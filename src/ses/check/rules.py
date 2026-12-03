"""The rules of S1. Each has two fixtures in tests/test_rules.py: one that must fire, one that must not.

Messages say the cause and the fastest fix (docs/09, section 10).
"""

from __future__ import annotations

from collections.abc import Iterator

from ses.check.engine import Context, Finding, metric_needs, rule
from ses.core.cards import get, known

LEVELS = ["C0", "C1", "C2", "C3", "C4", "exact"]


@rule("R001")
def coordinates(ctx: Context) -> Iterator[Finding]:
    """Coordinates and registration declared; a block when a metric needs them."""
    ds = ctx.dataset
    if ds is None or get(ds.data, "support.type") != "grid":
        return
    missing = [n for n in ("registration", "extent") if not known(get(ds.data, f"support.grid.{n}"))]
    needs_coords = any((metric_needs(m) or {}).get("band") or (metric_needs(m) or {}).get("periodic") for m in ctx.metrics)
    if missing:
        yield Finding("R001", "block" if needs_coords else "caveat",
                      f"{ds.ref} does not declare the grid {' and '.join(missing)}",
                      "declare them in the dataset card; half a cell of misregistration alone costs 1.3% (evidence A5)")
    elif not known(get(ds.data, "support.grid.axes")):
        yield Finding("R001", "caveat", f"{ds.ref} does not say which array axis is which",
                      "declare support.grid.axes; until then, quantities derived along one axis are not computed")


@rule("R004")
def spectral_band(ctx: Context) -> Iterator[Finding]:
    """Spectral metrics only within the declared resolved band, on periodic axes (with P005)."""
    ds = ctx.dataset
    if ds is None:
        return
    for m in ctx.metrics:
        needs = metric_needs(m) or {}
        if needs.get("band") and not any(isinstance(get(r.data, "resolved_band.kmax_per_axis"), int) for r in ctx.references):
            yield Finding("R004", "block", f"{m} needs the resolved band, and no reference card of {ds.ref} declares it",
                          "audit the reference to fill resolved_band.kmax_per_axis, or drop the metric")
        periodic = get(ds.data, "support.grid.periodic")
        if needs.get("periodic") and not (isinstance(periodic, list) and periodic):
            yield Finding("P005", "block", f"{m} uses a Fourier spectrum, and {ds.ref} is not periodic",
                          "drop the metric; windowed spectra are not available yet")


@rule("R006")
def split_by_case(ctx: Context) -> Iterator[Finding]:
    """The scored split is a split of the dataset, made of whole cases."""
    task, ds = ctx.task, ctx.dataset
    if task is None or ds is None:
        return
    split = task.data.get("split")
    splits = get(ds.data, "cases.splits")
    if isinstance(split, dict):
        unit = split.get("unit", "unknown")
        if unit != "case":
            yield Finding("R006", "block", f"{task.ref} scores a split made of {unit}s, not of whole cases",
                          "score a split of the dataset card; frames or pixels of one case are never independent (evidence A7)")
        return
    if isinstance(split, str) and isinstance(splits, dict):
        name = split.split(":")[0].strip()
        if name not in splits:
            yield Finding("R006", "block", f"{task.ref} scores split '{name}', which {ds.ref} does not have "
                                           f"(it has {', '.join(map(str, splits))})",
                          "use a split of the dataset; a split made in code cannot be checked")
    elif not known(splits):
        yield Finding("R006", "caveat", f"{ds.ref} does not say how its splits were made",
                      "fill cases.splits and cases.split_rule in the dataset card")


@rule("S005")
def case_is_the_unit(ctx: Context) -> Iterator[Finding]:
    """Frames, pixels, windows or samples are never counted as independent."""
    unit = get(ctx.protocol, "statistics.unit")
    if known(unit) and unit != "case":
        yield Finding("S005", "block", f"statistics.unit is '{unit}': frames, pixels, windows and samples are never independent",
                      "set statistics.unit: case; values of one case are then resampled together")


@rule("U001")
def calibration_by_case(ctx: Context) -> Iterator[Finding]:
    """Calibration uses whole cases, disjoint from the cases scored."""
    uq = ctx.protocol.get("uq")
    cal = uq.get("calibrate_on") if isinstance(uq, dict) else None
    if cal is None or cal == "none":
        return
    unit, split = (cal.get("unit", "case"), cal.get("split")) if isinstance(cal, dict) else ("case", cal)
    test = ctx.task.data.get("split") if ctx.task else None
    if unit != "case":
        yield Finding("U001", "block", f"calibration uses {unit}s, so calibration and scoring share cases",
                      "calibrate on a split of whole cases that is disjoint from the scored split")
    elif split == test:
        yield Finding("U001", "block", f"calibration and scoring use the same split '{split}'",
                      "calibrate on another split of whole cases")


@rule("S010")
def one_primary_endpoint(ctx: Context) -> Iterator[Finding]:
    prim = ctx.protocol.get("primary")
    metric = prim.get("metric") if isinstance(prim, dict) else None
    if not isinstance(metric, str):
        yield Finding("S010", "block", "the protocol names no primary endpoint",
                      "set primary: {metric, variable, lead, region} before the test split is scored")
    elif metric not in ctx.metrics:
        yield Finding("S010", "block", f"the primary metric {metric} is not among the protocol's metrics",
                      "add it to metrics or change primary.metric")


