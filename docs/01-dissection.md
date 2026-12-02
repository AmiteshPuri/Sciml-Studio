# The brief, part by part

For each section of the PDF: what it says, what it really requires, what is missing or wrong, and the decision taken in this design. Evidence codes (A1, B3, C9) refer to [02-evidence](02-evidence.md).

Verdicts: **Keep**, **Keep and sharpen**, **Change**, **Add**, **Cut or postpone**.

---

## Summary of the verdicts

| Part of the brief | Verdict | One-line reason |
| --- | --- | --- |
| 01 Idea, six capabilities | Keep, **add a seventh** | Cost against accuracy versus a solver is missing, and it is the reason surrogates exist |
| 01 Four registered objects | **Change** to seven | Task, Reference and Prediction are missing. Without Task, model independence fails |
| 02 Users and workflow | **Add** | The section titled "who uses SES" names no users |
| 02 Six scientific domains | **Cut** to two for v1, revised | Fields on grids first, meshes second. Revised on 2026-12-02: one contract covers every domain from the start, and packs arrive in order: grids and ODEs, SDEs and chaos, then meshes ([10](10-all-domains.md)) |
| 03 Three layers, five systems | Keep and sharpen | Good split. Needs a narrow waist: stored predictions |
| 03 Local, hosted, hybrid | Local now, institutional worker later, **hosted cut** | Hosted means running strangers' code on your account. Revised on 2026-12-02: the public hub is a static page that runs no code ([11](11-build-with.md)) |
| 03 Streamlit first | **Change** | Report first, then a small viewer that any interface can embed. Revised on 2026-12-02: then a React and TypeScript Studio after a usability round ([09](09-experience.md)) |
| 04 Four-level profiles | Keep and sharpen | This is the heart. Becomes a rule engine with stable rule ids |
| 05 Scalability | Keep and sharpen | Right instincts. Dask becomes optional, sharding and retention are added |
| 05/06 Catalogue | **Change** | Three verified entries beat thirty unverified ones |
| 06 Security | **Change** | Pickle is not the only hole: `.pt2` executed code here, and Windows Home cannot hide your files from a model |
| 07 Metrics | **Change** | Definitions are ambiguous. Every number needs an id, a unit, a floor and an interval |
| 07 OOD | **Change** | OOD is a relation between a model and a case. The ratio needs a difficulty control |
| 07 UQ | **Change** | Coverage has three meanings. Reduce all methods to five representations |
| 08 Package and API | Keep and sharpen | Add the process boundary, which the brief does not have |
| 08 Experiment record | Keep and sharpen | Manifests on disk are truth, the database is a rebuildable index |
| 09 M1 to M10 | **Change** | Horizontal layers become vertical slices that are useful on their own |
| 09 Demonstrators | **Change** | Both are regular grids, so the "two modalities" criterion is not met. Darcy beta shift is trivial |
| 10 to 14 CFD and dynamics track | Keep, **bind to the software** | Each learning project delivers a dataset, a known-answer test and a credibility card |
| 15 Resources | Keep, update | Links alive. Some moved |
| Not in the brief | **Add** | Testing of the evaluator itself, test-set budget, leakage checks, licensing, cost, success criteria |

---

## 01. Executive summary

**Says.** A hybrid, local-first platform for testing SciML models, not a training framework. Six capabilities: prediction, rollout, OOD, UQ, physics, reproducibility. The differentiator is the ability to configure and reproduce scientific tests.

**Really requires.** A language for stating an evaluation, a checker that decides whether the statement is valid, an engine, and a record that someone else can check. The dashboard, hub and catalogue are conveniences around these four.

**Missing.**
1. *Cost and baseline fairness.* 79% of papers claiming to beat a solver used a weak baseline (B8). A seventh capability is needed: accuracy against cost, next to a classical solver at matched error.
2. *The reference.* The brief treats the dataset as truth except for one good sentence in section 11. Your own dataset shows why that fails (A1, A2).
3. *A decision.* Six capabilities produce numbers. A user wants "may I use this model here?". The output should be an operating envelope with a tolerance and a confidence.

