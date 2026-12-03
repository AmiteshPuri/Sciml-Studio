"""Reproductions on real data. The study-data tests need SES_ROOT_STUDIES; the public-file test needs
SES_ROOT_PUBLIC pointing at the folder that holds pdebench-fno-predictions/test_13_predictions.npz."""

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
PDEBENCH_13 = "public:pdebench-fno-predictions/test_13_predictions.npz"
PDEBENCH_13_SHA256 = "f7407c193791a6bf4d45bdb5d43e2408f8ee54c2e09783fce5b6db09e5914a40"  # Hub commit b24308d2


def _need(text: str) -> Path:
    root = "SES_ROOT_" + text.split(":")[0].upper()
    if not os.environ.get(root):
        pytest.skip(f"set {root} to run this reproduction")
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


def test_reproduces_the_pdebench_reevaluation_test_13(tmp_path):
    """The S1 exit test: the published per-timestep nRMSE (3.45e-4) and all 1000 stored per-sample scores."""
    from ses.core.hashing import file_sha256

    path = _need(PDEBENCH_13)
    assert file_sha256(path) == "sha256:" + PDEBENCH_13_SHA256
    out = tmp_path / "runs"
    assert main(["quick", str(path), str(path), "--var", "u:preds=targets", "--dims", "case,x,time,channel",
                 "--skip", "10", "--primary-lead", "all", "--out", str(out), "--n-boot", "1000"]) == 0
    s = _summary(out)
    estimate = s["primary"]["mean"]["estimate"]
    assert float(f"{estimate:.3g}") == 3.45e-4
    assert estimate == pytest.approx(3.4499437678e-4, rel=1e-9)
    (run,) = [p for p in out.iterdir() if p.is_dir()]
    table = __import__("pyarrow.parquet", fromlist=["x"]).read_table(run / "scores-model.parquet").to_pydict()
    joint = dict((c, v) for c, m, v in zip(table["case"], table["metric"], table["value"]) if m == "rel_l2_joint@1")
    stored = np.load(path, allow_pickle=False)["per_sample"]
    assert np.max(np.abs(np.array([joint[i] for i in range(len(stored))]) - stored)) < 5e-8
    (comparison,) = s["comparisons"]
    assert comparison["control"] == "persistence" and comparison["skill"]["estimate"] < -9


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
