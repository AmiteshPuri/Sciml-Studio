# Evidence

Everything the design relies on, with a status for each claim.

- **Measured**: run on this machine on 2026-12-01, on your own data or code, read-only. Scripts and JSON results are in [`evidence/`](evidence/).
- **Verified**: read at the primary source on 2026-12-01 (paper abstract, package registry, dataset card, issue, source file).
- **Agent-measured**: run by a research agent on this machine. I read its output and script but did not re-run it.
- **Reported** or **inferred** is said explicitly where it applies.

Limits that apply to all measurements: one laptop, three small datasets, one checkpoint. They show that a problem exists and how large it is here. They do not establish how large it is everywhere.

---

## A. What your own data and code already show

### A1. The stored vorticity in `dataset.h5` is about a third numerical debris

Measured, `experiments/exp1.py`, `exp3.py`, `exp7.py`. Data: `spectral-patch-tokenization-1/data/dataset.h5`, test split.

| Check | Result |
| --- | --- |
| Enstrophy outside the 2/3 dealiasing band (50 trajectories, one frame each) | 12.9% |
| Relative L2 between the stored vorticity and its own projection onto the band the solver evolves | 0.345 (velocity: 0.038) |
| Residual of the **reference itself**, divided by rms(dw/dt), any time discretisation | 2.41 to 2.43 |
| Same residual after projection: 4th-order central / trapezoid / 2nd-order central / explicit Euler (the form in `physics/ns_residual.py`) | 0.0066 / 0.021 / 0.041 / 0.192 |
| `L_phys` (mean square residual, explicit Euler) of the reference, before and after projection | 151.3 and about 0.86 |
| My re-implementation of the solver from stored frame 0 against stored frame 1 | 1.8e-7, so the analysis operators match the generator |
| Fully dealiased solver from the projected frame against the projected next frame | 1.5e-7 |

**Cause.** `_rhs_hat` in `datasets/ns2d_solver.py` of the tokenisation study masks the *inputs* of the nonlinear product but not its output, and `fields_from_omega_hat` saves the full spectrum. Modes above the cutoff receive aliased products, are never fed back, and are written to disk. The torch solver has the same structure.

**Consequences.** In-band dynamics are correct. A *perfect* in-band model would still score 0.333 relative L2 on vorticity against the stored reference (192 test frames). Your VQ-VAE scores 0.502 against the stored reference and 0.400 against the projected one. The physics loss is dominated by the debris.

**Repair.** Projecting the stored fields recovers the fully dealiased solution exactly (1.5e-7). No simulation has to be re-run. This is a change to another repository, so it was not made here.

The divergence of the same data is 6e-7 relative. A divergence check passes perfectly on data that is one third debris, because velocity is derived from a streamfunction.

### A2. After removing the debris, the 64x64 reference is still 20% away from a 128x128 one

Measured, `exp6.py`, fully dealiased solver, float64, 24 trajectories, relative L2 of vorticity between a 64² and a 128² run from the same state.

| viscosity | 10 frames | 50 frames | 100 frames |
| --- | --- | --- | --- |
| 4e-3 | 0.016 | 0.022 | 0.024 |
| 1e-3 (your dataset) | 0.072 | 0.148 | **0.197** |
| 2.5e-4 | 0.119 | 0.283 | 0.437 |

The floor depends on the claim. "Emulates this 64² solver" has a floor near round-off. "Solves Navier-Stokes at this viscosity" has a floor of 20% at 100 steps. The platform must make the user pick one.

It also grows as viscosity falls, so an OOD reference generated at the same resolution is worse than the ID reference.

### A3. Chaos is not the limit on this dataset

Measured, `exp6b.py`. Twin runs separate at 0.335 ± 0.093 per time unit (sd over 24 trajectories). A 1% error would need about 254 frames to reach 30%. Rollouts of 100 frames are inside the predictable range, so trajectory metrics are legitimate there. The resolution floor in A2 is what binds.

### A4. The OOD degradation ratio moves even when no model is involved

Measured, `exp6.py`. Error at each viscosity divided by the error at 1e-3, for three predictors that have no training distribution.

| viscosity | persistence (10 / 50 frames) | coarse 32² solver (10 / 50) | twin with 1% initial error (10 / 50) |
| --- | --- | --- | --- |
| 4e-3 | 0.71 / 0.92 | 0.59 / 0.50 | 0.82 / 0.55 |
| 5e-4 | 1.10 / 1.02 | 1.11 / 1.14 | 1.13 / 1.31 |
| 2.5e-4 | 1.18 / 1.03 | 1.18 / 1.23 | 1.28 / 1.67 |

