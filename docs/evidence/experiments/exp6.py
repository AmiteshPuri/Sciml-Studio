"""E8: is E_OOD/E_ID confounded by intrinsic difficulty? E9: predictability ceiling (twin runs) and resolution floor. Fully dealiased solver, float64."""
import json, time, numpy as np, torch
dev = torch.device("cuda"); D = torch.float64
def grids(N):
    kx = torch.fft.rfftfreq(N, 1.0 / N, device=dev, dtype=D); ky = torch.fft.fftfreq(N, 1.0 / N, device=dev, dtype=D)
    KY, KX = torch.meshgrid(ky, kx, indexing="ij"); K2 = KX**2 + KY**2
    m = ((KX.abs() <= N / 3) & (KY.abs() <= N / 3)).to(D)
    y = torch.arange(N, device=dev, dtype=D) * 2 * np.pi / N
    f = torch.fft.rfft2(torch.cos(4 * y)[:, None].expand(N, N).contiguous()) * m
    return KX, KY, K2, torch.where(K2 == 0, torch.ones_like(K2), K2), m, f
class S:
    def __init__(s, N, nu, dt=2e-3): s.N, s.nu, s.dt = N, nu, dt; s.KX, s.KY, s.K2, s.K2s, s.m, s.f = grids(N)
    def rhs(s, h):
        h = h * s.m; psi = h / s.K2s; psi[..., 0, 0] = 0
        i = lambda a: torch.fft.irfft2(a, s=(s.N, s.N))
        nl = torch.fft.rfft2(i(1j * s.KY * psi) * i(1j * s.KX * h) + i(-1j * s.KX * psi) * i(1j * s.KY * h)) * s.m
        return -nl - s.nu * s.K2 * h + s.f
    def step(s, h, n):
        for _ in range(n):
            dt = s.dt; k1 = s.rhs(h); k2 = s.rhs(h + dt / 2 * k1); k3 = s.rhs(h + dt / 2 * k2); k4 = s.rhs(h + dt * k3)
            h = h + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        return h
    def phys(s, h): return torch.fft.irfft2(h, s=(s.N, s.N))
def resample(h, N, M):
    """Spectral truncation/padding N -> M of an rfft2 array (amplitude preserving)."""
    K = min(N, M) // 2 - 1; o = torch.zeros(*h.shape[:-2], M, M // 2 + 1, dtype=h.dtype, device=h.device)
    o[..., :K + 1, :K + 1] = h[..., :K + 1, :K + 1]; o[..., -K:, :K + 1] = h[..., -K:, :K + 1]
    return o * (M * M) / (N * N)
def grf(B, N, seed):
    r = np.random.default_rng(seed); kx = np.fft.rfftfreq(N, 1 / N); ky = np.fft.fftfreq(N, 1 / N); KX, KY = np.meshgrid(kx, ky)
    c = (r.normal(size=(B, N, N // 2 + 1)) + 1j * r.normal(size=(B, N, N // 2 + 1))) * np.sqrt((KX**2 + KY**2 + 9.0)**-2.0)
    c[:, 0, 0] = 0; f = np.fft.irfft2(c, s=(N, N)); f *= 1.5 / f.std((-1, -2), keepdims=True)
    return torch.tensor(f, device=dev, dtype=D)
rel = lambda a, b: (torch.sqrt(((a - b)**2).sum((-1, -2))) / torch.sqrt((b**2).sum((-1, -2))))
out = {}; t0 = time.time(); B = 24
w0 = grf(B, 64, 7)
for nu in (4e-3, 2e-3, 1e-3, 5e-4, 2.5e-4):
    R = S(128, nu); h = resample(torch.fft.rfft2(w0), 64, 128); h = R.step(h, 2000)     # reference at 128^2
    C = S(64, nu); q = resample(h, 128, 64) * C.m                                      # candidate reference at the repo's 64^2
    Z = S(32, nu); z = resample(h, 128, 32) * Z.m                                      # classical coarse solver as a baseline "surrogate"
    g = torch.Generator(device=dev).manual_seed(0)
    noise = torch.fft.rfft2(torch.randn(B, 128, 128, device=dev, dtype=D, generator=g)) * (R.K2 <= 64)
    ph = R.phys(h); nz = R.phys(noise); pert = 0.01 * ph.std((-1, -2), keepdim=True) / nz.std((-1, -2), keepdim=True)
    tw = h + noise * pert                                                              # twin: 1% perturbation of the initial state
    start = R.phys(h); rec = {}
    sp = (torch.fft.rfft2(R.phys(h)).abs()**2); rec["enstrophy_share_k>21_at_128"] = float(sp[..., (R.K2 > 21**2)].sum() / sp.sum())
    rec["eddy_turnover"] = float(1 / R.phys(h).std())
    for fr in range(1, 101):
        h, q, z, tw = R.step(h, 20), C.step(q, 20), Z.step(z, 20), R.step(tw, 20)
        if fr in (1, 5, 10, 25, 50, 100):
            ref = R.phys(h); ref64 = C.phys(resample(h, 128, 64) * C.m); ref32 = Z.phys(resample(h, 128, 32) * Z.m)
            rec[f"h{fr}"] = dict(persistence=float(rel(start, ref).mean()), coarse32_solver=float(rel(Z.phys(z), ref32).mean()),
                                 twin_1pct=float(rel(R.phys(tw), ref).mean()), solver64_vs_128=float(rel(C.phys(q), ref64).mean()))
    out[f"nu={nu:g}"] = rec; print(f"nu={nu:g}", json.dumps(rec), f"[{time.time()-t0:.0f}s]", flush=True)
base = out["nu=0.001"]
out["degradation_ratio_vs_nu_1e-3 (no model involved)"] = {k: {h: {m: round(out[k][h][m] / base[h][m], 2) for m in ("persistence", "coarse32_solver", "twin_1pct")} for h in ("h10", "h25", "h50")} for k in out if k.startswith("nu=")}
print(json.dumps(out["degradation_ratio_vs_nu_1e-3 (no model involved)"], indent=1))
# E9: leading growth rate by a small-perturbation twin at nu=1e-3
R = S(64, 1e-3); h = R.step(torch.fft.rfft2(w0) * R.m, 2000)
n = torch.fft.rfft2(torch.randn(B, 64, 64, device=dev, dtype=D, generator=torch.Generator(device=dev).manual_seed(3))) * (R.K2 <= 64)
p = h + n * (1e-7 * R.phys(h).std() / R.phys(n).std()); gr = []
for fr in range(1, 301):
    h, p = R.step(h, 20), R.step(p, 20); gr.append(rel(R.phys(p), R.phys(h)).cpu().numpy())
gr = np.array(gr); lg = np.log(gr); t = np.arange(1, 301) * 0.04
win = slice(50, 250); lam = np.array([np.polyfit(t[win], lg[win, b], 1)[0] for b in range(B)])
out["lyapunov"] = dict(mean=float(lam.mean()), sd=float(lam.std()), lyapunov_time=float(1 / lam.mean()), final_relerr_mean=float(gr[-1].mean()),
    frames_for_1pct_to_reach_30pct=float(np.log(30) / lam.mean() / 0.04))
print(out["lyapunov"]); out["elapsed_s"] = time.time() - t0
json.dump(out, open("exp6.json", "w"), indent=1)
