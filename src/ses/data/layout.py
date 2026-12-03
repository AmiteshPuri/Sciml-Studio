"""What each axis of an array means, inferred when the shape leaves no doubt and asked otherwise.

Dimension names: ``case`` (the independent unit), ``offset`` (several starts per case), ``lead`` or
``time``, ``channel`` (size one, dropped), ``component`` (the state vector of an ODE or SDE), and spatial
axes, which are any other names (``y``, ``x``, or ``a``, ``b`` when their orientation is unknown).
"""

from __future__ import annotations

from dataclasses import dataclass

from ses.core.errors import SesError

NON_SPATIAL = ("case", "offset", "lead", "time", "channel", "component", "sample")


@dataclass(frozen=True)
class Layout:
    """The dimension names of an array."""

    dims: tuple[str, ...]

    def axis(self, name: str) -> int | None:
        return self.dims.index(name) if name in self.dims else None

    @property
    def time_dim(self) -> str | None:
        return "lead" if "lead" in self.dims else ("time" if "time" in self.dims else None)

    @property
    def space(self) -> tuple[str, ...]:
        """The axes a field-level metric reduces over: spatial axes, or the state components."""
        return tuple(d for d in self.dims if d not in NON_SPATIAL or d == "component")

    @property
    def support(self) -> str:
        return "vector" if "component" in self.dims else "grid"


def parse_dims(text: str | list[str], ndim: int) -> Layout:
    """Read ``case,time,y,x`` (or a list) and check it against the number of axes.

    Raises:
        SesError: Wrong count, repeated names, or no case axis.
    """
    dims = tuple(d.strip() for d in (text.split(",") if isinstance(text, str) else text))
    if len(dims) != ndim:
        raise SesError(f"--dims names {len(dims)} axes ({', '.join(dims)}) but the array has {ndim}")
    if len(set(dims)) != len(dims):
        raise SesError(f"--dims repeats a name: {', '.join(dims)}")
    if "case" not in dims:
        raise SesError("--dims must name one axis 'case': the independent unit, such as a trajectory")
    return Layout(dims)


def infer(shape: tuple[int, ...]) -> tuple[Layout | None, str]:
    """Infer dimension names from a shape when only one reading is plausible.

    Args:
        shape: The array shape.

    Returns:
        A layout and a note saying what was assumed, or None and the question to ask.
    """
    example = {3: "case,time,x  or  case,y,x  or  case,time,component", 4: "case,time,y,x  or  case,channel,y,x"}
    ask = (f"Which axis is which? The arrays have shape {tuple(shape)}. Pass --dims, for example "
           f"--dims {example.get(len(shape), 'case,time,y,x')}")
    if len(shape) == 4:
        if shape[1] == 1:
            return Layout(("case", "channel", "y", "x")), "axis 1 has size 1: read as a channel"
        if shape[1] > 4:
            return Layout(("case", "time", "y", "x")), "read as case, time, y, x (pass --dims to change)"
    if len(shape) == 5 and shape[2] == 1 and shape[1] > 4:
        return Layout(("case", "time", "channel", "y", "x")), "read as case, time, channel of size 1, y, x"
    return None, ask
