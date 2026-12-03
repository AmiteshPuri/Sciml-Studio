"""Two fixtures per rule: one that must fire, one that must not (docs/05)."""

from __future__ import annotations

import pytest

from conftest import findings_for, rule_ids

BASE_FINDINGS = findings_for()


def test_base_world_is_clean():
    assert rule_ids(BASE_FINDINGS, "block") == set()
    assert rule_ids(BASE_FINDINGS, "caveat") == set()


def _spectral(c):
    c["protocol"]["metrics"].append("spectrum_log_error@2")


CASES = [
    ("R001", "block", lambda c: (_spectral(c), c["dataset"]["support"]["grid"].__setitem__("registration", "unknown"))),
    ("R001", "caveat", lambda c: c["dataset"]["support"]["grid"].__setitem__("registration", "unknown")),
    ("R001", "caveat", lambda c: c["dataset"]["support"]["grid"].__setitem__("axes", "unknown")),
    ("R004", "block", lambda c: (_spectral(c), c["reference"].__setitem__("resolved_band", "none"))),
    ("P005", "block", lambda c: (_spectral(c), c["dataset"]["support"]["grid"].__setitem__("periodic", "none"))),
    ("R006", "block", lambda c: c["task"].__setitem__("split", "val")),
    ("R006", "block", lambda c: c["task"].__setitem__("split", {"unit": "pixel", "fraction": 0.2})),
    ("S005", "block", lambda c: c["protocol"]["statistics"].__setitem__("unit", "frame")),
    ("U001", "block", lambda c: c["protocol"].__setitem__("uq", {"calibrate_on": {"split": "test", "unit": "pixel"}})),
    ("U001", "block", lambda c: c["protocol"].__setitem__("uq", {"calibrate_on": "test"})),
    ("S010", "block", lambda c: c["protocol"]["primary"].__setitem__("metric", "vrmse@1")),
    ("M001", "block", lambda c: c["task"].__setitem__("truth_used", "ensemble")),
    ("M001", "block", lambda c: c["protocol"]["metrics"].append("made_up@1")),
    ("T001", "block", lambda c: c["model"]["signature"].__setitem__("dt", 0.2)),
    ("T003", "caveat", lambda c: c["model"]["signature"].__setitem__("resolution", 16)),
    ("T004", "block", lambda c: c["task"]["outputs"].__setitem__("variables", ["w", "p"])),
    ("T004", "block", lambda c: c["protocol"].__setitem__("uq", {"representation": "samples"})),
    ("R008", "caveat", lambda c: c["reference"]["credibility"].__setitem__("level", "C1")),
    ("DEFECT X", "block", lambda c: c["reference"].__setitem__("defects", [{"id": "X", "severity": "block", "finding": "bad"}])),
    ("T005", "caveat", lambda c: c["model"]["training"].__setitem__("dataset", "unknown")),
    ("T006", "info", lambda c: c["model"]["training"].__setitem__("dataset", "d@1")),
]


@pytest.mark.parametrize("rule,severity,mutate", CASES, ids=[f"{r}-{s}-{i}" for i, (r, s, _) in enumerate(CASES)])
def test_rule_fires_and_base_does_not(rule, severity, mutate):
    fired = findings_for(mutate)
    assert rule in rule_ids(fired, severity), [f.line() for f in fired]
    assert rule not in rule_ids(BASE_FINDINGS, severity)


def test_calibration_on_another_split_of_whole_cases_passes():
    fired = findings_for(lambda c: c["protocol"].__setitem__("uq", {"calibrate_on": "train"}))
    assert "U001" not in rule_ids(fired)


def test_override_with_a_reason_lifts_a_block_and_stays_recorded():
    def mutate(c):
        c["reference"]["defects"] = [{"id": "X", "severity": "block", "finding": "bad"}]
        c["plan"]["overrides"] = [{"finding": "DEFECT X", "reason": "scored on purpose"}]

    fired = findings_for(mutate)
    defect = next(f for f in fired if f.rule == "DEFECT X")
    assert defect.overridden == "scored on purpose" and not defect.blocks


def test_override_without_a_reason_does_nothing():
    def mutate(c):
        c["reference"]["defects"] = [{"id": "X", "severity": "block", "finding": "bad"}]
        c["plan"]["overrides"] = [{"finding": "DEFECT X"}]

    assert "DEFECT X" in rule_ids(findings_for(mutate), "block")
