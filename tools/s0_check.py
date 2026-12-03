"""S0 exit test: check the example cards against the card language.

Usage:  python tools/s0_check.py [--write]        (Python 3.10+, PyYAML)

For every card under cards/ it checks the header, every field of spec/fields.yaml that applies
(present as a value, `unknown` or `none`), allowed values, references (id@version) and that no card
claims a stronger status than what it points to. For every plan it previews six rules (T001, T003,
T004, S010, R008, block-severity defects) and the metric applicability of spec/metrics.yaml; a plan
with `expect:` is a fixture that must be refused with those codes.

This is a paper-prototype tool for S0, not the rule engine of S1. With --write it also writes
spec/s0-coverage.md. Exit code 0 means the exit test passed.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "cards"
SPEC = ROOT / "spec"
RULES_MD = ROOT / "docs" / "05-science-rules.md"
EXAMPLES = ["ns2d-kolmogorov", "li2021-ns", "pdebench-darcy", "lorenz63", "ou-process", "cylinder-flow"]
STATES = ("unknown", "none")
RANK = {"example": 0, "planned": 1, "real": 2}
EXTERNAL = ("hf://", "http://", "https://", "arxiv:", "doi:")
MISSING = object()
LEVELS = ["C0", "C1", "C2", "C3", "C4", "exact"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def get(data, path):
    cur = data
    for part in path.split("."):
        if isinstance(cur, str) and cur in STATES:
            return cur  # a parent set to unknown or none passes its state down
        if not isinstance(cur, dict) or part not in cur:
            return MISSING
        cur = cur[part]
    return cur


def expand(data, path):
    """Yield (concrete path, value) for a field path that may contain '*' (map keys)."""
    parts = path.split(".")

    def rec(cur, i, done):
        if i == len(parts):
            yield ".".join(done), cur
            return
        if isinstance(cur, str) and cur in STATES:
            yield ".".join(done + parts[i:]), cur
            return
        part = parts[i]
        if part == "*":
            if isinstance(cur, dict):
                for key, val in cur.items():
                    yield from rec(val, i + 1, done + [str(key)])
            return
        if not isinstance(cur, dict) or part not in cur:
            yield ".".join(done + parts[i:]), MISSING
            return
        yield from rec(cur[part], i + 1, done + [part])

    yield from rec(data, 0, [])


def state(value):
    if value is MISSING or value is None:
        return "missing"
    if isinstance(value, str) and value in STATES:
        return value
    return "value"


def type_ok(value, kind):
    return {
        "int": isinstance(value, int) and not isinstance(value, bool),
        "number": isinstance(value, (int, float)) and not isinstance(value, bool),
        "bool": isinstance(value, bool),
        "list": isinstance(value, list),
        "map": isinstance(value, dict),
        "str": isinstance(value, str),
    }[kind]


class Card:
    def __init__(self, path, data):
        self.path = path
        self.rel = path.relative_to(ROOT).as_posix()
        self.data = data if isinstance(data, dict) else {}
        self.example = path.parent.name
        self.kind = self.data.get("kind")
        self.id = self.data.get("id")
        self.version = self.data.get("version")
        self.status = self.data.get("status")
        self.resolved = self.data  # protocols: after merging the levels they extend

    @property
    def key(self):
        return (self.id, self.version)

    @property
    def ref(self):
        return f"{self.id}@{self.version}"


class Checker:
    def __init__(self):
        self.fields = load(SPEC / "fields.yaml")
        self.metrics = load(SPEC / "metrics.yaml")["metrics"]
        self.rule_ids = set(re.findall(r"^\| ([A-Z]\d{3}) \|", RULES_MD.read_text(encoding="utf-8"), re.M))
        self.cards = [Card(p, load(p)) for p in sorted(CARDS.rglob("*.yaml"))]
        self.index = {}
        self.errors = []      # (card, code, message): these fail the exit test
        self.records = []     # (card, path, state, rules, q)
        self.plan_results = []
        for c in self.cards:
            if c.key in self.index:
                self.err(c, "DUPLICATE", f"{c.ref} also in {self.index[c.key].rel}")
            self.index[c.key] = c

    def err(self, card, code, msg):
        self.errors.append((card, code, msg))

    # references -------------------------------------------------------------------------
    def resolve(self, card, ref, want=None):
        if not isinstance(ref, str) or ref in STATES:
            return None
        if ref.startswith(EXTERNAL):
            return None
        m = re.fullmatch(r"([\w.-]+)@(\d+)", ref)
        if not m:
            self.err(card, "REF", f"'{ref}' is neither id@version nor an external URI")
            return None
        target = self.index.get((m.group(1), int(m.group(2))))
        if target is None:
            self.err(card, "REF", f"{ref} not found")
            return None
        if want and target.kind != want:
            self.err(card, "REF", f"{ref} is a {target.kind}, expected a {want}")
            return None
        if RANK.get(card.status, 0) > RANK.get(target.status, 0):
            self.err(card, "STATUS", f"status {card.status} is stronger than {ref} ({target.status})")
        return target

    def refs_of(self, card):
        d = card.data
        out = []
        if card.kind in ("reference", "task"):
            out.append((d.get("dataset"), "dataset"))
        if card.kind == "plan":
            out += [(d.get("task"), "task"), (d.get("model"), "model"), (d.get("protocol"), "protocol")]
        if card.kind == "protocol" and isinstance(d.get("extends"), list):
            out += [(r, "protocol") for r in d["extends"]]
        if card.kind == "model":
            out.append((get(d, "training.dataset"), "dataset"))
        if card.kind == "dataset":
            if isinstance(get(d, "lineage.derived_from"), list):
                out += [(r, "dataset") for r in get(d, "lineage.derived_from")]
            if get(d, "source.kind") == "generated":
                out.append((get(d, "source.generator"), "scenario"))
        return [(r, w) for r, w in out if r is not MISSING]

    # protocols ----------------------------------------------------------------------------
    @staticmethod
    def merge(base, top):
        out = dict(base)
        for k, v in top.items():
            out[k] = Checker.merge(out[k], v) if isinstance(out.get(k), dict) and isinstance(v, dict) else v
        return out

    def resolve_protocol(self, card, seen=()):
        merged = {}
        ext = card.data.get("extends")
        if isinstance(ext, list):
            for r in ext:
                m = re.fullmatch(r"([\w.-]+)@(\d+)", str(r))
                parent = self.index.get((m.group(1), int(m.group(2)))) if m else None
                if parent is not None and parent.key not in seen:
                    merged = self.merge(merged, self.resolve_protocol(parent, seen + (card.key,)))
        own = {k: v for k, v in card.data.items() if k not in ("notes",)}
        merged = self.merge(merged, own)
        return merged

    # field checks --------------------------------------------------------------------------
    def when(self, card, expr, dataset):
        if not expr:
            return True
        for clause in expr.split(" and "):
            m = re.fullmatch(r"\s*([\w.]+)\s*(==|!=|in)\s*(.+?)\s*", clause)
            path, op, rhs = m.groups()
            if path.startswith("dataset."):
                if dataset is None:
                    return False
                val = get(dataset.data, path[len("dataset."):])
            else:
                val = get(card.resolved, path)
            sval = None if val is MISSING else str(val)
            items = [x.strip() for x in rhs.strip("[]").split(",")]
            if op == "==" and sval != items[0]:
                return False
            if op == "!=" and sval == items[0]:
                return False
            if op == "in" and sval not in items:
                return False
        return True

    def check_card(self, card):
        dataset = None
        if card.kind in ("reference", "task"):
            dataset = self.resolve(card, card.data.get("dataset"), "dataset")
        for r, want in self.refs_of(card):
            if card.kind in ("reference", "task") and want == "dataset" and r == card.data.get("dataset"):
                continue
            self.resolve(card, r, want)
        specs = self.fields["header"] + self.fields["kinds"].get(card.kind, [])
        if card.kind not in self.fields["kinds"]:
            self.err(card, "KIND", f"unknown kind {card.kind!r}")
        for spec in specs:
            if not self.when(card, spec.get("when"), dataset):
                continue
            for path, value in expand(card.resolved, spec["path"]):
                st = state(value)
                self.records.append((card, path, st, spec.get("rules", []), spec.get("q")))
                if st == "missing":
                    self.err(card, "MISSING", path)
                    continue
                if spec.get("concrete") and st != "value":
                    self.err(card, "CONCRETE", f"{path} must have a value, not {st}")
                    continue
                if st != "value":
                    continue
                if "enum" in spec:
                    items = value if isinstance(value, list) else [value]
                    bad = [x for x in items if isinstance(x, (str, int, float)) and str(x) not in map(str, spec["enum"])]
                    if bad:
                        self.err(card, "ENUM", f"{path}: {bad} not in {spec['enum']}")
                if "type" in spec and not type_ok(value, spec["type"]):
                    self.err(card, "TYPE", f"{path}: expected {spec['type']}")

    # plan previews ---------------------------------------------------------------------------
    def references_for(self, dataset):
        return [c for c in self.cards if c.kind == "reference" and c.data.get("dataset") == dataset.ref]

    def check_plan(self, plan):
        d = plan.data
        task = self.index.get(self._key(d.get("task")))
        model = self.index.get(self._key(d.get("model"))) if d.get("model") not in STATES else None
        proto = self.index.get(self._key(d.get("protocol")))
        if task is None or proto is None:
            return
        dataset = self.index.get(self._key(task.data.get("dataset")))
        refs = self.references_for(dataset) if dataset else []
        p = proto.resolved
        found = []  # (code, severity, message)

        def add(code, sev, msg):
            found.append((code, sev, msg))

        step = get(dataset.data, "time.step") if dataset else MISSING
        stride = get(task.data, "outputs.stride")
        if model is not None:
            dt = get(model.data, "signature.dt")
            if isinstance(dt, (int, float)) and isinstance(step, (int, float)) and isinstance(stride, int) and stride > 0:
                if abs(dt - stride * step) > 1e-9 * max(abs(dt), 1e-30):
                    add("T001", "block", f"model dt {dt} != stride {stride} x data step {step}")
            res = get(model.data, "signature.resolution")
            shape = get(dataset.data, "support.grid.shape") if dataset else MISSING
            if isinstance(res, int) and isinstance(shape, dict) and any(isinstance(v, int) and v != res for v in shape.values()):
                add("T003", "caveat", f"model resolution {res} differs from data grid {shape}: resolution shift")
            outs = get(model.data, "signature.outputs")
            wanted = get(task.data, "outputs.variables")
            if isinstance(outs, dict) and isinstance(wanted, list):
                lacking = [v for v in wanted if v not in outs]
                if lacking:
                    add("T004", "block", f"task asks for {lacking}, the model does not output them")
            caps = get(model.data, "capabilities")
            if isinstance(get(p, "uq"), dict) and get(p, "uq.representation") == "samples" and isinstance(caps, list) and "sample" not in caps:
                add("T004", "block", "protocol asks for samples, the model cannot sample")
            if get(model.data, "training.dataset") == task.data.get("dataset"):
                add("T006", "info", "the model was trained on this dataset: results are in-distribution")
            lineage = get(dataset.data, "lineage.derived_from") if dataset else MISSING
            if isinstance(lineage, list) and get(model.data, "training.dataset") in lineage:
                add("T006", "info", "the data derive from the model's training data: results are in-distribution")
        truth = task.data.get("truth_used")
        support = get(dataset.data, "support.type") if dataset else MISSING
        ttype = get(dataset.data, "time.type") if dataset else MISSING
        metrics = get(p, "metrics")
        for mid in metrics if isinstance(metrics, list) else []:
            spec = self.metrics.get(mid)
            if spec is None:
                add("METRIC", "block", f"{mid} is not a known metric id")
                continue
            needs = spec.get("needs") or {}
            if "truth" in needs and truth not in needs["truth"]:
                add("APPLICABILITY", "block", f"{mid} needs a {'/'.join(needs['truth'])} truth, the task uses {truth}")
            if "support" in needs and support not in needs["support"]:
                add("APPLICABILITY", "block", f"{mid} is defined on {needs['support']}, the data are on a {support}")
            if needs.get("time") and ttype == "steady":
                add("APPLICABILITY", "block", f"{mid} needs a time axis")
            if model is not None:
                rep = get(model.data, "output_representation")
                if "output" in needs and rep not in needs["output"]:
                    add("APPLICABILITY", "block", f"{mid} needs {needs['output']} outputs, the model gives {rep}")
                caps = get(model.data, "capabilities")
                lacking = [c for c in needs.get("capability", []) if not isinstance(caps, list) or c not in caps]
                if lacking:
                    add("APPLICABILITY", "block", f"{mid} needs capability {lacking}")
        primary = get(p, "primary.metric")
        if isinstance(metrics, list) and primary not in metrics:
            add("S010", "block", f"primary metric {primary} is not among the metrics")
        claim = task.data.get("claim")
        for ref in refs:
            level = get(ref.data, "credibility.level")
            if claim in ("emulates-solver", "solves-equation") and level in LEVELS and LEVELS.index(level) < 2:
                add("R008", "caveat", f"reference {ref.ref} is {level}: accuracy numbers carry a caveat")
            defects = ref.data.get("defects")
            for dfx in defects if isinstance(defects, list) else []:
                sev = "block" if dfx.get("severity") == "block" else "caveat"
                add(f"DEFECT {dfx.get('id')}", sev, f"{dfx.get('finding')} ({ref.ref})")
        overrides = {o.get("finding"): o.get("reason") for o in d.get("overrides") or []}
        expect = d.get("expect") or []
        blocks = [f for f in found if f[1] == "block" and f[0] not in overrides]
        codes = {f[0] for f in blocks}
        if expect:
            ok = all(e in codes for e in expect) and codes <= set(expect)
            if not ok:
                self.err(plan, "FIXTURE", f"expected blocks {expect}, got {sorted(codes)}")
        elif blocks:
            for code, _, msg in blocks:
                self.err(plan, code, msg)
        self.plan_results.append((plan, found, overrides, expect))

    def _key(self, ref):
        m = re.fullmatch(r"([\w.-]+)@(\d+)", str(ref))
        return (m.group(1), int(m.group(2))) if m else None

    # run --------------------------------------------------------------------------------------
    def run(self):
        for c in self.cards:
            if c.kind == "protocol":
                c.resolved = self.resolve_protocol(c)
        for c in self.cards:
            self.check_card(c)
        for c in self.cards:
            if c.kind == "plan":
                self.check_plan(c)
        for spec_list in [self.fields["header"]] + list(self.fields["kinds"].values()):
            for spec in spec_list:
                for r in spec.get("rules", []):
                    if r not in self.rule_ids:
                        self.errors.append((None, "RULE", f"{r} in fields.yaml is not a rule of docs/05"))
        for ex in EXAMPLES:
            kinds = Counter(c.kind for c in self.cards if c.example == ex)
            runs = [c for c in self.cards if c.example == ex and c.kind == "protocol" and c.data.get("level") == "run"]
            for k in ("dataset", "reference", "task", "plan"):
                if not kinds.get(k):
                    self.errors.append((None, "EXAMPLE", f"{ex} has no {k} card"))
            if not runs:
                self.errors.append((None, "EXAMPLE", f"{ex} has no run-level protocol"))
        return not self.errors

    # report -----------------------------------------------------------------------------------
    def report(self):
        lines = []
        w = lines.append
        passed = not self.errors
        n_cards = len(self.cards)
        st = Counter(s for _, _, s, _, _ in self.records)
        w("# S0 coverage report")
        w("")
        w("Generated by `python tools/s0_check.py --write`. Do not edit by hand.")
        w("")
        w(f"**Exit test: {'PASSED' if passed else 'FAILED'}.** {n_cards} cards, {sum(st.values())} applicable fields: "
          f"{st['value']} with a value, {st['unknown']} unknown, {st['none']} none, {st['missing']} missing.")
        w("")
        if self.errors:
            w("## Errors")
            w("")
            for card, code, msg in self.errors:
                w(f"- `{card.rel if card else 'spec'}` {code}: {msg}")
            w("")
        w("## The five questions, answered per example")
        w("")
        w("| Example | Q1 support | Q2 time | Q3 truth in the data | Q3 truth used by tasks | Q4 model output | Q5 observed |")
        w("| --- | --- | --- | --- | --- | --- | --- |")
        for ex in EXAMPLES:
            cs = [c for c in self.cards if c.example == ex]
            ds = [c for c in cs if c.kind == "dataset"]
            ts = [c for c in cs if c.kind == "task"]
            ms = [c for c in cs if c.kind == "model"]
            q1 = ", ".join(sorted({str(get(c.data, "support.type")) for c in ds}))
            q2 = ", ".join(sorted({str(get(c.data, "time.type")) for c in ds}))
            q3 = ", ".join(sorted({str(get(c.data, "truth.type")) for c in ds}))
            q3t = ", ".join(sorted({str(c.data.get("truth_used")) for c in ts}))
            q4 = "; ".join(f"{get(c.data, 'output_representation')} ({', '.join(get(c.data, 'capabilities') or [])})" for c in ms) or "no model card"
            q5 = ", ".join(sorted({v if isinstance(v, str) else "qoi" for c in ds for v in (get(c.data, "observations") or [])}))
            w(f"| {ex} | {q1} | {q2} | {q3} | {q3t} | {q4} | {q5} |")
        w("")
        w("## Fields per example")
        w("")
        w("| Example | Cards | Applicable fields | Value | Unknown | None | Missing | Values with a source |")
        w("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for ex in EXAMPLES + ["shared"]:
            recs = [r for r in self.records if r[0].example == ex]
            cnt = Counter(r[2] for r in recs)
            sourced = 0
            vals = [r for r in recs if r[2] == "value" and not r[1] in ("kind", "id", "version", "status", "title")]
            for card, path, _, _, _ in vals:
                srcs = card.data.get("sources") or {}
                if any(path == k or path.startswith(k + ".") for k in srcs):
                    sourced += 1
            ncards = len({r[0].rel for r in recs})
            share = f"{sourced} of {len(vals)}" if vals else "-"
            w(f"| {ex} | {ncards} | {len(recs)} | {cnt['value']} | {cnt['unknown']} | {cnt['none']} | {cnt['missing']} | {share} |")
        w("")
        w("## Rule readiness")
        w("")
        w("Can each rule be evaluated from the cards of an example? `ready`: every field it reads has a value or none. "
          "`unknown`: at least one field is unknown, so the rule reports that instead of a verdict. `-`: no field applies.")
        w("")
        rules = sorted({r for _, _, _, rs, _ in self.records for r in rs})
        w("| Rule | " + " | ".join(EXAMPLES) + " |")
        w("| --- |" + " --- |" * len(EXAMPLES))
        for r in rules:
            row = []
            for ex in EXAMPLES:
                sts = [s for c, _, s, rs, _ in self.records if c.example == ex and r in rs]
                if not sts:
                    row.append("-")
                elif "missing" in sts:
                    row.append("**missing**")
                elif "unknown" in sts:
                    row.append("unknown")
                else:
                    row.append("ready")
            w(f"| {r} | " + " | ".join(row) + " |")
        w("")
        w("## Plans: what a check would say today")
        w("")
        for plan, found, overrides, expect in self.plan_results:
            tag = f" (fixture, must be refused with {', '.join(expect)})" if expect else ""
            w(f"**{plan.ref}**{tag}")
            w("")
            if not found:
                w("- nothing to report")
            for code, sev, msg in found:
                note = f" Overridden: {overrides[code]}" if code in overrides else ""
                w(f"- {sev.upper()} {code}: {msg}.{note}")
            w("")
        w("## Unknown facts, per example")
        w("")
        for ex in EXAMPLES:
            unk = [(c, p) for c, p, s, _, _ in self.records if c.example == ex and s == "unknown"]
            w(f"**{ex}**: {len(unk)} unknown")
            w("")
            for c, p in unk:
                reasons = c.data.get("unknowns") or {}
                reason = reasons.get(p) or next((v for k, v in reasons.items() if p.startswith(k + ".")), "")
                w(f"- `{c.ref}` {p}" + (f": {reason}" if reason else ""))
            w("")
        return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true", help="also write spec/s0-coverage.md")
    args = ap.parse_args()
    ck = Checker()
    passed = ck.run()
    text = ck.report()
    if args.write:
        (SPEC / "s0-coverage.md").write_text(text + "\n", encoding="utf-8", newline="\n")
    st = Counter(s for _, _, s, _, _ in ck.records)
    print(f"{len(ck.cards)} cards, {sum(st.values())} applicable fields: {st['value']} value, {st['unknown']} unknown, "
          f"{st['none']} none, {st['missing']} missing; {len(ck.errors)} errors")
    for card, code, msg in ck.errors:
        print(f"  {card.rel if card else 'spec'}: {code} {msg}")
    print("EXIT TEST", "PASSED" if passed else "FAILED")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
