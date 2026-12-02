# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""E5 statistical unit; E7b pointwise vs simultaneous coverage and leakage, on real trajectories."""
import json, numpy as np, h5py
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    te = f["test/vorticity"][:].astype(np.float32); va = f["val/vorticity"][:].astype(np.float32); tr = f["train/vorticity"][:100].astype(np.float32)
N = 64
kx = np.fft.rfftfreq(N, 1.0 / N); ky = np.fft.fftfreq(N, 1.0 / N); KX, KY = np.meshgrid(kx, ky)
mask = (np.abs(KX) <= 64 / 3) & (np.abs(KY) <= 64 / 3)
P = lambda a: np.fft.irfft2(np.fft.rfft2(a) * mask, s=(N, N)).astype(np.float32)
te, va, tr = P(te), P(va), P(tr)
rng = np.random.default_rng(0); out = {}
H = 5
def err(x): return np.sqrt(((x[:, H:] - x[:, :-H])**2).sum((-1, -2))) / np.sqrt((x[:, H:]**2).sum((-1, -2)))
e = err(te)                                             # (50, 115) persistence error per frame
m = e.mean(); B, T = e.shape
naive_frame = e.std(ddof=1) / np.sqrt(e.size)
traj = e.mean(1); se_traj = traj.std(ddof=1) / np.sqrt(B)
boot = np.array([traj[rng.integers(0, B, B)].mean() for _ in range(5000)])
px = ((te[:, H:] - te[:, :-H])**2)
naive_pixel = float(np.sqrt(px.reshape(-1)[rng.choice(px.size, 2_000_000)].var() / px.size)) / float(px.mean())
traj_px = px.mean((1, 2, 3)); se_pixel_traj = float(traj_px.std(ddof=1) / np.sqrt(B) / traj_px.mean())
# integrated autocorrelation time of the per-frame error
c = e - e.mean(1, keepdims=True); ac = np.array([(c[:, :T - L] * c[:, L:]).mean() / (c**2).mean() for L in range(T - 1)])
neg = np.argmax(ac < 0.05); iat = 1 + 2 * ac[1:neg].sum()
out["persistence_error"] = dict(mean=float(m), se_naive_frames=float(naive_frame), se_trajectory=float(se_traj), ratio=float(se_traj / naive_frame),
    boot_ci95=[float(np.quantile(boot, .025)), float(np.quantile(boot, .975))], iat_frames=float(iat), effective_frames_per_trajectory=float(T / iat), frames_per_trajectory=T,
    mse_rel_se_naive_pixels=naive_pixel, mse_rel_se_trajectory=se_pixel_traj, pixel_ratio=se_pixel_traj / naive_pixel)
# paired vs unpaired: second predictor = damped persistence, fitted on train
a = float((tr[:, H:] * tr[:, :-H]).sum() / (tr[:, :-H]**2).sum())
e2 = np.sqrt(((te[:, H:] - a * te[:, :-H])**2).sum((-1, -2))) / np.sqrt((te[:, H:]**2).sum((-1, -2)))
d = (e - e2).mean(1)
out["paired_vs_unpaired"] = dict(damping=a, mean_diff=float(d.mean()), se_paired=float(d.std(ddof=1) / np.sqrt(B)),
    se_unpaired=float(np.sqrt(e.mean(1).var(ddof=1) / B + e2.mean(1).var(ddof=1) / B)))
out["paired_vs_unpaired"]["variance_reduction"] = (out["paired_vs_unpaired"]["se_unpaired"] / out["paired_vs_unpaired"]["se_paired"])**2
# conformal: predictor = damped persistence at horizon H; score field |e|
ab = lambda x: np.abs(x[:, H:] - a * x[:, :-H])
cal, tst = ab(va), ab(te)
al = 0.1
q_pix = float(np.quantile(cal.reshape(-1)[rng.choice(cal.size, 3_000_000)], 1 - al))
out["pixel_pooled_band"] = dict(halfwidth=q_pix, pointwise_coverage=float((tst <= q_pix).mean()),
    simultaneous_frame_coverage=float((tst.max((-1, -2)) <= q_pix).mean()), simultaneous_trajectory_coverage=float((tst.max((1, 2, 3)) <= q_pix).mean()))
n = len(cal); k = int(np.ceil((n + 1) * (1 - al)))
s = np.sort(cal.max((1, 2, 3))); q_sup = float(s[k - 1])
out["trajectory_sup_band"] = dict(n_cal=n, halfwidth=q_sup, simultaneous_trajectory_coverage=float((tst.max((1, 2, 3)) <= q_sup).mean()), pointwise_coverage=float((tst <= q_sup).mean()),
    width_ratio_vs_pixel_band=q_sup / q_pix)
# distribution of realised pointwise coverage per test trajectory for the pixel-pooled band
ptc = (tst <= q_pix).mean((1, 2, 3)); out["pixel_pooled_band"]["per_trajectory_pointwise_coverage_min_max"] = [float(ptc.min()), float(ptc.max())]
json.dump(out, open("exp5.json", "w"), indent=1); print(json.dumps(out, indent=1))
