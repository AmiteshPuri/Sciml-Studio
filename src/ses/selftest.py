"""Known-answer tests of the grid and ODE packs, runnable by users as ``ses selftest``.

Each check computes something whose exact or published value is known, the way docs/04 (section 12)
asks: metrics against closed forms, spectra against Parseval, a Lorenz-63 Lyapunov exponent against its
reference value, and bootstrap intervals against their nominal coverage.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from ses.score import metrics as M
from ses.score.controls import band_projection
from ses.score.dynamics import leading_lyapunov, lorenz63
from ses.stats.bootstrap import mean_interval


@dataclass
class Check:
    name: str
    expected: float
    got: float
    tolerance: float

    @property
    def ok(self) -> bool:
        if math.isnan(self.expected):
            return math.isnan(self.got)
        return abs(self.got - self.expected) <= self.tolerance


def _field(rng: np.random.Generator, n: int = 64, slope: float = -3.0) -> np.ndarray:
    """A periodic random field with a power-law spectrum and energy in every shell."""
    k = np.sqrt(np.fft.fftfreq(n, 1.0 / n)[:, None] ** 2 + np.fft.fftfreq(n, 1.0 / n)[None, :] ** 2)
    amp = np.where(k > 0, (k + 1.0) ** (slope / 2.0), 0.0)
    coeff = amp * (rng.standard_normal((n, n)) + 1j * rng.standard_normal((n, n)))
    return np.real(np.fft.ifft2(coeff)) * n


def rel_l2_scaling() -> Check:
    r = _field(np.random.default_rng(1))[None]
    return Check("rel_l2@1 of 1.1 u against u is 0.1", 0.1, float(M.rel_l2(1.1 * r, r)[0]), 1e-12)


def rel_l2_sign() -> Check:
    r = _field(np.random.default_rng(2))[None]
    return Check("rel_l2@1 of -u against u is 2", 2.0, float(M.rel_l2(-r, r)[0]), 1e-12)


def rel_l2_zero_reference() -> Check:
    r = np.zeros((1, 8, 8))
    return Check("rel_l2@1 against a zero reference is undefined, not zero", float("nan"), float(M.rel_l2(r + 1, r)[0]), 0)


def vrmse_shift() -> Check:
    r = _field(np.random.default_rng(3))[None]
    return Check("vrmse@1 of u + 0.5 is 0.5 / std(u)", 0.5 / float(r.std()), float(M.vrmse(r + 0.5, r)[0]), 1e-12)


def advection_speed_error() -> Check:
    n, k, c, c2, dt = 128, 3, 1.0, 1.05, 0.1
    x = np.arange(n) * 2 * np.pi / n
    t = dt * np.arange(1, 41)[:, None]
    ref, pred = np.sin(k * (x - c * t)), np.sin(k * (x - c2 * t))
    exact = 2 * np.abs(np.sin(k * (c - c2) * t[:, 0] / 2))
    return Check("advection with a 5% speed error: rel_l2@1 = 2|sin(k dc t / 2)| at every lead", 0.0,
                 float(np.max(np.abs(M.rel_l2(pred, ref) - exact))), 1e-10)


def _heat(nu: float, nu2: float) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    n, kx, ky, dt = 64, 2, 3, 0.05
    x = np.arange(n) * 2 * np.pi / n
    mode = np.sin(kx * x)[:, None] * np.sin(ky * x)[None, :]
    t = dt * np.arange(1, 61)
    big_k = kx**2 + ky**2
    ref = np.exp(-nu * big_k * t)[:, None, None] * mode
    pred = np.exp(-nu2 * big_k * t)[:, None, None] * mode
    return ref, pred, t, big_k


def heat_viscosity_error() -> Check:
    nu, nu2 = 0.01, 0.02
    ref, pred, t, big_k = _heat(nu, nu2)
    exact = np.abs(np.exp(-(nu2 - nu) * big_k * t) - 1)
    return Check("heat equation with twice the viscosity: rel_l2@1 = |exp(-dnu K t) - 1|", 0.0,
                 float(np.max(np.abs(M.rel_l2(pred, ref) - exact))), 1e-10)


def heat_valid_time() -> Check:
    nu, nu2, dt = 0.01, 0.02, 0.05
    ref, pred, t, big_k = _heat(nu, nu2)
    t_star = -math.log(1 - M.VALID_TIME_THRESHOLD) / ((nu2 - nu) * big_k)
    expected = math.floor(t_star / dt) + 1
    got = M.first_exceedance(M.rel_l2(pred, ref))
    return Check("valid_time@1 lands on the first lead after -ln(0.7) / (dnu K)", float(expected),
                 float(got + 1 if got is not None else -1), 0)


def spectrum_scaling() -> Check:
    r = _field(np.random.default_rng(4))[None]
    return Check("spectrum_log_error@2 of 1.5 u is |2 log10 1.5| in every shell", abs(2 * math.log10(1.5)),
                 float(M.spectrum_log_error(1.5 * r, r, 21)[0]), 1e-10)


def spectrum_parseval() -> Check:
    f = _field(np.random.default_rng(5))[None]
    shells = M.shell_spectrum(f, 46)[0].sum()
    mean_sq = float((f**2).mean())
    return Check("shells 1 to 46 hold all the energy of a zero-mean field (Parseval)", 0.0,
                 abs(shells - mean_sq) / mean_sq, 1e-12)


def projection_idempotent() -> Check:
    f = _field(np.random.default_rng(6))[None]
    p = band_projection(f, 21, 2)
    return Check("band projection is idempotent", 0.0, float(np.max(np.abs(band_projection(p, 21, 2) - p))), 1e-12)


def oscillator_frequency_error() -> Check:
    w, w2, dt = 1.0, 1.02, 0.1
    t = dt * np.arange(1, 101)
    ref = np.stack([np.cos(w * t), -np.sin(w * t)], axis=1)
    pred = np.stack([np.cos(w2 * t), -np.sin(w2 * t)], axis=1)
    exact = 2 * np.abs(np.sin((w2 - w) * t / 2))
    return Check("harmonic oscillator with a 2% frequency error: rel_l2@1 over the state = 2|sin(dw t / 2)|", 0.0,
                 float(np.max(np.abs(M.rel_l2(pred, ref) - exact))), 1e-10)


def lorenz_lyapunov() -> Check:
    lam = leading_lyapunov(lorenz63, (1.0, 1.0, 1.0), 0.01, 50_000)
    return Check("Lorenz-63 leading Lyapunov exponent, reference 0.906 (dysts)", 0.906, lam, 0.03)


def bca_coverage() -> Check:
    rng = np.random.default_rng(7)
    reps, hits = 200, 0
    for i in range(reps):
        x = rng.normal(1.0, 2.0, size=40)
        iv = mean_interval(x, n_boot=2000, seed=i)
        hits += iv.low <= 1.0 <= iv.high
    return Check("95% BCa intervals of a mean cover the truth 95% of the time (200 samples of 40)", 0.95, hits / reps, 0.04)


def clustered_width() -> Check:
    rng = np.random.default_rng(8)
    case_effect = rng.normal(0, 1, 60)
    values = np.repeat(case_effect, 10) + rng.normal(0, 0.01, 600)
    clusters = np.repeat(np.arange(60), 10)
    honest = mean_interval(values, clusters, n_boot=4000)
    naive = mean_interval(values, None, n_boot=4000)
    ratio = (honest.high - honest.low) / (naive.high - naive.low)
    return Check("treating 10 frames per case as independent shrinks the interval by about sqrt(10)", math.sqrt(10), ratio, 0.5)


def paired_identical() -> Check:
    x = np.random.default_rng(9).normal(size=30)
    iv = mean_interval(x - x)
    return Check("identical predictions differ by exactly 0, with a zero-width interval", 0.0, abs(iv.estimate) + abs(iv.high - iv.low), 0)


CHECKS: list[Callable[[], Check]] = [rel_l2_scaling, rel_l2_sign, rel_l2_zero_reference, vrmse_shift, advection_speed_error,
                                     heat_viscosity_error, heat_valid_time, spectrum_scaling, spectrum_parseval,
                                     projection_idempotent, oscillator_frequency_error, lorenz_lyapunov, bca_coverage,
                                     clustered_width, paired_identical]


def run_all() -> list[Check]:
    return [check() for check in CHECKS]
