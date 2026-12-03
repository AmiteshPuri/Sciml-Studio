"""Score predictions against a reference, one case at a time.

Every predictor (the model and each control) yields blocks shaped ``(offset, lead, *space)`` for one case
and one variable; the reference yields the matching truth. Nothing is averaged here: rows go to one
ScoreTable per predictor. A block that turns non-finite is diverged from that lead on: its errors there
are infinite and it stays in every denominator (rule S007).
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from ses.core.errors import SesError
from ses.data.layout import Layout
from ses.data.readers import DataFile
from ses.score import metrics as M
from ses.score.controls import band_projection
from ses.score.table import ScoreTable

log = logging.getLogger(__name__)

Block = Callable[[int, str], np.ndarray]
WHOLE_ROLLOUT = -1  # lead value of per-block metrics such as valid_time@1


def _squeeze_channels(arr: np.ndarray, dims: list[str]) -> tuple[np.ndarray, list[str]]:
    for i in reversed(range(len(dims))):
        if dims[i] == "channel":
            if arr.shape[i] != 1:
                raise SesError(f"a channel axis of size {arr.shape[i]}: name one array per variable instead")
            arr = arr.take(0, axis=i)
            dims = dims[:i] + dims[i + 1:]
    return arr, dims


class BlockSource:
    """Stored predictions: arrays with dims case, optional offset, optional lead or time, then space.

    Args:
        file: Open data file.
        names: Variable to array name.
        layout: Dims of every array.
        positions: Index along the case axis for each case position.
    """

    def __init__(self, file: DataFile, names: dict[str, str], layout: Layout, positions: Sequence[int],
                 time_slice: slice | None = None) -> None:
        self.file, self.names, self.layout, self.positions = file, names, layout, list(positions)
        self.time_slice = time_slice

    def __call__(self, pos: int, var: str) -> np.ndarray:
        dims = list(self.layout.dims)
        idx: list = [slice(None)] * len(dims)
        idx[dims.index("case")] = self.positions[pos]
        if self.time_slice is not None and self.layout.time_dim is not None:
            idx[dims.index(self.layout.time_dim)] = self.time_slice
        arr = self.file.read(self.names[var], tuple(idx))
        dims.remove("case")
        arr, dims = _squeeze_channels(arr, dims)
        if "offset" not in dims:
            arr, dims = arr[np.newaxis], ["offset"] + dims
        tdim = "lead" if "lead" in dims else ("time" if "time" in dims else None)
        if tdim is None:
            arr, dims = np.expand_dims(arr, 1), [dims[0], "lead"] + dims[1:]
            tdim = "lead"
        order = [dims.index("offset"), dims.index(tdim)] + [i for i, d in enumerate(dims) if d not in ("offset", tdim)]
        return np.transpose(arr, order)


class FrameSource:
    """A reference stored as arrays with dims case, optional time, then space; frames picked per lead.

    Args:
        file: Open data file.
        names: Variable to array name.
        layout: Dims of every array.
        positions: Index along the case axis for each case position.
        frames: For each offset, the time index of every lead; None when there is no time axis.
        inputs: For each offset, the time index of the last input frame; None when it is not available.
    """

    def __init__(self, file: DataFile, names: dict[str, str], layout: Layout, positions: Sequence[int],
                 frames: list[list[int]] | None = None, inputs: list[int] | None = None) -> None:
        self.file, self.names, self.layout, self.positions = file, names, layout, list(positions)
        self.frames, self.inputs = frames, inputs
        self.has_time = layout.time_dim is not None
        if self.has_time and frames is None:
            raise SesError("the reference has a time axis but no frames were chosen")

    def _case(self, pos: int, var: str, times: list[int] | None) -> np.ndarray:
        dims = list(self.layout.dims)
        idx: list = [slice(None)] * len(dims)
        idx[dims.index("case")] = self.positions[pos]
        t0 = 0
        if self.has_time and times:
            t0, t1 = min(times), max(times) + 1
            idx[dims.index(self.layout.time_dim)] = slice(t0, t1)
        arr = self.file.read(self.names[var], tuple(idx))
        dims.remove("case")
        arr, dims = _squeeze_channels(arr, dims)
        if self.has_time:
            tax = dims.index(self.layout.time_dim)
            arr = np.moveaxis(arr, tax, 0)
            n = arr.shape[0]
            if times and (max(times) - t0) >= n:
                raise SesError(f"the reference has only {t0 + n} frames; the task needs frame {max(times)}")
            arr = arr[[t - t0 for t in times]] if times else arr
        else:
            arr = arr[np.newaxis]
        return arr

    def truth(self, pos: int, var: str) -> np.ndarray:
        if not self.has_time:
            return self._case(pos, var, None)[np.newaxis]
        return np.stack([self._case(pos, var, f) for f in self.frames])

    def persistence(self, pos: int, var: str) -> np.ndarray:
        """The last input frame, repeated over every lead."""
        if not self.has_time or self.inputs is None or any(t is None or t < 0 for t in self.inputs):
            raise SesError("persistence needs the last input frame, which this setup does not have")
        blocks = []
        for t, f in zip(self.inputs, self.frames):
            frame = self._case(pos, var, [t])
            blocks.append(np.repeat(frame, len(f), axis=0))
        return np.stack(blocks)

    def projected(self, kmax: int) -> Block:
        """The reference projected onto |k_i| <= kmax: the best an in-band model can do against it."""
        n_space = len(self.layout.space)
        return lambda pos, var: band_projection(self.truth(pos, var), kmax, n_space)


@dataclass
class Scoring:
    """Rows per predictor, and what was scored."""

    tables: dict[str, ScoreTable]
    case_ids: list[int]
    variables: list[str]
    leads: list[int]
    diverged: dict[str, int]
    blocks: int


def _score_block(table: ScoreTable, case: int, offset: int, var: str, p: np.ndarray, r: np.ndarray,
                 leads: list[int], metric_ids: Sequence[str], band: int | None, weights: np.ndarray | None,
                 timed: bool) -> bool:
    n = p.shape[0]
    bad = ~np.isfinite(p.reshape(n, -1)).all(axis=1)
    first_bad = int(np.argmax(bad)) if bad.any() else None
    rl2 = M.rel_l2(p, r, weights)
    if first_bad is not None:
        rl2[first_bad:] = np.inf
    for mid in metric_ids:
        if mid == "valid_time@1":
            if timed:
                i = M.first_exceedance(rl2)
                value = leads[i] if i is not None else leads[-1]
                table.add(case, offset, [WHOLE_ROLLOUT], var, mid, [value], censored=[i is None])
            continue
        if mid == "rel_l2_joint@1":
            joint = np.inf if first_bad is not None else M.rel_l2_joint(p, r, weights)
            table.add(case, offset, [WHOLE_ROLLOUT], var, mid, [joint])
            continue
        if mid in M.FIELD:
            vals = rl2 if mid == "rel_l2@1" else M.FIELD[mid](p, r, weights)
        elif mid in M.SPECTRAL and band:
            vals = M.SPECTRAL[mid](p, r, band)
        else:
            continue
        if first_bad is not None:
            vals = np.array(vals, dtype=float)
            vals[first_bad:] = np.inf
        table.add(case, offset, leads, var, mid, vals)
    return first_bad is not None


def score(predictors: dict[str, Block], truth: Block, case_ids: Sequence[int], variables: Sequence[str],
          leads: Sequence[int], metric_ids: Sequence[str], band: int | None = None,
          weights: np.ndarray | None = None, position_offsets: Sequence[int] | None = None) -> Scoring:
    """Score every predictor on every case, offset, lead and variable.

    Args:
        predictors: Name to block reader, the model first.
        truth: Block reader of the reference.
        case_ids: Identity of each case position, kept in the table. Several positions may share a case,
            for example frames of one trajectory; give each its own ``position_offsets`` entry.
        variables: Variables to score.
        leads: Lead number of each step of a block; [0] for a steady or same-frame task.
        metric_ids: Metric ids to compute; ids that are not field, spectral or series metrics are skipped.
        band: Largest shell for spectral metrics, or None to skip them.
        weights: Quadrature weights over space, or None for a uniform grid.
        position_offsets: Offset recorded for each position, added to the block's own offsets.

    Raises:
        SesError: A prediction block does not match the reference block.
    """
    leads = list(leads)
    timed = leads != [0]
    tables = {name: ScoreTable() for name in predictors}
    diverged = dict.fromkeys(predictors, 0)
    blocks = 0
    for pos, cid in enumerate(case_ids):
        for var in variables:
            r = truth(pos, var)
            if r.shape[1] != len(leads):
                raise SesError(f"the reference block has {r.shape[1]} leads, expected {len(leads)}")
            for name, read in predictors.items():
                p = read(pos, var)
                if p.shape != r.shape:
                    raise SesError(f"{name}, case {cid}, {var}: prediction block {p.shape} does not match the "
                                   f"reference block {r.shape} (offset, lead, space)")
                base = int(position_offsets[pos]) if position_offsets is not None else 0
                for o in range(r.shape[0]):
                    if _score_block(tables[name], int(cid), base + o, var, p[o], r[o], leads, metric_ids, band, weights, timed):
                        diverged[name] += 1
            blocks += r.shape[0]
        if (pos + 1) % 50 == 0:
            log.info("scored %d of %d cases", pos + 1, len(case_ids))
    return Scoring(tables, [int(c) for c in case_ids], list(variables), leads, diverged, blocks)
