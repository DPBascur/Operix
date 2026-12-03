"""Reproduce the synthetic references in the 3 December closure protocol."""

import json
from math import sqrt
from pathlib import Path
import sys

from operix_engine.byte_tracker import ByteTracker
from operix_engine.detection import BoundingBox, Detection
from operix_engine.operational_config import OperationalConfig, RuleConfig, Zone
from operix_engine.rules import RuleEngine
from operix_engine.spatiotemporal import SpatiotemporalAnalyzer
from operix_engine.tracking import Track


FPS = 10
PROXIMITY = "person_forklift_proximity"
COEXISTENCE = "zone_coexistence"
DWELL = "zone_dwell"
ENTRY = "zone_entry"
TEMPORAL = (PROXIMITY, COEXISTENCE, DWELL)
KINDS = (*TEMPORAL, ENTRY)
ZONE = Zone("floor", "Sector de prueba", ((.3, .2), (.75, .2), (.75, .9), (.3, .9)), purpose="restricted")
PERSON_INSIDE = Track(1, 0, "person", .9, BoundingBox(40, 30, 48, 60))
PERSON_OUTSIDE = Track(1, 0, "person", .9, BoundingBox(5, 30, 13, 60))
NEAR = Track(1, 1, "forklift", .9, BoundingBox(54, 28, 65, 60))
FAR = Track(1, 1, "forklift", .9, BoundingBox(84, 28, 95, 60))
SCENES = {
    "positive": ("OOIIIIIIII", NEAR, {**dict.fromkeys(TEMPORAL, [7]), ENTRY: [2]}),
    "negative": ("OOOOOOOOOO", FAR, {}),
    "inside_at_start": ("IIIIIIIIII", FAR, {DWELL: [5]}),
    "observation_gap": ("IIII-IIII", NEAR, {}),
    "return": ("OIIIIIIIOIIIIIII", NEAR, {**dict.fromkeys(TEMPORAL, [6, 14]), ENTRY: [1, 9]}),
}


def rule_engine():
    parameters = {
        DWELL: {"class_name": "person", "min_duration_s": .5},
        ENTRY: {"class_name": "person", "min_duration_s": 0},
        PROXIMITY: {"minimum_duration_seconds": .5, "max_distance": .12},
        COEXISTENCE: {"minimum_duration_seconds": .5, "max_distance": sqrt(2)},
    }
    rules = tuple(RuleConfig(kind, 1, True, {"kind": kind, "zone_id": ZONE.zone_id, **options})
                  for kind, options in parameters.items())
    config = OperationalConfig(1, "closure", (ZONE,), rules)
    return RuleEngine(config), SpatiotemporalAnalyzer(
        width=100, height=100, fps=FPS, zones=config.zones, proximity_roles=config.proximity_roles,
    )


def match_events(kind, predicted, expected, unobservable):
    unused = expected.copy()
    errors = []
    false_positives = []
    duplicates = 0
    for frame, person, forklift in predicted:
        valid_identity = (person, forklift) == (1, 1 if kind in (PROXIMITY, COEXISTENCE) else None)
        matches = [reference for reference in unused if abs(reference - frame) <= 1] if valid_identity else []
        if matches:
            target = min(matches, key=lambda reference: abs(frame - reference))
            unused.remove(target)
            errors.append((frame - target) / FPS)
        else:
            false_positives.append(frame)
            duplicates += int(valid_identity and any(abs(frame - reference) <= 1 for reference in expected))
    return {
        "reference_frames": expected, "observed": predicted, "tp": len(errors),
        "fp": len(false_positives), "fn": len(unused), "duplicates": duplicates,
        "tn_windows": int(not expected and not predicted and not unobservable),
        "unobservable_episodes": unobservable, "timing_error_s": errors,
    }


