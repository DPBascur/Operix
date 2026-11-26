"""Motor continuo para una fuente RTSP interna autorizada por el Backend."""

import argparse
from collections import Counter, deque
from concurrent.futures import Future, ThreadPoolExecutor
from contextlib import nullcontext, redirect_stderr
from dataclasses import dataclass, replace
from datetime import datetime, timedelta, timezone
from functools import cached_property, partial
import hashlib
import ipaddress
import json
import math
import os
from pathlib import Path
import re
import signal
import sys
from threading import Event, Thread
from time import perf_counter as monotonic
from urllib.parse import urlsplit
from uuid import UUID

import cv2
import numpy as np
import torch

from operix_engine.byte_tracker import ByteTrackConfig, ByteTracker
from operix_engine.dual_perception import ClassPerceptionChannel, DualPerception, PerceptionFrame
from operix_engine.framing import FramingGuard
from operix_engine.event_publishing import (
    EventContext, HttpEventSink, event_candidate_payload, publish_document_with_retries,
    report_evidence_with_retries, upload_evidence_with_retries,
)
from operix_engine.operational_config import load_operational_config
from operix_engine.pattern_framing import PatternFramingGuard
from operix_engine.rtsp_inference import InferenceBusy, InferenceClient, InferenceError, InferenceTimeout
from operix_engine.rtsp_lab_clips import ClipStore, JpegRing
from operix_engine.rtsp_lab_overlay import OverlayMetadata
from operix_engine.rtsp_frame_clock import ClockedReader
from operix_engine.rtsp_lab_policy import CameraRateBudget, EventAdmission, EventPolicy, InvalidEventPolicy
from operix_engine.rtsp_pilot import Capture, Epoch
from operix_engine.rules import EquipmentScopeAudit, RuleEngine
from operix_engine.spatiotemporal import SpatiotemporalAnalyzer
from operix_engine.video_event_pipeline import _visible_tracks
from operix_engine.visualization import OpenCvRenderer, TrajectoryAccumulator, VisualizationConfig
from run_rtsp_pilot import FORKLIFT_SHA, PERSON_SHA, Reader, checked_file, detector
from rtsp_lab_onnx import cuda_detectors, load_unified_perception, unified_selected
from stream_dual_perception import _write_atomic


MAX_SECONDS = 1800
PREVIEW_INTERVAL = .1
STATUS_INTERVAL = 1
PNG_LIMIT = 2 * 1024 * 1024
POST_LIMIT = 2 * 1024 * 1024
INFERENCE_STALL_SECONDS = 5
WARM_IDLE_SECONDS = 12
WARM_PROCESS_SECONDS = 900
PYTORCH_PROFILE = "pytorch-fp32"
ONNX_PROFILE = "onnx-cuda"
UNIFIED_PROFILE = "unified-v7"
DETECTOR_THRESHOLDS = {"person": (.10, .70), "forklift": (.45, .55)}


class InvalidInferenceProfile(ValueError):
    pass


class OnnxStartupError(RuntimeError):
    pass


def inference_profile(env, args):
    try:
        unified = unified_selected(env)
    except ValueError as error:
        raise InvalidInferenceProfile(str(error)) from error
    if unified:
        if env.get("OPERIX_RTSP_INFERENCE_SOCKET"):
            raise InvalidInferenceProfile("UNIFIED V7 requiere un worker dedicado")
        return UNIFIED_PROFILE
    profile = env.get("OPERIX_RTSP_LAB_INFERENCE_PROFILE", PYTORCH_PROFILE)
    if profile not in (PYTORCH_PROFILE, ONNX_PROFILE):
        raise InvalidInferenceProfile("Perfil de inferencia RTSP lab inválido")
    if profile == ONNX_PROFILE and (
        env.get("OPERIX_RTSP_INFERENCE_SOCKET") or not env.get("OPERIX_RTSP_LAB_ONNX_DIR", "").strip()
        or args.width * 9 != args.height * 16
    ):
        raise InvalidInferenceProfile("ONNX CUDA requiere worker dedicado, artefactos locales y fuente 16:9")
    return profile


def utc_now():
    return datetime.now(timezone.utc)


def authorized_url(env):
    url = env.get("OPERIX_RTSP_URL", "")
    parsed = urlsplit(url)
    allowed = ipaddress.ip_address(env.get("OPERIX_RTSP_ALLOWED_IP", ""))
    if (parsed.scheme != "rtsp" or not parsed.hostname or ipaddress.ip_address(parsed.hostname) != allowed
            or not parsed.path.startswith("/") or parsed.fragment or parsed.port == 0
            or any(ord(char) <= 32 or ord(char) == 127 for char in url)):
        raise ValueError("Fuente fuera de la autorización RTSP")
    return url


def load_context(output, config_path):
    document = json.loads((output / "context.json").read_text(encoding="utf-8"))
    source = document["source"]
    if (source["kind"] != "lab" or source["timestamp_basis"] != "LAB_RECEPTION_UTC"
            or any(not re.fullmatch(r"[0-9a-fA-F]{64}", source[key])
                   for key in ("video_sha256", "config_sha256"))):
        raise ValueError("Identidad de fuente lab inválida")
    snapshot = config_path.read_bytes()
    config = load_operational_config(config_path)
    if (config_path.read_bytes() != snapshot
            or hashlib.sha256(snapshot).hexdigest() != source["config_sha256"].lower()):
        raise ValueError("La configuración no coincide con el contexto")
    if config.calibration:
        camera_id = source.get("camera_id")
        manual = config.calibration.get("manual_evidence")
        if (camera_id != config.view_id or not (
                config.calibration.get("pattern_evidence") or manual)
                or config.calibration["source_sha256"]
                != hashlib.sha256(f"operix:camera:{camera_id}".encode()).hexdigest()):
            raise ValueError("La calibración RTSP requiere una referencia confirmada de esta cámara")
        if manual and (manual["capture"]["camera_id"] != camera_id
                       or manual["capture"]["source_sha256"] != source["video_sha256"]):
            raise ValueError("La referencia manual RTSP pertenece a otra grabación")
    elif config.motion and config.motion.unit == "m":
        raise ValueError("RTSP lab requiere configuración de imagen sin calibración ligada a un archivo")
    context = EventContext(UUID(document["analysis_run_id"]), config.view_id,
                           datetime.fromisoformat(document["analysis_started_at"]), source)
    return context, config


