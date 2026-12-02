# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""Canary (mutation) matrix: perturb the reference in known ways and see which metrics notice. Also metric-definition spread (E6)."""
import json, numpy as np, h5py
from scipy.stats import wasserstein_distance
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    w0 = f["test/vorticity"][:, :101].astype(np.float32)
N = 64; nu = 1e-3; dt = 0.04
kx = np.fft.rfftfreq(N, 1.0 / N); ky = np.fft.fftfreq(N, 1.0 / N); KX, KY = np.meshgrid(kx, ky)
K2 = KX**2 + KY**2; K2s = np.where(K2 == 0, 1, K2); KM = np.sqrt(K2)
mask = (np.abs(KX) <= 64 / 3) & (np.abs(KY) <= 64 / 3)
F = np.fft.rfft2
def iF(h): return np.fft.irfft2(h, s=(N, N)).astype(np.float32)
y = np.arange(N) * 2 * np.pi / N; forc = np.repeat(np.cos(4 * y)[:, None], N, 1).astype(np.float32)
P = lambda a: iF(F(a) * mask)
w = P(w0)
def vel(a):
    ps = np.where(K2 == 0, 0, F(a) / K2s); return iF(1j * KY * ps), iF(-1j * KX * ps)
u, v = vel(w)
rng = np.random.default_rng(1)
B, T = w.shape[:2]
sd = w.std()
can = {}
def add(name, ww, uu=None, vv=None):
    if uu is None: uu, vv = vel(ww)
    can[name] = (ww.astype(np.float32), uu.astype(np.float32), vv.astype(np.float32))
add("perfect copy", w, u, v)
add("tiny mean bias (+0.01, 0.5% of std)", w + 0.01, u, v)
add("amplitude x0.95", 0.95 * w)
add("over-smoothed (|k|>8 removed)", iF(F(w) * (KM <= 8)))
add("white noise 5% of std", w + 0.05 * sd * rng.standard_normal(w.shape).astype(np.float32), u, v)
lag = np.concatenate([w[:, :1], w[:, :-1]], 1); add("one-frame lag", lag)
add("one-pixel shift in x", np.roll(w, 1, -1))
add("mirror image in x (wrong parity)", w[..., ::-1])
add("wrong trajectory (shuffled cases)", w[np.roll(np.arange(B), 7)])
add("frozen (persistence from t=0)", np.repeat(w[:, :1], T, 1))
add("climatology (ensemble+time mean field)", np.broadcast_to(w.mean((0, 1), keepdims=True), w.shape).copy())
# velocity-only defects: vorticity channel untouched
phi = iF(F(rng.standard_normal((B, T, N, N)).astype(np.float32)) * (KM <= 6)); phi /= phi.std()
gx, gy = iF(1j * KX * F(phi)), iF(1j * KY * F(phi)); s = 0.05 * u.std() / gx.std()
add("compressible 5% noise in u,v only", w, u + s * gx, v + s * gy)
add("u,v lag vorticity by 3 frames", w, np.concatenate([u[:, :1]] * 3 + [u[:, :-3]], 1), np.concatenate([v[:, :1]] * 3 + [v[:, :-3]], 1))
bad = w.copy(); t = np.arange(T); bad[3] = w[3] * (1 + 0.02 * np.maximum(t - 60, 0))[:, None, None]; add("1 of 50 cases drifts late", bad)
spike = w + 0.3 * np.cos(20 * np.arange(N) * 2 * np.pi / N)[None, None, None, :].astype(np.float32); add("spurious k=20 ripple", spike)
del phi, gx, gy

def spec(a, kmax=32):
    H = np.abs(np.fft.fft2(a))**2
    q = np.fft.fftfreq(N) * N; qx, qy = np.meshgrid(q, q); km = np.sqrt(qx**2 + qy**2).astype(int)
    return np.stack([H[..., km == k].sum(-1) for k in range(kmax)], -1)
idx = [1, 20, 40, 60, 80, 100]
ref_sp = spec(w[:, idx])
def lsd(sp, lo, hi): return float(np.sqrt(((np.log(sp[..., lo:hi] + 1e-10) - np.log(ref_sp[..., lo:hi] + 1e-10))**2).mean(-1)).mean())
def terms(ww, uu, vv):
    H = F(ww); return P(uu * iF(1j * KX * H) + vv * iF(1j * KY * H)) - nu * iF(-K2 * H) - forc
def resid(ww, uu, vv):
    S = terms(ww, uu, vv); R = (ww[:, 1:] - ww[:, :-1]) / dt + .5 * (S[:, 1:] + S[:, :-1]); return float(np.sqrt((R**2).mean()))
def div(uu, vv):
    a, b = iF(1j * KX * F(uu)), iF(1j * KY * F(vv)); return float(np.sqrt(((a + b)**2).mean()) / np.sqrt((a**2).mean() + (b**2).mean()))
