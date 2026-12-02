import json, re, sys
sys.path.insert(0, ".")
src = open("exp6.py", encoding="utf-8").read().split("out = {}; t0 = time.time()")[0]
exec(compile(src, "exp6_head", "exec"))
out = {}
for line in open(sys.argv[1], encoding="utf-8"):
    m = re.match(r"(nu=[0-9.e-]+) (\{.*\}) \[", line)
    if m: out[m.group(1)] = json.loads(m.group(2))
base = out["nu=0.001"]
out["ratio_vs_nu_0.001_no_model_involved"] = {k: {h: {m: round(v[h][m] / base[h][m], 2) for m in ("persistence", "coarse32_solver", "twin_1pct")} for h in ("h10", "h25", "h50")} for k, v in list(out.items())}
B = 24; w0 = grf(B, 64, 7); R = S(64, 1e-3); h = R.step(torch.fft.rfft2(w0) * R.m, 2000)
n = torch.fft.rfft2(torch.randn(B, 64, 64, device=dev, dtype=D, generator=torch.Generator(device=dev).manual_seed(3))) * (R.K2 <= 64)
p = h + n * (1e-7 * R.phys(h).std() / R.phys(n).std()); gr = []
for fr in range(300):
    h, p = R.step(h, 20), R.step(p, 20); gr.append(rel(R.phys(p), R.phys(h)))
lg = torch.log(torch.stack(gr)); t = torch.arange(1, 301, device=dev, dtype=D) * 0.04
a, b = slice(50, 250), None
tt = t[a] - t[a].mean(); lam = (tt[:, None] * (lg[a] - lg[a].mean(0))).sum(0) / (tt**2).sum()
out["growth_rate"] = dict(mean=float(lam.mean()), sd=float(lam.std()), e_folding_time=float(1 / lam.mean()), final_relerr_mean=float(torch.exp(lg[-1]).mean()),
                          time_for_1pct_to_reach_30pct=float(np.log(30.) / float(lam.mean())), frames_for_1pct_to_reach_30pct=float(np.log(30.) / float(lam.mean()) / 0.04))
json.dump(out, open("exp6.json", "w"), indent=1)
print(json.dumps(out["ratio_vs_nu_0.001_no_model_involved"], indent=0)); print(out["growth_rate"])
