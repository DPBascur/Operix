"""Caso adversarial etiquetado por construcción; observaciones de cajas repetibles."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "engine/tests"))
from operix_engine.operational_config import OperationalConfig, RuleConfig
from operix_engine.operational_config import Zone
from operix_engine.motion import MotionConfig
from operix_engine.rules import RuleEngine
from test_occupants import PossibleOccupantTest, rider, truck

fixture = PossibleOccupantTest()
for third_party_projection in (False, True):
    if not third_party_projection:
        label = "occupant on own truck"
    else:
        label = "adjacent third party projected into cabin; same velocity"
    for exclusion in (False, True):
        fixture.setUp()
        zone = Zone("floor", "Floor", ((0, 0), (1, 0), (1, 1), (0, 1)))
        motion = MotionConfig("normalized", .3, 4, .2, .01, .04, .015, True, .2)
        rule = RuleConfig("pedestrians", 1, True, {
            "kind": "person_forklift_proximity", "zone_id": "floor", "max_distance": .8,
            "minimum_duration_seconds": 1., "exclude_possible_occupant": exclusion,
        })
        engine = RuleEngine(OperationalConfig(1, "probe", (zone,), (rule,), motion=motion))
        candidates = []
        for i in range(15):
            # By construction the two physical scenes have identical 2D projections.
            state = fixture.analyzer.update(i, (truck(7*i), rider(7*i)))
            result = engine.evaluate(state)
            candidates.extend(item for item in result.candidates if item.rule_id == rule.rule_id)
        print(label, "exclude=", exclusion, "candidates=", len(candidates),
              "reason=", result.evaluations[0].reason)
        assert len(candidates) == (0 if exclusion else 1)
