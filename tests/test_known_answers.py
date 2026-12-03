"""Known answers of the grid and ODE packs (ses selftest), and an independent check of the BCa interval."""

from __future__ import annotations

import numpy as np
import pytest

from ses.selftest import CHECKS
from ses.stats.bootstrap import mean_interval, ratio_skill_interval, statistic_interval


@pytest.mark.parametrize("check", CHECKS, ids=[c.__name__ for c in CHECKS])
def test_known_answer(check):
    result = check()
    assert result.ok, f"{result.name}: expected {result.expected}, got {result.got}"


def test_bca_agrees_with_scipy():
    stats = pytest.importorskip("scipy.stats")
    x = np.random.default_rng(11).exponential(size=60)
    ours = mean_interval(x, n_boot=40000, seed=1)
    theirs = stats.bootstrap((x,), np.mean, n_resamples=40000, method="BCa", random_state=2).confidence_interval
    width = ours.high - ours.low
    assert abs(ours.low - theirs.low) < 0.03 * width
    assert abs(ours.high - theirs.high) < 0.03 * width


def test_fewer_than_20_cases_give_no_interval():
    iv = mean_interval(np.arange(12.0))
    assert np.isnan(iv.low) and "S003" in iv.note


def test_a_diverged_case_makes_the_mean_undefined_but_not_the_median():
    x = np.r_[np.linspace(0.1, 0.3, 39), np.inf]
    assert np.isinf(mean_interval(x).estimate)
    med = statistic_interval(x, np.median, n_boot=500)
    assert np.isfinite(med.estimate) and np.isfinite(med.low) and np.isfinite(med.high)


def test_skill_of_a_model_twice_as_good_as_its_control_is_one_half():
    control = np.random.default_rng(12).uniform(1, 2, 40)
    iv = ratio_skill_interval(control / 2, control)
    assert abs(iv.estimate - 0.5) < 1e-12 and iv.low == iv.high == pytest.approx(0.5)
