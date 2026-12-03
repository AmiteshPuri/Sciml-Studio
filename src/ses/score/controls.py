"""Model-free controls built from the reference itself (rule O003; docs/05, section 6)."""

from __future__ import annotations

import numpy as np

CONTROLS = ("persistence", "band-projection")


def band_projection(field: np.ndarray, kmax: int, n_space: int) -> np.ndarray:
    """Keep only Fourier modes with |k_i| <= kmax on every spatial axis.

    This is the square band a 2/3-dealiased pseudo-spectral solver evolves. Projecting a stored field onto
    it gives the best any in-band model can do against that field (evidence A1).

    Args:
        field: Array whose last ``n_space`` axes are periodic spatial axes.
        kmax: Largest integer wavenumber kept per axis.
        n_space: Number of trailing spatial axes.

    Returns:
        The projected field, same shape.
    """
    axes = tuple(range(field.ndim - n_space, field.ndim))
    sizes = [field.shape[a] for a in axes]
    coeff = np.fft.rfftn(field, axes=axes)
    mask = np.ones(coeff.shape[-n_space:], dtype=bool)
    for i, n in enumerate(sizes):
        k = np.fft.rfftfreq(n, d=1.0 / n) if i == n_space - 1 else np.fft.fftfreq(n, d=1.0 / n)
        shape = [1] * n_space
        shape[i] = k.size
        mask &= (np.abs(k) <= kmax).reshape(shape)
    return np.fft.irfftn(coeff * mask, s=sizes, axes=axes)
