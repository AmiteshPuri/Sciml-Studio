# Data, checkpoints and demonstrators

Sizes and licences were read from Hugging Face, DaRUS and Zenodo on 2026-12-01 (snapshot and notes in [`evidence/registry/`](evidence/registry/)). Nothing was downloaded beyond small range reads.

## 1. Recommended first set

Small, licensed, and each tests something different.

| Order | What | Why it is first | Size needed | Licence |
| --- | --- | --- | --- | --- |
| 1 | Generated 1D advection-diffusion and 2D Taylor-Green | exact solutions, tests the evaluator | none | own |
| 2 | Your `dataset.h5`, projected to version 2 | real use, known defect (A1) | on disk | own |
| 3 | Your `ns.h5` (Li et al. regenerated) and `darcy.h5` | real use, published FNO context | on disk | CC BY 4.0 |
| 4 | `pdebench-fno-audit/fno-predictions` | stored predictions **with** targets and per-sample scores: tests bring-your-own-predictions with no model at all | 17.6 GB in all, start with one 1D file | MIT |
| 5 | Darcy 2D, Li et al., Zenodo 12784353 | matches a small FNO checkpoint with a test vector | 94 MB (32²) to 374 MB (128²) | CC BY 4.0 |
| 6 | The Well `turbulent_radiative_layer_2D`, test split | real 2D turbulence, published numbers that reproduce | 0.98 GB, 9 files | CC BY 4.0 |
| 7 | MeshGraphNets `cylinder_flow` | the mesh modality | 1.8 GB (stride-8 train and validation copy), test split separately | Apache-2.0 for that copy |

## 2. Verified-entry candidates

An entry becomes *verified* only when SES reproduces the number on the stated split from a pinned revision. Until then it is *listed*.

| # | Model | Data | Number to reproduce | Format and size | Licence of weights | Notes |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | stored predictions, PDEBench FNO re-evaluation | same repository | per-test nRMSE on its card, for example 4.68e-3 (advection, beta 1.0), 1.41e-3 (Burgers, nu 0.1) | npz | MIT | No model needed. Its `per_sample` is the global variant: a good test of metric ids |
| 2 | `zenteiq-ai/scirex-fno-darcy` | Zenodo 12784353, 85² | 1.109% relative L2, 200 test samples | safetensors, 11 MB, with `sample.safetensors` (input and expected output) | Apache-2.0 | JAX host, Python below 3.13, library LGPL. Tests a second framework |
| 3 | `polymathic-ai/UNetConvNext-turbulent_radiative_layer_2D` | The Well test split | 0.1956 published, 0.1931 [0.1885, 0.1975] by a third party. Persistence 0.5755 | safetensors, about 75 MB | none stated | Do not redistribute |
| 4 | `polymathic-ai/UNetClassic-turbulent_radiative_layer_2D` | same | 0.2418 published, 0.2401 by a third party | safetensors | none stated | |
| 5 | `polymathic-ai/FNO-turbulent_radiative_layer_2D` | same | 0.5001 published, **2.0035** by a third party | safetensors | none stated | Negative entry: shows what "does not reproduce" looks like |
| 6 | `ketiswp/meshgraphnet-hf` | `cylinder_flow`, 100 test trajectories | RMSE x1e-3: 2.35 (1 step), 6.67 (50 steps), 55.83 (all 600) | safetensors, 9.4 MB, custom code | Apache-2.0 | Mesh modality. Custom code, so tier T3 until reviewed |
| 7 | `pdebench-fno-audit/fno-weights` | PDEBench (DaRUS) | per-test nRMSE on the card, with two extra seeds for four tests | `.pt`, tensor-only, loads with `weights_only=True`, 0.29 GB | MIT | The seed ablation is exactly what rule T008 asks for |
| 8 | PDEBench pretrained models, DaRUS 2987 | DaRUS 2986 | 21 of 26 published values were reproduced independently | `.pt` in archives, 4.1 GB | CC BY 4.0 | Data versions matter (a generator bug was fixed in 2023) |
| 9 | `BGLab/DeepONet-FlowBench-FPO` | FlowBench, 1.44 GB per npz | about 5% relative L2, one step | Lightning `.ckpt`, 19 MB each | MIT | The DeepONet weights with matching public data that could be confirmed. FlowBench is CC BY-NC |
| 10 | your VQ-VAE, 15 epochs | your test split | 0.480 (192 frames, version 1 data) | `.pt`, `weights_only` loads | own | Reproduced here, bitwise, on repeat |

## 3. A floor that changes how to read a benchmark

PDEBench Darcy, forcing beta. Label error is the mean nRMSE of the stored solution against an exact solve of the same discrete problem (64 test samples, agent-measured, B6). Model error is the best FNO on the re-evaluation card above. Putting the two side by side is my inference, and the two use different sample sets.

| beta | label error | best FNO nRMSE | reading |
| --- | --- | --- | --- |
| 0.01 | 0.376 | 0.267 | model error is **below** the error of the labels |
| 0.1 | 0.164 | 0.118 | below |
| 1 | 0.034 | 0.028 | below |
| 10 | 0.0025 | 0.0115 | resolvable |
| 100 | 0.0032 | 0.0095 | resolvable |

For three of the five files, ranking models ranks how well they imitate an unconverged time-marching solve.

## 4. Dataset register

