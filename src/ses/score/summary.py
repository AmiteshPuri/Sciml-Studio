"""Summaries over cases: per metric, variable and lead; the primary endpoint; comparisons with controls.

Order of reduction is fixed: space (in the metric), then variable, then lead, then case. A summary never
drops a diverged case: its error is infinite, the mean is then undefined, and the median with its
interval is reported instead.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ses.score.scorer import WHOLE_ROLLOUT, Scoring
from ses.score.table import ScoreTable
from ses.stats.bootstrap import (Interval, mean_interval, ratio_skill_interval, smallest_detectable_difference,
                                 statistic_interval)

ALL = "all"


@dataclass
class Row:
    """One cell of a summary: a metric, a variable and a lead, over cases."""

    predictor: str
    metric: str
    variable: str
    lead: int
    mean: Interval
    median: float
    p95: float
    worst: float
    worst_case: int
    n_diverged: int
    n_undefined: int
    median_interval: Interval | None = None


@dataclass
class Comparison:
    """The primary endpoint of the model against one control, paired by case."""

    control: str
    difference: Interval
    skill: Interval
    smallest_detectable: float


@dataclass
class ValidTime:
    predictor: str
    variable: str
    median: float
    q25: float
    q75: float
    censored: float
    n: int
    horizon: int


@dataclass
class Summary:
    rows: list[Row]
    primary: Row | None
    comparisons: list[Comparison]
    valid_times: list[ValidTime]
    fail_rates: dict[str, float]
    primary_spec: dict = field(default_factory=dict)


ALL_LEADS = WHOLE_ROLLOUT


def lead_text(lead: int) -> str:
    return "over all leads" if lead == ALL_LEADS else f"at lead {lead}"


def values_for(table: ScoreTable, metric: str, variable: str, lead: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(case, offset, value) for one cell of a summary.

    Variable ``all`` averages the variables of each (case, offset); lead -1 averages the leads of each
    (case, offset). With equal counts per lead this is the reduction order of docs/05: space, variable,
    lead, then case. For a per-rollout metric such as valid_time@1, lead -1 selects its single value.
    """
    s = table.select(metric, None if variable == ALL else variable, None if lead == ALL_LEADS else lead)
    if len(s["value"]) == 0 or (variable != ALL and lead != ALL_LEADS):
        return s["case"], s["offset"], s["value"]
    keys = np.stack([s["case"], s["offset"]], axis=1)
    uniq, inv = np.unique(keys, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    sums = np.bincount(inv, weights=s["value"])
    counts = np.bincount(inv)
    return uniq[:, 0], uniq[:, 1], sums / counts


def _row(predictor: str, metric: str, variable: str, lead: int, cases: np.ndarray, vals: np.ndarray,
         n_boot: int, seed: int) -> Row:
    undefined = np.isnan(vals)
    cases, vals = cases[~undefined], vals[~undefined]
    diverged = int(np.isinf(vals).sum())
    if len(vals) == 0:
        empty = Interval(np.nan, np.nan, np.nan, 0.95, 0, 0, np.nan, "no defined values")
        return Row(predictor, metric, variable, lead, empty, np.nan, np.nan, np.nan, -1, 0, int(undefined.sum()))
    mean = mean_interval(vals, cases, n_boot=n_boot, seed=seed)
    median_iv = statistic_interval(vals, np.median, cases, n_boot=min(n_boot, 2000), seed=seed) if diverged else None
    worst_i = int(np.argmax(vals))
    return Row(predictor, metric, variable, lead, mean, float(np.median(vals)),
               float(np.quantile(vals, 0.95, method="inverted_cdf")), float(vals[worst_i]), int(cases[worst_i]),
               diverged, int(undefined.sum()), median_iv)


def summarise(scoring: Scoring, primary: dict, n_boot: int = 10000, seed: int = 0) -> Summary:
    """Summarise every predictor, then compare the model with each control at the primary endpoint.

    Args:
        scoring: Output of ``score``.
        primary: ``{"metric", "variable", "lead"}``; variable may be ``all``.
        n_boot: Bootstrap resamples.
        seed: Seed of the resampling.
    """
    rows: list[Row] = []
    valid: list[ValidTime] = []
    for name, table in scoring.tables.items():
        for metric in table.metrics():
            if metric == "valid_time@1":
                for var in table.variables(metric):
                    s = table.select(metric, var, WHOLE_ROLLOUT)
                    v = s["value"]
                    valid.append(ValidTime(name, var, float(np.median(v)), float(np.quantile(v, 0.25)),
                                           float(np.quantile(v, 0.75)), float(s["censored"].mean()), len(v),
                                           max(scoring.leads)))
                continue
            variables = table.variables(metric)
            if len(variables) > 1:
                variables = variables + [ALL]
            leads = table.leads(metric)
            if sum(lead >= 0 for lead in leads) > 1:
                leads = leads + [ALL_LEADS]
            for var in variables:
                for lead in leads:
                    cases, _, vals = values_for(table, metric, var, lead)
                    rows.append(_row(name, metric, var, lead, cases, vals, n_boot, seed))
    fails = {name: (scoring.diverged[name] / scoring.blocks if scoring.blocks else 0.0) for name in scoring.tables}
    prim = None
    comparisons: list[Comparison] = []
    model = next(iter(scoring.tables))
    for r in rows:
        if (r.predictor, r.metric, r.variable, r.lead) == (model, primary.get("metric"), primary.get("variable"), primary.get("lead")):
            prim = r
    if prim is not None:
        mc, mo, mv = values_for(scoring.tables[model], prim.metric, prim.variable, prim.lead)
        for name, table in scoring.tables.items():
            if name == model:
                continue
            cc, co, cv = values_for(table, prim.metric, prim.variable, prim.lead)
            if not (np.array_equal(mc, cc) and np.array_equal(mo, co)):
                continue
            ok = ~(np.isnan(mv) | np.isnan(cv))
            diff = mean_interval(mv[ok] - cv[ok], mc[ok], n_boot=n_boot, seed=seed)
            skill = ratio_skill_interval(mv[ok], cv[ok], mc[ok], n_boot=n_boot, seed=seed)
            comparisons.append(Comparison(name, diff, skill, smallest_detectable_difference(diff)))
    return Summary(rows, prim, comparisons, valid, fails, dict(primary))