@rule("M001")
def metric_applicability(ctx: Context) -> Iterator[Finding]:
    """Every metric's needs are met by the task, the data and the model."""
    truth = ctx.task.data.get("truth_used") if ctx.task else None
    ds = ctx.dataset
    support = get(ds.data, "support.type") if ds else None
    steady = get(ds.data, "time.type") == "steady" if ds else False
    rep = get(ctx.model.data, "output_representation") if ctx.model else None
    for m in ctx.metrics:
        needs = metric_needs(m)
        if needs is None:
            yield Finding("M001", "block", f"{m} is not a known metric id", "use an id listed in ses/spec/metrics.yaml")
            continue
        if "truth" in needs and truth not in needs["truth"]:
            yield Finding("M001", "block", f"{m} needs a {' or '.join(needs['truth'])} truth, and the task uses {truth}",
                          "use a distributional metric such as crps@1 or energy_score@1" if truth == "ensemble" else "change the metric or the task")
        if "support" in needs and support not in needs["support"]:
            yield Finding("M001", "block", f"{m} is defined on {', '.join(needs['support'])}, and the data are on a {support}",
                          "drop the metric")
        if needs.get("time") and steady:
            yield Finding("M001", "block", f"{m} needs a time axis, and the data are steady", "drop the metric")
        if ctx.model is not None and "output" in needs and rep not in needs["output"]:
            yield Finding("M001", "block", f"{m} needs {', '.join(needs['output'])} outputs, and the model gives {rep}",
                          "drop the metric or use a model that samples")


@rule("T001")
def time_step(ctx: Context) -> Iterator[Finding]:
    """Model time step equals task stride times data step."""
    if ctx.model is None or ctx.dataset is None or ctx.task is None:
        return
    dt = get(ctx.model.data, "signature.dt")
    step = get(ctx.dataset.data, "time.step")
    stride = get(ctx.task.data, "outputs.stride")
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (dt, step, stride)) and stride > 0:
        if abs(dt - stride * step) > 1e-9 * max(abs(dt), 1e-30):
            yield Finding("T001", "block", f"the model steps {dt}, and the task asks for stride {stride} x data step {step}",
                          "fix signature.dt in the model card or the task's stride")


@rule("T003")
def resolution(ctx: Context) -> Iterator[Finding]:
    if ctx.model is None or ctx.dataset is None:
        return
    res = get(ctx.model.data, "signature.resolution")
    shape = get(ctx.dataset.data, "support.grid.shape")
    if isinstance(res, int) and isinstance(shape, dict) and any(isinstance(v, int) and v != res for v in shape.values()):
        yield Finding("T003", "caveat", f"the model was trained at {res} and the data are {shape}: a resolution shift",
                      "label results as resolution shift, or resample as a recorded step with its own floor")


@rule("T004")
def capabilities(ctx: Context) -> Iterator[Finding]:
    """What the task and protocol ask for is declared by the model."""
    if ctx.model is None or ctx.task is None:
        return
    outs = get(ctx.model.data, "signature.outputs")
    wanted = get(ctx.task.data, "outputs.variables")
    if isinstance(outs, dict) and isinstance(wanted, list):
        lacking = [v for v in wanted if v not in outs]
        if lacking:
            yield Finding("T004", "block", f"the task asks for {', '.join(lacking)}, which the model does not output",
                          "drop those outputs from the task, or use a model that predicts them")
    caps = get(ctx.model.data, "capabilities")
    caps = caps if isinstance(caps, list) else []
    uq = ctx.protocol.get("uq")
    if isinstance(uq, dict) and uq.get("representation") == "samples" and "sample" not in caps:
        yield Finding("T004", "block", "the protocol asks for samples, and the model cannot sample", "use uq: none or a sampling model")
    for m in ctx.metrics:
        lacking = [c for c in (metric_needs(m) or {}).get("capability", []) if c not in caps]
        if lacking:
            yield Finding("T004", "block", f"{m} needs the model capability {', '.join(lacking)}", "drop the metric or declare the capability")


@rule("R008")
def reference_credibility(ctx: Context) -> Iterator[Finding]:
    claim = ctx.task.data.get("claim") if ctx.task else None
    if claim not in ("emulates-solver", "solves-equation"):
        return
    for ref in ctx.references:
        level = get(ref.data, "credibility.level")
        if level in LEVELS and LEVELS.index(level) < 2:
            yield Finding("R008", "caveat", f"reference {ref.ref} is at {level}: every accuracy number carries this caveat",
                          "audit the reference to reach C2 (S2)")


@rule("DEFECT")
def reference_defects(ctx: Context) -> Iterator[Finding]:
    """Defects recorded on the reference card, with their own severity."""
    for ref in ctx.references:
        defects = ref.data.get("defects")
        for d in defects if isinstance(defects, list) else []:
            sev = "block" if d.get("severity") == "block" else "caveat"
            yield Finding(f"DEFECT {d.get('id')}", sev, f"{d.get('finding')} ({ref.ref})", str(d.get("treatment", "")))


@rule("T006")
def lineage(ctx: Context) -> Iterator[Finding]:
    """In-distribution labels from training lineage (T006), or unknown labels when lineage is unknown (T005)."""
    if ctx.model is None or ctx.task is None:
        return
    trained_on = get(ctx.model.data, "training.dataset")
    data = ctx.task.data.get("dataset")
    lineage = get(ctx.dataset.data, "lineage.derived_from") if ctx.dataset else None
    if not known(trained_on):
        yield Finding("T005", "caveat", f"the training data of {ctx.model.ref} are unknown: out-of-distribution labels read unknown",
                      "fill training.dataset in the model card")
    elif trained_on == data or (isinstance(lineage, list) and trained_on in lineage):
        yield Finding("T006", "info", f"{ctx.model.ref} was trained on {trained_on}: results are in-distribution, not generalisation")