So `E_OOD / E_ID = 1.3` for half the viscosity is consistent with no generalisation failure at all, and a ratio below 1 is not evidence of robustness. The ratio needs a difficulty control computed at the same shift.

### A5. Metrics have blind spots, and some rank predictors in the wrong order

Measured, `exp4.py`. Fourteen known defects (and a perfect copy as control) were applied to clean reference trajectories (50 cases, 101 frames) and scored. Full table in `exp4.json`. Selected rows:

| Defect | rel. L2 (w) | repo's log-spectral distance | log-spectral, band 1-21 | residual / floor | divergence | worst case | 
| --- | --- | --- | --- | --- | --- | --- |
| +0.01 mean bias (0.5% of std) | 0.005 | **4.21** | 1e-7 | 1.0 | 5e-7 | 0.007 |
| white noise, 5% of std | 0.051 | 7.42 | 0.018 | 40.8 | 5e-7 | 0.071 |
| frozen field (persistence) | 0.976 | **0.51** | 0.40 | 40.3 | 5e-7 | 1.12 |
| wrong trajectory, same statistics | **1.41** | 0.57 | 0.51 | **1.0** | 5e-7 | 1.81 |
| mirror image | 1.29 | 0.018 | 2e-7 | 102 | 5e-7 | 1.47 |
| one-pixel shift | 0.427 | 0.018 | 2e-7 | 1.0 | 5e-7 | 0.578 |
| compressible 5% noise in (u, v) only | **0.000** | 0 | 0 | 3.3 | 0.208 | 0.000 |
| 1 case in 50 drifts late | 0.003 | 0.006 | 0.006 | 4.3 | 5e-7 | **0.162** |

- The log-spectral distance in `evaluation/rollout_eval.py` includes the k = 0 bin, whose reference power is about 1e-7. It scores a 0.5% bias as 8 times worse than a frozen field.
- An entirely wrong trajectory has a physics residual exactly at the floor.
- A one-pixel registration error costs 43% relative L2.
- The divergence diagnostic moves for only one of the fourteen imperfect predictors tested.
- The mean and median miss the one case that diverges. The worst case finds it.

### A6. "Relative L2" is not one number

Measured, `exp4.py`. The same predictions (10-frame persistence) under six common definitions: 0.625, 0.626, 0.628, 0.585, 0.391, 0.258. For 1-frame persistence: 0.029 to 0.089, a factor of 3.1.

From your own recorded run `20261104-124516`: mean of per-pair ratios 0.0412 at k = 1, pooled ratio about 0.053 on the same predictions, a 30% difference. Your acceptance margin was 3%.

### A7. The statistical unit changes the error bar by one to two orders of magnitude

Measured, `exp5.py`, 5-frame persistence on 50 test trajectories.

- Standard error is 7.6 times too small if frames are treated as independent, and 89 times too small if pixels are.
- One trajectory of 115 frames carries about 2.6 independent frames.
- Pairing two similar predictors on the same cases reduces variance 338-fold (SE 0.0005 against 0.0086).

### A8. "90% coverage" has at least three meanings

Measured, `exp5.py`, `exp9.py`. Calibrated on 50 validation trajectories, tested on 50 others.

| Target | mean half-width | pixels inside | trajectories with at least 90% of pixels inside | trajectories fully inside |
| --- | --- | --- | --- | --- |
| pooled pixels (usual practice) | 1.33 | 89.9% | **56%** | 0% |
| per trajectory: 90% of the field, for 90% of trajectories | 1.50 (+13%) | 92.6% | 82% | 0% |
| simultaneous: every pixel and frame | 8.05 (+508%) | 100.0% | 100% | 94% |

With 50 calibration trajectories the realised coverage of a nominal 90% band ranges from 82.6% to 96.0% (5th to 95th percentile of Beta(46, 5)), so 82% is within expectation. The smallest n with a finite threshold is 9 for 90% and 19 for 95%.

### A9. Small ensembles look overconfident even when they are perfect

Measured, `exp2.py`. Coverage of the [2.5%, 97.5%] sample-quantile interval from a perfectly calibrated Gaussian ensemble of n members: 5 members 64%, 10 members 79%, 100 members 93.4%. A 100-sample run reporting 93% "95% coverage" is not underdispersed. A t-interval or a corrected spread-skill ratio gives the right answer at every n.