def reception_payload(candidate, context, received_at, processed_at, pts, uses_pts):
    source = {**context.source, "capture": {
        "received_at": received_at.isoformat(), "processed_at": processed_at.isoformat(),
        "source_pts_s": pts, "time_basis": "source_pts" if uses_pts else "local_arrival",
    }}
    # El candidato conserva el reloj de la época, mientras occurred_at documenta la recepción UTC.
    return event_candidate_payload(candidate, replace(
        context, recording_started_at=received_at - timedelta(seconds=candidate.timestamp_s), source=source,
    ))


class WorkerStatus:
    def __init__(self, args):
        self.args = args
        self.started = monotonic()
        self.last_update = -math.inf
        self.state = None
        self.run_id = None
        self.inference_mode = "dedicated"
        self.inference_profile = None
        self.awaiting_next = False
        self.event_policy = None
        self.equipment_scope = None
        self.capture = None
        self.epochs = Counter()
        self.received = deque(maxlen=600)
        self.capture_reads = deque(maxlen=600)
        self.completed = deque(maxlen=600)
        self.connection = 0
        self.timings = {name: deque(maxlen=600) for name in (
            "arrival_to_result", "queue_age", "inference", "rules", "jpeg",
            "person_detector", "forklift_detector", "tracking", "spatial_guard", "geometry",
            "rule_evaluation", "overlays",
            "png", "publication", "clip", "arrival_to_publication", "inference_request",
            "inference_queue", "person_batch", "forklift_batch",
            "registration_queue", "registration", "arrival_to_registration", "postroll",
            "png_upload", "arrival_to_png", "arrival_to_clip", "evidence_status",
        )}
        self.metrics = Counter({key: 0 for key in (
            "frames_processed", "candidates", "events_submitted", "events_published", "events_duplicate",
            "events_failed", "events_skipped_quota", "events_skipped_backpressure",
            "events_skipped_rate_limit", "events_skipped_rate_unavailable", "events_skipped_episode_duplicate",
            "clips_saved",
            "clips_existing", "clips_unavailable", "clips_disk_limit", "clips_failed", "clips_storage_busy",
            "evidence_saved", "evidence_failed", "png_skipped_disk_limit",
            "evidence_skipped_storage_busy", "evidence_skipped_storage_error",
            "clips_expired", "clip_retention_errors",
            "registration_attempts", "png_upload_attempts", "evidence_status_attempts",
            "evidence_status_failed", "tracking_resets", "tracking_preserved_gaps",
        )})
        self.preview_frame = None
        self.last_frame_at = None
        self.last_frame_received = None
        self.epoch = 0
        self.framing = None
        self.last_framing_state = None
        self.inference_drops = Counter()
        self.inference_batch_sizes = Counter()

    def capture_trace(self, kind, connection, timestamp, **fields):
        # Capture invoca el callback con el bloqueo de ready.
        if kind == "open":
            self.connection = connection
        elif kind == "decoded":
            self.received.append((timestamp, connection))
            if "read_started" in fields:
                self.capture_reads.append((timestamp - fields["read_started"]) * 1000)

    def write(self, state, reason=None):
        now = monotonic()
        framing_state = None
        if self.framing is not None:
            if state in {"reconnecting", "error", "completed", "stopped"}:
                self.framing.suspend("capture_unavailable")
            framing_state = (self.framing.state, self.framing.reason)
        if (reason is None and state == self.state and framing_state == self.last_framing_state
                and now - self.last_update < STATUS_INTERVAL):
            return
        elapsed = now - self.started
        capture_counts = {}
        decoded_recently = 0
        arrivals = []
        capture_reads = ()
        queue_depth = queue_peak = 0
        if self.capture is not None:
            with self.capture.ready:
                capture_counts = dict(self.capture.counts)
                received = [(timestamp, connection) for timestamp, connection in self.received
                            if now - 5 <= timestamp <= now]
                arrivals = [timestamp for timestamp, connection in received if connection == self.connection]
                decoded_recently = len(received)
                queue_depth = len(self.capture.queue)
                queue_peak = self.capture.depth
                capture_reads = tuple(self.capture_reads)
        received_fps = 0.0
        if len(arrivals) >= 2 and now - arrivals[-1] <= .5 and arrivals[-1] > arrivals[0]:
            received_fps = round((len(arrivals) - 1) / (arrivals[-1] - arrivals[0]), 2)
        timing_metrics = {}
        for name, values in (*self.timings.items(), ("capture_read_wall", capture_reads)):
            ordered = sorted(values)
            timing_metrics[f"{name}_ms"] = round(values[-1], 2) if values else None
            for quantile in (.50, .95):
                timing_metrics[f"p{int(quantile * 100)}_{name}_ms"] = (
                    round(ordered[math.ceil(quantile * len(ordered)) - 1], 2) if ordered else None
                )
        results_recently = sum(now - 5 <= timestamp <= now for timestamp, _ in self.completed)
        covered = None
        if decoded_recently:
            completed_from_recent_frames = sum(now - 5 <= received <= now for _, received in self.completed)
            covered = min(1., completed_from_recent_frames / decoded_recently)
        api_state = {"starting": "connecting", "processing": "analyzing", "completed": "stopped"}.get(state, state)
        source_fps = getattr(self.args, "source_fps", None) or self.args.fps
        error_message = None
        if state == "error":
            error_message = (
                "El Motor compartido dejó de responder. Vuelva a iniciar cuando esté disponible."
                if reason == "INFERENCE_UNAVAILABLE" else "El Motor RTSP lab no pudo continuar."
            )
        document = {
            "state": state, "status": api_state, "updated_at": utc_now().isoformat(), "termination_reason": reason,
            "last_frame_at": self.last_frame_at,
            "last_error": error_message,
            "analysis_run_id": self.run_id,
            "capture_ready": self.capture is not None,
            "awaiting_next": self.awaiting_next,
            "metrics": {
                **self.metrics, **timing_metrics, "elapsed_s": round(elapsed, 3), "received_fps": received_fps,
                "source_fps": source_fps if math.isfinite(source_fps) else None,
                "configured_analysis_fps": self.args.fps if math.isfinite(self.args.fps) else None,
                "frames_sampling_skipped": capture_counts.get("sampling_skip", 0),
                "analysis_fps": round(self.metrics["frames_processed"] / max(elapsed, 1e-9), 2),
                "analysis_fps_5s": round(results_recently / 5, 2),
                "observed_fraction_5s": round(covered, 4) if covered is not None else None,
                "queue_depth": queue_depth, "max_queue_depth": queue_peak,
                "last_frame_age_ms": (round((now - self.last_frame_received) * 1000, 2)
                                      if self.last_frame_received is not None else None),
                "frames_dropped": (sum(self.inference_drops.values())
                                   + sum(value for key, value in capture_counts.items() if key.endswith("_drop"))),
                "frames_inference_dropped": sum(self.inference_drops.values()),
                "frames_disconnect_dropped": capture_counts.get("disconnect_drop", 0)
                                             + self.inference_drops["disconnect"],
                "inference_drops": dict(self.inference_drops),
                "inference_batch_sizes": dict(self.inference_batch_sizes),
                "inference_mode": self.inference_mode,
                "inference_profile": self.inference_profile,
                "width": self.args.width, "height": self.args.height, "capture": capture_counts,
                "epoch": self.epoch, "epochs": dict(self.epochs), "preview_frame": self.preview_frame,
                "preview_clock_basis": "local_receive_mtime" if self.preview_frame is not None else None,
                "event_limit": self.event_policy.event_limit if self.event_policy else None,
                "event_policy": self.event_policy.status() if self.event_policy else None,
                **({"equipment_rule_scope": self.equipment_scope.snapshot()} if self.equipment_scope is not None else {}),
                **({"framing": self.framing.status()} if self.framing is not None else {}),
            },
        }
        _write_atomic(self.args.output / "status.json", json.dumps(document, allow_nan=False).encode("utf-8"))
        self.last_update, self.state = now, state
        self.last_framing_state = framing_state


