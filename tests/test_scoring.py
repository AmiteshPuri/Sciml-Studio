"""End to end on synthetic files: ses quick and ses score, with answers known in advance."""

from __future__ import annotations

import json
from pathlib import Path

import h5py
import numpy as np
import pytest
import yaml

from ses.cli import main
from ses.data.readers import DataFile
from ses.score.metrics import rel_l2


def _run_dir(out: Path) -> Path:
    (run,) = [p for p in out.iterdir() if p.is_dir()]
    return run


def _summary(out: Path) -> dict:
    return json.loads((_run_dir(out) / "summary.json").read_text(encoding="utf-8"))


def test_quick_scaled_rollout_has_the_exact_error_and_a_persistence_control(tmp_path):
    ref = np.random.default_rng(0).normal(size=(30, 12, 16, 16))
    np.savez(tmp_path / "ref.npz", w=ref)
    np.savez(tmp_path / "pred.npz", w=1.1 * ref[:, 2:])
    out = tmp_path / "runs"
    assert main(["quick", str(tmp_path / "pred.npz"), str(tmp_path / "ref.npz"), "--ref-time-start", "2",
                 "--out", str(out), "--n-boot", "500"]) == 0
    s = _summary(out)
    assert s["primary"]["mean"]["estimate"] == pytest.approx(0.1, abs=1e-12)
    assert s["primary"]["lead"] == 10
    assert [c["control"] for c in s["comparisons"]] == ["persistence"]
    run = _run_dir(out)
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "completed" and manifest["kind"] == "eval" and manifest["config_hash"].startswith("sha256:")
    lines = [json.loads(x) for x in (run / "metrics.jsonl").read_text(encoding="utf-8").splitlines()]
    assert lines and all(x["run_id"] == run.name for x in lines)
    assert "rel_l2@1" in (run / "report.html").read_text(encoding="utf-8")


def test_quick_steady_fields_with_a_channel_axis_across_formats(tmp_path):
    rng = np.random.default_rng(1)
    ref = rng.normal(size=(25, 1, 16, 16))
    pred = ref + 0.1 * rng.normal(size=ref.shape)
    with h5py.File(tmp_path / "ref.h5", "w") as f:
        f["test/u"] = ref
    np.savez(tmp_path / "pred.npz", u=pred)
    out = tmp_path / "runs"
    assert main(["quick", str(tmp_path / "pred.npz"), str(tmp_path / "ref.h5"), "--out", str(out), "--n-boot", "500"]) == 0
    s = _summary(out)
    expected = np.mean([rel_l2(pred[i, :1], ref[i, :1])[0] for i in range(25)])
    assert s["primary"]["lead"] == 0
    assert s["primary"]["mean"]["estimate"] == pytest.approx(expected, rel=1e-12)


def test_quick_frames_of_one_trajectory_count_as_one_case(tmp_path):
    rng = np.random.default_rng(2)
    ref = rng.normal(size=(40, 16, 16))
    np.savez(tmp_path / "ref.npz", w=ref)
    np.savez(tmp_path / "pred.npz", w=ref + 0.2 * rng.normal(size=ref.shape))
    out = tmp_path / "runs"
    assert main(["quick", str(tmp_path / "pred.npz"), str(tmp_path / "ref.npz"), "--dims", "case,y,x",
                 "--frames-per-case", "4", "--out", str(out), "--n-boot", "500"]) == 0
    s = _summary(out)
    assert s["primary"]["mean"]["n_cases"] == 10 and s["primary"]["mean"]["n_values"] == 40
    assert any(f["rule"] == "S003" for f in s["findings"])


def test_quick_keeps_a_diverged_case_in_the_denominator(tmp_path):
    rng = np.random.default_rng(3)
    ref = rng.normal(size=(25, 8, 8, 8))
    pred = 1.05 * ref[:, 2:]
    pred[3, 3:] = np.nan
    np.savez(tmp_path / "ref.npz", w=ref)
    np.savez(tmp_path / "pred.npz", w=pred)
    out = tmp_path / "runs"
    assert main(["quick", str(tmp_path / "pred.npz"), str(tmp_path / "ref.npz"), "--ref-time-start", "2",
                 "--out", str(out), "--n-boot", "300"]) == 0
    s = _summary(out)
    assert s["fail_rates"]["model"] == pytest.approx(1 / 25)
    assert s["primary"]["n_diverged"] == 1 and s["primary"]["mean"]["estimate"] == "inf"
    assert s["primary"]["median"] == pytest.approx(0.05, abs=1e-12)


def test_quick_skip_scores_after_the_inputs_over_all_leads_and_jointly(tmp_path):
    rng = np.random.default_rng(5)
    target = rng.normal(size=(25, 32, 9, 1))
    pred = target.copy()
    pred[:, :, 3:] *= 1.2
    np.savez(tmp_path / "f.npz", preds=pred, targets=target)
    f, out = str(tmp_path / "f.npz"), tmp_path / "runs"
    assert main(["quick", f, f, "--var", "u:preds=targets", "--dims", "case,x,time,channel", "--skip", "3",
                 "--primary-lead", "all", "--out", str(out), "--n-boot", "300"]) == 0
    s = _summary(out)
    assert (s["primary"]["lead"], s["primary"]["variable"]) == (-1, "u")
    assert s["primary"]["mean"]["estimate"] == pytest.approx(0.2, abs=1e-12)
    table = __import__("pyarrow.parquet", fromlist=["x"]).read_table(_run_dir(out) / "scores-model.parquet").to_pydict()
    joint = [v for m, v in zip(table["metric"], table["value"]) if m == "rel_l2_joint@1"]
    assert len(joint) == 25 and np.allclose(joint, 0.2, atol=1e-12)
    assert [c["control"] for c in s["comparisons"]] == ["persistence"]


