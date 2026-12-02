# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""E14: three different meanings of "90% coverage" on the same predictor, calibrated on 50 trajectories, tested on 50 others. E13: hashing cost."""
import json, time, hashlib, numpy as np, h5py
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    te = f["test/vorticity"][:].astype(np.float32); va = f["val/vorticity"][:].astype(np.float32); tr = f["train/vorticity"][:200].astype(np.float32)
N = 64; kx = np.fft.rfftfreq(N, 1 / N); ky = np.fft.fftfreq(N, 1 / N); KX, KY = np.meshgrid(kx, ky); mk = (np.abs(KX) <= 64 / 3) & (np.abs(KY) <= 64 / 3)
P = lambda a: np.fft.irfft2(np.fft.rfft2(a) * mk, s=(N, N)).astype(np.float32)
te, va, tr = P(te), P(va), P(tr); H = 5; al = .1
a = float((tr[:, H:] * tr[:, :-H]).sum() / (tr[:, :-H]**2).sum())
E = lambda x: np.abs(x[:, H:] - a * x[:, :-H])
# scale model fitted on train only: expected |error| grows with local gradient magnitude of the input frame (heteroscedastic scale)
def scale(x):
    h = np.fft.rfft2(x[:, :-H]); g = np.sqrt(np.fft.irfft2(1j * KX * h, s=(N, N))**2 + np.fft.irfft2(1j * KY * h, s=(N, N))**2); return g
gt = scale(tr); et = E(tr); A = np.stack([np.ones(200000), gt.ravel()[(ix := np.random.default_rng(0).choice(gt.size, 200000))]], 1); co = np.linalg.lstsq(A, et.ravel()[ix], rcond=None)[0]
sg = lambda x: np.maximum(co[0] + co[1] * scale(x), 0.05)
out = {}; n = len(va); k = int(np.ceil((n + 1) * (1 - al)))
for nm, sc in (("constant width", lambda x: np.ones_like(E(x))), ("width scaled by local gradient", sg)):
    c, t = E(va) / sc(va), E(te) / sc(te); w = sc(te)
    r = {}
    qp = float(np.quantile(c.ravel()[np.random.default_rng(1).choice(c.size, 3_000_000)], 1 - al))
    q90 = float(np.sort(np.quantile(c.reshape(n, -1), .9, axis=1))[k - 1])       # >=90% of pixels of a new trajectory inside, for 90% of trajectories
    sup = float(np.sort(c.max((1, 2, 3)))[k - 1])
    for lab, q in (("pixel-pooled (usual practice)", qp), ("per-trajectory: 90% of pixels, 90% of trajectories", q90), ("simultaneous: every pixel and frame", sup)):
        inside = t <= q
        r[lab] = dict(mean_halfwidth=float((q * w).mean()), pointwise=float(inside.mean()), traj_with_90pct_pixels_inside=float((inside.reshape(n, -1).mean(1) >= .9).mean()), traj_fully_inside=float(inside.reshape(n, -1).all(1).mean()))
    out[nm] = r
t0 = time.time(); h = hashlib.sha256()
with open(os.path.join(REPO, "data", "dataset.h5"), "rb") as f: d = hashlib.file_digest(f, "sha256")
out["sha256_seconds_for_3.29GB"] = time.time() - t0; out["sha256_GB_per_s"] = 3.288534925 / out["sha256_seconds_for_3.29GB"]
json.dump(out, open("exp9.json", "w"), indent=1); print(json.dumps(out, indent=1))