class LabPipeline:
    def __init__(self, config, args, *, infer_remotely=False, onnx_directory=None, unified_directory=None,
                 source_sha256=None, cached_detector=None):
        self.dimensions = args.width, args.height
        calibration = config.calibration
        self.framing = None
        invalidated = False
        if calibration is not None:
            invalidated = calibration["status"] == "invalid"
            if manual := calibration.get("manual_evidence"):
                directory = Path(__file__).resolve().parents[2] / "backend" / os.environ.get("OPERIX_MEDIA_ROOT", "media")
                digest = manual["preview_sha256"]
                raw = (directory / "calibration-references" / f"{digest}.jpg").read_bytes()
                if hashlib.sha256(raw).hexdigest() != digest:
                    raise ValueError("La referencia manual no coincide con la calibración")
                reference = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
                if reference is None:
                    raise ValueError("La imagen de referencia manual no se puede leer")
                self.framing = FramingGuard(reference, operator_invalidated=invalidated)
            else:
                self.framing = PatternFramingGuard(
                    calibration["pattern_evidence"], dimensions=self.dimensions, operator_invalidated=invalidated,
                )
        if infer_remotely or unified_directory is not None:
            detectors = nullcontext((None, None))
        else:
            checked_file(args.person_weights, PERSON_SHA, "PERSON")
            checked_file(args.forklift_weights, FORKLIFT_SHA, "FORKLIFT")
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA no disponible")
            torch.set_float32_matmul_precision("highest")
            torch.backends.cudnn.allow_tf32 = False
            if onnx_directory is None:
                detectors = nullcontext((
                    detector(args.person_weights, *DETECTOR_THRESHOLDS["person"]),
                    detector(args.forklift_weights, *DETECTOR_THRESHOLDS["forklift"]),
                ))
            else:
                specs = {
                    role: {"confidence": confidence, "nms_iou": iou, "class_filter": role}
                    for role, (confidence, iou) in DETECTOR_THRESHOLDS.items()
                }
                detectors = cuda_detectors(onnx_directory, specs)
        with detectors as (person, forklift):
            self.perception = DualPerception(
                person=ClassPerceptionChannel("person", person, ByteTracker(ByteTrackConfig())),
                forklift=ClassPerceptionChannel("forklift", forklift, ByteTracker(ByteTrackConfig())),
            )
            if unified_directory is not None:
                self.perception, _ = load_unified_perception(
                    unified_directory, self.perception,
                    np.zeros((args.height, args.width, 3), dtype=np.uint8), torch.cuda.synchronize,
                    source_sha256=source_sha256,
                    cached_detector=cached_detector,
                )
            elif not infer_remotely:
                self.perception.process(np.zeros((args.height, args.width, 3), dtype=np.uint8),
                                        synchronize=torch.cuda.synchronize)
        self.analyzer = SpatiotemporalAnalyzer(
            width=args.width, height=args.height, fps=args.fps, zones=config.zones,
            proximity_roles=config.proximity_roles, calibration=calibration, motion=config.motion,
            observe_occupants=config.observe_occupants,
        )
        self.rules = None if invalidated else RuleEngine(config)
        self.equipment_scope = (
            EquipmentScopeAudit() if any(
                rule.enabled and "equipment_category" in rule.parameters for rule in config.rules
            ) else None
        )
        self.zones = tuple(zone for zone in config.zones if zone.enabled)
        visual = VisualizationConfig(max_trajectory_points=60, inactive_retention_frames=30, relations=config.relations)
        self.renderer = OpenCvRenderer(visual)
        self.histories = {name: TrajectoryAccumulator(visual) for name in ("person", "forklift")}

    def reset(self, epoch, *, preserve_tracking=False):
        if not preserve_tracking:
            self.perception.reset()
        # Image-only transitions can advance the spatial epoch on their own.
        self.analyzer.reset(epoch=max(epoch, self.analyzer.epoch + 1))
        if self.rules is not None:
            self.rules.reset()
        if self.framing is not None:
            self.framing.suspend("awaiting_pattern_match")
        for history in self.histories.values():
            history.reset()

    def process(self, frame, timestamp, *, detected=None, inference_ms=None, timings=None, observe_overlay=None):
        if detected is None:
            observed, timing = self.perception.process(frame.image, synchronize=torch.cuda.synchronize)
            inference_ms = (timing.person_inference_s + timing.forklift_inference_s) * 1000
            if timings is not None:
                timings["person_detector"].append(timing.person_inference_s * 1000)
                timings["forklift_detector"].append(timing.forklift_inference_s * 1000)
                timings["tracking"].append((timing.person_tracking_s + timing.forklift_tracking_s) * 1000)
        else:
            tracking_started = monotonic()
            observed = PerceptionFrame(detected.person, detected.forklift,
                                       self.perception.person.track(detected.person),
                                       self.perception.forklift.track(detected.forklift))
            if timings is not None:
                timings["tracking"].append((monotonic() - tracking_started) * 1000)
        rules_started = monotonic()
        tracks, _, _ = _visible_tracks(observed.person_tracks + observed.forklift_tracks, *self.dimensions)
        guard_started = monotonic()
        spatial_allowed = (
            self.framing is None or self.framing.update(frame.image, frame.index, frame.received) == "VALID"
        )
        geometry_started = monotonic()
        spatial = self.analyzer.update(frame.index, tracks, timestamp_s=timestamp, image_only=not spatial_allowed)
        evaluation_started = monotonic()
        result = self.rules.evaluate(spatial) if spatial_allowed and self.rules is not None else None
        if result is not None and self.equipment_scope is not None:
            self.equipment_scope.update(result)
        candidates = result.candidates if result is not None else ()
        overlay_started = monotonic()
        rules_ms = (overlay_started - rules_started) * 1000
        if observe_overlay is not None:
            observe_overlay(frame, tracks, spatial_allowed=spatial_allowed, spatial=spatial,
                            calibration=self.framing.state if self.framing else "UNCALIBRATED",
                            display_equipment=observed.display_equipment)
        annotated = frame.image
        occupied = []
        boxes = [track.bounding_box for track in tracks]
        active_zones = {item.zone_id for item in candidates}
        for zone in self.zones if spatial_allowed else ():
            annotated = self.renderer.render_zone(
                annotated, zone, event=zone.zone_id in active_zones, occupied=occupied, object_boxes=boxes,
            )
        for name, history in self.histories.items():
            class_tracks = getattr(observed, f"{name}_tracks")
            annotated = self.renderer.render_tracks(
                annotated, class_tracks, history.update(frame.index, class_tracks), occupied=occupied, object_boxes=boxes,
            )
        annotated = self.renderer.render_proximity(
            annotated, spatial, result, metric_expected=self.framing is not None, occupied=occupied,
        )
        if timings is not None:
            if self.framing is not None:
                timings["spatial_guard"].append((geometry_started - guard_started) * 1000)
            timings["geometry"].append((evaluation_started - geometry_started) * 1000)
            timings["rule_evaluation"].append((overlay_started - evaluation_started) * 1000)
            timings["overlays"].append((monotonic() - overlay_started) * 1000)
        return annotated, candidates, inference_ms, rules_ms