def compat(ww, uu, vv):
    c = iF(1j * KX * F(vv)) - iF(1j * KY * F(uu)); return float(np.sqrt(((ww - c)**2).mean()) / np.sqrt((w**2).mean()))
def acf(ww, L=5):
    a = ww - ww.mean((-1, -2), keepdims=True); return float((a[:, L:] * a[:, :-L]).mean() / (a**2).mean())
floor = resid(w, u, v); acf_ref = acf(w); ens_ref = float((w**2).mean())
sub = rng.choice(w.size, 200000, replace=False)
wr = w.ravel()[sub]
# null bands for distributional metrics: split-half of the 50 reference trajectories
nulls = {"enstrophy": [], "W1": [], "acf": []}
for _ in range(60):
    p = rng.permutation(B); a, b = w[p[:25]], w[p[25:]]
    nulls["enstrophy"].append(abs(float((a**2).mean() / (b**2).mean() - 1)))
    nulls["W1"].append(wasserstein_distance(rng.choice(a.ravel(), 50000), rng.choice(b.ravel(), 50000)) / sd)
    nulls["acf"].append(abs(acf(a) - acf(b)))
null95 = {k: float(np.quantile(x, .95)) for k, x in nulls.items()}
rows = []
for name, (a, b, c) in can.items():
    e = a - w
    per = np.sqrt((e**2).sum((-1, -2))) / np.sqrt((w**2).sum((-1, -2)))          # (B,T)
    st, sr = np.stack([a, b, c]), np.stack([w, u, v])
    sp = spec(a[:, idx])
    tr = per.mean(1)
    vpt = np.where((per > .3).any(1), (per > .3).argmax(1), T).mean()
    rows.append(dict(canary=name, relL2_w_mean=float(per.mean()), relL2_pooled_channels=float(np.sqrt(((st - sr)**2).sum()) / np.sqrt((sr**2).sum())),
        worst_case_relL2=float(tr.max()), median_case_relL2=float(np.median(tr)), logspec_repo=lsd(sp, 0, 32), logspec_band_1_21=lsd(sp, 1, 22),
        residual_over_floor=resid(a, b, c) / floor, divergence=div(b, c), compat=compat(a, b, c), enstrophy_err=abs(float((a**2).mean()) / ens_ref - 1),
        W1=float(wasserstein_distance(a.ravel()[sub], wr) / sd), acf_err=abs(acf(a) - acf_ref), valid_frames_at_0p3=float(vpt)))
out = {"residual_floor_rms": floor, "null95": null95, "rows": rows}
# E6: same predictions, different definitions of "relative L2" (frozen predictor at horizons, and lag predictor)
defs = {}
for nm, pred in {"persistence, 10 frames": (w[:, :-10], w[:, 10:]), "persistence, 1 frame": (w[:, :-1], w[:, 1:])}.items():
    p_, r_ = pred; pu, pv = vel(p_); ru, rv = vel(r_)
    d = {}
    d["mean of per-frame ratios (vorticity)"] = float((np.sqrt(((p_ - r_)**2).sum((-1, -2))) / np.sqrt((r_**2).sum((-1, -2)))).mean())
    d["ratio of pooled norms (vorticity)"] = float(np.sqrt(((p_ - r_)**2).sum()) / np.sqrt((r_**2).sum()))
    d["per-trajectory space-time norm, then mean"] = float((np.sqrt(((p_ - r_)**2).sum((1, 2, 3))) / np.sqrt((r_**2).sum((1, 2, 3)))).mean())
    s1, s2 = np.stack([p_, pu, pv], 2), np.stack([r_, ru, rv], 2)
    d["channels stacked in one norm, mean over frames"] = float((np.sqrt(((s1 - s2)**2).sum((2, 3, 4))) / np.sqrt((s2**2).sum((2, 3, 4)))).mean())
    d["per-channel ratio, averaged over channels"] = float((np.sqrt(((s1 - s2)**2).sum((3, 4))) / np.sqrt((s2**2).sum((3, 4)))).mean())
    d["velocity only"] = float((np.sqrt(((s1 - s2)[:, :, 1:]**2).sum((2, 3, 4))) / np.sqrt((s2[:, :, 1:]**2).sum((2, 3, 4)))).mean())
    defs[nm] = d
out["definition_spread"] = defs
json.dump(out, open("exp4.json", "w"), indent=1)
print("floor", floor, "null95", null95)
hdr = list(rows[0].keys())
for r in rows: print(f"{r['canary'][:40]:40s} " + " ".join(f"{k.split('_')[0][:7]}={r[k]:.3g}" for k in hdr[1:]))
print(json.dumps(defs, indent=1))
