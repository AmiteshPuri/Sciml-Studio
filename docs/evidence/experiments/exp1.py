# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""E1 residual floors, E2 compatibility floors, E3 spectrum facts on the user's reference data (read-only)."""
import sys, json, time
import numpy as np, h5py
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
out = {}
t0 = time.time()
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    g = f["test"]
    t = time.time()
    one = g["vorticity"][0]
    out["read_one_traj_one_var_s"] = time.time() - t
    out["one_traj_mb"] = one.nbytes / 1e6
    t = time.time()
    w = g["vorticity"][:].astype(np.float64); u = g["velocity_u"][:].astype(np.float64); v = g["velocity_v"][:].astype(np.float64)
    out["read_test_split_s"] = time.time() - t
    out["read_test_split_mb_raw"] = 3 * w.size * 4 / 1e6
    out["n_chunks_total"] = int(sum(np.prod([int(np.ceil(s / c)) for s, c in zip(d.shape, d.chunks)]) for sp in f for d in f[sp].values()))
    out["vorticity_test_storage_mb"] = g["vorticity"].id.get_storage_size() / 1e6
N = 64; nu = 1e-3; dt = 0.04; kf = 4.0
kx = np.fft.rfftfreq(N, 1.0 / N); ky = np.fft.fftfreq(N, 1.0 / N)
KX, KY = np.meshgrid(kx, ky)
y = np.arange(N) * 2 * np.pi / N
forc = np.repeat(np.cos(kf * y)[:, None], N, 1)
F = lambda a: np.fft.rfft2(a); iF = lambda a: np.fft.irfft2(a, s=(N, N))
def grad(a):
    h = F(a); return iF(1j * KX * h), iF(1j * KY * h)
def lap(a): return iF(-(KX**2 + KY**2) * F(a))
rms = lambda a: float(np.sqrt(np.mean(a**2)))
wx, wy = grad(w)
adv = u * wx + v * wy
vis = nu * lap(w)
S = adv - vis - forc            # steady part: dw/dt + S = 0
d1 = (w[:, 1:] - w[:, :-1]) / dt
res = {
 "explicit_euler (the repo's residual)": d1 + S[:, :-1],
 "implicit_euler": d1 + S[:, 1:],
 "trapezoid": d1 + 0.5 * (S[:, :-1] + S[:, 1:]),
 "central_2nd": (w[:, 2:] - w[:, :-2]) / (2 * dt) + S[:, 1:-1],
 "central_4th": (-w[:, 4:] + 8 * w[:, 3:-1] - 8 * w[:, 1:-3] + w[:, :-4]) / (12 * dt) + S[:, 2:-2],
}
dwdt = rms(res["central_4th"] - S[:, 2:-2])
out["rms_terms"] = {"dw/dt": dwdt, "advection": rms(adv), "diffusion": rms(vis), "forcing": rms(forc), "vorticity": rms(w), "u": rms(u), "v": rms(v)}
out["reference_residual_rms"] = {k: rms(a) for k, a in res.items()}
out["reference_residual_over_dwdt"] = {k: rms(a) / dwdt for k, a in res.items()}
out["reference_residual_mean_sq (what L_phys reports)"] = {k: float(np.mean(a**2)) for k, a in res.items()}
# E2
ux, uy = grad(u); vx, vy = grad(v)
gradmag = np.sqrt(np.mean(ux**2 + uy**2 + vx**2 + vy**2))
out["divergence_rms_over_gradrms"] = rms(ux + vy) / float(gradmag)
out["vorticity_minus_curl_over_vorticity"] = rms(w - (vx - uy)) / rms(w)
# E3 spectrum facts
def spec_user(field):
    P = np.abs(np.fft.fft2(field))**2
    a = np.fft.fftfreq(N) * N
    kxg, kyg = np.meshgrid(a, a)
    km = np.sqrt(kxg**2 + kyg**2).astype(int)
    return np.array([P[km == k].sum() for k in range(N // 2)])
sp = np.stack([spec_user(w[i, 60]) for i in range(50)])
out["spectrum_mean_bins"] = sp.mean(0).tolist()
out["k0_bin_power_median"] = float(np.median(sp[:, 0]))
Wh = np.abs(np.fft.fft2(w[:, 60]))**2
a = np.fft.fftfreq(N) * N
kxg, kyg = np.meshgrid(a, a)
outside = (np.abs(kxg) > 64 / 3) | (np.abs(kyg) > 64 / 3)
out["enstrophy_fraction_outside_2/3_band"] = float(Wh[:, outside].sum() / Wh.sum())
out["enstrophy_fraction_k>=16"] = float(Wh[:, np.sqrt(kxg**2 + kyg**2) >= 16].sum() / Wh.sum())
tau = 1.0 / rms(w)
out["eddy_turnover_1_over_wrms"] = tau
out["rollout_100_steps_in_turnovers"] = 100 * dt / tau
out["elapsed_s"] = time.time() - t0
json.dump(out, open("exp1.json", "w"), indent=1)
for k, v_ in out.items():
    if k != "spectrum_mean_bins": print(k, json.dumps(v_) if isinstance(v_, dict) else v_)
print("bins", [f"{x:.3g}" for x in out["spectrum_mean_bins"]])
