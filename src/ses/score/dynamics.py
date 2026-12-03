"""Small dynamical-systems tools for known-answer tests and predictability floors.

Plain Python floats: three-component systems step faster this way than through NumPy calls.
"""

from __future__ import annotations

import math
from collections.abc import Callable

State = tuple[float, ...]


def lorenz63(state: State, sigma: float = 10.0, rho: float = 28.0, beta: float = 8.0 / 3.0) -> State:
    """The Lorenz-63 vector field."""
    x, y, z = state
    return (sigma * (y - x), x * (rho - z) - y, x * y - beta * z)


def rk4_step(f: Callable[[State], State], x: State, dt: float) -> State:
    """One classical Runge-Kutta step."""
    k1 = f(x)
    k2 = f(tuple(a + 0.5 * dt * b for a, b in zip(x, k1)))
    k3 = f(tuple(a + 0.5 * dt * b for a, b in zip(x, k2)))
    k4 = f(tuple(a + dt * b for a, b in zip(x, k3)))
    return tuple(a + dt / 6.0 * (b + 2 * c + 2 * d + e) for a, b, c, d, e in zip(x, k1, k2, k3, k4))


def leading_lyapunov(f: Callable[[State], State], x0: State, dt: float, n_steps: int, n_transient: int = 1000,
                     d0: float = 1e-8) -> float:
    """Leading Lyapunov exponent by Benettin's method: a twin renormalised to distance d0 after every step.

    Args:
        f: Vector field.
        x0: Starting state; a transient is discarded first.
        dt: Time step.
        n_steps: Steps over which growth is averaged.
        n_transient: Steps discarded to reach the attractor.
        d0: Twin separation.

    Returns:
        The exponent, per unit time.
    """
    x = x0
    for _ in range(n_transient):
        x = rk4_step(f, x, dt)
    y = (x[0] + d0,) + tuple(x[1:])
    total = 0.0
    for _ in range(n_steps):
        x = rk4_step(f, x, dt)
        y = rk4_step(f, y, dt)
        d = math.sqrt(sum((a - b) ** 2 for a, b in zip(x, y)))
        total += math.log(d / d0)
        y = tuple(a + (b - a) * d0 / d for a, b in zip(x, y))
    return total / (n_steps * dt)