### A10. Agreement of the headline metric hides per-sample disagreement

Measured, `exp7.py`, your VQ-VAE checkpoint, 192 frames, RTX 5060, torch 2.13.

| Change | max field change | codebook indices changed | change in mean rel. L2 |
| --- | --- | --- | --- |
| repeat, same settings | 0 (bitwise) | 0 | 0 |
| batch size 64 to 1 | 1.6e-6 | 0 | 1e-6 % |
| GPU to CPU | 1.2e-6 | 0 | 5e-7 % |
| TF32 on | 0.103 | 0.3% | 0.001% |
| bf16 autocast | **0.176** | **4.6%** | 0.08% |

Precision must be part of a run's identity. Batch size can be recorded and tolerated.

### A11. Label-free symmetry checks carry real signal

Measured, `exp10.py`. Translation in x is an exact symmetry of this problem. The VQ-VAE violates it by 25 to 36%. The spread over an orbit of 8 shifts rank-correlates 0.71 with the true error across 50 independent cases (relative to relative). The raw value 0.85 was mostly a field-amplitude effect (amplitude alone gives 0.81), which is why the confound check belongs in the tool. Pixel-level correlation is weak, 0.13.

### A12. Your files do not describe themselves

Measured, `exp11.py`. Of 20 facts a physics-aware evaluation needs, the files and JSON sidecars carry 7 (`dataset.h5`), 4 (`ns.h5`) and 3 (`darcy.h5`). Grid registration, boundary conditions, axis order, governing equation, resolved band and target semantics are missing from all three. Your own `verify_physics.py` shows why registration matters: a half-cell offset alone costs 1.3e-2 on the Li et al. data.

### A13. Small defects in existing evaluation code (found by reading)

- `rollout_eval.py` computes the physics residual as a mean over the batch and writes that one value into every trajectory's row. Per-trajectory statistics on that column are invalid.
- `frequency_analysis.py` plots spectra against `k = 1..N`, but bin 0 is k = 0, so the axis is shifted by one.
- `compute_all_metrics` stacks velocity and vorticity in one norm. Their standard deviations differ by a factor of 3.8.

These are listed as evidence that metric code needs one tested home, not as criticism. The same class of bug existed in The Well's trainer (B5).

### A14. Distance from the training data detects a shift but does not predict error

Measured, `exp13.py`, NumPy only on the CPU (torch was blocked by Windows at the time, C17). Fully dealiased Kolmogorov flow at 64², trained at viscosity 1e-3 only (24 trajectories), tested at five viscosities with fresh seeds (12 trajectories each, 24 one-step pairs per trajectory). Distance: exact 5-nearest-neighbour distance to the training frames on standardised log energy spectra, which is what a flat FAISS index computes. Model: a per-mode linear one-step operator fitted on the training pairs.

| viscosity | mean distance | AUROC against in-distribution cases | model one-step error | persistence one-step error | model / persistence |
| --- | --- | --- | --- | --- | --- |
| 4e-3 | 18.8 | 1.00 | 0.041 | 0.041 | 1.02 |
| 2e-3 | 7.5 | 0.98 | 0.057 | 0.056 | 1.01 |
| 1e-3 (training regime) | 3.7 | | 0.076 | 0.076 | 1.01 |
| 5e-4 | 4.4 | 0.85 | 0.095 | 0.095 | 1.00 |
| 2.5e-4 | 6.9 | 0.98 | 0.114 | 0.114 | 1.00 |

- The distance flags every shifted regime (AUROC 0.85 to 1.00).
- Across all 60 test cases it correlates **negatively** with the model's error (Spearman -0.43): the far-away high-viscosity flows are easier. Against excess error (model over persistence) the correlation is weak (+0.30).
- Limit: this simple model is almost exactly persistence, so it shows nothing about how a real neural surrogate degrades. What it does show is that novelty and difficulty are different axes, and a single "OOD score" would mislead.

---

## B. What public sources show

