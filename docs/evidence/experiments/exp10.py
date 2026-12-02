# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""Metamorphic (reference-free) audit of the user's VQ-VAE: x-translation is an exact symmetry of the data law. Does violating it predict true error? (read-only)"""
import sys, json, numpy as np, torch, h5py
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
sys.path.insert(0, REPO)
from models.vit_encoder import ViTEncoder
from models.vqvae import VQVAE
ck = torch.load(os.path.join(REPO, "outputs", "vit_physics", "checkpoints", "vqvae", "best.pt"), map_location="cpu", weights_only=True)
m = VQVAE(ViTEncoder(3, 8, 8, 128, 4, 4, 4.0, 64), 8, 512, 8, 0.25, 128, 64); m.load_state_dict(ck["model"]); m.eval().cuda()
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    x = np.stack([f["test"][k][:, ::10] for k in ("velocity_u", "velocity_v", "vorticity")], 2)          # 50 cases x 12 frames
B, T = x.shape[:2]; x = torch.from_numpy(x.reshape(-1, 3, 64, 64))
@torch.no_grad()
def f(a): return torch.cat([m(a[i:i + 64].cuda())["reconstruction"].cpu() for i in range(0, len(a), 64)])
nrm = lambda a: torch.sqrt((a.double()**2).sum((1, 2, 3)))
kx = np.fft.rfftfreq(64, 1 / 64); ky = np.fft.fftfreq(64, 1 / 64); KX, KY = np.meshgrid(kx, ky); mk = torch.tensor((np.abs(KX) <= 64 / 3) & (np.abs(KY) <= 64 / 3))
P = lambda a: torch.fft.irfft2(torch.fft.rfft2(a.double()) * mk, s=(64, 64)).float()
def spearman(p, q):
    """Rank correlation in torch only, so numpy never starts a second OpenMP runtime in this process."""
    r = lambda v: torch.argsort(torch.argsort(torch.as_tensor(v).double().flatten())).double()
    u, v = r(p), r(q); u, v = u - u.mean(), v - v.mean()
    return float((u * v).sum() / torch.sqrt((u**2).sum() * (v**2).sum()))
out = {}
y = f(x); err = nrm(y - x) / nrm(x); out["recon_relL2_vs_stored"] = float(err.mean())
xp = P(x); yp = f(xp); ep = nrm(yp - xp) / nrm(xp); out["recon_relL2_clean_input_vs_clean_reference"] = float(ep.mean())
out["output_change_when_debris_removed_from_input"] = float((nrm(yp - y) / nrm(y)).mean())
res = {}
for s in (1, 2, 4, 8, 16, 32):
    ys = torch.roll(f(torch.roll(x, s, -1)), -s, -1); ev = nrm(ys - y) / nrm(y)
    res[f"shift_x_{s}px"] = dict(equivariance_error=float(ev.mean()), spearman_with_true_error=spearman(ev, err))
for s in (4, 16):     # y-shift by the forcing period (16 px) is a symmetry, 4 px is not
    ys = torch.roll(f(torch.roll(x, s, -2)), -s, -2); ev = nrm(ys - y) / nrm(y); res[f"shift_y_{s}px ({'symmetry' if s == 16 else 'not a symmetry'})"] = dict(equivariance_error=float(ev.mean()), spearman_with_true_error=spearman(ev, err))
out["translation"] = res
# average of the signed orbit as an ensemble: does the spread track the error per frame and per pixel?
orb = torch.stack([torch.roll(f(torch.roll(x, s, -1)), -s, -1) for s in (0, 1, 3, 5, 7, 11, 13, 17)])
sp = orb.std(0); mean = orb.mean(0)
out["orbit_mean_relL2"] = float((nrm(mean - x) / nrm(x)).mean())
out["spearman_frame_spread_vs_error"] = spearman(nrm(sp), nrm(mean - x))
w = slice(2, 3); i = torch.randperm(sp[:, w].numel(), generator=torch.Generator().manual_seed(0))[:200000]
out["spearman_pixel_spread_vs_abs_error (vorticity)"] = spearman(sp[:, w].reshape(-1)[i], (mean - x)[:, w].abs().reshape(-1)[i])
rs, re_ = nrm(sp) / nrm(mean), nrm(mean - x) / nrm(x)
out["spearman_frame_RELATIVE_spread_vs_RELATIVE_error"] = spearman(rs, re_)
out["spearman_field_norm_vs_abs_error (confound check)"] = spearman(nrm(x), nrm(mean - x))
c = torch.arange(len(x)) // T; mn = lambda v: torch.stack([v[c == k].mean() for k in range(B)])
out["spearman_case_level (n=50 independent cases), relative"] = spearman(mn(rs), mn(re_))
json.dump(out, open("exp10.json", "w"), indent=1); print(json.dumps(out, indent=1))
