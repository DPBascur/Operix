"""Registro local acotado; el Motor corre aislado en su propio Python."""

from __future__ import annotations

import atexit
from contextlib import nullcontext
import hashlib
import json
from copy import deepcopy
import logging
import os
import shutil
import subprocess
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from django.conf import settings
from django.db import transaction
from apps.events.clips import finish_clips, reserve_result
from apps.events.publication import event_publisher_environment

from .catalog import load_catalog, resolve_policy
from .models import AnalysisRunSnapshot, AnalysisSource, SpatialConfiguration
from .preview import PreviewClock
from .validation import validate_spatial


ROOT = Path(__file__).resolve().parents[3]
PROFILES = {
    "A": ROOT / "engine/config/examples/desktop-zone-dwell.json",
    "B": ROOT / "engine/config/examples/warehouse-nearmiss-zone-dwell.json",
    "C": ROOT / "engine/config/examples/warehouse-box-pickup-zone-dwell.json",
}
PROFILE_NAMES = {
    "A": "Proximidad peatón–montacargas",
    "B": "Ingreso observado en zona",
    "C": "Observación de operación logística",
}
SIMULATION_NAMES = {
    "A": "Permanencia en almacén",
    "B": "Persona y montacargas",
    "C": "Recogida de cajas",
}
INDUSTRIAL_DEMOS = {
    "A": ("cctv_proximidad", "Onal-Dandil-7_te6-operix.mp4",
          "4cc19635f469449e0ae2d88f57f7b5cce9a4a595c07bc21714f09c00f688944d"),
    "B": ("cctv_ingreso", "Onal-Dandil-7_tr21.mp4",
          "a373103474bde192774aefeb89142226b5ec4c829a34034620c343fb2422c79d"),
    "C": ("cctv_observacion", "NVIDIA-W026-C00-540p15.mp4",
          "9c0c7da989a9c651a4c52288dfc4ac5389cce41d69ff4b5fb9d3dc5dc923bca6"),
}
PROFILE_DEMO_SETTINGS = {
    "A": ("warehouse_fire", "OPERIX_DEMO_VIDEO_A"),
    "B": ("forklift_human_nearmiss", "OPERIX_DEMO_VIDEO_B"),
    "C": ("warehouse_box_pickup", "OPERIX_DEMO_VIDEO_C"),
}
PERSON_MODEL_ID = "YOLO11M_COCO_PERSON"
PERSON_SHA256 = "d5ffc1a674953a08e11a8d21e022781b1b23a19b730afc309290bd9fb5305b95"
FORKLIFT_MODEL_ID = "FORKLIFT_SPECIALIST_V2"
FORKLIFT_SHA256 = "1465105ea80737ddc65d72e97d6dc24fc253995a98d6d4eea9b377fe3a8edce6"
TERMINAL = {"completed", "cancelled", "error"}
RESTARTABLE = TERMINAL | {"ready"}
_sessions: dict[uuid.UUID, "AnalysisSession"] = {}
_lock = threading.RLock()
logger = logging.getLogger(__name__)


def frozen_perception():
    return {
        "person": {"model_id": PERSON_MODEL_ID, "weights_sha256": PERSON_SHA256,
                   "class_filter": "person", "imgsz": 640, "confidence": .10, "nms_iou": .70},
        "forklift": {"model_id": FORKLIFT_MODEL_ID, "weights_sha256": FORKLIFT_SHA256,
                     "class_filter": "forklift", "imgsz": 640, "confidence": .45, "nms_iou": .55},
    }


def active_perception(profile=None):
    if profile is None:
        profile = os.environ.get("OPERIX_DETECTOR_PROFILE", "legacy-dual")
    if profile == "legacy-dual":
        return frozen_perception()
    if profile != "unified-v7":
        raise ValueError("Perfil de detector desconocido")
    directory = os.environ.get("OPERIX_UNIFIED_V7_DIR")
    if not directory or not (Path(directory) / "industrial-unified.onnx").is_file():
        raise ValueError("Falta el artefacto UNIFIED V7 aprobado")
    config = json.loads((ROOT / "engine/config/unified-v7.json").read_bytes())
    return {
        role: {"model_id": config["model_id"], "weights_sha256": config["sha256"],
               "class_filter": role, "imgsz": config["input"][1],
               "confidence": config["confidence"][role], "nms_iou": config["nms_iou"]}
        for role in ("person", "forklift")
    }


