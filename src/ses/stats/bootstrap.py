"""Bias-corrected and accelerated (BCa) bootstrap intervals over cases (docs/05, section 8).

The case is the unit. When a case contributes several values (several starts, or frames of one
trajectory), whole cases are resampled together, and the jackknife leaves out one case at a time. With
fewer than 20 cases no interval is given (rule S003).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from statistics import NormalDist

import numpy as np

_N = NormalDist()
MIN_CASES = 20


@dataclass
class Interval:
    """An estimate with its interval. ``low`` and ``high`` are nan when no interval is given."""

    estimate: float
    low: float
    high: float
    level: float
    n_cases: int
    n_values: int
    se: float
    note: str = ""


def _clusters(values: np.ndarray, clusters: np.ndarray | None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    ids = np.arange(len(values)) if clusters is None else np.asarray(clusters)
    _, inv = np.unique(ids, return_inverse=True)
    sums = np.bincount(inv, weights=values)
    counts = np.bincount(inv).astype(float)
    return inv, sums, counts


def _bca(estimate: float, boot: np.ndarray, jack: np.ndarray, level: float, n_cases: int, n_values: int) -> Interval:
    se = float(np.std(boot, ddof=1))
    if not np.isfinite(se) or se == 0.0:
        return Interval(estimate, estimate, estimate, level, n_cases, n_values, 0.0, "no variation between cases")
    b = len(boot)
    p_less = (np.sum(boot < estimate) + 0.5 * np.sum(boot == estimate)) / b
    z0 = _N.inv_cdf(min(max(p_less, 1.0 / b), 1.0 - 1.0 / b))
    d = jack.mean() - jack
    denom = 6.0 * float(np.sum(d**2)) ** 1.5
    a = float(np.sum(d**3)) / denom if denom > 0 else 0.0
    alpha = (1.0 - level) / 2.0
    probs = []
    for z in (_N.inv_cdf(alpha), _N.inv_cdf(1.0 - alpha)):
        probs.append(_N.cdf(z0 + (z0 + z) / (1.0 - a * (z0 + z))))
    low, high = np.quantile(boot, probs)
    return Interval(estimate, float(low), float(high), level, n_cases, n_values, se)


def mean_interval(values: np.ndarray, clusters: np.ndarray | None = None, level: float = 0.95,
                  n_boot: int = 10000, seed: int = 0) -> Interval:
    """BCa interval of the mean, resampling whole cases.

    Args:
        values: One value per (case, start).
        clusters: Case id of each value; None when every value is its own case.
        level: Coverage of the interval.
        n_boot: Bootstrap resamples.
        seed: Seed of the resampling.

    Returns:
        The mean of all values and its interval.
    """
    x = np.asarray(values, dtype=float)
    _, sums, counts = _clusters(x, clusters)
    g, n = len(sums), len(x)
    estimate = float(sums.sum() / counts.sum())
    if not np.isfinite(estimate):
        return Interval(estimate, np.nan, np.nan, level, g, n, np.nan, "not finite: some cases diverged; read the median")
    if g < MIN_CASES:
        return Interval(estimate, np.nan, np.nan, level, g, n, np.nan, f"{g} cases: fewer than {MIN_CASES}, so no interval (rule S003)")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, g, size=(n_boot, g))
    boot = sums[idx].sum(axis=1) / counts[idx].sum(axis=1)
    jack = (sums.sum() - sums) / (counts.sum() - counts)
    return _bca(estimate, boot, jack, level, g, n)


def statistic_interval(values: np.ndarray, stat: Callable[[np.ndarray], float], clusters: np.ndarray | None = None,
                       level: float = 0.95, n_boot: int = 2000, seed: int = 0) -> Interval:
    """BCa interval of any statistic of the pooled values, resampling whole cases (slower than the mean).

    Args:
        values: One value per (case, start); infinite values are allowed, for example diverged cases.
        stat: Statistic of a 1-D array, such as ``np.median``.
        clusters: Case id of each value.
        level: Coverage of the interval.
        n_boot: Bootstrap resamples.
        seed: Seed of the resampling.
    """
    x = np.asarray(values, dtype=float)
    inv, _, _ = _clusters(x, clusters)
    g, n = int(inv.max()) + 1 if len(x) else 0, len(x)
    members = [x[inv == k] for k in range(g)]
    estimate = float(stat(x))
    if g < MIN_CASES:
        return Interval(estimate, np.nan, np.nan, level, g, n, np.nan, f"{g} cases: fewer than {MIN_CASES}, so no interval (rule S003)")
    rng = np.random.default_rng(seed)
    boot = np.array([stat(np.concatenate([members[k] for k in rng.integers(0, g, size=g)])) for _ in range(n_boot)])
    jack = np.array([stat(np.concatenate(members[:k] + members[k + 1:])) for k in range(g)])
    finite = np.isfinite(boot)
    if not finite.all():
        return Interval(estimate, np.nan, np.nan, level, g, n, np.nan, "the statistic is infinite in some resamples")
    return _bca(estimate, boot, jack, level, g, n)


def ratio_skill_interval(model: np.ndarray, control: np.ndarray, clusters: np.ndarray | None = None,
                         level: float = 0.95, n_boot: int = 10000, seed: int = 0) -> Interval:
    """Skill 1 - mean(model) / mean(control) over paired values, with a BCa interval over cases."""
    m, c = np.asarray(model, dtype=float), np.asarray(control, dtype=float)
    _, sm, counts = _clusters(m, clusters)
    _, sc, _ = _clusters(c, clusters)
    g, n = len(sm), len(m)
    estimate = float(1.0 - sm.sum() / sc.sum())
    if not np.isfinite(estimate):
        return Interval(estimate, np.nan, np.nan, level, g, n, np.nan, "not finite: some cases diverged")
    if g < MIN_CASES:
        return Interval(estimate, np.nan, np.nan, level, g, n, np.nan, f"{g} cases: fewer than {MIN_CASES}, so no interval (rule S003)")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, g, size=(n_boot, g))
    boot = 1.0 - sm[idx].sum(axis=1) / sc[idx].sum(axis=1)
    jack = 1.0 - (sm.sum() - sm) / (sc.sum() - sc)
    return _bca(estimate, boot, jack, level, g, n)


def smallest_detectable_difference(diff: Interval) -> float:
    """2.8 standard errors of a paired difference: 80% power at 5% two-sided (rule S001)."""
    return 2.8 * diff.se if np.isfinite(diff.se) else float("nan")
