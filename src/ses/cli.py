"""Command line: ``ses quick``, ``ses score``, ``ses check``, ``ses explain``, ``ses cards``, ``ses selftest``."""

from __future__ import annotations

import argparse
import dataclasses
import logging
import math
import os
import sys
from pathlib import Path
from typing import Any

import numpy as np
import yaml

import ses
from ses.check.engine import Finding, blocked, build_context, check, fixture_result
from ses.core.cards import Card, Registry, get, known, resolve_location
from ses.core.errors import SesError
from ses.core.hashing import quick_id
from ses.data.layout import Layout, infer, parse_dims
from ses.data.readers import DataFile
from ses.plan.layers import explain, resolve_protocol
from ses.plan.validate import validate
from ses.record.run import Run, write_json_atomic
from ses.report.html import fmt, interval_text, render
from ses.score import metrics as M
from ses.score.scorer import BlockSource, FrameSource, Scoring, score
from ses.score.summary import ALL, ALL_LEADS, Summary, lead_text, summarise, values_for

log = logging.getLogger("ses")


def out(text: str = "") -> None:
    """Write a line of results to standard output; diagnostics go through logging."""
    sys.stdout.write(text + "\n")


# helpers ---------------------------------------------------------------------------------------

def _registry(args: argparse.Namespace) -> Registry:
    folder = args.registry or os.environ.get("SES_REGISTRY") or ("cards" if Path("cards").is_dir() else None)
    if folder is None:
        raise SesError("no card folder: pass --registry or set SES_REGISTRY")
    return Registry.from_dirs(folder)


def _plan(registry: Registry, text: str) -> Card:
    path = Path(text)
    if path.suffix in (".yaml", ".yml") and path.is_file():
        card = Card(yaml.safe_load(path.read_text(encoding="utf-8")), path, path.parent.name)
        if registry.get(card.ref) is None:
            registry.add(card)
        return registry.get(card.ref) or card
    card = registry.get(text, "plan")
    if card is None:
        raise SesError(f"no plan '{text}' in the registry; give id@version or a plan file")
    return card


def _jsonable(x: Any) -> Any:
    if dataclasses.is_dataclass(x) and not isinstance(x, type):
        return {k: _jsonable(v) for k, v in dataclasses.asdict(x).items()}
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if math.isnan(x) else (str(x) if math.isinf(x) else float(x))
    if isinstance(x, np.integer):
        return int(x)
    return x


def _series(scoring: Scoring, summary: Summary) -> dict[str, tuple[list, list, list, list]]:
    p = summary.primary
    if p is None:
        return {}
    series = {}
    for name in scoring.tables:
        rows = sorted((r for r in summary.rows if r.predictor == name and r.metric == p.metric and r.variable == p.variable
                       and r.lead >= 0), key=lambda r: r.lead)
        if rows:
            series[name] = ([r.lead for r in rows], [r.mean.estimate for r in rows], [r.mean.low for r in rows],
                            [r.mean.high for r in rows])
    return series


def _finish(run: Run, scoring: Scoring, summary: Summary, findings: list[Finding], inputs: list[dict], notes: list[str],
            title: str) -> None:
    for name, table in scoring.tables.items():
        table.write(run.dir, f"scores-{name}")
    for r in summary.rows:
        for stat, value in (("mean", r.mean.estimate), ("ci_low", r.mean.low), ("ci_high", r.mean.high), ("median", r.median)):
            run.metric(r.metric, value, lead=r.lead, variable=r.variable, predictor=r.predictor, statistic=stat)
    write_json_atomic(run.dir / "summary.json", _jsonable({"primary": summary.primary, "comparisons": summary.comparisons,
                                                           "valid_times": summary.valid_times, "fail_rates": summary.fail_rates,
                                                           "findings": findings, "notes": notes}))
    p = summary.primary
    per_case: list[tuple[int, float]] = []
    if p is not None:
        cases, offsets, vals = values_for(scoring.tables["model"], p.metric, p.variable, p.lead)
        per_case = [(int(c), float(v)) for c, v in zip(cases, vals)]
    render(run.dir / "report.html", title, run.manifest, summary, findings, _series(scoring, summary), per_case, inputs, notes)