def local_event_api_url():
    value = settings.OPERIX_EVENT_API_BASE_URL
    parsed = urlparse(value)
    if (parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}
            or parsed.username or parsed.password or parsed.query or parsed.fragment):
        raise RuntimeError("La publicación web requiere una URL de API local sin credenciales")
    return value


@dataclass
class AnalysisSession:
    id: uuid.UUID
    directory: Path
    filename: str
    profile: str
    video_path: Path
    source_sha256: str
    source_bytes: int
    source_kind: str
    demo_source_id: str | None
    zone: dict
    state: str = "ready"
    process: subprocess.Popen | None = None
    run: int = 0
    active_config: dict | None = None
    active_base_sha256: str | None = None
    result_config: dict | None = None
    last_access: float = field(default_factory=time.monotonic)
    _guard: threading.RLock = field(default_factory=threading.RLock, repr=False)
    _cleanup_timer: threading.Timer | None = field(default=None, repr=False)
    preview_clock: PreviewClock = field(default_factory=PreviewClock, repr=False)
    failure_detail: str | None = None
    outbox_directory: Path | None = None
    analysis_run_id: str | None = None
    _closed: bool = field(default=False, repr=False)
    _cleanup_generation: int = field(default=0, repr=False)
    owner_id: int | None = None
    profile_config: dict | None = field(default=None, repr=False)
    spatial_revision: int = 0

    def operational_config(self) -> dict:
        actual = deepcopy(self.profile_config) if self.profile_config is not None else read_profile(self.profile)
        if self.spatial_revision:
            return actual
        original_zone_id = actual["zones"][0]["zone_id"]
        actual["zones"] = [deepcopy(self.zone)]
        if self.source_kind == "manual":
            actual["view_id"] = "manual_video"
        for rule in actual["rules"]:
            if rule["parameters"].get("zone_id") == original_zone_id:
                rule["parameters"]["zone_id"] = self.zone["zone_id"]
        return actual

    def policy_configuration(self, base):
        if self.owner_id is None:
            return base, None
        rules, policy = resolve_policy(load_catalog(self.owner_id), profile=self.profile,
                                       demo_source_id=self.demo_source_id, source_sha256=self.source_sha256)
        return ({**base, "rules": rules} if rules is not None else base), policy

    def with_equipment_profile(self, document):
        profile = self.profile_config.get("equipment_profile") if self.profile_config is not None else None
        actual = dict(document)
        actual.pop("equipment_profile", None)
        if profile is not None:
            actual["equipment_profile"] = profile
        return actual

    def apply_spatial(self, document, revision):
        self.profile_config = deepcopy(self.with_equipment_profile(document))
        self.spatial_revision = revision
        self.zone = deepcopy(document["zones"][0])

    def touch(self) -> None:
        self.last_access = time.monotonic()

    def status(self) -> dict:
        with self._guard:
            self.touch()
            payload = {
                "id": str(self.id), "state": self.state,
                "filename": self.filename, "profile": self.profile,
                "source_sha256": self.source_sha256, "source_bytes": self.source_bytes,
                "source_kind": self.source_kind, "demo_source_id": self.demo_source_id,
                "zone": self.zone, "frame": 0, "total": None,
                "spatial_revision": self.spatial_revision,
                "percent": None, "fps": None, "person_detections": 0,
                "forklift_detections": 0, "person_tracks": 0, "forklift_tracks": 0,
                "run": self.run, "result": None,
                "configuration": (
                    {"profile": self.profile, **rule_snapshot(self.operational_config())}
                    if self.profile_config is not None else None
                ),
                "analysis_run_id": self.analysis_run_id,
                "persistence": {"state": "pending" if self.outbox_directory else "disabled",
                                "candidates": 0, "saved": 0, "failed": 0},
                # Solo candidatos del último frame comunicado por IPC; no es un histórico.
                "candidates": [],
            }
            path = self.directory / "status.json"
            if path.exists() and self.state in {"preparing", "processing", "completed", "error", "cancelled"}:
                try:
                    data = json.loads(path.read_text(encoding="utf-8"))
                    payload.update(data)
                    if self.state in {"preparing", "processing"}:
                        # El receipt final no basta si el proceso todavía puede fallar.
                        pending_exit = (data["state"] == "completed" and self.process is not None
                                        and self.process.poll() is None)
                        self.state = "processing" if pending_exit else data["state"]
                except (OSError, json.JSONDecodeError, KeyError):
                    pass
            if self.process is not None and self.process.poll() is not None and self.state not in TERMINAL:
                self.state = "error"
                self.failure_detail = "El Motor terminó antes de completar el análisis. Puede volver a intentarlo."
                payload.update(state="error", detail=self.failure_detail)
            if self.process is not None and self.process.poll() not in (None, 0) and self.state == "completed":
                self.state = "error"
                self.failure_detail = "El proceso del Motor terminó con error; no se confirma una ejecución completa."
            if self.state == "completed":
                result = self.directory / "annotated.mp4"
                if result.is_file() and self.active_config is not None:
                    self.result_config = {
                        **self.active_config,
                        "source_fps": payload.get("source_fps"),
                        "frames": payload.get("frame"),
                        "width": payload.get("width"),
                        "height": payload.get("height"),
                        "video": payload.get("result_video"),
                        "timestamp_source": payload.get("timestamp_source"),
                        "framing": payload.get("framing"),
                        **({"equipment_context": payload["equipment_context"]} if "equipment_context" in payload else {}),
                        "warnings": payload.get("warnings", []),
                    }
                else:
                    self.state = "error"
                    payload["detail"] = "No se generó un resultado reproducible."
            payload["result"] = self.result_config if self.state == "completed" else None
            payload["active_configuration"] = (
                self.active_config if self.state in {"preparing", "processing"} else None
            )
            if self.outbox_directory and (self.state in {"error", "cancelled"} or
                    (self.state in TERMINAL and payload["persistence"]["state"] == "pending")):
                payload["persistence"] = {"state": "failed", "detail": "El análisis terminó sin confirmar la persistencia; revise el journal."}
            if self.outbox_directory and (self.outbox_directory / "replay-summary.json").is_file():
                try:
                    payload["persistence"] = json.loads((self.outbox_directory / "replay-summary.json").read_text(encoding="utf-8"))
                except (ValueError, OSError):
                    payload["persistence"] = {"state": "failed", "detail": "No se pudo verificar la persistencia."}
            payload["pending_changes"] = bool(
                self.result_config and
                (self.profile != self.result_config["profile"] or self.zone != self.result_config["zone"]
                 or (payload["configuration"] is not None and "config_sha256" in self.result_config
                     and payload["configuration"]["config_sha256"] != (
                         self.active_base_sha256 or self.result_config["config_sha256"]
                     )))
            )
            payload["state"] = self.state
            if self.state == "cancelled":
                payload["termination_reason"] = "CANCELLED"
            if self.state != "completed" and payload.get("percent") is not None:
                payload["percent"] = min(payload["percent"], 99.9)
            if self.failure_detail is not None:
                payload["detail"] = self.failure_detail
            clock = self.preview_clock
            enabled = payload.get("preview_sample_fps") is not None
            preview_pending = enabled and self.state in {"preparing", "processing"}
            if preview_pending and clock.started_at is not None and payload.get("preview_latest_frame") is not None:
                clock.select(
                    now=time.monotonic(), source_fps=payload["source_fps"],
                    sample_fps=payload["preview_sample_fps"], latest=payload["preview_latest_frame"],
                    total=payload.get("total") or payload["frame"], completed=False,
                )
            payload["preview"] = {
                "pending": preview_pending,
                "frame_index": clock.frame_index,
                "source_timestamp": (
                    clock.frame_index / payload["source_fps"]
                    if clock.frame_index is not None and payload.get("source_fps") else None
                ),
                "playback_rate": 1,
            }
            return payload

    def schedule_cleanup(self) -> None:
        with self._guard:
            if self._closed or self._cleanup_timer is not None:
                return
            self._schedule_after(settings.OPERIX_ANALYSIS_RETENTION_SECONDS)

    def _schedule_after(self, seconds: float) -> None:
        self._cleanup_generation += 1
        generation = self._cleanup_generation
        timer = threading.Timer(seconds, lambda: expire_session(self.id, generation))
        timer.daemon = True
        self._cleanup_timer = timer
        timer.start()

    def stop(self) -> None:
        # Mismo orden que START/DELETE: registro antes que guard de sesión.
        # No liberar la reserva GPU mientras terminate/wait aún están pendientes.
        with _lock:
            self._stop()

    def _stop(self) -> None:
        with self._guard:
            self.status()  # Un completed/error ya publicado no se transforma en cancel.
            if self.state not in {"preparing", "processing"}:
                raise ValueError("No hay un análisis en curso para detener")
            self.state = "cancelled"
            process = self.process
            run = self.run
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        with self._guard:
            if self.process is not process or self.run != run:
                return  # Otro inicio ya posee la sesión; nunca limpiar sus salidas.
            self.process = None
            self.result_config = None
            for filename in ("status.json", "frame.jpg", "annotated.partial.mp4", "annotated.mp4", "error.log"):
                (self.directory / filename).unlink(missing_ok=True)
            shutil.rmtree(self.directory / "preview", ignore_errors=True)
            self.preview_clock = PreviewClock()
        self.schedule_cleanup()

    def close(self) -> None:
        with self._guard:
            self._closed = True
            self._cleanup_generation += 1
            process = self.process
            if self.state in {"preparing", "processing"}:
                self.state = "cancelled"
            if self._cleanup_timer is not None:
                self._cleanup_timer.cancel()
                self._cleanup_timer = None
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        with self._guard:
            if self.process is process:
                self.process = None