| Dataset | Size | Format | Licence | Shift axes without new simulation | Known problems |
| --- | --- | --- | --- | --- | --- |
| PDEBench (DaRUS 2986, v8) | 3.9 TB, 336 files | HDF5 | CC BY 4.0 | one parameter per PDE | Darcy labels (above), same permeability in all beta files, reports of time-scaling and float32 issues |
| The Well | 15 TB, 16 physics | HDF5 | CC BY 4.0 for most, some tags missing | varies by set | `shear_flow` leakage in v1 and v2 (B1, B2), `rayleigh_benard` coordinates (B4), `hf://` streaming broken on Windows in 1.2.0 |
| APEBench / Exponax | generated | arrays | MIT | any coefficient, difficulty scaled | APEBench package last released 2024-11 |
| PDEArena NS conditioned | 82 GB | HDF5 | MIT | buoyancy | |
| RealPDEBench | 783 GB (cylinder real: 36 GB) | Arrow | CC BY-NC 4.0 | 10 in-range and 10 out-of-range Reynolds numbers, measured data | data non-commercial |
| CFDBench | 14 GB | zip of npy | Apache-2.0 (Hub card) | boundary, property, geometry splits built in | repository states no licence |
| AirfRANS (PLAID remeshed) | 0.6 GB | Parquet, PLAID | ODbL | Reynolds, angle of attack splits | share-alike database licence |
| PLAID `2D_profile`, `Tensile2d`, `VKI-LS59`, `Rotor37` | 0.4 to 4 GB | Parquet, PLAID | CC BY-SA 4.0 | held-out test targets by design | Python below 3.14 for `pyplaid` |
| MeshGraphNets cylinder, airfoil | 1.8 to 16 GB | HDF5, npy, TFRecord copies | Apache-2.0, MIT or "other" depending on the copy | inlet speed and radius in the data | choose one copy and pin it |
| FlowBench | 1.7 TB, 1.4 GB per file | npz | CC BY-NC 4.0 | geometry families | large files |
| `scaomath` and `sloeschcke` Navier-Stokes sets on the Hub | 87 and 51 GB | pt, HDF5 | MIT (Hub card) | Reynolds | confirm provenance before use |
| PDE-OBS | 251 GB | HDF5 with per-file SHA-256 | CC BY 4.0 | observation patterns | new, 2026 |
| AhmedML, WindsorML, DrivAerML | 3.1, 4.0, 15.8 TB | VTK | CC BY-SA 4.0 | geometry | out of v1 |
| AeroZoo, HiLiftAeroML (NVIDIA) | 1.5 and 66.9 TB | tar, tgz | CC BY 4.0 | geometry, conditions | out of v1 |

## 5. Contamination

A platform that calls a result "zero-shot" must know this table.

| Model | Trained on, according to its card | So it cannot be called out-of-distribution on |
| --- | --- | --- |
| Walrus | 15 datasets of The Well, plus FlowBench | those |
| Poseidon T/B/L | its own compressible and incompressible sets (camlab), CC BY-NC | those and near relatives |
| The Well baselines | the dataset in their name | that dataset |
| `scirex-fno-darcy` | Li et al. Darcy, 1,000 samples | that distribution |
| MeshGraphNet (entry 6) | `cylinder_flow` train split | cylinder flow in its parameter range |
| your VQ-VAE | `dataset.h5` train split, version 1 | that distribution, and note it learned the debris |

Unknown lineage is written as unknown, and generalisation claims are then blocked by rule T006 or T005.

## 6. Demonstrators, revised

**D0. 1D advection-diffusion** (slice 1). Exact solution. Peclet ladder. Canaries. Purpose: prove the evaluator.

**D1. 2D Navier-Stokes, grid, time-dependent** (slices 2 to 5). Data: your projected set plus a regenerated viscosity ladder {4e-3, 2e-3, 1e-3, 5e-4, 2.5e-4} at a resolution that passes the audit at each step. At 64² and 1e-3 the floor is already 20% at 100 frames, so the references need 128² or more. The five-viscosity experiment at 128², 24 trajectories, 8 units of time took about 6 minutes on this GPU in float64, so a 500-trajectory ladder is hours, not days. Models: your VQ-VAE with DiT, a small FNO trained locally, coarse solvers, persistence. Uncertainty: DiT samples and a five-member FNO ensemble.

**D2. Darcy, grid, steady** (slice 5). Data: Li et al. (Zenodo) as in-distribution. Shifts generated with a finite-volume or scikit-fem host: contrast, correlation length, boundary values, an L-shaped domain. Not beta, which is linear and therefore trivial. Models: the scirex FNO and a DeepONet trained locally (no matching public DeepONet checkpoint could be confirmed).

**D3. Cylinder wake, mesh, time-dependent** (slice 8). Data: MeshGraphNets `cylinder_flow`, later your own OpenFOAM cases from the learning track. Model: entry 6. Quantities of interest: drag, lift, Strouhal number.

D1 and D3 together satisfy "two dataset modalities". A and B of the brief did not.

## 7. Metadata standards

| Standard | Covers | Missing for this purpose |
| --- | --- | --- |
| CF conventions | axes, units, coordinates, cell methods | solver, reference error, independent unit |
| Croissant (with RAI fields) | files, fields, splits, licence, provenance | physics, grids, floors |
| PLAID data model | meshes, fields, scalars, splits, problem definition | reference error, resolved band |
| CGNS, VTKHDF | meshes and solutions | evaluation semantics |
| RO-Crate, Process Run Crate | run provenance and packaging | metric definitions |
| Hugging Face cards | discovery, licence, lineage tags | everything numerical |
| MLmodel signature, ONNX | tensor names and shapes | units, time step, coordinates |

SES cards are a superset written in plain YAML, with exporters to Croissant (dataset) and RO-Crate (record). The fields nobody has are the independent unit, the resolved band, the five floors, the target semantics and the regime axes.
