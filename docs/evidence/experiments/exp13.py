"""E13: does distance to the training data, in a model-free feature space, track how far a case is out of distribution,
and does it predict a trained model's error? NumPy only (torch and FAISS were blocked by Windows policy at the time).

Data: fully dealiased 2D Kolmogorov flow, 64x64, nu ladder. Train at nu = 1e-3 only.
Model: a per-Fourier-mode linear one-step operator fitted on training pairs (the simplest spectral surrogate).
Distance: exact k-nearest-neighbour distance (what a flat FAISS index returns) on standardised log energy spectra.
"""
import json, sys, time
import numpy as np

N = 64
kx = np.fft.rfftfreq(N, 1.0 / N); ky = np.fft.fftfreq(N, 1.0 / N); KX, KY = np.meshgrid(kx, ky)
K2 = KX**2 + KY**2; K2s = np.where(K2 == 0, 1.0, K2); M = ((np.abs(KX) <= N / 3) & (np.abs(KY) <= N / 3)).astype(float)
y = np.arange(N) * 2 * np.pi / N; FH = np.fft.rfft2(np.repeat(np.cos(4 * y)[:, None], N, 1)) * M
ir = lambda a: np.fft.irfft2(a, s=(N, N))


def rhs(h, nu):
    h = h * M; psi = h / K2s; psi[..., 0, 0] = 0
    nl = np.fft.rfft2(ir(1j * KY * psi) * ir(1j * KX * h) + ir(-1j * KX * psi) * ir(1j * KY * h)) * M
    return -nl - nu * K2 * h + FH


def step(h, nu, n, dt=2e-3):
    for _ in range(n):
        a = rhs(h, nu); b = rhs(h + dt / 2 * a, nu); c = rhs(h + dt / 2 * b, nu); d = rhs(h + dt * c, nu)
        h = h + dt / 6 * (a + 2 * b + 2 * c + d)
    return h


def grf(B, seed):
    r = np.random.default_rng(seed)
    c = (r.normal(size=(B, N, N // 2 + 1)) + 1j * r.normal(size=(B, N, N // 2 + 1))) * np.sqrt((K2 + 9.0)**-2.0); c[:, 0, 0] = 0
    f = np.fft.irfft2(c, s=(N, N)); return f * (1.5 / f.std((-1, -2), keepdims=True))


t0 = time.time(); data = {}
plan = [("train", 1e-3, 24, 11)] + [(f"{nu:g}", nu, 12, 100 + i) for i, nu in enumerate((4e-3, 2e-3, 1e-3, 5e-4, 2.5e-4))]
for name, nu, B, seed in plan:
    h = step(np.fft.rfft2(grf(B, seed)) * M, nu, 2000)
    fr = []
    for k in range(25):
        h = step(h, nu, 20); fr.append(h.copy())
    data[name] = np.stack(fr, 1)                                   # (B, 25, N, N//2+1) spectra
    print(name, data[name].shape, f"{time.time() - t0:.0f}s", flush=True)

# model: per-mode complex multiplier, least squares over all training pairs
X, Y = data["train"][:, :-1], data["train"][:, 1:]
G = (Y * X.conj()).sum((0, 1)) / np.maximum((np.abs(X)**2).sum((0, 1)), 1e-30)

# features: log energy in shells 1..21, standardised with training statistics
km = np.sqrt(K2).round().astype(int); w = np.where(KX == 0, 1.0, 2.0)
def feats(Hs):
    P = np.abs(Hs)**2 * w
    return np.log(np.stack([P[..., km == s].sum(-1) for s in range(1, 22)], -1) + 1e-12)
Ftr = feats(data["train"]).reshape(-1, 21); mu, sd = Ftr.mean(0), Ftr.std(0) + 1e-9; Ftr = (Ftr - mu) / sd
def knn(F, k=5):
    d2 = (F**2).sum(1)[:, None] + (Ftr**2).sum(1)[None] - 2 * F @ Ftr.T
    return np.sqrt(np.maximum(np.sort(d2, 1)[:, :k], 0)).mean(1)
rel = lambda a, b: np.sqrt((np.abs(a - b)**2).sum((-1, -2))) / np.sqrt((np.abs(b)**2).sum((-1, -2)))

out = {"nu_train": 1e-3, "regimes": {}}; per_case = []
for name in ("0.004", "0.002", "0.001", "0.0005", "0.00025"):
    Hs = data[name]; B = Hs.shape[0]
    dist = knn(((feats(Hs).reshape(-1, 21) - mu) / sd)).reshape(B, -1)
    e_model = rel(G * Hs[:, :-1], Hs[:, 1:]); e_pers = rel(Hs[:, :-1], Hs[:, 1:])
    roll = Hs[:, 0].copy(); e10 = []
    for t in range(10): roll = G * roll
    e10 = rel(roll, Hs[:, 10])
    out["regimes"][name] = dict(knn_distance=float(dist.mean()), model_one_step=float(e_model.mean()), persistence_one_step=float(e_pers.mean()),
                                model_10_steps=float(e10.mean()), model_over_persistence=float(e_model.mean() / e_pers.mean()))
    for b in range(B): per_case.append((name, float(dist[b].mean()), float(e_model[b].mean()), float(e_pers[b].mean())))
idd = out["regimes"]["0.001"]
for name, r in out["regimes"].items():
    r["ratio_model"] = r["model_one_step"] / idd["model_one_step"]; r["ratio_persistence"] = r["persistence_one_step"] / idd["persistence_one_step"]
    r["excess_degradation"] = r["ratio_model"] / r["ratio_persistence"]
id_d = np.array([c[1] for c in per_case if c[0] == "0.001"])
def auroc(a, b): return float(np.mean([(x > y) + 0.5 * (x == y) for x in a for y in b]))
for name in out["regimes"]:
    if name != "0.001": out["regimes"][name]["auroc_vs_id"] = auroc(np.array([c[1] for c in per_case if c[0] == name]), id_d)
def spearman(a, b):
    r = lambda v: np.argsort(np.argsort(v)).astype(float); a, b = r(np.asarray(a)), r(np.asarray(b)); a -= a.mean(); b -= b.mean()
    return float((a * b).sum() / np.sqrt((a**2).sum() * (b**2).sum()))
out["spearman_distance_vs_model_error_all_cases"] = spearman([c[1] for c in per_case], [c[2] for c in per_case])
out["spearman_distance_vs_excess_error_all_cases"] = spearman([c[1] for c in per_case], [c[2] / c[3] for c in per_case])
out["n_cases"] = len(per_case); out["seconds"] = time.time() - t0
json.dump(out, open(sys.argv[1], "w"), indent=1); print(json.dumps(out, indent=1))