def _demo_path(profile: str, suite: str | None = None) -> tuple[str, Path] | None:
    if not isinstance(profile, str) or profile not in PROFILE_DEMO_SETTINGS:
        raise ValueError("Perfil de zona no válido")
    directory = os.environ.get("OPERIX_INDUSTRIAL_DEMO_DIR")
    if suite == "real" or (suite is None and directory):
        from .lab_control import checked_hash, file_identity

        if not directory:
            return None
        source_id, filename, sha256 = INDUSTRIAL_DEMOS[profile]
        path = Path(directory) / filename
        try:
            if not path.is_symlink() and checked_hash(path, file_identity(path.lstat())) == sha256:
                return source_id, path
        except (OSError, ValueError):
            pass
        return None
    source_id, setting_name = PROFILE_DEMO_SETTINGS[profile]
    raw_path = str(getattr(settings, setting_name, "")).strip()
    if not raw_path:
        return None
    path = Path(raw_path).expanduser().resolve()
    if not path.is_file():
        return None
    return source_id, path


def read_profile(profile: str, demo_source_id: str | None = None) -> dict:
    path = PROFILES[profile]
    if demo_source_id == INDUSTRIAL_DEMOS[profile][0]:
        path = path.with_name(f"industrial-demo-{profile.lower()}.json")
    return json.loads(path.read_text(encoding="utf-8"))