| # | Finding | Source | Status |
| --- | --- | --- | --- |
| B1 | The Well `shear_flow` v1.0 on Hugging Face: about 80% of validation and test trajectories are exact copies of training trajectories | dataset card, warning dated October 2026 | Verified |
| B2 | The v2.0 fix still leaks: velocity and pressure do not depend on Schmidt number, and each (Re, Sc) pair was split separately | `the_well` issue 106, opened 2026-11-05 | Verified, and checked by range reads (agent-measured: 11 of 12 v1 test trajectories identical; 12 of 12 v2 velocities identical to a training trajectory at another Sc) |
| B3 | The Well checkpoints for `turbulent_radiative_layer_2D`: UNetConvNext 0.1931 against 0.1956 published and UNetClassic 0.2401 against 0.2418 reproduce. FNO scores 2.0035 against 0.5001 and TFNO 3.983 against 0.5016. Persistence scores 0.5755 | `the_well` issue 49, comment of 2026-11-05 | Verified that the comment says this. The numbers are a third party's |
| B4 | `rayleigh_benard` ships the wrong coordinate spacing (the fix was applied to x, the Chebyshev axis is y) | `the_well` issue, opened 2026-08-07, open | Verified |
| B5 | The Well's long-time validation metrics reflected only the last batch | `the_well` issue, closed 2026-02-13 | Verified |
| B6 | PDEBench Darcy labels differ from an exact solve of the same discrete problem by a mean nRMSE of 0.376 (beta 0.01), 0.164 (0.1), 0.034 (1), 0.003 (10, 100). The permeability fields are identical across all five beta files (48 of 48 samples) | range reads of DaRUS files; `experiments/exp12.py` | beta = 1 confirmed independently on your local copy (mean 0.0335, median 0.0023, worst 0.34, 64 samples). Other betas agent-measured |
| B6b | At beta = 1, a finite-volume solver that puts the zero wall value at the cell face instead of one cell outside scores 6.8% (arithmetic face coefficient) or 6.0% (harmonic) against the labels, worse than the best FNO (2.8%) | `experiments/exp12.py` | Measured. Your own 5.0% is in the same range |
| B7 | An independent re-run of PDEBench reproduces 21 of 26 published nRMSE values. One miss is 0.627 against 0.0059 | reproduction report, 2026-11-03 | Verified that the report says this |
| B8 | 79% (60 of 76) of papers claiming to beat a standard solver on a fluid PDE used a weak baseline. 94.8% (220 of 232) of sampled abstracts with results mention only positive ones | McGreivy and Hakim, arXiv 2407.07218 | Verified |
| B9 | Tuning alone beats the published FNO and TFNO baselines of The Well on 15 of 17 tasks | arXiv 2610.33967 | Verified (abstract) |
| B10 | PDE foundation models: full-horizon VRMSE exceeds short-horizon in 140 of 144 configurations, median amplification 2.04 | arXiv 2610.31935 | Verified (abstract) |
| B11 | Neural operators fail at zero-shot super-resolution and are susceptible to aliasing | arXiv 2510.06646 (ICLR) | Verified (abstract) |
| B12 | In linear advection, trained surrogates reproduce the training scheme's own amplitude and phase errors, more than 99.8% of the predicted imitation ceiling | arXiv 2610.09255 | Verified (abstract) |
| B13 | A lower residual selected the worse solution in 83% of matched pairs of PINN solvers | arXiv 2608.21683 | Verified (abstract) |
| B14 | Ensemble members that differ only by initialisation often account for the largest share of neural-operator variability (about 46,000 models trained) | arXiv 2611.31526 | Verified (abstract) |
| B15 | Coverage guarantees cannot in general be carried from one time to another in function space | arXiv 2611.08409 (NeurIPS 2026) | Verified (abstract) |
| B16 | A split-conformal band that contains at least a fraction 1-gamma of the field with probability 1-alpha, with Beta-distributed calibration-conditional coverage, is proved for neural operators | arXiv 2608.28515 | Verified (abstract) |
| B17 | Leakage or related errors documented in 41 papers from 30 fields, affecting 648 papers | Kapoor and Narayanan project page | Verified |
| B19 | On PDEBench Darcy the best FNO of a public re-evaluation has nRMSE 0.267, 0.118 and 0.028 at beta 0.01, 0.1 and 1. The label errors in B6 are larger in all three cases | model card of `pdebench-fno-audit/fno-weights` combined with B6 | Inferred by combining a verified card with agent-measured label errors on a different sample set |
| B18 | NASA-STD-7009B (models and simulations) was approved 2024-03-05 and is free to read. ASME's public VVUQ list has no published VVUQ 70 (machine learning) standard | NASA PDF, ASME page | Verified. Absence from the list is not proof that no draft exists |
| B20 | PDEBench FNO re-evaluation, test 13 (1D diffusion-reaction), predictions file at Hub commit b24308d2: it has no `initial_step` field, although the dataset card says every file has one. The stored per-sample scores match only when the first 10 frames are skipped (largest difference 1.9e-8); the weights card's usage example passes `init_step=5`. Its 256 grid points sit at (4i + 0.5)/1024, a stride-4 subsample of 1024 cell centres | `pdebench-fno-audit/fno-predictions` and `fno-weights` cards; SES S1 run | Measured on 2026-12-03 |
| B21 | On the same file, copying the last input frame (persistence) scores per-timestep nRMSE 3.42e-5; the re-evaluated FNO scores 3.45e-4, the published value, so it is 10.1 times worse than persistence and beats it in 1 case of 1000. In the median case the true field does not change after the inputs and is spatially uniform, so VRMSE is undefined there | SES S1 run, checked by an independent script | Measured on 2026-12-03 |

