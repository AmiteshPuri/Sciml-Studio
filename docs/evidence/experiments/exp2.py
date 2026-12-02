"""E4 finite-ensemble interval coverage; E7a conformal sample-size facts. Closed form checked by simulation."""
import json, numpy as np
from scipy import stats
rng = np.random.default_rng(0)
out = {}
rows = []
for n in (3, 5, 8, 10, 20, 30, 50, 100, 200, 500):
    lev = 0.95
    closed = lev * (n - 1) / (n + 1)             # expected coverage of [q_.025, q_.975], linear-interpolated quantiles, perfectly calibrated ensemble
    m = 40000
    s = rng.standard_normal((m, n)); y = rng.standard_normal(m)
    lo, hi = np.quantile(s, [0.025, 0.975], axis=1)
    sim = float(((y >= lo) & (y <= hi)).mean())
    mu, sd = s.mean(1), s.std(1, ddof=1)
    gauss = float((np.abs(y - mu) <= 1.96 * sd).mean())
    tcorr = float((np.abs(y - mu) <= stats.t.ppf(0.975, n - 1) * sd * np.sqrt(1 + 1 / n)).mean())
    spread, skill = float(np.sqrt((sd**2).mean())), float(np.sqrt(((y - mu)**2).mean()))
    rows.append(dict(n=n, quantile_closed_form=round(closed, 4), quantile_sim=round(sim, 4), gaussian_1p96sd=round(gauss, 4), t_interval=round(tcorr, 4),
                     spread_skill_raw=round(spread / skill, 4), spread_skill_corrected=round(spread * np.sqrt((n + 1) / n) / skill, 4)))
out["E4_expected_coverage_of_nominal_95_interval_for_a_PERFECT_ensemble"] = rows
conf = []
for n in (10, 19, 20, 39, 50, 99, 100, 200, 500, 1000):
    for alpha in (0.1, 0.05):
        k = int(np.ceil((n + 1) * (1 - alpha)))
        if k > n:
            conf.append(dict(n=n, alpha=alpha, possible=False)); continue
        a, b = k, n + 1 - k
        conf.append(dict(n=n, alpha=alpha, possible=True, mean=round(a / (a + b), 4),
                         cov_5pct=round(float(stats.beta.ppf(0.05, a, b)), 3), cov_95pct=round(float(stats.beta.ppf(0.95, a, b)), 3)))
out["E7a_split_conformal_calibration_conditional_coverage"] = conf
json.dump(out, open("exp2.json", "w"), indent=1)
for r in rows: print(r)
for c in conf: print(c)
