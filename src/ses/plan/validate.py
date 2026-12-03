"""Validate cards against the card language (``ses/spec/fields.yaml``).

Every field that applies must hold a value, ``unknown`` or ``none``; allowed values and types are checked;
references must resolve; a card may not claim a stronger status than any card it points to.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from ses.core.cards import EXTERNAL, MISSING, RANK, REF, STATES, Card, Registry, expand, get, load_spec, state
from ses.plan.layers import resolve_protocol


@dataclass
class Issue:
    """A problem that fails validation."""

    card: Card | None
    code: str
    message: str

    def __str__(self) -> str:
        where = self.card.label if self.card else "spec"
        return f"{where}: {self.code} {self.message}"


@dataclass
class Record:
    """One applicable field instance and its state, for coverage reports."""

    card: Card
    path: str
    state: str
    rules: tuple[str, ...]
    q: str | None


@dataclass
class Validation:
    issues: list[Issue]
    records: list[Record]
    resolved: dict[tuple[Any, Any], dict]

    @property
    def ok(self) -> bool:
        return not self.issues


def _type_ok(value: Any, kind: str) -> bool:
    return {
        "int": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "bool": isinstance(value, bool),
        "list": isinstance(value, list),
        "map": isinstance(value, dict),
        "str": isinstance(value, str),
    }[kind]


def references(card: Card) -> list[tuple[Any, str]]:
    """(reference, expected kind) pairs a card points to."""
    d = card.data
    out: list[tuple[Any, str]] = []
    if card.kind in ("reference", "task"):
        out.append((d.get("dataset"), "dataset"))
    if card.kind == "plan":
        out += [(d.get("task"), "task"), (d.get("model"), "model"), (d.get("protocol"), "protocol")]
    if card.kind == "protocol" and isinstance(d.get("extends"), list):
        out += [(r, "protocol") for r in d["extends"]]
    if card.kind == "model":
        out.append((get(d, "training.dataset"), "dataset"))
    if card.kind == "dataset":
        lineage = get(d, "lineage.derived_from")
        if isinstance(lineage, list):
            out += [(r, "dataset") for r in lineage]
        if get(d, "source.kind") == "generated":
            out.append((get(d, "source.generator"), "scenario"))
    return [(r, w) for r, w in out if r is not MISSING]


def _resolve(registry: Registry, card: Card, ref: Any, want: str, issues: list[Issue]) -> Card | None:
    if not isinstance(ref, str) or ref in STATES or ref.startswith(EXTERNAL):
        return None
    m = REF.fullmatch(ref)
    if not m:
        issues.append(Issue(card, "REF", f"'{ref}' is neither id@version nor an external URI"))
        return None
    target = registry.index.get((m.group(1), int(m.group(2))))
    if target is None:
        issues.append(Issue(card, "REF", f"{ref} not found"))
        return None
    if target.kind != want:
        issues.append(Issue(card, "REF", f"{ref} is a {target.kind}, expected a {want}"))
        return None
    if RANK.get(card.status, 0) > RANK.get(target.status, 0):
        issues.append(Issue(card, "STATUS", f"status {card.status} is stronger than {ref} ({target.status})"))
    return target


def _when(expr: str | None, data: dict, dataset: Card | None) -> bool:
    if not expr:
        return True
    for clause in expr.split(" and "):
        m = re.fullmatch(r"\s*([\w.]+)\s*(==|!=|in)\s*(.+?)\s*", clause)
        if m is None:
            raise ValueError(f"cannot read the condition '{clause}' in fields.yaml")
        path, op, rhs = m.groups()
        if path.startswith("dataset."):
            if dataset is None:
                return False
            val = get(dataset.data, path[len("dataset."):])
        else:
            val = get(data, path)
        sval = None if val is MISSING else str(val)
        items = [x.strip() for x in rhs.strip("[]").split(",")]
        if (op == "==" and sval != items[0]) or (op == "!=" and sval == items[0]) or (op == "in" and sval not in items):
            return False
    return True


def validate(registry: Registry) -> Validation:
    """Check every card of a registry.

    Returns:
        The issues found, a record per applicable field, and the resolved protocols.
    """
    spec = load_spec("fields.yaml")
    known_rules = set(load_spec("rules.yaml")["rules"])
    issues: list[Issue] = [Issue(dup, "DUPLICATE", f"{dup.ref} also in {first.label}") for dup, first in registry.duplicates]
    records: list[Record] = []
    resolved = {c.key: resolve_protocol(registry, c)[0] for c in registry.of_kind("protocol")}
    for card in registry.cards:
        data = resolved.get(card.key, card.data) if card.kind == "protocol" else card.data
        dataset = None
        if card.kind in ("reference", "task"):
            dataset = _resolve(registry, card, card.data.get("dataset"), "dataset", issues)
        for ref, want in references(card):
            if card.kind in ("reference", "task") and want == "dataset" and ref == card.data.get("dataset"):
                continue
            _resolve(registry, card, ref, want, issues)
        if card.kind not in spec["kinds"]:
            issues.append(Issue(card, "KIND", f"unknown kind {card.kind!r}"))
        for field in spec["header"] + spec["kinds"].get(card.kind, []):
            if not _when(field.get("when"), data, dataset):
                continue
            for path, value in expand(data, field["path"]):
                st = state(value)
                records.append(Record(card, path, st, tuple(field.get("rules", [])), field.get("q")))
                if st == "missing":
                    issues.append(Issue(card, "MISSING", path))
                elif field.get("concrete") and st != "value":
                    issues.append(Issue(card, "CONCRETE", f"{path} must have a value, not {st}"))
                elif st == "value":
                    if "enum" in field:
                        items = value if isinstance(value, list) else [value]
                        allowed = [str(x) for x in field["enum"]]
                        bad = [x for x in items if isinstance(x, (str, int, float)) and str(x) not in allowed]
                        if bad:
                            issues.append(Issue(card, "ENUM", f"{path}: {bad} not in {field['enum']}"))
                    if "type" in field and not _type_ok(value, field["type"]):
                        issues.append(Issue(card, "TYPE", f"{path}: expected {field['type']}"))
    for group in [spec["header"], *spec["kinds"].values()]:
        for field in group:
            for rule in field.get("rules", []):
                if rule not in known_rules:
                    issues.append(Issue(None, "RULE", f"{rule} in fields.yaml is not a known rule"))
    return Validation(issues, records, resolved)
