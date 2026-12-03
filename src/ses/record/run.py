"""A run directory with its manifest, human log and machine-readable metrics log.

Every evaluation is a run: ``runs/<run_id>/`` with ``manifest.json`` (written as ``running`` at the start
and stamped ``completed`` or ``failed`` at the end), ``eval.log`` for people and ``metrics.jsonl`` for
programs. A run still marked ``running`` after its process ended was killed.
"""

from __future__ import annotations

import json
import logging
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import ses
from ses.core.hashing import config_sha256

log = logging.getLogger(__name__)


def new_run_id() -> str:
    """A sortable UTC timestamp, YYYYMMDD-HHMMSS."""
    return datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_json_atomic(path: Path, data: Any) -> None:
    """Write JSON through a temporary file and a rename, so it is never seen half-written."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, default=str) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _git(args: list[str]) -> str | None:
    here = Path(ses.__file__).resolve().parent
    try:
        out = subprocess.run(["git", "-C", str(here), *args], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.strip() if out.returncode == 0 else None


def code_state() -> tuple[str | None, bool | None]:
    """The commit of the SES code that runs, and whether its tree has uncommitted changes."""
    commit = _git(["rev-parse", "--short=12", "HEAD"])
    if commit is None:
        return None, None
    status = _git(["status", "--porcelain", "--untracked-files=no"])
    return commit, bool(status)


def runs_home() -> Path:
    """Where runs go unless --out says otherwise: $SES_HOME/runs, else ./runs."""
    home = os.environ.get("SES_HOME")
    return (Path(home) / "runs") if home else Path("runs")


class Run:
    """One evaluation run. Use as a context manager: an exception stamps the run ``failed``."""

    def __init__(self, kind: str, config: dict, config_path: str | None, out: str | Path | None = None,
                 parent_run_id: str | None = None, notes: str = "") -> None:
        self.run_id = new_run_id()
        base = Path(out) if out else runs_home()
        self.dir = base / self.run_id
        n = 1
        while self.dir.exists():
            n += 1
            self.dir = base / f"{self.run_id}-{n}"
        self.dir.mkdir(parents=True)
        commit, dirty = code_state()
        self.manifest = {
            "run_id": self.dir.name,
            "parent_run_id": parent_run_id,
            "kind": kind,
            "git_commit": commit,
            "git_dirty": dirty,
            "config_path": config_path,
            "config_hash": config_sha256(config),
            "config": config,
            "start_time": now_iso(),
            "end_time": None,
            "status": "running",
            "resumed_from_checkpoint": None,
            "notes": notes,
            "ses_version": ses.__version__,
            "python": platform.python_version(),
        }
        write_json_atomic(self.dir / "manifest.json", self.manifest)
        self._handler = logging.FileHandler(self.dir / "eval.log", encoding="utf-8")
        self._handler.setFormatter(logging.Formatter(f"%(asctime)s {self.dir.name} %(levelname)s %(name)s: %(message)s"))
        logging.getLogger("ses").addHandler(self._handler)
        self._metrics = open(self.dir / "metrics.jsonl", "a", encoding="utf-8", newline="\n")
        log.info("run %s started in %s", self.dir.name, self.dir)

    def metric(self, metric: str, value: float, **fields: Any) -> None:
        """Append one line to metrics.jsonl and flush it."""
        row = {"run_id": self.dir.name, "step": fields.pop("lead", None), "wall_time": now_iso(), "metric": metric,
               "value": None if value is None or value != value else float(value), **fields}
        self._metrics.write(json.dumps(row, default=str) + "\n")
        self._metrics.flush()

    def update(self, **fields: Any) -> None:
        self.manifest.update(fields)
        write_json_atomic(self.dir / "manifest.json", self.manifest)

    def __enter__(self) -> Run:
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        status = "completed" if exc_type is None else "failed"
        if exc is not None:
            log.error("run %s failed: %s", self.dir.name, exc)
        self.update(status=status, end_time=now_iso())
        self._metrics.close()
        logging.getLogger("ses").removeHandler(self._handler)
        self._handler.close()
