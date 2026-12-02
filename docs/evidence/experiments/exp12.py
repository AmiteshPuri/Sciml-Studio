# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""Independent check of B6 at beta = 1 on the local PDEBench Darcy copy: is the stored u the steady solution of the discrete problem? (read-only, no network)"""
import json, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla
z = np.load(os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "ijepa-pde", "data", "raw", "darcy", "rg_000.npz")); print({k: z[k].shape for k in z.files})
ka = "a" if "a" in z.files else z.files[0]; ku = "u" if "u" in z.files else z.files[1]
A, U = z[ka][:64].astype(np.float64).reshape(-1, 128, 128), z[ku][:64].astype(np.float64).reshape(-1, 128, 128)
n = 128; dx = 1.0 / n; I = np.arange(n * n).reshape(n, n)
def solve(nu, face, wall):
    p = np.pad(nu, 1, mode="edge")
    f = (lambda a, b: .5 * (a + b)) if face == "arith" else (lambda a, b: 2 * a * b / (a + b))
    ax, ay = f(p[1:, 1:-1], p[:-1, 1:-1]) / dx**2, f(p[1:-1, 1:], p[1:-1, :-1]) / dx**2
    if wall == "face": ax[[0, -1]] *= 2; ay[:, [0, -1]] *= 2        # zero value at the wall face instead of one cell outside
    d = (ax[:-1] + ax[1:] + ay[:, :-1] + ay[:, 1:]).ravel()
    r = [I.ravel(), I[1:].ravel(), I[:-1].ravel(), I[:, 1:].ravel(), I[:, :-1].ravel()]
    c = [I.ravel(), I[:-1].ravel(), I[1:].ravel(), I[:, :-1].ravel(), I[:, 1:].ravel()]
    v = [d, -ax[1:-1].ravel(), -ax[1:-1].ravel(), -ay[:, 1:-1].ravel(), -ay[:, 1:-1].ravel()]
    M = sp.csc_matrix((np.concatenate(v), (np.concatenate(r), np.concatenate(c))), shape=(n * n, n * n)); return sla.spsolve(M, np.ones(n * n)).reshape(n, n), M
nrm = lambda a: np.sqrt((a**2).mean((-1, -2))); out = {}
for face in ("arith", "harm"):
    for wall in ("ghost", "face"):
        S = []; R = []
        for a, u in zip(A, U):
            s, M = solve(a, face, wall); S.append(s); R.append(np.sqrt(((M @ u.ravel() - 1)**2).mean()))
        e = nrm(U - np.stack(S)) / nrm(U); out[f"{face}/{wall}"] = dict(mean=float(e.mean()), median=float(np.median(e)), p90=float(np.quantile(e, .9)), max=float(e.max()), frac_gt_1pct=float((e > .01).mean()), residual_rms_over_source=float(np.mean(R)))
json.dump(out, open("exp12.json", "w"), indent=1); print(json.dumps(out, indent=1))