## C. What was measured about running this on Windows

| # | Question | Result | Status |
| --- | --- | --- | --- |
| C1 | Is native Python reliable here? | Smart App Control is on and blocks unsigned DLLs on cloud reputation, intermittently. Today it blocked `c10_cuda.dll` (conda env `pinns`), `torch\_C.pyd` (conda base), `h5.pyd` and `torch_cpu.dll` (Python 3.14). The two conda environments loaded normally later the same day | Measured, Windows Code Integrity log |
| C2 | Can one process hold everything? | conda MKL and pip torch load two OpenMP runtimes and abort (`OMP: Error #15`). The documented override may "silently produce incorrect results", so it was not used | Measured |
| C3 | Can one environment hold everything? | No. `the_well` 1.2.0 pins `fsspec==2024.10.0`; `nvidia-physicsnemo` 2.3.0 needs `fsspec>=2026.9.0`. zarr 3.4, scipy 1.18, pint and scoringrules need Python 3.12+; pyplaid and torch-uncertainty stop below 3.14; modelscan below 3.13 | Verified, PyPI metadata |
| C4 | Which Python fits the core? | 3.12 satisfies every core dependency shortlisted in [06-tools](06-tools.md), 3.13 all but modelscan. The three Pythons installed here are 3.11, 3.14 and 3.15 | Verified |
| C5 | Can a process tree be killed cleanly? | Plain terminate left 2 of 3 processes alive. A Windows Job Object killed all in 2 to 7 ms without admin rights and enforced a memory cap | Agent-measured, re-run and confirmed |
| C6 | Cost of crossing process and Python versions (256 MiB, 3.14 to 3.11) | two runs: shared memory 0.9 to 1.1 GB/s round trip, `.npy` memory map 0.3 to 0.4, stdin/stdout pipe 0.15 to 0.23, ping 26 to 38 µs | Agent-measured, re-run and confirmed |
| C7 | Small files on NTFS with the installed antivirus | 10,000 files of 32 KiB: 14 MB/s write. Twenty 16 MiB files: 545 MB/s. My own test: 2,459 small files/s | Agent-measured and measured |
| C8 | Is a hand-written SQLite lease queue enough? | 2,000 jobs, 4 workers, one killed while holding a 1 s lease, no heartbeat. 14 runs of about 1.8 s: every job finished in every run and the crashed job was always reclaimed. In 13 runs each job executed once. **In one run a live worker outlasted its lease and one job executed twice.** So the queue is at-least-once and needs heartbeats, fencing and idempotent commits | Agent-measured as "exactly once", corrected by re-running |
| C9 | Can a model be sandboxed natively on Windows Home? | Writes can be restricted (low integrity or write-restricted token) and CUDA still works. Reading your documents and using the network stay allowed. Windows Sandbox is not available on Home | Agent-measured; Microsoft docs verified |
| C10 | Is `torch.export` (`.pt2`) a safe exchange format? | No. A tampered archive ran code during `torch.export.load` in torch 2.8.0 and 2.13.0. A member check before loading catches it. safetensors stores complex64 correctly | Agent-measured with a harmless marker. Code execution re-run and confirmed in both versions |
| C11 | Does FNO export? | Yes, reload difference 0.0, dynamic batch works. Dynamic resolution fails in 2.8 and works in 2.13. AOTInductor fails on Windows without Triton | Agent-measured |
| C12 | Can a browser play fields smoothly? | Local HTTP to Node client, three variables per frame: 256² raw float32 53 fps, 512² uint8+zstd 109 fps, 512² raw float32 22 fps (simplest server). Faster servers reach 210 and 81 fps for float32 | Agent-measured, network and decode only, no drawing |
| C13 | Hashing cost | 0.5 GB/s SHA-256 on this machine: 6.5 s for `dataset.h5`, about 33 min per TB | Measured |
| C14 | SQLite location | The project folder is inside OneDrive. WAL needs all processes on one host and does not work on network filesystems (SQLite docs). Databases and stores must live outside synced folders | Verified; the risk for OneDrive is inferred |
| C15 | SFNO on Windows | `torch-harmonics` 0.9.x publishes Linux wheels only | Verified, PyPI |
| C16 | Can a static web page read Hub data directly? | Yes. A public dataset file answered a cross-origin range request with `206 Partial Content`, and the CDN copy of a large binary file returned `access-control-allow-origin: *` with the requested byte range. Preflight for the `range` header is allowed | Measured on 2026-12-02 |
| C17 | Is native Windows reliable for compute here? | No, on this machine. On 2026-12-02 Smart App Control blocked torch in the conda base environment (`caffe2_nvrtc.dll`, then `_C`), torch in `pinns` (`asmjit.dll`), a freshly installed NumPy (`_umath_linalg`), and FAISS (`_swigfaiss`) in a new environment. Retrying did not help within minutes. These libraries loaded the day before | Measured, Windows Code Integrity log |
| C18 | What does the Hub host for free? | Static Spaces are free for everyone. Gradio and Docker Spaces need a paid plan to create; free accounts in good standing can host 2 ZeroGPU Spaces. Spaces have 16 GB RAM, 2 CPU cores and 50 GB non-persistent disk by default. Jobs need a positive credit balance | Verified, Hub documentation |
| C19 | Does PhysicsNeMo run on Windows? | Its CUDA 12 backend is Linux-only (README). The basic install uses PyPI's default PyTorch and is a pure-Python wheel; whether it works on Windows was not tested | Verified README; install not tested |
| C20 | Can a product use the name OpenFOAM? | OpenCFD's policy: the marks may be used only to refer to its software; not in names of goods or services without a written licence, not in company or domain names, not shortened or recapitalised, and without implying endorsement. Its guidelines discourage names such as `hydrostaticFoam` | Verified, OpenCFD pages |

