# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""Is the large reference residual real? Project the stored fields onto the band the solver actually evolves and test again."""
import json, numpy as np, h5py
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    w = f["test/vorticity"][:20].astype(np.float64); u = f["test/velocity_u"][:20].astype(np.float64); v = f["test/velocity_v"][:20].astype(np.float64)
N = 64; nu = 1e-3; dt = 0.04
kx = np.fft.rfftfreq(N, 1.0 / N); ky = np.fft.fftfreq(N, 1.0 / N); KX, KY = np.meshgrid(kx, ky)
K2 = KX**2 + KY**2; K2s = np.where(K2 == 0, 1, K2)
mask = (np.abs(KX) <= 64 / 3) & (np.abs(KY) <= 64 / 3)
F = np.fft.rfft2; iF = lambda h: np.fft.irfft2(h, s=(N, N))
y = np.arange(N) * 2 * np.pi / N; forc = np.repeat(np.cos(4 * y)[:, None], N, 1)
rms = lambda a: float(np.sqrt(np.mean(a**2)))
P = lambda a: iF(F(a) * mask)
out = {}
# 1) projected equation: d(Pw)/dt + P(u_P . grad w_P) - nu lap Pw - f
wP = P(w); wh = F(wP)
psi = wh / K2s; psi = np.where(K2 == 0, 0, psi)
uP, vP = iF(1j * KY * psi), iF(-1j * KX * psi)
wx, wy = iF(1j * KX * wh), iF(1j * KY * wh)
adv = P(uP * wx + vP * wy); vis = nu * iF(-K2 * wh)
S = adv - vis - forc
c4 = (-wP[:, 4:] + 8 * wP[:, 3:-1] - 8 * wP[:, 1:-3] + wP[:, :-4]) / (12 * dt)
d1 = (wP[:, 1:] - wP[:, :-1]) / dt
R = {"explicit_euler": d1 + S[:, :-1], "trapezoid": d1 + .5 * (S[:, 1:] + S[:, :-1]),
     "central_2nd": (wP[:, 2:] - wP[:, :-2]) / (2 * dt) + S[:, 1:-1], "central_4th": c4 + S[:, 2:-2]}
out["projected: rms(dw/dt)"] = rms(c4)
out["projected: residual/dwdt"] = {k: rms(r) / rms(c4) for k, r in R.items()}
# 2) where does the unprojected residual live in wavenumber?
Wh = F(w); psi = np.where(K2 == 0, 0, Wh / K2s)
uf, vf = iF(1j * KY * psi), iF(-1j * KX * psi)
S0 = u * iF(1j * KX * Wh) + v * iF(1j * KY * Wh) - nu * iF(-K2 * Wh) - forc
R0 = (w[:, 2:] - w[:, :-2]) / (2 * dt) + S0[:, 1:-1]
E = np.abs(F(R0))**2
out["raw residual energy share inside 2/3 band"] = float(E[..., mask].sum() / E.sum())
out["raw residual energy share outside 2/3 band"] = float(E[..., ~mask].sum() / E.sum())
# 3) how much of the stored field is outside the evolved band
out["relL2(stored vorticity, its own projection)"] = rms(w - wP) / rms(w)
out["relL2(stored u, its own projection)"] = rms(u - P(u)) / rms(u)
# 4) re-run the solver from a PROJECTED stored frame and from the raw stored frame, compare with the next stored frame
def rhs(h, deal_out):
    hd = h * mask; ps = np.where(K2 == 0, 0, hd / K2s)
    a, b = iF(1j * KY * ps), iF(-1j * KX * ps)
    nl = F(a * iF(1j * KX * hd) + b * iF(1j * KY * hd))
    if deal_out: nl = nl * mask
    return -nl - nu * K2 * h + F(forc)
def step(h, n, dt=2e-3, deal_out=False):
    for _ in range(n):
        k1 = rhs(h, deal_out); k2 = rhs(h + dt / 2 * k1, deal_out); k3 = rhs(h + dt / 2 * k2, deal_out); k4 = rhs(h + dt * k3, deal_out)
        h = h + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
    return h
h1 = step(F(w[:, 0]), 20); out["solver(w0)->w1 vs stored w1, full field"] = rms(iF(h1) - w[:, 1]) / rms(w[:, 1])
h1b = step(F(wP[:, 0]), 20, deal_out=True)
out["fully dealiased solver(P w0) vs P(stored w1)"] = rms(iF(h1b) - wP[:, 1]) / rms(wP[:, 1])
out["as-coded solver started from raw w0, in-band part vs P(stored w1)"] = rms(iF(h1 * mask) - wP[:, 1]) / rms(wP[:, 1])
json.dump(out, open("exp3.json", "w"), indent=1)
for k, a in out.items(): print(k, "=", a)
