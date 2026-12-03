"""The rule engine: every finding has a rule id, a severity, a cause and a fix.

Severities (docs/05): ``block`` refuses to run unless the plan overrides it with a written reason, which
stays in the report; ``caveat`` runs and attaches the sentence to every affected number; ``info`` informs.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

from ses.core.cards import Card, Registry, get, load_spec
from ses.core.errors import SesError
from ses.plan.layers import resolve_protocol

SEVERITIES = ("block", "caveat", "info")


@dataclass
class Finding:
    """One result of a rule."""

    rule: str
    severity: str
    message: str
    fix: str = ""
    overridden: str | None = None

    @property
    def blocks(self) -> bool:
        return self.severity == "block" and self.overridden is None

    def line(self) -> str:
        head = f"{self.severity.upper():7s} {self.rule}  {self.message}"
        tail = f"\n          fix: {self.fix}" if self.fix else ""
        over = f"\n          overridden: {self.overridden}" if self.overridden else ""
        return head + tail + over


@dataclass
class Context:
    """Everything a rule may read about one plan."""

    registry: Registry
    plan: Card
    task: Card | None
    model: Card | None
    protocol: dict
    dataset: Card | None
    references: list[Card]

    @property
    def metrics(self) -> list[str]:
        m = self.protocol.get("metrics")
        return [x for x in m if isinstance(x, str)] if isinstance(m, list) else []


RuleFn = Callable[[Context], Iterable[Finding]]
RULES: dict[str, RuleFn] = {}


def rule(rule_id: str) -> Callable[[RuleFn], RuleFn]:
    """Register a rule function under its id."""

    def wrap(fn: RuleFn) -> RuleFn:
        RULES[rule_id] = fn
        return fn

    return wrap


def metric_needs(metric_id: str) -> dict | None:
    """What a metric needs, from ses/spec/metrics.yaml; None for an unknown id."""
    spec = load_spec("metrics.yaml")["metrics"].get(metric_id)
    return None if spec is None else dict(spec.get("needs") or {})


def build_context(registry: Registry, plan: Card) -> Context:
    """Resolve the cards a plan points to.

    Raises:
        SesError: The plan's task or protocol cannot be found.
    """
    d = plan.data
    task = registry.get(d.get("task"), "task")
    proto_card = registry.get(d.get("protocol"), "protocol")
    if task is None or proto_card is None:
        raise SesError(f"{plan.ref}: its task ({d.get('task')}) and protocol ({d.get('protocol')}) must both exist")
    model = registry.get(d.get("model"), "model")
    if d.get("model") not in (None, "none") and model is None:
        raise SesError(f"{plan.ref}: model {d.get('model')} not found")
    dataset = registry.get(task.data.get("dataset"), "dataset")
    refs = registry.references_for(dataset) if dataset else []
    protocol, _ = resolve_protocol(registry, proto_card)
    return Context(registry, plan, task, model, protocol, dataset, refs)


def check(ctx: Context) -> list[Finding]:
    """Run every rule and apply the plan's overrides."""
    from ses.check import rules  # noqa: F401  (importing registers the rules)

    findings: list[Finding] = []
    for fn in RULES.values():
        findings.extend(fn(ctx))
    overrides = {}
    for o in ctx.plan.data.get("overrides") or []:
        if isinstance(o, dict) and o.get("finding") and o.get("reason"):
            overrides[str(o["finding"])] = str(o["reason"])
    for f in findings:
        if f.rule in overrides:
            f.overridden = overrides[f.rule]
    order = {s: i for i, s in enumerate(SEVERITIES)}
    return sorted(findings, key=lambda f: (order.get(f.severity, 9), f.rule))


def blocked(findings: list[Finding]) -> bool:
    return any(f.blocks for f in findings)


def fixture_result(plan: Card, findings: list[Finding]) -> str | None:
    """For a plan with ``expect:``, None when it is refused with exactly those rules, else what went wrong."""
    expect = [str(e) for e in (plan.data.get("expect") or [])]
    if not expect:
        return None
    codes = {f.rule for f in findings if f.blocks}
    if all(e in codes for e in expect) and codes <= set(expect):
        return None
    return f"expected blocks {expect}, got {sorted(codes)}"


def model_field(ctx: Context, path: str):
    return get(ctx.model.data, path) if ctx.model else None