def rule_snapshot(config: dict) -> dict:
    return {"rules": config["rules"], "zones":config["zones"], "calibration":config.get("calibration"), "motion":config.get("motion"), "relations":config.get("relations"),
            **({"equipment_profile": config["equipment_profile"]} if "equipment_profile" in config else {}),
            "config_sha256": hashlib.sha256(config_bytes(config)).hexdigest()}


def config_bytes(config: dict) -> bytes:
    return json.dumps(config, sort_keys=True).encode()


def profile_catalog(suite: str | None = None) -> list[dict]:
    result = []
    for profile in PROFILES:
        demo = _demo_path(profile, suite)
        real = suite == "real" or (suite is None and bool(os.environ.get("OPERIX_INDUSTRIAL_DEMO_DIR")))
        try:
            configuration = rule_snapshot(read_profile(profile, demo[0] if demo else None))
        except (OSError, ValueError, KeyError):
            configuration = None
        result.append({
            "id": profile,
            "display_name": (PROFILE_NAMES if real else SIMULATION_NAMES)[profile],
            "configuration": configuration,
            "default_demo_video": None if demo is None else {
                "id": demo[0],
                "filename": demo[1].name,
                "bytes": demo[1].stat().st_size,
            },
        })
    return result


def get_demo_video(profile: str, source_id: str) -> Path | None:
    if profile not in PROFILE_DEMO_SETTINGS:
        raise ValueError("Perfil de zona no válido")
    suite = "real" if source_id == INDUSTRIAL_DEMOS[profile][0] else "simulation"
    demo = _demo_path(profile, suite)
    if demo is None or demo[0] != source_id:
        return None
    return demo[1]


def _clean_filename(value: object) -> str:
    filename = str(value).replace("\\", "/").split("/")[-1]
    return "".join(char for char in filename if char.isprintable())[:120]


def _validate_video_file(path: Path, filename: str, size: int) -> None:
    extension = path.suffix.lower()
    if extension not in {".mp4", ".mov", ".avi"}:
        raise ValueError("Se admite video MP4, MOV o AVI")
    if size > settings.OPERIX_ANALYSIS_MAX_UPLOAD_BYTES:
        raise ValueError("El video supera el tamaño máximo configurado")
    with path.open("rb") as source:
        first = source.read(16)
    header_ok = first[:4] == b"RIFF" if extension == ".avi" else first[4:8] == b"ftyp"
    if not header_ok:
        raise ValueError(f"{filename} no tiene una cabecera de video reconocible")