**Positioning claim to drop.** "The differentiator is the ability to configure and reproduce tests" is now partly true of PhysicsNeMo-CFD and PDECheck. The defensible differentiator is *validity*: what the tool refuses, what it qualifies, and what it can prove it would have noticed.

**Decision.** Keep the idea. Restate it as a test bench with a checker and an evidence record.

## 02. Product scope

**Says.** A seven-step workflow (register data, inspect, register model, smoke test, attach profile, run, visualise) and six domains.

**Really requires.** A named first user. The natural one is you: two repositories here already contain separate metric, rollout, uncertainty, robustness and provenance code (A6, A13).

**Problem in step 4.** "Validate the adapter with a smoke test" assumes the model can be loaded. Many cannot: conflicting environments (C3), missing code, closed models. **Add step 0: bring your own predictions.** A stored prediction file needs no adapter, no environment and no trust.

**Problem with the domains.** PDE fields, ODE trajectories, time series, graphs, inverse problems and generative models differ in what a "case" is, not only in array layout. Supporting all six at once gives six shallow evaluators.

**Decision.** v1: time-dependent and steady fields on regular grids, deterministic and generative. v1.1: one mesh dataset. ODE systems come almost free as zero-dimensional fields. Climate, inverse problems and molecular systems are out until someone needs them.

## 03. Software architecture

**Says.** Interface, scientific engine, execution and storage. Five systems. Modular monolith plus a worker.

**Keep.** The split is right and the architecture rule ("do not begin with microservices") is right.

**Sharpen.** Two structural ideas are missing.
1. *A narrow waist.* Inference writes a Prediction Set. Scoring reads it. Nothing else connects them. Then metrics can be recomputed without the model, any language can take part, and a new metric never triggers new inference.
2. *A process boundary per model environment.* It is a hard requirement, not a nicety: `the_well` and `physicsnemo` cannot share an environment (C3), and two scientific stacks in one process crashed here (C2).

**Streamlit.** Its rerun-per-interaction model does not suit synchronised playback of four panels. More important, a dashboard is not needed to be useful. A self-contained HTML report is. The viewer should be a small web component that the report, a notebook and a later dashboard all embed.

**Hosted mode.** Running unknown checkpoints for other people means executing untrusted code, paying for compute and holding private data. Cut until there are users asking and money to do it safely. Hybrid survives as "the same worker protocol over SSH or Slurm".

## 04. Dataset-aware configuration

**Says.** Global, domain, dataset, experiment levels. Validate capability, calibration units, scenario provenance. Resolve and save.

**This is the best part of the brief.** It becomes the core of the product.

**Sharpen.**
- *Validation must be a rule engine.* Each rule has an id, a severity (pass, caveat, block), a reason in one sentence, a reference and its own tests. A block can be overridden with a written reason that appears in the report forever.
- *Two more checks must exist.* Can this protocol fail? (canaries, A5) and how precise can it be? (how many cases are needed to see the difference you care about, A7).
- *Configuration must say where each value came from.* With four levels, "why is this 0.1?" is the most common support question.

**Conflict with your conventions.** `sciml-codebase-style` says OmegaConf YAML, not a hand-rolled schema. The brief says typed contracts and validation. Recommendation: OmegaConf for layering and merging, Pydantic for validating the merged result. Both are needed and they do not overlap.

**Climate row.** Attractive but out of v1. WeatherBench-X, scores and Earth2Studio already serve it well.

## 05. Large data and models

**Says.** Register first, read selectively. xarray, Zarr, HDF5, Dask. Chunked outputs. Preserve recurrent state. Expose precision.

**Keep.** All of it.