def test_quick_asks_which_axis_is_which_when_it_cannot_tell(tmp_path, capsys):
    ref = np.zeros((30, 16, 16))
    np.savez(tmp_path / "ref.npz", w=ref + 1)
    np.savez(tmp_path / "pred.npz", w=ref + 1)
    assert main(["quick", str(tmp_path / "pred.npz"), str(tmp_path / "ref.npz"), "--out", str(tmp_path)]) == 1
    assert "--dims" in capsys.readouterr().err


def test_reader_lists_shapes_without_loading_and_skips_pickles(tmp_path):
    np.savez(tmp_path / "a.npz", x=np.zeros((3, 4)), obj=np.array([{"a": 1}], dtype=object))
    with DataFile(tmp_path / "a.npz") as f:
        assert f.arrays["x"].shape == (3, 4) and "obj" not in f.arrays


def _world(tmp_path: Path, n_cases: int = 30) -> tuple[Path, np.ndarray]:
    rng = np.random.default_rng(4)
    data = rng.normal(size=(n_cases, 12, 8, 8))
    with h5py.File(tmp_path / "data.h5", "w") as f:
        f["test/w"] = data
        f["train/w"] = data[:5]
    cards = tmp_path / "cards"
    cards.mkdir()
    docs = [
        {"kind": "dataset", "id": "toy", "version": 1, "status": "real", "title": "toy",
         "source": {"kind": "file", "path": str(tmp_path / "data.h5"), "key": "{split}/{variable}", "dims": ["case", "time", "y", "x"]},
         "support": {"type": "grid", "grid": {"shape": {"y": 8, "x": 8}, "extent": {"x": [0, 1], "y": [0, 1]},
                                              "registration": "node", "periodic": ["x", "y"], "axes": ["y", "x"]}},
         "time": {"type": "uniform", "step": 0.1, "count": 12, "origin": "t = 0"}, "truth": {"type": "deterministic"},
         "cases": {"unit": "trajectory", "splits": {"train": 5, "test": n_cases}, "split_rule": "seeds"}},
        {"kind": "reference", "id": "toy-audit", "version": 1, "status": "real", "title": "audit", "dataset": "toy@1",
         "resolved_band": {"kmax_per_axis": 3}, "credibility": {"level": "C2"}, "defects": "none"},
        {"kind": "task", "id": "roll", "version": 1, "status": "real", "title": "roll", "dataset": "toy@1", "mode": "rollout",
         "inputs": {"variables": ["w"], "history": 2}, "outputs": {"variables": ["w"], "horizon": 3, "stride": 1},
         "initial_offsets": [0, 4], "truth_used": "deterministic", "claim": "emulates-solver", "split": "test", "region": "all"},
        {"kind": "protocol", "id": "run", "version": 1, "status": "real", "title": "run", "level": "run",
         "metrics": ["rel_l2@1", "valid_time@1", "spectrum_log_error@2"], "controls": ["persistence"],
         "primary": {"metric": "rel_l2@1", "variable": "w", "lead": 3}, "statistics": {"unit": "case"}, "uq": "none"},
        {"kind": "plan", "id": "toy-plan", "version": 1, "status": "real", "title": "plan", "task": "roll@1",
         "model": "none", "protocol": "run@1"},
    ]
    for d in docs:
        (cards / f"{d['id']}.yaml").write_text(yaml.safe_dump(d), encoding="utf-8")
    return cards, data


def test_score_with_a_plan_reads_frames_per_offset_and_lead(tmp_path):
    cards, data = _world(tmp_path)
    frames = [[2, 3, 4], [6, 7, 8]]  # history 2: offset 0 ends at frame 1, offset 4 at frame 5
    pred = np.stack([data[:, f] for f in frames], axis=1)
    np.savez(tmp_path / "pred.npz", w=pred)
    out = tmp_path / "runs"
    assert main(["score", str(tmp_path / "pred.npz"), "--plan", "toy-plan@1", "--registry", str(cards),
                 "--out", str(out), "--n-boot", "500"]) == 0
    s = _summary(out)
    assert s["primary"]["mean"]["estimate"] == 0.0 and s["primary"]["mean"]["n_values"] == 60
    persistence_case0 = rel_l2(np.repeat(data[0, 1:2], 3, axis=0), data[0, 2:5])
    table = __import__("pyarrow.parquet", fromlist=["x"]).read_table(_run_dir(out) / "scores-persistence.parquet").to_pydict()
    got = [v for c, o, l, m, v in zip(table["case"], table["offset"], table["lead"], table["metric"], table["value"])
           if c == 0 and o == 0 and m == "rel_l2@1"]
    np.testing.assert_allclose(got, persistence_case0, rtol=1e-12)


def test_score_refuses_a_blocked_plan_and_scores_nothing(tmp_path, capsys):
    cards, data = _world(tmp_path)
    plan = yaml.safe_load((cards / "run.yaml").read_text(encoding="utf-8"))
    plan["statistics"] = {"unit": "pixel"}
    (cards / "run.yaml").write_text(yaml.safe_dump(plan), encoding="utf-8")
    np.savez(tmp_path / "pred.npz", w=np.zeros((30, 2, 3, 8, 8)))
    out = tmp_path / "runs"
    assert main(["score", str(tmp_path / "pred.npz"), "--plan", "toy-plan@1", "--registry", str(cards), "--out", str(out)]) == 2
    assert "S005" in capsys.readouterr().out and not out.exists()