def _register_session(
    *, profile: str, filename: str, video_path: Path, source_sha256: str,
    source_bytes: int, source_kind: str, demo_source_id: str | None,
    directory: Path, owner_id: int | None, expected_sha256: str | None,
    replace_session_id: uuid.UUID | None = None,
) -> AnalysisSession:
    if expected_sha256 is not None and source_sha256 != expected_sha256:
        raise ValueError("El video no coincide con el SHA-256 de la fuente seleccionada")
    profile_config = read_profile(profile, demo_source_id)
    zone = (profile_config["zones"][0]
            if source_kind == "demo" else
            {"zone_id": "custom_zone", "name": "Zona del video", "polygon": []})
    session = AnalysisSession(
        uuid.uuid4(), directory, filename, profile, video_path, source_sha256,
        source_bytes, source_kind, demo_source_id, zone,
        profile_config=profile_config, owner_id=owner_id,
    )
    with _lock:
        replaced = _sessions.get(replace_session_id) if replace_session_id else None
        if replaced is not None and (replaced.owner_id != owner_id or replaced.state not in RESTARTABLE):
            raise RuntimeError("La sesión indicada no se puede reemplazar")
        if replaced is None and len(_sessions) >= settings.OPERIX_ANALYSIS_MAX_SESSIONS:
            raise RuntimeError("Se alcanzó el límite de análisis simultáneos")
        if owner_id is not None:
            if expected_sha256 is not None:
                saved = SpatialConfiguration.objects.filter(
                    owner_id=owner_id, source_sha256=source_sha256,
                ).order_by("-revision").first()
                if saved:
                    session.apply_spatial(saved.document, saved.revision)
            AnalysisSource.objects.update_or_create(
                owner_id=owner_id, source_sha256=source_sha256,
                defaults={"filename": filename, "profile": profile, "source_kind": source_kind,
                          "demo_source_id": demo_source_id, "source_bytes": source_bytes},
            )
        if replaced is not None:
            remove_session(replaced.id)
        _sessions[session.id] = session
    session.schedule_cleanup()
    return session


def create_session(upload, profile: str, *, owner_id: int | None = None,
                   expected_sha256: str | None = None) -> AnalysisSession:
    if not isinstance(profile, str) or profile not in PROFILES:
        raise ValueError("Perfil de zona no válido")
    filename = _clean_filename(upload.name)
    extension = Path(filename).suffix.lower()
    if extension not in {".mp4", ".mov", ".avi"}:
        raise ValueError("Se admite video MP4, MOV o AVI")
    if upload.size > settings.OPERIX_ANALYSIS_MAX_UPLOAD_BYTES:
        raise ValueError("El video supera el tamaño máximo configurado")
    first = upload.read(16)
    upload.seek(0)
    header_ok = first[:4] == b"RIFF" if extension == ".avi" else first[4:8] == b"ftyp"
    if not header_ok:
        raise ValueError("El archivo no tiene una cabecera de video reconocible")
    directory = Path(tempfile.mkdtemp(prefix="operix-analysis-"))
    try:
        video_path = directory / f"input{extension}"
        digest = hashlib.sha256()
        with video_path.open("wb") as destination:
            count = 0
            for chunk in upload.chunks():
                count += len(chunk)
                if count > settings.OPERIX_ANALYSIS_MAX_UPLOAD_BYTES:
                    raise ValueError("El video supera el tamaño máximo configurado")
                destination.write(chunk)
                digest.update(chunk)
        _validate_video_file(video_path, filename, count)
        return _register_session(
            profile=profile, filename=filename, video_path=video_path,
            source_sha256=digest.hexdigest(), source_bytes=count,
            source_kind="manual", demo_source_id=None, directory=directory, owner_id=owner_id,
            expected_sha256=expected_sha256,
        )
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise


def create_demo_session(profile: str, *, owner_id: int | None = None, source_id: str | None = None,
                        expected_sha256: str | None = None,
                        replace_session_id: uuid.UUID | None = None) -> AnalysisSession:
    if source_id is None:
        demo = _demo_path(profile)
    else:
        path = get_demo_video(profile, source_id)
        demo = (source_id, path) if path else None
    if demo is None:
        raise ValueError("El perfil no tiene un video demo disponible")
    source_id, video_path = demo
    filename = _clean_filename(video_path.name)
    source_bytes = video_path.stat().st_size
    _validate_video_file(video_path, filename, source_bytes)
    digest = hashlib.sha256()
    with video_path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    directory = Path(tempfile.mkdtemp(prefix="operix-analysis-"))
    try:
        return _register_session(
            profile=profile, filename=filename, video_path=video_path,
            source_sha256=digest.hexdigest(), source_bytes=source_bytes,
            source_kind="demo", demo_source_id=source_id, directory=directory, owner_id=owner_id,
            expected_sha256=expected_sha256,
            replace_session_id=replace_session_id,
        )
    except Exception:
        shutil.rmtree(directory, ignore_errors=True)
        raise


