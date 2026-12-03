# Roadmap, learning track, risks, decisions

Nothing starts without your go-ahead. Durations are rough guesses for one person at about ten hours a week. Treat them as relative sizes.

## 1. Slices

Revised on 2026-12-02 for the wider goal: every kind of AI-for-science model, a public surface for everyone, and the experience of [09](09-experience.md) at the centre. Each slice is usable on its own and ends with a test that can fail. Sizes are rough guesses at about ten hours a week.

| # | Slice | You can then | Exit test | Size |
| --- | --- | --- | --- | --- |
| S0 | **Paper prototype.** Cards for your three datasets, one ODE system, one SDE and the cylinder case; tasks; one protocol per domain. **Done on 2026-12-03, exit test passed** ([findings](../spec/s0-findings.md)) | argue about the language while it is cheap | every field of [10](10-all-domains.md) filled or marked unknown for all six examples | 1 to 2 weeks |
| S1 | **Score a file.** **Done on 2026-12-03, all three exit tests passed, see [13](13-s1-score-a-file.md).** Contracts for grid and vector supports, readers, metrics with ids, per-case tables, paired statistics, first rules, `ses quick`, HTML report | judge any stored prediction, PDE or ODE | reproduces a public prediction file; known-answer tests of grid and ODE packs pass; a pixel-level split is blocked | 5 weeks |
| S2 | **Trust the reference.** Audit, floors, canaries, credibility card | audit data before training on it | finds A1 unaided; canary matrix of A5 reproduced; planted duplicates found | 3 weeks |
| S3 | **Run a model.** Host protocol, locked environments, WSL2 hosts, rollout, shards, at-least-once queue with fencing, resume | test a model in its own environment | your VQ-VAE, or the DiT once trained, survives a random kill with byte-identical scores (changed in S0: no DiT checkpoint exists); a Windows policy block is reported as an environment error | 5 weeks |
| S3m | **Clickable mock and first usability round** | know the explorer works before building it | G4 and G9 of 09 met by 4 of 5 participants | 2 weeks |
| | **Stop and decide** (03): did it change a research decision? would a neighbour project take the rules? | | | |
| S4 | **Studio v1.** Results explorer: verdict, scorecard, regimes, rollout, one case, evidence; notebook widgets | see and explore results | G5, G7, G8 in CI | 6 weeks |
| S5 | **Shift and simulate.** Regime axes, solver hosts (exponax, scikit-fem, diffrax), re-verified references, controls, excess degradation, envelope, simulation lab for grid scenarios, `ses gate` | say where a model may be used, generate new cases | viscosity ladder with controls; envelope drawn; gate catches a planted regression | 5 weeks |
| S6 | **Doubt it.** Representations, ensembles, sampling, conformal targets; SDE pack (energy score, signature MMD); chaos measures | defensible uncertainty, stochastic models | A8, A9 and the Ornstein-Uhlenbeck tests pass; path-law canaries detected | 5 weeks |
| S7 | **Share it.** Records on the Hub, static public hub, free-CI rescoring, verification badges, catalogue with verified entries, docs | let everyone check everyone | a stranger reproduces three entries at V1 and V3 | 5 weeks |
| S8 | **Mesh and CFD.** Mesh supports, weights, surface quantities, OpenFOAM and SU2 hosts (GPL adapter separate), cylinder scenario in the lab | the CFD domain | MeshGraphNet entry reproduced; Schäfer-Turek values within their published ranges | 6 weeks |
| S9 | **Scale it.** SSH and Slurm hosts, PhysicsNeMo host, larger stores | clusters and big models | one record from laptop and cluster at V3 | 4 weeks |

S0 to S3m is the smallest honest product: about 16 to 17 weeks.

**What changed against the first plan.** ODE and SDE examples join S0 and S1, because the contract must hold for them from the start (10). A mock and a usability round come before the Studio is built (09, section 12). The public hub is a static Space with free CI (11). PhysicsNeMo arrives as a host in S9, not as a dependency. Hosted execution of other people's models stays out.

## 2. The learning track, bound to the software

The 20-week plan is kept. Each project now delivers an asset.

| Weeks | Project | Must reproduce | Delivers to SES | Slice |
| --- | --- | --- | --- | --- |
| 1 to 3 | 1D advection-diffusion, finite differences | exact solution, observed order 1 and 2, von Neumann limits | D0 dataset, known-answer tests for spatial and temporal order | S1 |
| 4 to 6 | Burgers and a small finite-volume code; **add a short spectral module** (2/3 rule, aliasing, resolved band) | Cole-Hopf, modified-equation diffusion, your own A1 explained from first principles | operator-floor tests, canary "wrong dealiasing" | S2 |
| 7 to 10 | Lid-driven cavity, own code then OpenFOAM | Ghia et al. (1982) centreline profiles, grid refinement with GCI by CFDverify | first C3 credibility card, boundary-error diagnostic | S2 |
| 11 to 14 | Cylinder wake, OpenFOAM | Schäfer-Turek Re 20: C_D 5.57953523384, C_L 0.010618948146, dp 0.11752016697; Re 100: St and force ranges from the same page; onset of shedding near Re 47 for the unconfined cylinder (Hopf, textbook value) | mesh dataset D3, force and Strouhal diagnostics | S8 |
| 12 | Channel and pipe | Poiseuille profile and pressure drop to round-off order | mass-balance and wall diagnostics | S2 |
| 15 to 17 | Kolmogorov flow, viscosity ladder | linear stability threshold (Re 9.9669 at alpha = 1), growth rates from twins | D1 ladder with re-verified references, predictability floor | S5 |
| 18 to 20 | Intro RANS and LES | channel flow against Lee-Moser or Moser-Kim-Mansour profiles; NASA Turbulence Modeling Resource cases | target-semantics rule R007 exercised on real data | S8 |

