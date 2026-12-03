"""The S0 exit test as a test: the example cards validate, plans pass or are refused as intended, and
eight planted errors are each caught (ported from tools/s0_mutations.py)."""

from __future__ import annotations

import pytest

from ses.check.engine import blocked, build_context, check, fixture_result
from ses.core.cards import Registry
from ses.plan.validate import validate


def test_example_cards_validate(repo_registry):
    result = validate(repo_registry)
    assert result.ok, [str(i) for i in result.issues]
    assert not [r for r in result.records if r.state == "missing"]


def test_plans_run_or_are_refused_as_intended(repo_registry):
    for plan in repo_registry.of_kind("plan"):
        findings = check(build_context(repo_registry, plan))
        if plan.data.get("expect"):
            assert fixture_result(plan, findings) is None, plan.ref
        else:
            assert not blocked(findings), (plan.ref, [f.line() for f in findings if f.blocks])


def _mutated(root, rel, old, new):
    cards = Registry.from_dirs(root / "cards")
    target = next(c for c in cards.cards if c.path.as_posix().endswith(rel))
    import yaml

    text = target.path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {rel}"
    target.data.clear()
    target.data.update(yaml.safe_load(text.replace(old, new, 1)))
    return Registry(cards.cards)


def _issues(registry):
    return [f"{i.code} {i.message}" for i in validate(registry).issues]


def _plan_blocks(registry, plan_ref):
    plan = registry.get(plan_ref, "plan")
    return [f"{f.rule} {f.message}" for f in check(build_context(registry, plan)) if f.blocks]


MUTATIONS = [
    ("ns2d-kolmogorov/dataset-v1.yaml", "    registration: node\n", "", "issues", None, "MISSING support.grid.registration"),
    ("ns2d-kolmogorov/task-reconstruct.yaml", "claim: reproduces-data", "claim: guess", "issues", None, "ENUM claim"),
    ("ns2d-kolmogorov/task-next-40.yaml", "dataset: ns2d-kolmogorov-64@2", "dataset: ns2d-kolmogorov-64@3", "issues", None,
     "REF ns2d-kolmogorov-64@3 not found"),
    ("ns2d-kolmogorov/model-vqvae.yaml", "status: real", "status: example", "issues", None,
     "STATUS status real is stronger than vqvae-vit-physics@1"),
    ("cylinder-flow/model-meshgraphnet.yaml", "  dt: 0.01", "  dt: 0.02", "plan", "cylinder-meshgraphnet-hf@1", "T001"),
    ("ns2d-kolmogorov/plan.yaml", "overrides:", "ignored_overrides:", "plan", "ns2d-vqvae-reconstruct@1", "DEFECT OUT-OF-BAND"),
    ("pdebench-darcy/protocol.yaml", "metrics: [rel_l2@1, worst_case@1]", "metrics: [rel_l2@1, worst_case@1, valid_time@1]",
     "plan", "darcy-bring-predictions@1", "M001 valid_time@1 needs a time axis"),
]


@pytest.mark.parametrize("rel,old,new,where,plan,expected", MUTATIONS, ids=[m[-1].split()[0] + "-" + m[0].split("/")[0] for m in MUTATIONS])
def test_planted_error_is_caught(root, rel, old, new, where, plan, expected):
    registry = _mutated(root, rel, old, new)
    found = _issues(registry) if where == "issues" else _plan_blocks(registry, plan)
    assert any(x.startswith(expected) for x in found), found


def test_fixture_refused_for_the_wrong_reason_is_reported(root):
    registry = _mutated(root, "ou-process/plan-refused.yaml", "expect: [M001]", "expect: [T004]")
    plan = registry.get("ou-pointwise-refused@1", "plan")
    assert fixture_result(plan, check(build_context(registry, plan))) == "expected blocks ['T004'], got ['M001']"