def evidence_png(image):
    height, width = image.shape[:2]
    scale = min(1.0, 960 / max(height, width))
    while True:
        sample = image if scale == 1 else cv2.resize(
            image, (max(1, round(width * scale)), max(1, round(height * scale))), interpolation=cv2.INTER_AREA,
        )
        encoded, png = cv2.imencode(".png", sample, [cv2.IMWRITE_PNG_COMPRESSION, 3])
        if not encoded:
            raise RuntimeError("La codificación PNG falló")
        if png.nbytes <= PNG_LIMIT:
            return png.tobytes()
        scale *= .75


@dataclass
class EventImage:
    image: np.ndarray | None

    @cached_property
    def encoded(self):
        started = monotonic()
        try:
            png = evidence_png(self.image)
        except (RuntimeError, cv2.error):
            png = None
        self.image = None
        return png, (monotonic() - started) * 1000


@dataclass(eq=False)
class PendingEvent:
    payload: dict
    image: EventImage
    received: float
    accepted: float
    registration: Future
    frames: list | None = None
    postroll_finished: float | None = None
    event_id: str | None = None
    evidence: Future | None = None
    post_bytes: int = 0


class EventPublisher:
    def __init__(self, sink, clips, registration_executor, evidence_executor, metrics, fps, timings=None, *,
                 policy, rate_budget=None):
        self.sink, self.clips, self.metrics = sink, clips, metrics
        self.registration_executor, self.evidence_executor = registration_executor, evidence_executor
        self.pending = []
        self.post_frames = math.floor(fps)
        self.timings = timings
        self.admission = EventAdmission(policy, rate_budget=rate_budget)

    @property
    def has_quota(self):
        return self.admission.has_quota(self.metrics["events_submitted"])

    @property
    def waiting(self):
        return any(job.postroll_finished is None for job in self.pending)

    def _register(self, payload, received, accepted):
        started = monotonic()
        # A timed-out response may follow a committed event. The identical
        # retry recovers its ID so the queued PNG and clip can be attached.
        result, attempts = publish_document_with_retries(self.sink, payload, None)
        finished = monotonic()
        elapsed = (finished - started) * 1000
        timings = {"registration_queue": (started - accepted) * 1000,
                   "registration": elapsed, "publication": elapsed}
        if result.event_id:
            arrival = (finished - received) * 1000
            timings.update(arrival_to_registration=arrival, arrival_to_publication=arrival)
        return result, attempts, timings

    def _save_evidence(self, job):
        timings = {"postroll": (job.postroll_finished - job.accepted) * 1000}
        counters = {}
        operational = self.admission.policy.mode == "operational"
        try:
            with self.clips.evidence_slot() if operational else nullcontext(True) as acquired:
                if acquired:
                    self._write_evidence(job, counters, timings, operational)
                else:
                    counters.update(evidence_skipped_storage_busy=1, evidence_failed=1)
        except OSError:
            counters["evidence_skipped_storage_error"] = 1
            if "evidence_saved" not in counters:
                counters["evidence_failed"] = 1

        started = monotonic()
        result, attempts = report_evidence_with_retries(
            self.sink, job.event_id, max_attempts=2,
        )
        timings["evidence_status"] = (monotonic() - started) * 1000
        counters["evidence_status_attempts"] = attempts
        counters["evidence_status_failed"] = int(result.status == "failed")
        return counters, timings

    def _write_evidence(self, job, counters, timings, operational):
        was_encoded = "encoded" in vars(job.image)
        png, png_ms = job.image.encoded
        if not was_encoded:
            timings["png"] = png_ms
        png_status = "failed"
        if operational and png is not None and not self.clips.png_fits(len(png), self.admission.policy.png_total_bytes):
            counters["png_skipped_disk_limit"] = 1
            png = None
        if png is not None:
            started = monotonic()
            result, attempts = upload_evidence_with_retries(
                self.sink, job.event_id, job.payload, png, max_attempts=2,
            )
            finished = monotonic()
            timings["png_upload"] = (finished - started) * 1000
            counters["png_upload_attempts"] = attempts
            if result.status in {"published", "duplicate"}:
                png_status = "ready"
                timings["arrival_to_png"] = (finished - job.received) * 1000
        counters["evidence_saved" if png_status == "ready" else "evidence_failed"] = 1

        started = monotonic()
        try:
            if operational:
                counters["clips_expired"], counters["clip_retention_errors"] = self.clips.expire()
            clip_status = self.clips.save(job.event_id, job.payload, job.frames or [])
        except (OSError, RuntimeError, ValueError, cv2.error):
            clip_status = "failed"
        finished = monotonic()
        counters[f"clips_{clip_status}"] = 1
        timings["clip"] = (finished - started) * 1000
        if clip_status in {"saved", "existing"}:
            timings["arrival_to_clip"] = (finished - job.received) * 1000

    def advance(self, index, data, ring):
        for job in self.pending:
            if job.postroll_finished is not None:
                continue
            if job.frames is None:
                job.frames = list(ring.snapshot())
                if not self.post_frames or not job.frames:
                    job.postroll_finished = monotonic()
            elif job.post_bytes + len(data) > POST_LIMIT:
                job.postroll_finished = monotonic()
            else:
                job.frames.append((index, data))
                job.post_bytes += len(data)
                if index >= job.payload["frame_index"] + self.post_frames:
                    job.postroll_finished = monotonic()

    def flush(self):
        for job in self.pending:
            if job.postroll_finished is None:
                job.postroll_finished = monotonic()

    def _record(self, counts, timings):
        self.metrics.update(counts)
        if self.timings is not None:
            for name, elapsed in timings.items():
                self.timings[name].append(elapsed)

    def collect(self, *, drain=False):
        for job in self.pending[:]:
            if job.event_id is None:
                if not (drain or job.registration.done()):
                    continue
                result, attempts, timings = job.registration.result()
                self._record({f"events_{result.status}": 1, "registration_attempts": attempts}, timings)
                if result.event_id is None:
                    self.pending.remove(job)
                    continue
                job.event_id = result.event_id
            if job.postroll_finished is not None and job.evidence is None:
                job.evidence = self.evidence_executor.submit(self._save_evidence, job)
            if job.evidence is not None and (drain or job.evidence.done()):
                self._record(*job.evidence.result())
                self.pending.remove(job)

    def submit(self, candidates, context, received_at, processed_at, frame, epoch, annotated):
        self.metrics["candidates"] += len(candidates)
        image = None
        for candidate in candidates:
            accepted = monotonic()
            reason = self.admission.suppress(candidate, now=accepted,
                                             submitted=self.metrics["events_submitted"], pending=len(self.pending))
            if reason:
                self.metrics[f"events_skipped_{reason}"] += 1
                continue
            payload = reception_payload(candidate, context, received_at, processed_at, frame.pts, epoch.uses_pts)
            if image is None:
                image = EventImage(annotated.copy())
            registration = self.registration_executor.submit(
                self._register, {**payload, "evidence_pending": True}, frame.received, accepted,
            )
            self.pending.append(PendingEvent(payload, image, frame.received, accepted, registration))
            self.metrics["events_submitted"] += 1


