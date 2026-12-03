from __future__ import annotations

import copy
from pathlib import Path

import pytest

from ses.check.engine import build_context, check
from ses.core.cards import Registry

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture()
def repo_registry() -> Registry:
    return Registry.from_dirs(ROOT / "cards")


BASE = [
    {"kind": "dataset", "id": "d", "version": 1, "status": "real", "title": "toy",
     "support": {"type": "grid", "grid": {"shape": {"y": 8, "x": 8}, "extent": {"x": [0, 1], "y": [0, 1]},
                                          "registration": "node", "periodic": ["x", "y"], "axes": ["y", "x"]}},
     "time": {"type": "uniform", "step": 0.1, "count": 20, "origin": "t = 0"},
     "truth": {"type": "deterministic"},
     "cases": {"unit": "trajectory", "splits": {"train": 10, "test": 30}, "split_rule": "seeds"}},
    {"kind": "reference", "id": "r", "version": 1, "status": "real", "title": "audit", "dataset": "d@1",
     "resolved_band": {"kmax_per_axis": 3}, "credibility": {"level": "C2"}, "defects": "none"},
    {"kind": "task", "id": "t", "version": 1, "status": "real", "title": "rollout", "dataset": "d@1", "mode": "rollout",
     "inputs": {"variables": ["w"], "history": 1}, "outputs": {"variables": ["w"], "horizon": 5, "stride": 1},
     "truth_used": "deterministic", "claim": "emulates-solver", "split": "test"},
    {"kind": "model", "id": "m", "version": 1, "status": "real", "title": "model",
     "signature": {"inputs": {"w": [8, 8]}, "outputs": {"w": [8, 8]}, "dt": 0.1, "resolution": 8},
     "capabilities": ["predict", "rollout"], "output_representation": "point", "training": {"dataset": "other@1"}},
    {"kind": "protocol", "id": "p", "version": 1, "status": "real", "title": "run", "level": "run",
     "metrics": ["rel_l2@1"], "primary": {"metric": "rel_l2@1", "variable": "w", "lead": 5},
     "statistics": {"unit": "case"}, "uq": "none"},
    {"kind": "plan", "id": "plan", "version": 1, "status": "real", "title": "plan", "task": "t@1", "model": "m@1", "protocol": "p@1"},
]


def findings_for(mutate=None):
    """Rule findings for the toy world above, after an optional in-place mutation of its cards."""
    cards = copy.deepcopy(BASE)
    if mutate is not None:
        mutate({c["kind"]: c for c in cards})
    registry = Registry.from_mappings(cards)
    return check(build_context(registry, registry.get("plan@1", "plan")))


def rule_ids(findings, severity=None):
    return {f.rule for f in findings if severity is None or (f.severity == severity and not f.overridden)}
