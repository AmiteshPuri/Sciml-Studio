"""Reproductions on the study datasets. Skipped unless SES_ROOT_STUDIES points at the folder holding them."""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pytest
import yaml

from ses.cli import main
from ses.core.cards import resolve_location
from ses.data.readers import DataFile
from ses.score.controls import band_projection

pytestmark = pytest.mark.data

NS2D = "studies:spectral-patch-tokenization-1/data/dataset.h5"
LI2021 = "studies:ijepa-pde/data/ns.h5"


def _need(text: str) -> Path:
    if not os.environ.get("SES_ROOT_STUDIES"):
        pytest.skip("set SES_ROOT_STUDIES to run the study-data reproductions")
    path = resolve_location(text)
    if not path.is_file():
        pytest.skip(f"{path} not found")
    return path


def _summary(out: Path) -> dict:
    (run,) = [p for p in out.iterdir() if p.is_dir()]
    return json.loads((run / "summary.json").read_text(encoding="utf-8"))


def test_perfect_in_band_model_reproduces_evidence_a1(tmp_path, root):
    """exp7.py measured 0.33286249452501143 with its own code: 16 test trajectories, every 10th frame."""
    path = _need(NS2D)
    offsets = list(range(0, 120, 10))
    with DataFile(path) as f:
        arrays = {v: np.stack([band_projection(f.read(f"test/{v}", (slice(0, 16), o)), 21, 2) for o in offsets], axis=1)
                  for v in ("vorticity", "velocity_u", "velocity_v")}
    np.savez(tmp_path / "pred.npz", case_index=np.arange(16), **arrays)
    plan = {"kind": "plan", "id": "a1-reproduction", "version": 1, "status": "real",
            "title": "perfect in-band model against version 1", "task": "ns2d-reconstruct@1", "model": "none",
            "protocol": "ns2d-reconstruct-run@1",
            "overrides": [{"finding": "DEFECT OUT-OF-BAND", "reason": "measuring the defect itself"}]}
    (tmp_path / "plan.yaml").write_text(yaml.safe_dump(plan), encoding="utf-8")
    out = tmp_path / "runs"
    assert main(["score", str(tmp_path / "pred.npz"), "--plan", str(tmp_path / "plan.yaml"),
                 "--registry", str(root / "cards"), "--out", str(out), "--n-boot", "1000"]) == 0
    s = _summary(out)
    assert s["primary"]["variable"] == "vorticity" and s["primary"]["mean"]["n_values"] == 192
    assert s["primary"]["mean"]["estimate"] == pytest.approx(0.33286249452501143, rel=1e-9)
    (comparison,) = s["comparisons"]
    assert comparison["control"] == "band-projection" and comparison["difference"]["estimate"] == 0.0


def test_persistence_on_the_li2021_copy_matches_the_persistence_control(tmp_path, root):
    path = _need(LI2021)
    with DataFile(path) as f:
        last = f.read("test/w", (slice(None), 9))
    np.savez(tmp_path / "pred.npz", w=np.repeat(last[:, None], 40, axis=1).astype(np.float32))
    out = tmp_path / "runs"
    assert main(["score", str(tmp_path / "pred.npz"), "--plan", "li2021-bring-predictions@1",
                 "--registry", str(root / "cards"), "--out", str(out), "--n-boot", "1000"]) == 0
    s = _summary(out)
    assert s["primary"]["lead"] == 40 and s["primary"]["mean"]["n_cases"] == 100
    (comparison,) = s["comparisons"]
    assert abs(comparison["difference"]["estimate"]) < 1e-6