def get_session(session_id: uuid.UUID) -> AnalysisSession | None:
    with _lock:
        return _sessions.get(session_id)


def opened_sources(owner_id):
    with _lock:
        # On reopening a source, link its most recently created session.
        return {session.source_sha256: session for session in _sessions.values()
                if session.owner_id == owner_id}


def remove_session(session_id: uuid.UUID) -> None:
    with _lock:
        session = _sessions.get(session_id)
        if session is None:
            return
        session.close()
        _sessions.pop(session_id, None)
    try:
        shutil.rmtree(session.directory)
    except FileNotFoundError:
        return
    except OSError:
        # Windows puede mantener abierto el MP4 durante una respuesta Range.
        threading.Thread(
            target=_remove_directory_when_released,
            args=(session.directory,),
            name=f"analysis-cleanup-{session.id}",
            daemon=True,
        ).start()


def _remove_directory_when_released(directory: Path) -> None:
    for _ in range(60):
        time.sleep(0.5)
        try:
            shutil.rmtree(directory)
            return
        except FileNotFoundError:
            return
        except OSError:
            continue
    logger.warning("No se pudo liberar el directorio temporal de una sesión de análisis")


def close_all_sessions() -> None:
    """Cierre normal de esta instancia de API; no inspecciona procesos ajenos."""
    with _lock:
        identities = tuple(_sessions)
    for identity in identities:
        try:
            remove_session(identity)
        except OSError:
            logger.exception("No se pudo liberar una sesión al cerrar la API")


def expire_session(session_id: uuid.UUID, generation: int | None = None) -> None:
    with _lock:
        session = _sessions.get(session_id)
        if session is None:
            return
        with session._guard:
            if session._closed or (generation is not None and generation != session._cleanup_generation):
                return
            session._cleanup_timer = None
            idle = time.monotonic() - session.last_access
            if session.state in {"preparing", "processing"}:
                session._schedule_after(settings.OPERIX_ANALYSIS_RETENTION_SECONDS)
                return
            if idle < settings.OPERIX_ANALYSIS_RETENTION_SECONDS:
                session._schedule_after(settings.OPERIX_ANALYSIS_RETENTION_SECONDS - idle)
                return
            remove_session(session_id)


def _clear_run_outputs(session: AnalysisSession) -> None:
    try:
        (session.directory / "annotated.mp4").unlink(missing_ok=True)
    except PermissionError as error:
        raise ValueError("Cierre la reproducción del resultado antes de volver a analizar") from error
    shutil.rmtree(session.directory / "preview", ignore_errors=True)
    session.preview_clock = PreviewClock()
    for filename in (
        "status.json", "frame.jpg", "annotated.partial.mp4",
        "error.log", "polygon.json", "run_config.json",
    ):
        (session.directory / filename).unlink(missing_ok=True)


def start_session(session: AnalysisSession) -> None:
    # Política local explícita: una inferencia GPU a la vez, sin cola distribuida.
    # El lock cubre comprobación + Popen para dos solicitudes simultáneas.
    with _lock:
        if _sessions.get(session.id) is not session or session._closed:
            raise ValueError("La sesión fue eliminada; seleccione nuevamente la fuente")
        for other in _sessions.values():
            if other is not session and other.process is not None and other.process.poll() is None:
                raise ValueError("Ya hay otro análisis en curso. Espere a que termine o deténgalo.")
        try:
            _start_session(session)
        except Exception:
            session.schedule_cleanup()
            raise