**Sharpen with measurements.**
- `dataset.h5` has 216,000 chunks of one frame each. Converted chunk for chunk it would be 216,000 files. Use sharded Zarr v3, one shard per group of cases (C7).
- Dask is not needed on one machine where work is a list of independent cases. Make it an optional backend.
- *Retention policy is missing.* 50 cases x 100 leads x 100 samples x 3 variables x 64² is 24.6 GB for one model. Store summaries by default and full samples for a few cases.
- *Precision* must be part of identity: bf16 changed 4.6% of your codebook indices while the headline metric moved 0.08% (A10).
- *Normalisation ownership.* Exactly one side must own it. The core passes physical units and the adapter owns normalisation, as your `normalization.py` already argues.

## 06. Model catalogue

**Says.** Five families, many architectures, adapters rather than reimplementation. Separate implementation, checkpoint, weights licence, code licence, verification status.

**Keep** the distinction. It is correct and rare.

**Sharpen.**
- Verification status needs levels: *listed*, *loads*, *reproduces a published number within a stated tolerance*, *reproduced independently*. B3 shows that "published on the Hub by the authors" is not a level.
- Licence facts are harder than expected: none of the 60 Well baseline cards states a weights licence; Poseidon weights are CC BY-NC; RealPDEBench weights are CC BY while its data are CC BY-NC.
- *Contamination.* Walrus was trained on 15 Well datasets and FlowBench. Scoring it there is not zero-shot. The catalogue must carry training lineage.
- *LNO is three different things*: Local, Laplace and Latent Neural Operator. The brief asks for exact expanded acronyms and then uses this one.
- *SFNO* depends on torch-harmonics, whose recent releases have no Windows wheels (C15).

**Security.** "Prefer safe tensor formats" is right but incomplete. `torch.export` archives executed code on load in both torch versions installed here (C10). Natively on Windows Home a model process can be stopped from writing, not from reading your files or using the network (C9).

## 07. Evaluation protocols

**Says.** Relative L2, RMSE, weighted L2, spectra, conservation, divergence, residual, boundary, derived quantities. OOD ratio. Coverage and width.

**Ambiguities that change results.**
- Relative L2 has an epsilon, weighted L2 does not, and neither says over which axes or in which order averages are taken. The spread on your data is 2.4 to 3.1 times (A6).
- `E_OOD / (E_ID + eps)` changes by 1.02 to 1.67 with no model at all (A4).
- Empirical coverage `mean_i` does not say what `i` is (A8).

**Diagnostics that can be vacuous.**
- Divergence on a vorticity or streamfunction state is zero by construction. It passed at 6e-7 on data that is one third debris (A1).
- Conservation in a forced or dissipative flow must be a *budget*, not a drift.
- PDE residual needs the reference's own residual under the same operator. Without it the number has no meaning (A1). A perfectly wrong trajectory has a perfect residual (A5).

**Missing.** Tail behaviour (A5, last row), valid prediction time, divergence of rollouts counted as failures rather than dropped, cost, metamorphic checks that need no reference (A11), and any statement about statistics beyond the safeguard in section 08.

**UQ table.** Methods are listed, representations are not. Reduce everything to Point, Samples, Quantiles, Interval, Gaussian. Metrics declare which they accept. PhysicsNeMo-CFD uses the same idea with one `FieldDistribution`.

## 08. Interfaces and reproducibility

**Says.** Package areas, API groups, a full experiment record, and a statistical safeguard.

**Keep.** The safeguard ("do not treat correlated pixels or frames as independent") is right, and A7 gives its size: 7.6 and 89 times.

**Sharpen.**
- The record should have *verification levels*: integrity, rescoring, re-inference on the same machine, re-inference elsewhere, independent reimplementation. Each has its own tolerance.
- "Content hashes where feasible": 33 minutes per TB here (C13), so hash per case, lazily, and cache.
- Your `sciml-experiment-provenance` convention already defines run ids, manifests, status lifecycle and resume-as-new-run. Adopt it unchanged. It says "no database"; the brief says SQLite. Both hold if the database is an index that can be deleted and rebuilt.

**Missing.** A test-set ledger. Your `improvement_plan.md` already practises it by hand (no configuration other than the final ones touches the test split).

## 09. Implementation plan