def evaluate_events():
    scenarios = {}
    for name, (sequence, equipment, expected) in SCENES.items():
        engine, analyzer = rule_engine()
        observed = {kind: [] for kind in KINDS}
        for frame, state in enumerate(sequence):
            if state == "-":
                continue
            person = PERSON_INSIDE if state == "I" else PERSON_OUTSIDE
            for event in engine.evaluate(analyzer.update(frame, (person, equipment))).candidates:
                pair = getattr(event, "interaction", None)
                identity = (pair.person.track_id, pair.forklift.track_id) if pair else (event.track_id, None)
                observed[event.rule_id].append((event.frame_index, *identity))
        scenarios[name] = {
            "frames": len(sequence), "observed_frames": len(sequence) - sequence.count("-"),
            "rules": {kind: match_events(kind, observed[kind], expected.get(kind, []),
                                        int(name == "observation_gap" and kind in TEMPORAL)) for kind in KINDS},
        }
    return scenarios


def evaluate_tracking(frame_count, occlusion):
    tracker = ByteTracker()
    identities = {}
    matched = {label: [] for label in ("P1", "P2", "F1")}
    switches = 0
    observed = 0
    unexpected = 0
    for frame in range(frame_count):
        references = (
            ("P1", 0, "person", BoundingBox(10 + frame, 10, 30 + frame, 46)),
            ("P2", 0, "person", BoundingBox(12 + frame, 60, 32 + frame, 96)),
            ("F1", 1, "forklift", BoundingBox(58 + frame, 36, 80 + frame, 66)),
        )
        visible = [row for row in references if row[0] != "P1" or frame not in occlusion]
        tracks = list(tracker.update(tuple(Detection(index, label, .9, box) for _, index, label, box in visible)))
        observed += len(visible)
        for identity, _, label, box in visible:
            compatible = [(box.iou(track.bounding_box), index) for index, track in enumerate(tracks)
                          if track.class_name == label]
            if not compatible:
                continue
            score, index = max(compatible)
            if score < .5:
                continue
            track_id = tracks.pop(index).track_id
            switches += int(identity in identities and identities[identity] != track_id)
            identities[identity] = track_id
            matched[identity].append((frame, track_id))
        unexpected += len(tracks)
    return {
        "reference_all": 3 * frame_count, "visible": observed, "matched": sum(map(len, matched.values())),
        "no_observation": 3 * frame_count - observed, "unmatched_tracks": unexpected, "id_switches": switches,
        "fragments": {identity: sum(b[0] - a[0] > 1 for a, b in zip(samples, samples[1:]))
                      for identity, samples in matched.items()},
        "assigned_ids": {identity: sorted({track_id for _, track_id in samples})
                         for identity, samples in matched.items()},
        "matches_by_frame": matched,
    }


def main():
    if len(sys.argv) != 2:
        raise SystemExit("Uso: python engine/scripts/evaluate_final_controlled.py <resultado.json>")
    scenarios = evaluate_events()
    metrics = {}
    for kind in KINDS:
        rows = [s["rules"][kind] for s in scenarios.values()]
        counts = {key: sum(row[key] for row in rows)
                  for key in ("tp", "fp", "fn", "duplicates", "tn_windows", "unobservable_episodes")}
        tp, fp, fn = (counts[key] for key in ("tp", "fp", "fn"))
        metrics[kind] = {
            **counts, "precision": tp / (tp + fp) if tp + fp else None,
            "recall": tp / (tp + fn) if tp + fn else None,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else None,
            "max_abs_time_error_s": max((abs(error) for row in rows for error in row["timing_error_s"]), default=None),
        }
    result = {
        "material": "synthetic_positions", "fps": FPS, "event_cases": scenarios, "event_metrics": metrics,
        "tracking": {"continuous": evaluate_tracking(20, ()), "short_gap": evaluate_tracking(20, range(5, 8)),
                     "long_gap": evaluate_tracking(60, range(5, 45))},
    }
    Path(sys.argv[1]).write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