def _print_result(run: Run, summary: Summary, findings: list[Finding]) -> None:
    for f in findings:
        out(f.line())
    p = summary.primary
    if p is not None:
        var = "mean over variables" if p.variable == ALL else p.variable
        out(f"\n{p.metric} of {var} {lead_text(p.lead)}: {interval_text(p)}, {p.mean.n_cases} cases")
    for r in summary.rows:
        if r.predictor == "model" and r.lead == ALL_LEADS and p is not None and (r.metric, r.variable) != (p.metric, p.variable) \
                and r.variable == p.variable:
            out(f"  {r.metric} {lead_text(r.lead)}: {interval_text(r)}")
    for c in summary.comparisons:
        out(f"  against {c.control}: difference {fmt(c.difference.estimate)} [{fmt(c.difference.low)}, {fmt(c.difference.high)}], "
            f"skill {fmt(c.skill.estimate)}, smallest detectable difference {fmt(c.smallest_detectable)}")
    for v in summary.valid_times:
        out(f"  valid time ({v.predictor}, {v.variable}): median lead {fmt(v.median)}, {v.censored:.0%} censored")
    for name, rate in summary.fail_rates.items():
        if rate:
            out(f"  {name}: {rate:.1%} of blocks diverged")
    out(f"\nrun {run.dir.name}: {run.dir / 'report.html'}")


# commands --------------------------------------------------------------------------------------

def cmd_cards(args: argparse.Namespace) -> int:
    result = validate(_registry(args))
    for issue in result.issues:
        out(str(issue))
    counts = {s: sum(r.state == s for r in result.records) for s in ("value", "unknown", "none", "missing")}
    out(f"{len({r.card.label for r in result.records})} cards, {len(result.records)} applicable fields: "
        f"{counts['value']} value, {counts['unknown']} unknown, {counts['none']} none, {counts['missing']} missing; "
        f"{len(result.issues)} issues")
    return 0 if result.ok else 1


def cmd_check(args: argparse.Namespace) -> int:
    registry = _registry(args)
    plan = _plan(registry, args.plan)
    findings = check(build_context(registry, plan))
    for f in findings:
        out(f.line())
    passed = sum(1 for f in findings if not f.blocks)
    if plan.data.get("expect"):
        problem = fixture_result(plan, findings)
        out(f"fixture {plan.ref}: " + ("refused as expected" if problem is None else problem))
        return 0 if problem is None else 1
    out(f"{'BLOCKED' if blocked(findings) else 'can run'}: {sum(f.blocks for f in findings)} block, "
        f"{sum(f.severity == 'caveat' and not f.overridden for f in findings)} caveat, {passed} other")
    return 2 if blocked(findings) else 0


def cmd_explain(args: argparse.Namespace) -> int:
    registry = _registry(args)
    card = registry.get(args.protocol, "protocol")
    if card is None:
        raise SesError(f"no protocol '{args.protocol}' in the registry")
    merged, origins = resolve_protocol(registry, card)
    for line in explain(merged, origins, args.key):
        out(line)
    return 0


def _pair(pred: DataFile, ref: DataFile, pairs: list[str] | None) -> list[tuple[str, str, str]]:
    if pairs:
        out_ = []
        for p in pairs:
            name, sep, mapping = p.partition(":")
            if not sep:
                name, mapping = "", p
            a, _, b = mapping.partition("=")
            out_.append((name or (b or a).split("/")[-1], a, b or a))
        return out_
    if len(pred.arrays) == 1 and len(ref.arrays) == 1:
        (a,), (b,) = pred.arrays, ref.arrays
        return [(b.split("/")[-1], a, b)]
    common = sorted(set(pred.arrays) & set(ref.arrays))
    if not common:
        raise SesError(f"Which arrays go together? The predictions have {sorted(pred.arrays)} and the reference has "
                       f"{sorted(ref.arrays)}. Pass --var PRED=REF for each variable.")
    return [(c.split("/")[-1], c, c) for c in common]


