# Copyright (C) 2026 Daniel Felipe Peña Bascur
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Dos canales de percepción con asociación temporal independiente por clase."""

from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

from operix_engine.detection import Detection, Detector
from operix_engine.tracking import Track, Tracker


@dataclass(frozen=True, slots=True)
class DisplayEquipment:
    observation: Detection
    track_id: int | None
    role: str
    operational_track_id: int | None = None


@dataclass(frozen=True, slots=True)
class PerceptionFrame:
    person_detections: tuple[Detection, ...]
    forklift_detections: tuple[Detection, ...]
    person_tracks: tuple[Track, ...]
    forklift_tracks: tuple[Track, ...]
    display_equipment: tuple[DisplayEquipment, ...] | None = None

    @property
    def track_identities(self) -> tuple[tuple[str, int], ...]:
        """Un ID numérico solo es único dentro de su clase."""
        return tuple((track.class_name, track.track_id) for track in self.person_tracks + self.forklift_tracks)


@dataclass(frozen=True, slots=True)
class PerceptionTiming:
    person_inference_s: float
    forklift_inference_s: float
    person_tracking_s: float
    forklift_tracking_s: float


class ClassPerceptionChannel:
    """Filtra una única clase ANTES de entregarla a su propio tracker."""

    def __init__(self, class_name: str, detector: Detector | None, tracker: Tracker) -> None:
        if class_name not in ("person", "forklift"):
            raise ValueError("Canal de percepción no soportado")
        if detector is not None and class_name not in detector.class_names.values():
            raise ValueError(f"El modelo no declara la clase {class_name}")
        self.class_name = class_name
        self.detector = detector
        self.tracker = tracker
        # Ultralytics usa un contador global entre instancias BYTETracker.
        # La identidad pública se numera por canal, sin alterar asociaciones.
        self._local_ids: dict[int, int] = {}

    def detect(self, frame: NDArray[np.uint8]) -> tuple[Detection, ...]:
        if self.detector is None:
            raise RuntimeError("El canal requiere detecciones externas")
        return tuple(item for item in self.detector.detect(frame) if item.class_name == self.class_name)

    def track(self, detections: tuple[Detection, ...]) -> tuple[Track, ...]:
        if any(item.class_name != self.class_name for item in detections):
            raise ValueError("El tracker recibió una clase ajena a su canal")
        tracks = self.tracker.update(detections)
        if any(item.class_name != self.class_name for item in tracks):
            raise ValueError("El tracker devolvió una clase ajena a su canal")
        normalized = []
        for track in tracks:
            local_id = self._local_ids.setdefault(track.track_id, len(self._local_ids) + 1)
            normalized.append(replace(track, track_id=local_id))
        return tuple(normalized)

    def reset(self) -> None:
        self.tracker.reset()
        self._local_ids.clear()


class DualPerception:
    """Orquesta canales opcionales sin fusionar sus IDs ni sus estados ByteTrack."""

    def __init__(
        self,
        *,
        person: ClassPerceptionChannel | None,
        forklift: ClassPerceptionChannel | None,
    ) -> None:
        if person is None and forklift is None:
            raise ValueError("Se requiere al menos un detector activo")
        if person is not None and person.class_name != "person":
            raise ValueError("El canal person tiene una clase incorrecta")
        if forklift is not None and forklift.class_name != "forklift":
            raise ValueError("El canal forklift tiene una clase incorrecta")
        if person is not None and forklift is not None and person.tracker is forklift.tracker:
            raise ValueError("person y forklift requieren trackers independientes")
        self.person = person
        self.forklift = forklift

    def process(
        self,
        frame: NDArray[np.uint8],
        *,
        synchronize: Callable[[], None] | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> tuple[PerceptionFrame, PerceptionTiming]:
        """Avanza ambos trackers exactamente una vez y mide cada etapa."""
        times = [0.0, 0.0, 0.0, 0.0]
        results: list[tuple[tuple[Detection, ...], tuple[Track, ...]]] = []
        for index, channel in enumerate((self.person, self.forklift)):
            if channel is None:
                results.append(((), ()))
                continue
            if synchronize is not None:
                synchronize()
            start = clock()
            detections = channel.detect(frame)
            if synchronize is not None:
                synchronize()
            times[index] = clock() - start
            start = clock()
            tracks = channel.track(detections)
            times[index + 2] = clock() - start
            results.append((detections, tracks))
        person, forklift = results
        return (
            PerceptionFrame(person[0], forklift[0], person[1], forklift[1]),
            PerceptionTiming(*times),
        )

    def reset(self) -> None:
        for channel in (self.person, self.forklift):
            if channel is not None:
                channel.reset()

    def process_batch(
        self, frames: tuple[NDArray[np.uint8], ...], *,
        synchronize: Callable[[], None] | None = None,
        clock: Callable[[], float] = time.perf_counter,
    ) -> tuple[tuple[PerceptionFrame, PerceptionTiming], ...]:
        """Agrupa solo detección; ambos trackers avanzan una vez por frame y en orden.

        El tiempo de detección del lote se reparte por frame para telemetría;
        no representa la latencia individual de un frame esperando su lote.
        """
        if not frames:
            return ()
        detections, inference_times = [], []
        for channel in (self.person, self.forklift):
            if channel is None:
                detections.append(tuple(() for _ in frames))
                inference_times.append(0.0)
                continue
            if synchronize is not None:
                synchronize()
            start = clock()
            batch_detector = getattr(channel.detector, "detect_batch", None)
            if batch_detector is None:
                observed = tuple(channel.detect(frame) for frame in frames)
            else:
                batch = batch_detector(frames)
                if len(batch) != len(frames):
                    raise RuntimeError("El detector no conservó el tamaño del lote")
                observed = tuple(tuple(d for d in items if d.class_name == channel.class_name)
                                 for items in batch)
            if synchronize is not None:
                synchronize()
            inference_times.append((clock() - start) / len(frames))
            detections.append(observed)
        results = []
        for index in range(len(frames)):
            tracks, tracking_times = [], []
            for role, channel in enumerate((self.person, self.forklift)):
                start = clock()
                tracks.append(channel.track(detections[role][index]) if channel else ())
                tracking_times.append(clock() - start if channel else 0.0)
            results.append((
                PerceptionFrame(detections[0][index], detections[1][index], tracks[0], tracks[1]),
                PerceptionTiming(*inference_times, *tracking_times),
            ))
        return tuple(results)


class SinglePerception(DualPerception):
    """Keep independent legacy tracking channels after one shared detector call."""

    def __init__(self, channels, detector, thresholds, *, display_tracker=None, fixed_equipment=None):
        super().__init__(person=channels.person, forklift=channels.forklift)
        self.detector = detector
        self.thresholds = thresholds
        self.display_tracker = display_tracker
        self.fixed_equipment = fixed_equipment
        self._display_ids = {}
        self._display_roles = {}

    def reset(self):
        super().reset()
        if self.display_tracker is not None:
            self.display_tracker.reset()
            self._display_ids.clear()
            self._display_roles.clear()

    def _display(self, equipment, forklifts, forklift_tracks):
        # Association in this tracker is shared across equipment classes. Rule
        # tracks still come from the original, independent FORKLIFT tracker.
        operational = {id(forklifts[t.detection_index]): t.track_id for t in forklift_tracks
                       if t.detection_index is not None and 0 <= t.detection_index < len(forklifts)}
        # Class-wise NMS can leave two nearly identical boxes for the very same
        # equipment. Group only competing classes for the visual tracker.
        boxes = []
        for observation in sorted(equipment, key=lambda item: item.confidence, reverse=True):
            duplicate = next((i for i, (chosen, _) in enumerate(boxes)
                              if observation.class_name != chosen.class_name
                              and observation.bounding_box.iou(chosen.bounding_box) >= .85), None)
            if duplicate is None:
                boxes.append((observation, operational.get(id(observation))))
            elif boxes[duplicate][1] is None and id(observation) in operational:
                boxes[duplicate] = (boxes[duplicate][0], operational[id(observation)])
        tracks = {track.detection_index: track for track in self.display_tracker.update(
            tuple(observation for observation, _ in boxes))}
        roles = {}
        visible = []
        for index, (observation, operational_id) in enumerate(boxes):
            track = tracks.get(index)
            local_id = None
            role = "industrial_equipment"
            if track is not None:
                local_id = self._display_ids.setdefault(track.track_id, len(self._display_ids) + 1)
                role, streak = self._display_roles.get(local_id, (role, 0))
                observed_role = "forklift" if observation.class_name == "forklift" else "industrial_equipment"
                streak = streak + 1 if observed_role != role else 0
                if streak == 3:
                    role, streak = observed_role, 0
                roles[local_id] = (role, streak)
            visible.append(DisplayEquipment(observation, local_id, role, operational_id))
        self._display_roles = roles
        return tuple(visible)

    def process(self, frame, *, synchronize=None, clock=time.perf_counter):
        if synchronize is not None:
            synchronize()
        before = clock()
        observations = self.detector.detect(frame)
        if synchronize is not None:
            synchronize()
        elapsed = clock() - before
        if self.fixed_equipment is not None:
            observations = self.fixed_equipment(observations, frame)
        groups = {"person": [], "forklift": []}
        for entry in observations:
            if entry.class_name in groups and entry.confidence >= self.thresholds[entry.class_name]:
                groups[entry.class_name].append(entry)
        people, forklifts = (tuple(groups[role]) for role in ("person", "forklift"))
        before = clock()
        people_tracks = self.person.track(people)
        middle = clock()
        forklift_tracks = self.forklift.track(forklifts)
        display = None
        if self.display_tracker is not None:
            equipment = tuple(entry for entry in observations if entry.class_name in ("forklift", "pallet_jack")
                              and entry.confidence >= self.thresholds[entry.class_name])
            display = self._display(equipment, forklifts, forklift_tracks)
        return (PerceptionFrame(people, forklifts, people_tracks, forklift_tracks, display),
                PerceptionTiming(elapsed, 0., middle - before, clock() - middle))