def run(args, status, stop_reason, *, model_cache=None):
    source_fps = getattr(args, "source_fps", None)
    source_fps = args.fps if source_fps is None else source_fps
    if not (0 < args.seconds <= MAX_SECONDS and 0 < args.fps <= source_fps <= 60
            and 0 < args.width <= 1920 and 0 < args.height <= 1080):
        raise ValueError("Límites de sesión inválidos")
    if reason := stop_reason():
        return reason
    event_policy = status.event_policy = EventPolicy.from_env(os.environ)
    profile = inference_profile(os.environ, args)
    url = authorized_url(os.environ)
    if not os.environ.get("OPERIX_EVENT_PUBLISH_TOKEN", "").strip():
        raise ValueError("Falta la autorización de publicación")
    sink = HttpEventSink(os.environ["OPERIX_EVENT_API_BASE_URL"], timeout_s=1, local_only=True)
    context, config = load_context(args.output, args.config)
    status.run_id = str(context.analysis_run_id)
    if model_cache is not None and (status.run_id != args.output.name
                                    or context.source.get("camera_id") != os.environ.get("OPERIX_RTSP_LAB_CAMERA_ID")):
        raise ValueError("La ejecución no corresponde al worker RTSP")
    media_root = (Path(__file__).resolve().parents[2] / "backend" / os.environ.get("OPERIX_MEDIA_ROOT", "media")).resolve()
    rate_budget = None
    if event_policy.mode == "operational":
        camera_id = os.environ.get("OPERIX_RTSP_LAB_CAMERA_ID")
        if camera_id != context.source.get("camera_id"):
            raise InvalidEventPolicy("RTSP camera does not match the authorized snapshot")
        rate_budget = CameraRateBudget(media_root, camera_id)
    stream_id = os.environ.get("OPERIX_RTSP_LAB_FRAME_CLOCK_ID")
    overlay = OverlayMetadata(args.output, status.run_id, config.zones if config else (),
                              write_atomic=_write_atomic, stream_id=stream_id)
    overlay.clear()
    clips = ClipStore(media_root, args.fps, total_bytes=event_policy.clip_total_bytes,
                      retention_days=event_policy.clip_retention_days, operational=event_policy.mode == "operational")
    if reason := stop_reason():
        return reason
    inference_socket = os.environ.get("OPERIX_RTSP_INFERENCE_SOCKET")
    inference = None
    if inference_socket:
        inference = InferenceClient(inference_socket, camera_id=context.source["camera_id"], run_id=status.run_id)
        status.inference_mode = "shared"
    if profile in (ONNX_PROFILE, UNIFIED_PROFILE):
        try:
            if profile == UNIFIED_PROFILE:
                cached = model_cache.get("detector") if model_cache is not None else None
                pipeline = LabPipeline(config, args, unified_directory=Path(os.environ["OPERIX_UNIFIED_V7_DIR"]),
                                       source_sha256=context.source["video_sha256"] if stream_id else None,
                                       cached_detector=cached)
                if model_cache is not None:
                    model_cache["detector"] = pipeline.perception.detector
                    status.metrics["reused_detector"] = cached is not None
            else:
                pipeline = LabPipeline(config, args, onnx_directory=Path(os.environ["OPERIX_RTSP_LAB_ONNX_DIR"]))
        except Exception as error:
            raise OnnxStartupError("No se pudo iniciar el perfil ONNX CUDA") from error
    else:
        pipeline = LabPipeline(config, args, infer_remotely=inference is not None)
    if inference is None:
        status.inference_profile = profile
    if config is not None and any(rule.enabled and "equipment_category" in rule.parameters for rule in config.rules):
        status.equipment_scope = pipeline.equipment_scope
    if config is not None and config.calibration is not None:
        status.framing = pipeline.framing
    if reason := stop_reason():
        return reason
    epoch, ring = Epoch(args.fps), JpegRing(args.fps)
    last_frame = last_preview = -math.inf
    preview_interval = 1.0 if os.environ.get("OPERIX_RTSP_LAB_MANAGED_PREVIEW") == "1" else PREVIEW_INTERVAL
    failures_at_frame = 0
    inference_stalled_since = None
    capture_rates = {"source_fps": source_fps} if source_fps != args.fps else {}
    def open_reader():
        if stream_id:
            return ClockedReader(url, source_fps, pipeline.dimensions, stream_id)
        return Reader(url, source_fps, pipeline.dimensions)

    capture = Capture(open_reader, fps=args.fps,
                      trace=status.capture_trace, **capture_rates)
    status.capture = capture
    status.write("connecting")
    with (
        ThreadPoolExecutor(max_workers=1, thread_name_prefix="rtsp-event") as registration,
        ThreadPoolExecutor(max_workers=1, thread_name_prefix="rtsp-evidence") as evidence,
    ):
        publisher = EventPublisher(sink, clips, registration, evidence, status.metrics, args.fps, status.timings,
                                   policy=event_policy, rate_budget=rate_budget)
        try:
            with capture:
                while not (reason := stop_reason()):
                    frame = capture.next()
                    if reason := stop_reason():
                        if frame is not None:
                            with capture.ready:
                                capture.counts["shutdown_drop"] += 1
                        break
                    now = monotonic()
                    overlay.expire(now)
                    publisher.collect()
                    with capture.ready:
                        failures = capture.counts["open_failure"] + capture.counts["read_failure"]
                    reconnecting = failures > failures_at_frame or (
                        frame is None and epoch.number and now - last_frame > .5
                    )
                    if reconnecting:
                        overlay.clear()
                    if frame is None:
                        if not capture.thread.is_alive():
                            raise RuntimeError("El lector RTSP terminó inesperadamente")
                        if reconnecting:
                            publisher.flush()
                            status.write("reconnecting")
                        else:
                            status.write("overloaded" if inference_stalled_since is not None
                                         else "processing" if epoch.number else "connecting")
                        continue
                    selected_at = monotonic()
                    received_at = utc_now() - timedelta(seconds=max(0, selected_at - frame.received))
                    status.timings["queue_age"].append(max(0, selected_at - frame.received) * 1000)
                    detected = None
                    if inference is not None:
                        try:
                            detected = inference.infer(
                                frame.image, epoch=epoch.number + int(epoch.discontinuity(frame) is not None),
                                frame_index=frame.index, deadline=frame.received + capture.max_age,
                            )
                        except InferenceBusy:
                            status.inference_drops["busy"] += 1
                        except InferenceTimeout:
                            status.inference_drops["deadline"] += 1
                        except InferenceError:
                            status.inference_drops["failed"] += 1
                            raise
                        if reason := stop_reason():
                            if detected is not None:
                                status.inference_drops["shutdown"] += 1
                            break
                        obsolete = not capture.is_current(frame)
                        if detected is None or obsolete:
                            if detected is not None:
                                status.inference_drops["disconnect"] += 1
                            if obsolete:
                                overlay.clear()
                                inference_stalled_since = None
                                status.write("reconnecting")
                            else:
                                if inference_stalled_since is None:
                                    inference_stalled_since = selected_at
                                if monotonic() - inference_stalled_since >= INFERENCE_STALL_SECONDS:
                                    raise InferenceError("La inferencia dejó de producir resultados")
                                status.write("overloaded")
                            continue
                        inference_stalled_since = None
                        request_ms = (monotonic() - selected_at) * 1000
                        status.timings["inference_request"].append(request_ms)
                        status.timings["inference_queue"].append(detected.wait_ms)
                        status.timings["person_batch"].append(detected.person_ms)
                        status.timings["forklift_batch"].append(detected.forklift_ms)
                        # Cuenta resultados por tamaño de lote en esta cámara, no lotes globales.
                        status.inference_batch_sizes[detected.batch_size] += 1
                    epoch_reason, timestamp = epoch.advance(frame)
                    if epoch_reason:
                        # The player is delayed. Prior exact-ordinal observations are still valid
                        # across a local queue drop, even as rules, clips and interpolation reset.
                        if not stream_id or epoch_reason != "queue_gap":
                            overlay.clear()
                        publisher.flush()
                        pipeline.reset(epoch.number, preserve_tracking=epoch.preserve_tracking)
                        ring.clear()
                        status.epoch = epoch.number
                        status.epochs[epoch_reason] += 1
                        status.metrics["tracking_preserved_gaps" if epoch.preserve_tracking else "tracking_resets"] += 1
                    observe_overlay = partial(overlay.observe, epoch=epoch.number, received_utc=received_at)
                    if detected is None:
                        annotated, candidates, inference_ms, rules_ms = pipeline.process(
                            frame, timestamp, timings=status.timings, observe_overlay=observe_overlay,
                        )
                    else:
                        annotated, candidates, inference_ms, rules_ms = pipeline.process(
                            frame, timestamp, detected=detected,
                            inference_ms=detected.person_ms + detected.forklift_ms, timings=status.timings,
                            observe_overlay=observe_overlay,
                        )
                    completed = monotonic()
                    status.completed.append((completed, frame.received))
                    status.timings["arrival_to_result"].append((completed - frame.received) * 1000)
                    status.timings["inference"].append(inference_ms)
                    status.timings["rules"].append(rules_ms)
                    processed_at = max(received_at, utc_now())
                    status.metrics["frames_processed"] += 1
                    fixed = getattr(pipeline.perception, "fixed_equipment", None)
                    suppressed = getattr(fixed, "suppressed", None)
                    if isinstance(suppressed, int):
                        status.metrics["fixed_equipment_suppressed"] = suppressed
                    status.last_frame_at = received_at.isoformat()
                    status.last_frame_received = frame.received
                    last_frame = now
                    failures_at_frame = failures
                    with capture.ready:
                        disconnected = capture.counts["open_failure"] + capture.counts["read_failure"] > failures
                    if disconnected:
                        overlay.clear()
                    else:
                        overlay.publish(completed)
                    preview_due = now - last_preview >= preview_interval or epoch_reason is not None
                    keep_context = publisher.has_quota
                    publisher.submit(candidates, context, received_at, processed_at, frame, epoch, annotated)
                    if preview_due or keep_context or publisher.waiting:
                        encoding = monotonic()
                        encoded, jpeg = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])
                        status.timings["jpeg"].append((monotonic() - encoding) * 1000)
                        if not encoded:
                            raise RuntimeError("La codificación JPEG falló")
                        data = jpeg.tobytes()
                        if keep_context:
                            ring.append(frame.index, data)
                        publisher.advance(frame.index, data, ring)
                        if preview_due:
                            _write_atomic(args.output / "preview.jpg", data,
                                          mtime_ns=round(received_at.timestamp() * 1e9))
                            last_preview, status.preview_frame = now, frame.index
                    if keep_context and not publisher.has_quota:
                        ring.clear()
                    with capture.ready:
                        disconnected = capture.counts["open_failure"] + capture.counts["read_failure"] > failures
                    if disconnected:
                        overlay.clear()
                    status.write("processing")
        finally:
            overlay.clear()
            publisher.flush()
            publisher.collect(drain=True)
    return reason