## D. Closest existing work

| Tool | What it already does | What it does not do |
| --- | --- | --- |
| **NVIDIA PhysicsNeMo-CFD** (Apache-2.0, pushed 2026-11-19) | Config-driven benchmark harness with pluggable `CFDModel` wrappers, `DatasetAdapter`s, metrics and report visuals. UQ through one `FieldDistribution` contract with declared method kind. Force, spectral and residual metrics. Focus on external aerodynamics meshes | From its README and guides (not an exhaustive code audit): no time-dependent rollouts with trajectory statistics, validity rules, reference floors or shift protocols. PhysicsNeMo removed automatic OK/WARN/REJECT labels: the policy is left to each recipe. Runs inside PhysicsNeMo's environment |
| **PDECheck** (MIT, v0.3.3, created June 2026, 3 stars) | Audits callable propagators or saved predictions: relative L2, semigroup composition, generators, residuals, with applicability and missing prerequisites recorded. Kernels checked on manufactured defects | Uniform grids only (stated in its limitations). No UQ, OOD protocol, dataset audit, mesh support, viewer or registry found in its paper |
| **PINNeAPPle** (Apache-2.0, v0.7.0, 2026-10) | Very broad toolkit (PINNs, operators, OpenFOAM, serving) with a "trust layer" that checks residuals and declared assumptions per prediction | A neutral, model-independent evaluation record. It trains and serves the models it judges |
| **Earth2Studio 1.0 / WeatherBench-X / scores** | Excellent for weather: stored-forecast evaluation, ensembles, chunked metrics | PDE and CFD data, meshes, solver references |
| **The Well, PDEBench, APEBench, RealPDEBench, CFDBench, AeroZoo** | Fixed datasets, baselines, metrics | Arbitrary user data and models, validity checking |
| **geo-eval-harness, Inspect AI, lm-evaluation-harness** | Mature harness architecture in other fields: tasks, adapters, caching, log viewers | Physics |
| **StatClaim, Tacet** (2026) | Languages that type-check statistical claims and refuse unaffordable ones | Physics, fields, references |
| **Domain-validity-gated metamorphic testing** (arXiv 2606.17529) | Admits a symmetry test only when its tolerance dominates the numerical floor, with a claim ledger | A general evaluation platform |

Conclusion, stated plainly: **almost no single idea in this design is new. Most have a 2026 paper. What does not exist is one maintained, model-neutral tool that applies them by default to a researcher's own data and leaves behind a record that can be checked.**