**Judgement on the plan.** 160 to 240 hours is enough for this list if OpenFOAM is limited to the cavity, cylinder and channel, and turbulence stays introductory. Missing from the original: spectral methods, post-processing practice (forces, spectra, probes), and one full verification exercise with written uncertainty. Can be cut: SU2, pipe flow in 3D, snappyHexMesh.

**Dynamics, in parallel** (Strogatz with MIT OCW 12.006J, free): linear stability with advection-diffusion, Hopf bifurcation with the cylinder, Lyapunov growth with Kolmogorov flow, `dysts` systems as known-answer tests.

**Resources, checked.** CFD Python (last push March 2024, still fine), its course page, NPTEL 112103289, OpenFOAM tutorial guide (ESI v2606), OpenFOAM v14 user guide (Foundation), NASA Glenn verification tutorial, SU2 tutorials. Moved: NASA Turbulence Modeling Resource is now `tmbwg.github.io/turbmodels`. Added, all free: featflow benchmark pages (Schäfer-Turek), CFDverify tutorials, dolfinx tutorial (Navier-Stokes chapter), physicsbaseddeeplearning.org, MIT OCW 2.29 Numerical Fluid Mechanics, ERCOFTAC KB wiki, Johns Hopkins Turbulence Databases. The links were collected by the research agents; the pages named "Moved" and the benchmark values were read, the others were only checked for reachability.

**OpenFOAM here.** WSL2 plus the Foundation's Ubuntu packages (v14, July 2026) or ESI packages (v2606, June 2026). Pick one and stay with it: they diverge. ESI is the better match for the brief's links.

## 3. Risks

| Risk | Likelihood | Effect | Response |
| --- | --- | --- | --- |
| Scope grows back to six domains and five model families | high | nothing finishes | slices, stopping rule, "not planned" list |
| A neighbour adds the missing pieces first | medium | project loses its reason | talk to PhysicsNeMo-CFD and PDECheck early, contribute rules |
| Rules are wrong or too strict | medium | users override everything | each rule has fixtures, overrides are counted, rules with many overrides are revised |
| The evaluator itself has a bug | certain at some point | wrong published numbers | known-answer tests, cross-checks, V1 rescoring of all past records on every release |
| Windows blocks native libraries | already happening (C1) | flaky runs | WSL2 hosts, environment errors classified |
| 16 GB of RAM with WSL2 and a browser | high | swapping | memory budgets N1, `.wslconfig` limit, one GPU job |
| Reference generation is too expensive | medium | no real OOD | ladders in 2D first, reuse public shifts |
| Learning track starves the software, or the reverse | high | half of both | assets in the table above are shared deliverables |
| Untrusted checkpoint | low | data theft | tiers, T3 only in WSL2 or a container |
| Motivation after the interesting part | medium | no docs, no users | S7 is where a stranger must succeed: schedule it, invite one |

## 4. Decisions for you

Revised on 2026-12-02 and **accepted as recommended on 2026-12-03**. D6 is in effect: the repository is licensed Apache-2.0. D2 (install WSL2) and D8 (project your dataset to version 2) are actions on your machine and in your other repository, and are not done yet.

| # | Decision | Recommendation | If you choose otherwise |
| --- | --- | --- | --- |
| D1 | First user | You, then the public through the hub in S7 | Going public before S3 means publishing an evaluator nobody has used |
| D2 | Where compute runs | Install WSL2 now. Hosts run there by default; the core stays native and cross-platform | Native only: on 2026-12-02 Windows blocked torch in both of your environments and a fresh NumPy (C17) |
| D3 | Domain order | Grid PDEs and ODEs first, then SDEs and chaos, then CFD on meshes | CFD first means OpenFOAM, meshes and 3D viewers before anything works |
| D4 | Interface | CLI and report first, then a React and TypeScript Studio after a usability round; no Streamlit | Streamlit or Gradio first is faster to start and cannot do linked views and playback well |
| D5 | Configuration | OmegaConf for layers, Pydantic for validation. Amended in S1: cards are validated by the field list itself, not by Pydantic ([13](13-s1-score-a-file.md), section 4) | OmegaConf alone loses typed errors |
| D6 | Licence | Apache-2.0 for the core; GPL adapters in separate packages | Without a licence the public repository is not reusable by anyone |
| D7 | Tests | pytest inside, `ses selftest` for users | One smoke test fits a study, not a library with plugins |
| D8 | Your dataset | Project it to version 2 before training on it again | Keep version 1 for old results and mark it |
| D9 | Public surface | A static Hugging Face Space plus Hub datasets, verified by free CI | A hosted server needs a paid plan and runs strangers' code |
| D10 | PhysicsNeMo, OpenFOAM and others | Build with them as hosts and separate processes, not on them (11) | Depending on one platform in the core gives up model neutrality |
| D11 | Hugging Face organisation and name | Choose a public name before S7; the trademark rules of 11 apply to any CFD adapter | Late renaming breaks links to published records |

## 5. What to do first, when you say go

S0, and nothing else. It is a week of writing cards. It tests whether the language can describe your own data before any code depends on it.