**Says.** M1 contracts, M2 lazy data, M3 local models, M4 Hugging Face and catalogue, M5 profiles, M6 inference and viewer, M7 diagnostics, M8 comparison and reports, M9 remote, M10 more domains. M1 to M6 critical.

**Problem.** The order is by layer. Nothing useful exists until M7. The catalogue (M4) comes before the evaluation it should verify.

**Decision.** Vertical slices. Each ends with something you would use on Monday. See [08-roadmap](08-roadmap.md).

**Demonstrators.**
- *1D advection-diffusion*: keep. It has exact solutions, so it tests the evaluator.
- *A, 2D Navier-Stokes with FNO*: your `dataset.h5` after projection, plus a regenerated shift set with a verified floor at each viscosity (A2). No public checkpoint matches, so train a small FNO or use your own models.
- *B, Darcy with DeepONet*: change. PDEBench Darcy varies only beta with identical permeability fields, and the PDE is linear, so `u` scales with beta and the shift is trivial. The labels are off by 38% on average at beta 0.01 (B6). Use a generated permeability and boundary shift with a finite-volume or finite-element solver (you have one in `physics.py`) and the published FNO checkpoint in [07](07-data-and-models.md).
- *The acceptance criterion "two different dataset modalities"* is not satisfied by two regular grids. Add C: cylinder flow on a mesh.

## 10 to 12. CFD foundation, solver workflow, turbulence

**Keep.** The content is sound. "Do not equate small solver residuals with grid convergence" and "record the physical and modelling meaning of every target field" become platform rules.

**Sharpen.**
- The track has no analytic benchmark numbers. [08-roadmap](08-roadmap.md) lists them: Schäfer-Turek cylinder, NASA grid-convergence example, Kolmogorov stability threshold, Poiseuille, Ghia cavity.
- Spectral methods are missing and are the source of most SciML data, including yours. A2 and A1 are spectral-methods lessons.
- OpenFOAM on this machine: the Foundation documents WSL for Windows; ESI v2606 offers Docker, MinGW and WSL. SU2 8.6.0 has native Windows binaries. WSL2 also solves C1, so one install serves both tracks.

## 13. Dynamics and chaos

**Keep.** The four levels of fidelity (instantaneous, trajectory, dynamical, statistical) are adopted as the report structure. "Not interchangeable" is right, and A5 gives examples where each is blind.

**Sharpen.** Add a predictability ceiling from twin experiments (A3) so that the right level is chosen per dataset rather than by taste.

## 14. Twenty-week plan

8 to 12 hours a week is 160 to 240 hours. Realistic for the stated goal, with two conditions: FVM depth is limited to one self-written solver plus OpenFOAM, and RANS/LES stays introductory. The main change is to make each block produce an asset for the software.

## 15. Resources

All printed links resolve. Updates: the NASA Turbulence Modeling Resource is now at `tmbwg.github.io/turbmodels`; the Schäfer-Turek reference values are at `wwwold.mathematik.tu-dortmund.de/~featflow`; CFDverify (ORNL, MIT) implements GCI and the Eça-Hoekstra procedure.

## 16. Synthesis

The pairing of questions ("is the prediction accurate?" with "what is the reference, and what errors does it contain?") is the strongest idea in the document. It is the architecture: every left-hand answer is only as good as the right-hand one, so the software must carry both.

---

## What the brief does not mention and needs

1. **Who evaluates the evaluator.** Known-answer tests for every metric and operator, manufactured solutions, cross-checks against other libraries.
2. **Canaries.** Proof that a protocol can fail.
3. **Leakage and contamination** across splits and between training and test sources (B1, B2).
4. **Test-set budget**, with a visible count.
5. **Statistical power before running**, not after.
6. **Failures as data.** A diverged rollout is a result. Dropping it biases everything upward.
7. **Licences** of weights, code, data and of SES itself.
8. **Success criteria** for the project. See [03-concept](03-concept.md).
9. **A stopping rule.** When to conclude that SES should become a plugin for PhysicsNeMo-CFD or a thin layer over PDECheck instead of its own platform.