def next_assignment(output):
    instruction = output / "next-run.json"
    try:
        with instruction.open("rb") as stream:
            document = json.loads(stream.read(256))
    except FileNotFoundError:
        return None
    run_id, stream_id = document["run_id"], document["stream_id"]
    if (str(UUID(run_id)) != run_id or run_id == output.name
            or not re.fullmatch(r"[0-9a-f]{32}", stream_id)):
        raise ValueError("Siguiente ejecución inválida")
    directory = output.parent / run_id
    if directory.is_symlink() or not directory.is_dir():
        raise ValueError("Directorio de ejecución inválido")
    return directory, stream_id


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "config", "person-weights", "forklift-weights"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--fps", type=float, default=12)
    parser.add_argument("--source-fps", type=float)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--height", type=int, default=540)
    parser.add_argument("--seconds", type=float, default=MAX_SECONDS)
    args = parser.parse_args()
    if not args.output.is_dir():
        parser.error("--output debe ser un directorio existente")

    status = WorkerStatus(args)
    interrupted = False
    parent_closed = Event()
    snapshot_committed = Event()

    def interrupt(*_):
        nonlocal interrupted
        interrupted = True

    def stop_reason():
        if (args.output / "stop").is_file():
            return "OPERATOR_STOP"
        if interrupted:
            return "SIGNAL"
        if parent_closed.is_set():
            return "PARENT_EXIT"
        if monotonic() - status.started >= args.seconds:
            return "TIME_LIMIT"
        return None

    signal.signal(signal.SIGTERM, interrupt)
    signal.signal(signal.SIGINT, interrupt)
    supervised = os.environ.get("OPERIX_WORKER_PARENT_PIPE") == "1"
    model_cache = {} if supervised and os.environ.get("OPERIX_RTSP_LAB_REUSE_WORKER") == "1" else None
    started = monotonic()
    if supervised:
        def watch_parent():
            try:
                descriptor = sys.stdin.fileno()
                if os.read(descriptor, 1) == b"\x01":
                    snapshot_committed.set()
                    os.read(descriptor, 1)
            finally:
                parent_closed.set()

        Thread(target=watch_parent, name="rtsp-parent", daemon=True).start()
    os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|probesize;65536|analyzeduration;250000"
    try:
        status.write("starting")
        if supervised:
            ready_deadline = monotonic() + 10
            while not snapshot_committed.wait(.05):
                if reason := stop_reason():
                    status.write("stopped", reason)
                    return 0
                if monotonic() >= ready_deadline:
                    status.write("error", "SNAPSHOT_NOT_COMMITTED")
                    return 1
        # El stderr nativo de FFmpeg puede incluir la URI con credenciales.
        with open(os.devnull, "w") as sink, redirect_stderr(sink):
            previous = os.dup(2)
            try:
                os.dup2(sink.fileno(), 2)
                while True:
                    reason = run(args, status, stop_reason, model_cache=model_cache)
                    status.awaiting_next = (
                        reason == "OPERATOR_STOP" and bool(model_cache)
                        and (args.output / "keep-detector").is_file()
                        and monotonic() - started < WARM_PROCESS_SECONDS
                        and not interrupted and not parent_closed.is_set()
                    )
                    status.write("completed" if reason == "TIME_LIMIT" else "stopped", reason)
                    if not status.awaiting_next:
                        return 0
                    deadline = monotonic() + WARM_IDLE_SECONDS
                    while monotonic() < deadline and not interrupted and not parent_closed.is_set():
                        try:
                            assignment = next_assignment(args.output)
                        except (OSError, KeyError, ValueError, TypeError):
                            return 0
                        if assignment:
                            break
                        parent_closed.wait(.05)
                    else:
                        return 0
                    directory, stream_id = assignment
                    args = argparse.Namespace(**{**vars(args), "output": directory, "config": directory / "config.json"})
                    os.environ["OPERIX_RTSP_LAB_FRAME_CLOCK_ID"] = stream_id
                    status = WorkerStatus(args)
                    status.write("starting")
            finally:
                os.dup2(previous, 2)
                os.close(previous)
    except Exception as error:
        if isinstance(error, InvalidEventPolicy):
            reason = "EVENT_POLICY_INVALID"
        elif isinstance(error, InvalidInferenceProfile):
            reason = "INFERENCE_PROFILE_INVALID"
        elif isinstance(error, OnnxStartupError):
            reason = "ONNX_CUDA_STARTUP_FAILED"
        else:
            reason = "INFERENCE_UNAVAILABLE" if isinstance(error, InferenceError) else "WORKER_FAILURE"
        status.write("error", reason)
        print("El Motor RTSP lab no pudo continuar.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