def _start_session(session: AnalysisSession) -> None:
    with session._guard:
        if session._closed or session.state not in RESTARTABLE or (
            session.process is not None and session.process.poll() is None
        ):
            raise ValueError("Espere a que termine el análisis actual")
        if len(session.zone.get("polygon", [])) < 3:
            raise ValueError("Dibuje y aplique una zona antes de iniciar el análisis")
        python = Path(settings.OPERIX_ENGINE_PYTHON)
        person = Path(settings.OPERIX_PERSON_WEIGHTS) if settings.OPERIX_PERSON_WEIGHTS else None
        forklift = Path(settings.OPERIX_FORKLIFT_WEIGHTS) if settings.OPERIX_FORKLIFT_WEIGHTS else None
        if not python.is_file() or person is None or not person.is_file() or forklift is None or not forklift.is_file():
            raise RuntimeError("Configure OPERIX_ENGINE_PYTHON y los pesos person/forklift fuera de Git")
        detector_profile = os.environ.get("OPERIX_DETECTOR_PROFILE", "legacy-dual")
        simulation_id = PROFILE_DEMO_SETTINGS[session.profile][0]
        if session.source_kind == "demo" and session.demo_source_id == simulation_id:
            detector_profile = os.environ.get("OPERIX_SIMULATION_DETECTOR_PROFILE", detector_profile)
        perception = active_perception(detector_profile)
        base = session.operational_config()
        actual, policy = session.policy_configuration(base)
        if (actual.get("calibration") or {}).get("status") == "invalid":
            raise ValueError("Encuadre invalidado. Revise zonas y recalibre antes de analizar.")
        if policy is not None or "equipment_profile" in actual:
            try:
                actual = validate_spatial(actual, session.source_sha256, ROOT)
            except ValueError as error:
                raise ValueError(f"La configuración de reglas no es compatible con esta fuente. {error}") from error
        run = session.run + 1
        run_id = str(uuid.uuid5(session.id, str(run)))
        snapshot = rule_snapshot(actual)
        with transaction.atomic() if session.owner_id is not None else nullcontext():
            if session.owner_id is not None:
                AnalysisRunSnapshot.objects.create(
                    id=run_id, owner_id=session.owner_id, profile=session.profile,
                    source_sha256=session.source_sha256, spatial_revision=session.spatial_revision or None,
                    configuration=actual, config_sha256=snapshot["config_sha256"], policy=policy,
                )
            _clear_run_outputs(session)
        session._cleanup_generation += 1
        if session._cleanup_timer is not None:
            session._cleanup_timer.cancel()
            session._cleanup_timer = None
        session.run = run
        session.analysis_run_id = run_id
        session.result_config = None
        session.failure_detail = None
        session.active_base_sha256 = hashlib.sha256(config_bytes(base)).hexdigest()
        session.active_config = {
            "profile": session.profile,
            "zone": json.loads(json.dumps(session.zone)),
            "source_video": session.filename,
            "source_sha256": session.source_sha256,
            "person_model_sha256": perception["person"]["weights_sha256"],
            "forklift_model_sha256": perception["forklift"]["weights_sha256"],
            **perception,
            "tracker": "ByteTrack independiente por clase",
            "run": session.run,
            "analysis_run_id": run_id,
            "spatial_revision": session.spatial_revision or None,
            **snapshot,
        }
        if policy is not None:
            session.active_config["policy"] = policy
        polygon_path = session.directory / "polygon.json"
        polygon_path.write_text(json.dumps(session.zone["polygon"]), encoding="utf-8")
        command = [
            str(python), str(ROOT / "engine/scripts/stream_dual_perception.py"),
            "--session-dir", str(session.directory), "--video", str(session.video_path),
            "--config", str(session.directory / "operational_config.json"), "--polygon", str(polygon_path),
            "--person-weights", str(person), "--person-sha256", PERSON_SHA256,
            "--forklift-weights", str(forklift), "--forklift-sha256", FORKLIFT_SHA256,
            "--batch-size", "1",
        ]
        if session.spatial_revision or policy is not None:
            index = command.index("--polygon")
            del command[index:index+2]
        config_path = session.directory / "operational_config.json"
        config_path.write_bytes(config_bytes(actual))
        session.outbox_directory = None
        if settings.EVENT_POST_ENABLED:
            api_url = local_event_api_url()
            session.outbox_directory = Path(settings.MEDIA_ROOT) / "analysis-events" / session.analysis_run_id
            session.outbox_directory.mkdir(parents=True, exist_ok=False)
            source = {"filename": session.filename, "kind": session.source_kind,
                      "video_sha256": session.source_sha256,
                      "config_sha256": session.active_config["config_sha256"],
                      "person_weights_sha256": perception["person"]["weights_sha256"],
                      "forklift_weights_sha256": perception["forklift"]["weights_sha256"],
                      "perception": {name: dict(session.active_config[name]) for name in ("person", "forklift")},
                      "timestamp_basis": "ANALYSIS_START_PROXY_NOT_RECORDING_TIME",
                      "session_id": str(session.id), "session_run": session.run}
            if session.spatial_revision or policy is not None or "equipment_profile" in actual:
                source["spatial_configuration"] = deepcopy(actual)
            if session.spatial_revision:
                source["spatial_revision"] = session.spatial_revision
            context_path = session.outbox_directory / "context.json"
            context_path.write_text(json.dumps({"analysis_run_id": session.analysis_run_id,
                "analysis_started_at": datetime.now(timezone.utc).isoformat(), "source": source,
                "api_url": api_url}), encoding="utf-8")
            session.active_config.update(source=source, event_retention="MANUAL_RETENTION")
            command.extend(["--event-context", str(context_path)])
        (session.directory / "run_config.json").write_text(
            json.dumps(session.active_config, ensure_ascii=False), encoding="utf-8")
        env = event_publisher_environment() if settings.EVENT_POST_ENABLED else os.environ.copy()
        env["OPERIX_DETECTOR_PROFILE"] = detector_profile
        env["YOLO_CONFIG_DIR"] = str(session.directory)
        env["OPERIX_WORKER_PARENT_PIPE"] = "1"
        session.state = "preparing"
        session.touch()
        try:
            session.process = subprocess.Popen(
                command, cwd=ROOT / "engine", env=env,
                stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except OSError:
            session.state = "error"
            session.failure_detail = "No se pudo iniciar el Motor. Revise la configuración local e inténtelo de nuevo."
            logger.exception("No se pudo iniciar el proceso del Motor")
            raise RuntimeError(session.failure_detail) from None

    process = session.process
    run = session.run

    def watch() -> None:
        try:
            process.wait(timeout=settings.OPERIX_ANALYSIS_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            with session._guard:
                if session.process is not process or session.run != run or session._closed:
                    return
                session.state = "error"
                session.failure_detail = "El análisis superó el tiempo máximo. Puede volver a intentarlo."
                process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        if process.poll() is not None and getattr(process, "stdin", None) is not None:
            process.stdin.close()
        with session._guard:
            if session.process is not process or session.run != run or session._closed:
                return
            session.status()
            returncode = process.poll()
            if type(returncode) is int and returncode != 0 and session.state != "cancelled":
                logger.error(
                    "El Motor terminó con error: session=%s run=%s returncode=%s (0x%08X)",
                    session.id, run, returncode, returncode & 0xFFFFFFFF,
                )
            if session.state not in TERMINAL:
                session.state = "error"
            if session.state != "completed":
                (session.directory / "annotated.partial.mp4").unlink(missing_ok=True)
                (session.directory / "annotated.mp4").unlink(missing_ok=True)
            clip_config = session.result_config if session.state == "completed" else None
            clip_source = reserve_result(session.directory / "annotated.mp4", clip_config) if clip_config else None
            session.process = None
        session.schedule_cleanup()
        if clip_source is not None:
            finish_clips(clip_source, clip_config)

    threading.Thread(target=watch, name=f"analysis-{session.id}", daemon=True).start()


def stream_frames(session: AnalysisSession):
    last_frame = None
    run = session.run
    while True:
        status = session.status()
        if session.run != run or status["state"] in {"cancelled", "error", "ready"}:
            break
        if status.get("preview_sample_fps") is not None:
            if status["state"] == "completed":
                break
            latest = status.get("preview_latest_frame")
            if latest is not None:
                with session._guard:
                    if session.run != run or session.state not in {"preparing", "processing"}:
                        break
                    index = session.preview_clock.select(
                        now=time.monotonic(), source_fps=status["source_fps"],
                        sample_fps=status["preview_sample_fps"], latest=latest,
                        total=status.get("total") or status["frame"],
                        completed=False,
                    )
                if index != last_frame:
                    try:
                        frame = (session.directory / "preview" / f"{index:09d}.jpg").read_bytes()
                    except OSError:
                        pass
                    else:
                        last_frame = index
                        yield (
                            b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: "
                            + str(len(frame)).encode()
                            + f"\r\nX-Frame-Index: {index}\r\nX-Source-Timestamp: {index / status['source_fps']:.6f}"
                              f"\r\nX-Latest-Processed-Frame: {status['frame'] - 1}\r\n\r\n".encode()
                            + frame + b"\r\n"
                        )
            time.sleep(0.01)  # Solo el consumidor HTTP espera; nunca el Motor.
            continue
        frame_path = session.directory / "frame.jpg"
        if frame_path.exists():
            try:
                stamp = frame_path.stat().st_mtime_ns
                if stamp != last_frame:
                    frame = frame_path.read_bytes()
                    last_frame = stamp
                    yield b"--frame\r\nContent-Type: image/jpeg\r\nContent-Length: " + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n"
            except OSError:
                pass
        if status["state"] in TERMINAL:
            break
        time.sleep(0.06)


atexit.register(close_all_sessions)
