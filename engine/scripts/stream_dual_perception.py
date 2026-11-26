# Copyright (C) 2026 Daniel Felipe Peña Bascur
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Procesa libremente y publica muestras JPEG indexadas por tiempo de fuente."""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import threading
import time
import traceback
from datetime import datetime
from uuid import UUID
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import cv2
import numpy as np
import torch

from operix_engine.byte_tracker import ByteTrackConfig, ByteTracker
from operix_engine.candidate_transport import candidate_payloads
from operix_engine.event_outbox import EventOutbox
from operix_engine.event_publishing import EventContext, HttpEventSink
from operix_engine.framing import RecordedFraming
from operix_engine.dual_perception import ClassPerceptionChannel, DualPerception
from operix_engine.operational_config import load_operational_config
from operix_engine.rules import EquipmentScopeAudit, RuleEngine
from operix_engine.spatiotemporal import SpatiotemporalAnalyzer
from operix_engine.video_event_pipeline import _visible_tracks
from operix_engine.video_processor import RecordedVideoSource, VideoContractError, VideoSourceError, inspect_recorded_video
from operix_engine.visualization import OpenCvRenderer, TrajectoryAccumulator, VisualizationConfig
from operix_engine.yolo_detector import YoloDetector, YoloDetectorConfig


def _write_atomic(path: Path, data: bytes, *, mtime_ns: int | None = None) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_bytes(data)
    if mtime_ns is not None:
        os.utime(temporary, ns=(mtime_ns, mtime_ns))
    for attempt in range(20):
        try:
            os.replace(temporary, path)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.01)  # Lectura concurrente breve del Backend en Windows.


def _status(directory: Path, **fields: object) -> None:
    _write_atomic(
        directory / "status.json",
        json.dumps(fields, ensure_ascii=False).encode("utf-8"),
    )


def _preview_due(frame_index, total, source_fps, previous, fps):
    """Muestrea la fuente, no el throughput; la API reproduce estas muestras a 1×."""
    if any(not math.isfinite(rate) or rate <= 0 for rate in (fps, source_fps)):
        raise ValueError("Los FPS de fuente y preview deben ser positivos y finitos")
    return (
        previous is None or frame_index == 0 or frame_index + 1 == total
        or math.floor(frame_index * fps / source_fps + 1e-9)
        > math.floor(previous * fps / source_fps + 1e-9)
    )


def _validated_zone(config, polygon_path: Path | None):
    if polygon_path is None:
        return config
    points = json.loads(polygon_path.read_text(encoding="utf-8"))
    if len(config.zones) != 1:
        raise ValueError("El editor requiere exactamente una zona en el perfil")
    zone = replace(config.zones[0], polygon=tuple(tuple(point) for point in points))
    # La pertenencia valida lados, área y autointersecciones con el mismo Motor.
    from operix_engine.zone_geometry import NormalizedPoint, point_in_zone

    point_in_zone(NormalizedPoint(0, 0), zone)
    return replace(config, zones=(zone,))


def _publish_preview(frame, directory: Path, frame_index: int, width: int) -> None:
    preview = frame
    if width and frame.shape[1] > width:
        height = round(frame.shape[0] * width / frame.shape[1])
        preview = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    success, encoded = cv2.imencode(".jpg", preview, [cv2.IMWRITE_JPEG_QUALITY, 80])
    if not success:
        raise RuntimeError("No se pudo codificar el frame de preview")
    # JPEG comprimidos en disco temporal; no se acumulan frames raw en RAM.
    _write_atomic(directory / f"{frame_index:09d}.jpg", encoded.tobytes())


def _analyzed_batches(frames, perception, batch_size, synchronize):
    """Lectura acotada; nunca omite frames ni reordena tracking/análisis."""
    if type(batch_size) is not int or batch_size <= 0:
        raise ValueError("batch_size debe ser entero positivo")
    iterator = iter(frames)
    while True:
        batch = []
        for _ in range(batch_size):
            tick = time.perf_counter_ns()
            try:
                index, frame = next(iterator)
            except StopIteration:
                break
            batch.append((index, frame, (time.perf_counter_ns() - tick) / 1e6))
        if not batch:
            return
        if batch_size == 1:
            results = (perception.process(batch[0][1], synchronize=synchronize),)
        else:
            results = perception.process_batch(
                tuple(item[1] for item in batch), synchronize=synchronize,
            )
        yield tuple((index, frame, observed, timing, decode_ms)
                    for (index, frame, decode_ms), (observed, timing)
                    in zip(batch, results, strict=True))


def _analyzed_frames(frames, perception, batch_size, synchronize):
    """Solapa un lote siguiente con render/IPC del actual; memoria acotada a dos."""
    batches = iter(_analyzed_batches(frames, perception, batch_size, synchronize))
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="operix-perception") as pool:
        future = pool.submit(next, batches, None)
        try:
            while True:
                batch = future.result()
                if batch is None:
                    return
                future = pool.submit(next, batches, None)
                yield from batch
        finally:
            future.cancel()


def _open_result_writer(path: Path, fps: float, dimensions: tuple[int, int]):
    """H.264 sin sondear el codificador FFmpeg incompatible en Windows.

    MSMF ya era el backend efectivo en este entorno. CAP_ANY intentaba antes
    FFmpeg sin OpenH264, entrando en la ruta de error asociada a OpenCV #30017.
    No se silencian logs ni se cambia a un códec menos compatible.
    """
    backend = cv2.CAP_MSMF if sys.platform == "win32" else cv2.CAP_ANY
    writer = cv2.VideoWriter(
        str(path), backend, cv2.VideoWriter_fourcc(*"avc1"), fps, dimensions,
    )
    if not writer.isOpened():
        writer.release()
        raise RuntimeError("Este equipo no dispone del codificador H.264 requerido para el resultado")
    return writer


def _release_analysis_resources(frames, writer) -> None:
    """Intenta ambos cierres y conserva todos los errores, incluido el de análisis."""
    original = sys.exception()
    failures = []
    for close in (frames.close, writer.release):
        try:
            close()
        except BaseException as error:
            failures.append(error)
    if failures:
        if original is not None:
            raise BaseExceptionGroup("Falló el análisis y su cleanup", [original, *failures]) from None
        if len(failures) == 1:
            raise failures[0]
        raise BaseExceptionGroup("Fallaron ambos cierres del análisis", failures)


def process(args: argparse.Namespace) -> None:
    from run_dual_perception import checked_file, model_identity
    from rtsp_lab_onnx import load_unified_perception, unified_selected

    unified = unified_selected(os.environ)
    if unified and args.batch_size != 1:
        raise ValueError("UNIFIED V7 requiere inferencia de un fotograma por llamada")
    if not unified:
        checked_file(args.person_weights, args.person_sha256, "person_weights")
        checked_file(args.forklift_weights, args.forklift_sha256, "forklift_weights")
    _status(args.session_dir, state="preparing", frame=0, total=None, percent=None,
            detail="Verificando integridad y cadencia del video")
    inspection = inspect_recorded_video(args.video)
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA no está disponible para ambos detectores")
    config = _validated_zone(load_operational_config(args.config), args.polygon)
    source_sha256 = None
    if config.calibration or config.equipment_profile:
        import hashlib
        with args.video.open("rb") as media:
            source_sha256 = hashlib.file_digest(media, "sha256").hexdigest()
        if config.calibration and config.calibration["source_sha256"] != source_sha256:
            raise ValueError("La calibración pertenece a otra fuente")
    outbox = None
    context = None
    persistence = {"state": "disabled", "candidates": 0, "saved": 0, "failed": 0}
    if getattr(args, "event_context", None):
        document = json.loads(args.event_context.read_text(encoding="utf-8"))
        context = EventContext(UUID(document["analysis_run_id"]), config.view_id,
                               datetime.fromisoformat(document["analysis_started_at"]), document["source"])
        outbox = EventOutbox(args.event_context.parent, HttpEventSink(document["api_url"], local_only=True))
        persistence = {"state": "pending", "candidates": 0, "saved": 0, "failed": 0}
    visual = VisualizationConfig(max_trajectory_points=60, inactive_retention_frames=30, relations=config.relations)
    renderer = OpenCvRenderer(visual)
    histories = {name: TrajectoryAccumulator(visual) for name in ("person", "forklift")}

    def channel(name: str, weights: Path, confidence: float, iou: float):
        detector = None if unified else YoloDetector(YoloDetectorConfig(
            weights, confidence_threshold=confidence, device="cuda",
            image_size=640, iou_threshold=iou,
        ))
        return ClassPerceptionChannel(name, detector, ByteTracker(ByteTrackConfig()))

    perception = DualPerception(
        person=channel("person", args.person_weights, 0.10, 0.70),
        forklift=channel("forklift", args.forklift_weights, 0.45, 0.55),
    )
    identities = {"person": model_identity(args.person_sha256),
                  "forklift": model_identity(args.forklift_sha256)}
    if unified:
        perception, model_id = load_unified_perception(
            Path(os.environ["OPERIX_UNIFIED_V7_DIR"]), perception,
            np.zeros((384, 640, 3), dtype=np.uint8), torch.cuda.synchronize,
            source_sha256=context.source["video_sha256"] if context and context.source["kind"] == "demo" else None,
        )
        identities = dict.fromkeys(("person", "forklift"), model_id)
    with RecordedVideoSource(args.video) as source:
        metadata = source.metadata()
        if metadata != inspection.metadata:
            raise VideoContractError("INVALID_METADATA", "La fuente cambió después de la verificación")
        partial_result = args.session_dir / "annotated.partial.mp4"
        final_result = args.session_dir / "annotated.mp4"
        writer = _open_result_writer(
            partial_result, metadata.declared_fps, (metadata.width, metadata.height),
        )
        output_backend = writer.getBackendName()
        analyzer = SpatiotemporalAnalyzer(
            width=metadata.width, height=metadata.height,
            fps=metadata.declared_fps, zones=config.zones,
            proximity_roles=config.proximity_roles,
            calibration=config.calibration, motion=config.motion, observe_occupants=config.observe_occupants,
            equipment_profile=config.equipment_profile, source_sha256=source_sha256,
        )
        framing = RecordedFraming(config.calibration)
        rules = None if framing.manually_invalid else RuleEngine(config)
        started = time.perf_counter()
        total = inspection.frame_count
        processed = 0
        observed = None
        totals_ms = {name: 0.0 for name in (
            "decode", "person_detector", "forklift_detector", "tracking",
            "rules", "renderer", "jpeg", "video_write", "status_ipc",
        )}
        measured = 0
        batch_size = getattr(args, "batch_size", 4)
        frames = iter(_analyzed_frames(source.frames(), perception, batch_size, torch.cuda.synchronize))
        last_preview = None
        excluded_observations = 0
        last_occupant_exclusion = None
        equipment_audit = EquipmentScopeAudit() if any(
            rule.enabled and "equipment_category" in rule.parameters for rule in config.rules
        ) else None

        def equipment_status():
            if equipment_audit is None and config.equipment_profile is None:
                return {}
            return {"equipment_context": {
                "taxonomy": analyzer.equipment_taxonomy.to_dict(),
                "rule_scope": equipment_audit.snapshot() if equipment_audit is not None else [],
            }}

        preview_fps = getattr(args, "preview_fps", 10.0)
        preview_dir = args.session_dir / "preview"
        preview_dir.mkdir(exist_ok=True)
        try:
            while True:
                try:
                    entry = next(frames)
                except StopIteration:
                    break
                frame_index, frame, observed, timing, decode_ms = entry
                if frame_index != processed or frame_index >= total:
                    raise VideoContractError("INVALID_METADATA", "La segunda lectura no coincide con la verificación")
                if frame_index == 0 and not unified:
                    devices = (
                        perception.person.detector.model_device,
                        perception.forklift.detector.model_device,
                    )
                    if any(not device.startswith("cuda") for device in devices):
                        raise RuntimeError("Un detector no quedó en CUDA")
                tick = time.perf_counter_ns()
                visible_tracks, _, _ = _visible_tracks(
                    observed.person_tracks + observed.forklift_tracks,
                    metadata.width, metadata.height,
                )
                timestamp = inspection.timestamps[frame_index]
                detections = observed.person_detections + observed.forklift_detections
                spatial_allowed = framing.update(
                    frame, frame_index, timestamp, (item.bounding_box for item in detections),
                )
                spatial = analyzer.update(
                    frame_index, visible_tracks, timestamp_s=timestamp, image_only=not spatial_allowed,
                )
                result = rules.evaluate(spatial) if spatial_allowed else None
                frame_candidates = candidate_payloads(result.candidates) if result is not None else []
                if equipment_audit is not None and result is not None:
                    equipment_audit.update(result)
                if config.observe_occupants and result is not None:
                    for item in result.evaluations:
                        if item.reason == "possible_occupant":
                            excluded_observations += 1
                            last_occupant_exclusion = {
                                "frame_index": frame_index, "timestamp_s": timestamp, "epoch": spatial.epoch,
                                "rule_id": item.rule_id, "rule_version": item.rule_version,
                                "person_track_id": item.interaction.person.track_id,
                                "forklift_track_id": item.interaction.forklift.track_id,
                                "reason": item.reason, "association": asdict(item.occupant_association),
                            }
                rules_ms = (time.perf_counter_ns() - tick) / 1e6
                tick = time.perf_counter_ns()
                annotated = frame
                occupied = []
                object_boxes = [track.bounding_box for track in visible_tracks]
                for zone in config.zones if result is not None else ():
                    if not zone.enabled:
                        continue
                    event = any(item.zone_id == zone.zone_id for item in result.candidates)
                    annotated = renderer.render_zone(
                        annotated, zone, event=event, occupied=occupied, object_boxes=object_boxes,
                    )
                for name in ("person", "forklift"):
                    tracks = getattr(observed, f"{name}_tracks")
                    annotated = renderer.render_tracks(
                        annotated, tracks, histories[name].update(frame_index, tracks),
                        occupied=occupied, object_boxes=object_boxes,
                    )
                annotated = renderer.render_proximity(
                    annotated, spatial, result, metric_expected=config.calibration is not None, occupied=occupied,
                )
                renderer_ms = (time.perf_counter_ns() - tick) / 1e6
                if outbox is not None and result is not None and result.candidates:
                    image = annotated
                    height, width = image.shape[:2]
                    if max(width, height) > 960:
                        scale = 960 / max(width, height)
                        image = cv2.resize(image, (round(width * scale), round(height * scale)))
                    try:
                        encoded, png = cv2.imencode(".png", image)
                    except cv2.error:
                        encoded, png = False, None
                    evidence = png.tobytes() if encoded and png is not None else None
                    if evidence is not None and len(evidence) > 2 * 1024 * 1024:
                        evidence = None
                    outbox.enqueue(result.candidates, context, evidence, fallback_frame=image)
                    persistence = outbox.summary()
                tick = time.perf_counter_ns()
                writer.write(annotated)
                video_write_ms = (time.perf_counter_ns() - tick) / 1e6
                tick = time.perf_counter_ns()
                if _preview_due(frame_index, total, metadata.declared_fps, last_preview, preview_fps):
                    _publish_preview(annotated, preview_dir, frame_index, args.preview_width)
                    last_preview = frame_index
                jpeg_ms = (time.perf_counter_ns() - tick) / 1e6
                processed = frame_index + 1
                if frame_index >= 20:
                    measured += 1
                    stage = {
                        "decode": decode_ms,
                        "person_detector": timing.person_inference_s * 1000,
                        "forklift_detector": timing.forklift_inference_s * 1000,
                        "tracking": (timing.person_tracking_s + timing.forklift_tracking_s) * 1000,
                        "rules": rules_ms, "renderer": renderer_ms,
                        "jpeg": jpeg_ms, "video_write": video_write_ms,
                    }
                    for name, milliseconds in stage.items():
                        totals_ms[name] += milliseconds
                elapsed = max(time.perf_counter() - started, 1e-9)
                tick = time.perf_counter_ns()
                _status(
                    args.session_dir, state="processing", frame=processed, total=total,
                    percent=min(99.9, round(100 * processed / total, 1)),
                    fps=round(processed / elapsed, 2), width=metadata.width,
                    height=metadata.height, source_fps=metadata.declared_fps,
                    preview_sample_fps=preview_fps, preview_latest_frame=last_preview,
                    person_detections=len(observed.person_detections),
                    forklift_detections=len(observed.forklift_detections),
                    person_tracks=len(observed.person_tracks),
                    forklift_tracks=len(observed.forklift_tracks),
                    candidates=frame_candidates, persistence=persistence,
                    **equipment_status(),
                    **({"occupant_context": {
                        "excluded_pair_rule_observations": excluded_observations,
                        "last_exclusion": last_occupant_exclusion,
                        "uncertain_pairs": sum(item.state == "UNCERTAIN"
                                               for item in spatial.occupant_associations.values()),
                    }} if config.observe_occupants else {}),
                    framing=framing.status(),
                    equipment_motion=[dict(track_id=o.track_id, class_name=o.class_name, **o.motion.to_dict())
                                      for o in spatial.objects if o.motion is not None],
                    declared_frame_count=metadata.declared_frame_count,
                    timestamp_source=inspection.timestamp_source, warnings=inspection.warnings,
                )
                if frame_index >= 20:
                    totals_ms["status_ipc"] += (time.perf_counter_ns() - tick) / 1e6
            if processed != total:
                raise VideoContractError("TRUNCATED_INPUT", "La lectura terminó antes del total previamente verificado")
            if last_preview != processed - 1:
                # También termina correctamente cuando la fuente no declaró su cantidad de frames.
                _publish_preview(annotated, preview_dir, processed - 1, args.preview_width)
                last_preview = processed - 1
        finally:
            _release_analysis_resources(frames, writer)
        capture = cv2.VideoCapture(str(partial_result))
        try:
            encoded_frames = int(round(capture.get(cv2.CAP_PROP_FRAME_COUNT)))
            encoded_fps = float(capture.get(cv2.CAP_PROP_FPS))
            encoded_width = int(round(capture.get(cv2.CAP_PROP_FRAME_WIDTH)))
            encoded_height = int(round(capture.get(cv2.CAP_PROP_FRAME_HEIGHT)))
            decoded_frames = 0
            while True:
                decoded, _ = capture.read()
                if not decoded:
                    break
                decoded_frames += 1
        finally:
            capture.release()
        if (decoded_frames != processed or encoded_frames != processed or
                abs(encoded_fps - metadata.declared_fps) > 0.1 or
                (encoded_width, encoded_height) != (metadata.width, metadata.height)):
            raise RuntimeError("El MP4 H.264 final no conservó frames, FPS o resolución")
        os.replace(partial_result, final_result)
        if outbox is not None:
            outbox.enqueue((), context, None)
            persistence = outbox.summary()
        _status(
            args.session_dir, state="completed", frame=processed,
            total=processed, percent=100, fps=round(processed / max(time.perf_counter() - started, 1e-9), 2),
            termination_reason="NORMAL_EOF", declared_frame_count=metadata.declared_frame_count,
            timestamp_source=inspection.timestamp_source, warnings=inspection.warnings,
            width=metadata.width, height=metadata.height,
            source_fps=metadata.declared_fps,
            preview_sample_fps=preview_fps, preview_latest_frame=last_preview,
            person_detections=len(observed.person_detections),
            forklift_detections=len(observed.forklift_detections),
            person_tracks=len(observed.person_tracks),
            forklift_tracks=len(observed.forklift_tracks),
            candidates=frame_candidates, persistence=persistence,
            **equipment_status(),
            framing=framing.status(),
            equipment_motion=[dict(track_id=o.track_id, class_name=o.class_name, **o.motion.to_dict())
                              for o in spatial.objects if o.motion is not None],
            result_video={"codec": "H.264/avc1", "encoder_backend": output_backend,
                          "fps": encoded_fps, "frames": encoded_frames,
                          "width": encoded_width, "height": encoded_height},
            timing_ms={name: round(value / measured, 3) for name, value in totals_ms.items()}
            if measured else None,
            model_identities=identities,
            **({"fixed_equipment_suppressed": fixed.suppressed}
               if (fixed := getattr(perception, "fixed_equipment", None)) else {}),
            **({"occupant_context": {"excluded_pair_rule_observations": excluded_observations,
                                    "last_exclusion": last_occupant_exclusion}}
               if config.observe_occupants else {}),
            profiling_frames=measured,
            performance={"detection_batch_size": batch_size, "preview_target_fps": preview_fps,
                         "detector_timing": "amortized batch milliseconds per frame"},
        )


def watch_backend_lifetime() -> None:
    def wait_for_backend():
        try:
            os.read(sys.stdin.fileno(), 1)
        finally:
            # EOF (including a crash of Django) invalidates this worker's session.
            os._exit(1)

    threading.Thread(target=wait_for_backend, name="backend-lifetime", daemon=True).start()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-dir", required=True, type=Path)
    parser.add_argument("--video", required=True, type=Path)
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--polygon", type=Path)
    parser.add_argument("--person-weights", required=True, type=Path)
    parser.add_argument("--person-sha256", required=True)
    parser.add_argument("--forklift-weights", required=True, type=Path)
    parser.add_argument("--forklift-sha256", required=True)
    parser.add_argument("--preview-width", type=int, default=1280)
    parser.add_argument("--preview-fps", type=float, default=10.0)
    parser.add_argument("--batch-size", type=int, default=1)
    parser.add_argument("--event-context", type=Path)
    args = parser.parse_args()
    if os.environ.get("OPERIX_WORKER_PARENT_PIPE") == "1":
        watch_backend_lifetime()
    try:
        process(args)
    except Exception as error:
        _write_atomic(args.session_dir / "error.log", traceback.format_exc().encode("utf-8"))
        try:
            previous = json.loads((args.session_dir / "status.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            previous = {}
        previous.pop("result_video", None)
        previous.update(state="error", detail="El Motor no pudo procesar el video o la zona.",
                        termination_reason=error.reason if isinstance(error, VideoContractError) else
                        "DECODE_FAILURE" if isinstance(error, VideoSourceError) else "PROCESSING_FAILURE")
        if previous.get("percent") is not None:
            previous["percent"] = min(99.9, previous["percent"])
        _status(args.session_dir, **previous)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