def cmd_quick(args: argparse.Namespace) -> int:
    notes = ["uncarded: no dataset card, so units, registration, floors and the training lineage are unknown"]
    with DataFile(args.pred) as pred, DataFile(args.ref) as ref:
        pairs = _pair(pred, ref, args.var)
        shapes = {pred.arrays[p].shape for _, p, _ in pairs}
        if len(shapes) != 1:
            raise SesError(f"the prediction arrays differ in shape: {sorted(shapes)}")
        shape = shapes.pop()
        if args.dims:
            layout = parse_dims(args.dims, len(shape))
        else:
            layout, note = infer(shape)
            if layout is None:
                raise SesError(note)
            notes.append(note)
        ref_shape = ref.arrays[pairs[0][2]].shape
        ref_layout = parse_dims(args.ref_dims, len(ref_shape)) if args.ref_dims else Layout(
            tuple("time" if d == "lead" else d for d in layout.dims))
        if len(ref_layout.dims) != len(ref_shape):
            raise SesError(f"the reference has shape {ref_shape}; pass --ref-dims to say which axis is which")
        n = shape[layout.axis("case")]
        if ref_shape[ref_layout.axis("case")] < n:
            raise SesError(f"the predictions have {n} cases and the reference only {ref_shape[ref_layout.axis('case')]}")
        frames = inputs = None
        leads = [0]
        skip = args.skip
        if skip and args.ref_time_start:
            raise SesError("use --skip (input frames present in both files) or --ref-time-start (predictions start later), not both")
        if layout.time_dim:
            steps = shape[layout.axis(layout.time_dim)] - skip
            start = skip or args.ref_time_start
            if steps < 1:
                raise SesError(f"--skip {skip} leaves no frames to score")
            if ref_layout.time_dim is None or ref_shape[ref_layout.axis(ref_layout.time_dim)] < start + steps:
                raise SesError(f"the reference needs {start + steps} frames from frame {start}")
            frames = [[start + j for j in range(steps)]]
            inputs = [start - 1] if start >= 1 else None
            leads = list(range(1, steps + 1))
            if skip:
                notes.append(f"the first {skip} frames of both files are inputs and are not scored")
        elif skip:
            raise SesError("--skip needs a time axis")
        names_p = {v: p for v, p, _ in pairs}
        names_r = {v: r for v, _, r in pairs}
        per = args.frames_per_case
        positions = list(range(n))
        case_ids = [i // per for i in positions] if per else positions
        truth = FrameSource(ref, names_r, ref_layout, positions, frames, inputs)
        predictors = {"model": BlockSource(pred, names_p, layout, positions, slice(skip, None) if skip else None)}
        if inputs is not None:
            predictors["persistence"] = truth.persistence
        else:
            notes.append("no persistence control: pass --ref-time-start K or --skip K when frame K is the first predicted one")
        if per:
            notes.append(f"{per} consecutive entries form one case: intervals resample whole cases (rule S005)")
        metric_ids = ["rel_l2@1", "rmse@1", "vrmse@1"] + (["valid_time@1", "rel_l2_joint@1"] if frames else [])
        if args.band:
            metric_ids.append("spectrum_log_error@2")
            notes.append(f"spectra up to shell {args.band}, with periodic axes as declared by --band")
        variable = pairs[0][0] if len(pairs) == 1 else ALL
        if args.primary_lead is None:
            lead = leads[-1]
        elif args.primary_lead == "all":
            lead = ALL_LEADS
        else:
            lead = int(args.primary_lead)
        primary = {"metric": "rel_l2@1", "variable": variable, "lead": lead}
        config = {"command": "quick", "pred": str(args.pred), "ref": str(args.ref), "pairs": pairs, "dims": list(layout.dims),
                  "ref_dims": list(ref_layout.dims), "ref_time_start": args.ref_time_start, "skip": skip, "frames_per_case": per,
                  "band": args.band, "metrics": metric_ids, "primary": primary, "n_boot": args.n_boot, "seed": args.seed}
        inputs_meta = [{"role": "predictions", "path": str(args.pred), "id": quick_id(args.pred)},
                       {"role": "reference", "path": str(args.ref), "id": quick_id(args.ref)}]
        with Run("eval", {**config, "inputs": inputs_meta}, None, args.out) as run:
            scoring = score(predictors, truth.truth, case_ids, [v for v, _, _ in pairs], leads, metric_ids, args.band,
                            position_offsets=[i % per for i in positions] if per else None)
            summary = summarise(scoring, primary, args.n_boot, args.seed)
            findings = [Finding("uncarded", "info", notes[0], "write a dataset card and use ses score with a plan")]
            if len(set(case_ids)) < 20:
                findings.append(Finding("S003", "caveat", f"{len(set(case_ids))} cases: fewer than 20, so no intervals", "score more cases"))
            _finish(run, scoring, summary, findings, inputs_meta, notes, f"ses quick: {Path(args.pred).name}")
            _print_result(run, summary, findings)
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    registry = _registry(args)
    plan = _plan(registry, args.plan)
    ctx = build_context(registry, plan)
    if plan.data.get("expect"):
        raise SesError(f"{plan.ref} is a fixture that must be refused; it is not scored")
    findings = check(ctx)
    if blocked(findings):
        for f in findings:
            out(f.line())
        out("BLOCKED: nothing was scored. Fix the findings above, or override one in the plan with a written reason.")
        return 2
    ds, task = ctx.dataset, ctx.task
    if get(ds.data, "source.kind") != "file":
        raise SesError(f"{ds.ref} is not a local file; download it and describe the copy in a dataset card first")
    key, dims = get(ds.data, "source.key"), get(ds.data, "source.dims")
    if not (known(key) and isinstance(dims, list)):
        raise SesError(f"{ds.ref} must declare source.key and source.dims to be read")
    split = str(task.data.get("split")).split(":")[0].strip()
    variables = list(get(task.data, "outputs.variables"))
    history = get(task.data, "inputs.history")
    history = history if isinstance(history, int) else 1
    stride = get(task.data, "outputs.stride")
    horizon = get(task.data, "outputs.horizon")
    offsets = task.data.get("initial_offsets")
    offsets = offsets if isinstance(offsets, list) else [0]
    timed = get(ds.data, "time.type") != "steady"
    rolls = isinstance(horizon, int) and task.data.get("mode") in ("rollout", "sample-paths", "statistics")
    leads = list(range(1, horizon + 1)) if rolls else [0]
    frames = inputs = None
    if timed:
        last_in = [o + history - 1 for o in offsets]
        frames = [[t + lead * (stride if isinstance(stride, int) else 1) for lead in leads] for t in last_in]
        inputs = last_in if rolls else None
    path = resolve_location(str(get(ds.data, "source.path")))
    data_dims = [str(d) for d in dims]
    space = [d for d in data_dims if d not in ("case", "time", "channel")]
    with DataFile(path) as ref, DataFile(args.pred) as pred:
        names_r = {v: key.format(split=split, variable=v) for v in variables}
        for v, name in names_r.items():
            if name not in ref.arrays:
                raise SesError(f"{path.name} has no array {name} for variable {v}")
        missing = [v for v in variables if v not in pred.arrays]
        if missing:
            raise SesError(f"the predictions must hold one array per output variable named {variables}; missing {missing}")
        pdims = ["case"] + (["offset"] if len(offsets) > 1 else []) + (["lead"] if rolls else []) + space
        pshape = pred.arrays[variables[0]].shape
        if len(pshape) == len(pdims) + 1 and "channel" in data_dims:
            pdims = pdims[: len(pdims) - len(space)] + ["channel"] + space
        pred_layout = parse_dims(pdims, len(pshape))
        n = pshape[0]
        positions = [int(i) for i in pred.read("case_index")] if "case_index" in pred.arrays else list(range(n))
        size = ref.arrays[names_r[variables[0]]].shape[data_dims.index("case")]
        if max(positions) >= size:
            raise SesError(f"case index {max(positions)} is outside split '{split}' of {ds.ref}, which has {size} cases")
        truth = FrameSource(ref, names_r, Layout(tuple(data_dims)), positions, frames, inputs)
        predictors = {"model": BlockSource(pred, {v: v for v in variables}, pred_layout, list(range(n)))}
        band = next((get(r.data, "resolved_band.kmax_per_axis") for r in ctx.references
                     if isinstance(get(r.data, "resolved_band.kmax_per_axis"), int)), None)
        controls = ctx.protocol.get("controls")
        for c in controls if isinstance(controls, list) else []:
            if c == "persistence" and inputs is not None:
                predictors["persistence"] = truth.persistence
            elif c == "band-projection" and band:
                predictors["band-projection"] = truth.projected(band)
            else:
                findings.append(Finding("O003", "info", f"control '{c}' is not available for this task in SES {ses.__version__}"))
        metric_ids = [m for m in ctx.metrics if m in M.IMPLEMENTED]
        skipped = [m for m in ctx.metrics if m not in M.IMPLEMENTED]
        if skipped:
            findings.append(Finding("M001", "info", f"not computed in SES {ses.__version__}: {', '.join(skipped)}"))
        prim = ctx.protocol.get("primary") or {}
        lead = prim.get("lead")
        primary = {"metric": prim.get("metric"), "variable": prim.get("variable"),
                   "lead": lead if isinstance(lead, int) else leads[-1]}
        inputs_meta = [{"role": "predictions", "path": str(args.pred), "id": quick_id(args.pred)},
                       {"role": f"reference {ds.ref}", "path": str(get(ds.data, "source.path")), "id": quick_id(path)}]
        config = {"command": "score", "plan": plan.ref, "task": task.ref, "protocol": ctx.protocol, "dataset": ds.ref,
                  "model": ctx.model.ref if ctx.model else None, "split": split, "offsets": offsets, "leads": leads,
                  "metrics": metric_ids, "band": band, "n_boot": args.n_boot, "seed": args.seed}
        with Run("eval", {**config, "inputs": inputs_meta}, plan.label, args.out) as run:
            scoring = score(predictors, truth.truth, positions, variables, leads, metric_ids, band)
            summary = summarise(scoring, primary, args.n_boot, args.seed)
            notes = [f"plan {plan.ref}", f"claim: {task.data.get('claim')}"]
            _finish(run, scoring, summary, findings, inputs_meta, notes, f"ses score: {plan.ref}")
            _print_result(run, summary, findings)
    return 0


def cmd_selftest(args: argparse.Namespace) -> int:
    from ses.selftest import run_all

    failed = 0
    for c in run_all():
        failed += not c.ok
        out(f"{'ok  ' if c.ok else 'FAIL'} {c.name}: expected {fmt(c.expected, 6)}, got {fmt(c.got, 6)}")
    out(f"{'all checks passed' if not failed else f'{failed} checks failed'}")
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="ses", description="SciML Studio: test models of physical systems.")
    ap.add_argument("--version", action="version", version=f"ses {ses.__version__}")
    ap.add_argument("-v", "--verbose", action="store_true", help="log progress")
    sub = ap.add_subparsers(dest="command", required=True)

    q = sub.add_parser("quick", help="score a predictions file against a reference file, no cards needed")
    q.add_argument("pred", help="predictions: .npz, .npy, .h5")
    q.add_argument("ref", help="reference: .npz, .npy, .h5")
    q.add_argument("--var", action="append", metavar="[NAME:]PRED=REF",
                   help="pair arrays when names differ, optionally naming the variable; repeat per variable")
    q.add_argument("--dims", help="axes of the predictions, for example case,time,y,x")
    q.add_argument("--ref-dims", help="axes of the reference, if they differ from the predictions'")
    q.add_argument("--ref-time-start", type=int, default=0, metavar="K",
                   help="reference frame of the first predicted frame; K >= 1 also adds a persistence control")
    q.add_argument("--skip", type=int, default=0, metavar="K",
                   help="the first K frames of both files are inputs: score from frame K on, with a persistence control")
    q.add_argument("--frames-per-case", type=int, default=0, metavar="N",
                   help="N consecutive entries of the case axis belong to one case, such as frames of one trajectory")
    q.add_argument("--band", type=int, help="periodic axes: add spectrum_log_error@2 over shells 1..BAND")
    q.add_argument("--primary-lead", help="lead of the primary endpoint, or 'all' for the mean over leads (default: the last)")
    for p in (q,):
        p.add_argument("--out", help="folder for the run directory (default $SES_HOME/runs or ./runs)")
        p.add_argument("--n-boot", type=int, default=10000)
        p.add_argument("--seed", type=int, default=0)
    q.set_defaults(fn=cmd_quick)

    s = sub.add_parser("score", help="score stored predictions for a plan of cards")
    s.add_argument("pred", help="predictions: one array per output variable, dims case[, offset][, lead], space")
    s.add_argument("--plan", required=True, help="plan id@version or plan file")
    s.add_argument("--registry", help="card folder (default $SES_REGISTRY or ./cards)")
    s.add_argument("--out", help="folder for the run directory (default $SES_HOME/runs or ./runs)")
    s.add_argument("--n-boot", type=int, default=10000)
    s.add_argument("--seed", type=int, default=0)
    s.set_defaults(fn=cmd_score)

    c = sub.add_parser("check", help="run the rules on a plan, no compute")
    c.add_argument("plan", help="plan id@version or plan file")
    c.add_argument("--registry")
    c.set_defaults(fn=cmd_check)

    e = sub.add_parser("explain", help="where a resolved protocol value came from")
    e.add_argument("protocol", help="protocol id@version")
    e.add_argument("key", help="dotted key, for example statistics.unit")
    e.add_argument("--registry")
    e.set_defaults(fn=cmd_explain)

    k = sub.add_parser("cards", help="validate every card against the card language")
    k.add_argument("--registry")
    k.set_defaults(fn=cmd_cards)

    t = sub.add_parser("selftest", help="known-answer tests of the metrics and statistics")
    t.set_defaults(fn=cmd_selftest)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    try:
        return args.fn(args)
    except SesError as exc:
        sys.stderr.write(f"error: {exc}\n")
        return 1
