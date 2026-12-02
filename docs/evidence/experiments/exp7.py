# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""E12: how reproducible is inference of the user's own VQ-VAE checkpoint across device, batch size, precision? (read-only)"""
import sys, json, time, numpy as np, torch, h5py
REPO = os.path.join(os.environ.get("SES_EVIDENCE_ROOT", "."), "spectral-patch-tokenization-1")
sys.path.insert(0, REPO)
from models.vit_encoder import ViTEncoder
from models.vqvae import VQVAE
out = {"torch": torch.__version__, "gpu": torch.cuda.get_device_name(0)}
p = os.path.join(REPO, "outputs", "vit_physics", "checkpoints", "vqvae", "best.pt")
try:
    ck = torch.load(p, map_location="cpu", weights_only=True); out["weights_only_load"] = "works"
except Exception as e:
    out["weights_only_load"] = f"fails: {type(e).__name__}: {str(e)[:160]}"; raise SystemExit(json.dumps(out))
out["ckpt_keys"] = list(ck.keys()); out["epoch"] = ck.get("epoch"); out["val_loss"] = ck.get("val_loss")
model = VQVAE(ViTEncoder(3, 8, 8, 128, 4, 4, 4.0, 64), 8, 512, 8, 0.25, 128, 64)
out["load_state"] = str(model.load_state_dict(ck["model"], strict=True)); model.eval()
out["params"] = sum(x.numel() for x in model.parameters())
with h5py.File(os.path.join(REPO, "data", "dataset.h5"), "r") as f:
    x = np.stack([f["test"][k][:16, ::10] for k in ("velocity_u", "velocity_v", "vorticity")], 2).reshape(-1, 3, 64, 64)
x = torch.from_numpy(x); out["n_frames"] = len(x)
rel = lambda a: float((torch.sqrt(((a.double() - x.double())**2).sum((1, 2, 3))) / torch.sqrt((x.double()**2).sum((1, 2, 3)))).mean())
@torch.no_grad()
def run(dev, bs, amp=None, tf32=False):
    torch.set_float32_matmul_precision("high" if tf32 else "highest"); torch.backends.cuda.matmul.allow_tf32 = tf32; torch.backends.cudnn.allow_tf32 = tf32
    m = model.to(dev); o, idx = [], []
    for i in range(0, len(x), bs):
        with torch.autocast(dev, dtype=amp or torch.bfloat16, enabled=amp is not None):
            r = m(x[i:i + bs].to(dev)); o.append(r["reconstruction"].float().cpu()); idx.append(r["encoding_indices"].cpu())
    return torch.cat(o), torch.cat(idx)
base, bi = run("cuda", 64); out["relL2_base(gpu,bs64,fp32)"] = rel(base)
cfg = {"gpu bs64 repeat": ("cuda", 64), "gpu bs1": ("cuda", 1), "gpu bs17": ("cuda", 17), "cpu bs64": ("cpu", 64), "gpu bs64 tf32": ("cuda", 64, None, True),
       "gpu bs64 bf16 autocast": ("cuda", 64, torch.bfloat16), "gpu bs64 fp16 autocast": ("cuda", 64, torch.float16)}
res = {}
for k, a in cfg.items():
    r, i = run(*a); per = (torch.sqrt(((r - base)**2).sum((1, 2, 3))) / torch.sqrt((base**2).sum((1, 2, 3))))
    res[k] = dict(bitwise_equal=bool(torch.equal(r, base)), mean_rel_field_change=float(per.mean()), max_rel_field_change=float(per.max()),
                  codebook_indices_changed=float((i != bi).float().mean()), metric=rel(r), metric_change_pct=100 * (rel(r) / rel(base) - 1))
out["variants"] = res
# how much of the reconstruction error is the out-of-band debris in the reference?
kx = np.fft.rfftfreq(64, 1 / 64); ky = np.fft.fftfreq(64, 1 / 64); KX, KY = np.meshgrid(kx, ky); mk = torch.tensor((np.abs(KX) <= 64 / 3) & (np.abs(KY) <= 64 / 3))
P = lambda a: torch.fft.irfft2(torch.fft.rfft2(a.double()) * mk, s=(64, 64))
w, wr = x[:, 2].double(), base[:, 2].double()
n = lambda a: torch.sqrt((a**2).sum((-1, -2)))
out["vorticity_relL2_vs_stored_reference"] = float((n(wr - w) / n(w)).mean())
out["vorticity_relL2_vs_projected_reference"] = float((n(wr - P(w)) / n(P(w))).mean())
out["relL2_of_a_PERFECT_in_band_model_vs_stored_reference"] = float((n(P(w) - w) / n(w)).mean())
json.dump(out, open("exp7.json", "w"), indent=1); print(json.dumps(out, indent=1))
