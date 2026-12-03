"""The per-case score table: one row per (case, offset, lead, variable, metric).

Rows are kept; averages are queries over them (docs/04, section 7). Written as Parquet when pyarrow is
available, otherwise as CSV.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

COLUMNS = ("case", "offset", "lead", "variable", "metric", "value", "censored")


class ScoreTable:
    """A growing table of scores."""

    def __init__(self) -> None:
        self._parts: dict[str, list[np.ndarray]] = {c: [] for c in COLUMNS}
        self._frame: dict[str, np.ndarray] | None = None

    def add(self, case: int, offset: int, leads: list[int] | np.ndarray, variable: str, metric: str,
            values: np.ndarray, censored: np.ndarray | None = None) -> None:
        """Append one row per lead."""
        values = np.atleast_1d(np.asarray(values, dtype=np.float64))
        n = values.size
        self._parts["case"].append(np.full(n, case, dtype=np.int64))
        self._parts["offset"].append(np.full(n, offset, dtype=np.int64))
        self._parts["lead"].append(np.asarray(leads, dtype=np.int64).reshape(n))
        self._parts["variable"].append(np.full(n, variable, dtype=object))
        self._parts["metric"].append(np.full(n, metric, dtype=object))
        self._parts["value"].append(values)
        cens = np.zeros(n, dtype=bool) if censored is None else np.asarray(censored, dtype=bool).reshape(n)
        self._parts["censored"].append(cens)
        self._frame = None

    def frame(self) -> dict[str, np.ndarray]:
        """All rows, column by column."""
        if self._frame is None:
            self._frame = {c: (np.concatenate(p) if p else np.empty(0)) for c, p in self._parts.items()}
        return self._frame

    def __len__(self) -> int:
        return len(self.frame()["value"])

    def select(self, metric: str, variable: str | None = None, lead: int | None = None) -> dict[str, np.ndarray]:
        """Rows of one metric, optionally of one variable and one lead."""
        f = self.frame()
        mask = f["metric"] == metric
        if variable is not None:
            mask &= f["variable"] == variable
        if lead is not None:
            mask &= f["lead"] == lead
        return {c: v[mask] for c, v in f.items()}

    def variables(self, metric: str) -> list[str]:
        return sorted(set(self.frame()["variable"][self.frame()["metric"] == metric]))

    def leads(self, metric: str) -> list[int]:
        return sorted(int(x) for x in set(self.frame()["lead"][self.frame()["metric"] == metric]))

    def metrics(self) -> list[str]:
        return sorted(set(self.frame()["metric"]))

    def write(self, folder: Path, name: str) -> Path:
        """Write the table as ``name.parquet``, or ``name.csv`` without pyarrow."""
        f = self.frame()
        try:
            import pyarrow as pa
            import pyarrow.parquet as pq
        except ImportError:
            path = folder / f"{name}.csv"
            with open(path, "w", newline="", encoding="utf-8") as fh:
                w = csv.writer(fh)
                w.writerow(COLUMNS)
                w.writerows(zip(*(f[c] for c in COLUMNS)))
            return path
        path = folder / f"{name}.parquet"
        table = pa.table({c: (f[c].astype(str) if f[c].dtype == object else f[c]) for c in COLUMNS})
        pq.write_table(table, path)
        return path
