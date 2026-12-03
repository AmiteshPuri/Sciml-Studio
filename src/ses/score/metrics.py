"""Metrics with ids (docs/05, section 4; ses/spec/metrics.yaml).

Field metrics take a prediction and a reference shaped ``(lead, *space)`` and return one value per lead.
They reduce over space first; variables, leads and cases are reduced later, in that order. Two results
share a column only if their metric ids match.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

VALID_TIME_THRESHOLD = 0.3


def _space(a: np.ndarray) -> tuple[int, ...]:
    return tuple(range(1, a.ndim))


def _wmean(x: np.ndarray, weights: np.ndarray | None) -> np.ndarray:
    axes = _space(x)
    if weights is None:
        return x.mean(axis=axes)
    return (x * weights).sum(axis=axes) / weights.sum()


def _per_lead(v: np.ndarray, like: np.ndarray) -> np.ndarray:
    return v.reshape((-1,) + (1,) * (like.ndim - 1))


def rel_l2(pred: np.ndarray, ref: np.ndarray, weights: np.ndarray | None = None) -> np.ndarray:
    """rel_l2@1: sqrt(sum_x w e^2) / sqrt(sum_x w u^2) per lead, with no epsilon.

    Args:
        pred: Prediction, shape (lead, *space).
        ref: Reference, same shape.
        weights: Quadrature weights over space, or None for equal weights.

    Returns:
        One value per lead; nan (undefined, never zero) where the reference norm is zero.
    """
    w = 1.0 if weights is None else weights
    axes = _space(ref)
    e = pred - ref
    num = np.sqrt((w * e * e).sum(axis=axes))
    den = np.sqrt((w * ref * ref).sum(axis=axes))
    with np.errstate(divide="ignore", invalid="ignore"):
        out = num / den
    return np.where(den > 0, out, np.nan)


def rel_l2_joint(pred: np.ndarray, ref: np.ndarray, weights: np.ndarray | None = None) -> float:
    """rel_l2_joint@1: one relative L2 over every lead and point of a block, a per-case scalar.

    This is the "Frobenius" or "global" nRMSE of the PDEBench re-evaluation, without its 1e-20.

    Args:
        pred: Prediction, shape (lead, *space).
        ref: Reference, same shape.
        weights: Quadrature weights over space, or None for equal weights.
    """
    w = 1.0 if weights is None else weights
    num = float(np.sqrt((w * (pred - ref) ** 2).sum()))
    den = float(np.sqrt((w * ref * ref).sum()))
    return num / den if den > 0 else float("nan")


def rmse(pred: np.ndarray, ref: np.ndarray, weights: np.ndarray | None = None) -> np.ndarray:
    """rmse@1: sqrt(mean_x w e^2) per lead."""
    return np.sqrt(_wmean((pred - ref) ** 2, weights))


def vrmse(pred: np.ndarray, ref: np.ndarray, weights: np.ndarray | None = None) -> np.ndarray:
    """vrmse@1: sqrt(mean_x w e^2) / std_x(u) per lead; nan where the reference is constant."""
    mu = _per_lead(_wmean(ref, weights), ref)
    sd = np.sqrt(_wmean((ref - mu) ** 2, weights))
    with np.errstate(divide="ignore", invalid="ignore"):
        out = rmse(pred, ref, weights) / sd
    return np.where(sd > 0, out, np.nan)


def shell_spectrum(field: np.ndarray, band: int) -> np.ndarray:
    """Energy per unit wavenumber in shells of rounded |k|, shells 1 to ``band``, per lead.

    Wavenumbers are integers per axis (the domain counts as one period). Energies are normalised so that
    the shells, k = 0 included, sum to the mean square of the field (Parseval).

    Args:
        field: Shape (lead, *space), periodic in every spatial axis.
        band: Largest shell kept.

    Returns:
        Shape (lead, band).
    """
    space = field.shape[1:]
    coeff = np.fft.fftn(field, axes=_space(field))
    energy = (np.abs(coeff) ** 2).reshape(field.shape[0], -1) / float(np.prod(space)) ** 2
    grids = np.meshgrid(*[np.fft.fftfreq(n, d=1.0 / n) for n in space], indexing="ij")
    shell = np.rint(np.sqrt(sum(g**2 for g in grids))).astype(int).ravel()
    out = np.zeros((field.shape[0], band))
    for k in range(1, band + 1):
        out[:, k - 1] = energy[:, shell == k].sum(axis=1)
    return out


def spectrum_log_error(pred: np.ndarray, ref: np.ndarray, band: int) -> np.ndarray:
    """spectrum_log_error@2: rms over shells 1..band of log10 E_pred(k) - log10 E_ref(k), per lead.

    Shells where the reference has no energy are left out; a shell where the prediction has none and the
    reference has some gives an infinite error. k = 0 is never included (rule R004).
    """
    ep, er = shell_spectrum(pred, band), shell_spectrum(ref, band)
    valid = er > 0
    with np.errstate(divide="ignore", invalid="ignore"):
        d = np.where(valid, np.log10(ep) - np.log10(er), 0.0)
        count = valid.sum(axis=1)
        out = np.sqrt((d**2).sum(axis=1) / count)
    return np.where(count > 0, out, np.nan)


def first_exceedance(series: np.ndarray, threshold: float = VALID_TIME_THRESHOLD) -> int | None:
    """Index of the first value above the threshold, or None if there is none. nan counts as above."""
    above = ~(series <= threshold)
    return int(np.argmax(above)) if above.any() else None


FIELD: dict[str, Callable[..., np.ndarray]] = {"rel_l2@1": rel_l2, "rmse@1": rmse, "vrmse@1": vrmse}
SPECTRAL = {"spectrum_log_error@2": spectrum_log_error}
SERIES = ("valid_time@1", "rel_l2_joint@1")
SUMMARY = ("worst_case@1", "fail_rate@1")
IMPLEMENTED = tuple(FIELD) + tuple(SPECTRAL) + SERIES + SUMMARY
