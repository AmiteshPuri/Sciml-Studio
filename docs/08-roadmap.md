# Roadmap, learning track, risks, decisions

Nothing starts without your go-ahead. Durations are rough guesses for one person at about ten hours a week. Treat them as relative sizes.

## 1. Slices

Each slice is usable on its own and ends with a test that can fail.

| # | Slice | You can then | Exit test | Size |
| --- | --- | --- | --- | --- |
| S0 | **Paper prototype.** Cards for your three datasets and two models, tasks, one protocol. No code | argue about the language while it is cheap | every fact in A12 is filled in or marked unknown, and two people read a card the same way | 1 week |
| S1 | **Score a file.** Contracts, readers (HDF5, Zarr, npz), metrics with ids, per-case tables, paired statistics, first 15 rules, HTML report | judge any stored prediction | reproduces the card values of one PDEBench prediction file; D0 known-answer tests pass; a pixel-level split is blocked | 5 weeks |
| S2 | **Trust the reference.** Audit, five floors, canaries, credibility card | audit a dataset before training on it | finds A1 unaided, plus planted duplicates and a planted half-cell shift; blind-spot list matches A5 | 3 weeks |
| S3 | **Run a model.** Host protocol, environments, rollout, shards, queue, resume, VRAM admission | evaluate in the model's own environment | your DiT rollout survives a kill at a random point with byte-identical scores; UNetConvNext on TRL-2D lands within 0.1885 to 0.1975 | 5 weeks |
| | **Stop and decide** (see the stopping rule in 03) | | | |
| S4 | **Look at it.** Player, failure gallery, LaTeX tables | show and publish | four panels at 256² at 30 fps; report opens offline | 3 weeks |
| S5 | **Shift it.** Regime axes, solver hosts, re-verified references, controls, excess degradation, envelope, gate | say where a model may be used | viscosity ladder of D1 with controls; gate returns the right exit code on a planted regression | 5 weeks |
| S6 | **Doubt it.** Representations, ensembles, sampling, conformal targets, calibration reports | make defensible uncertainty claims | A8 and A9 reproduced as tests; empirical coverage under shift reported | 4 weeks |
| S7 | **Share it.** Hub import, catalogue, verification levels, RO-Crate, docs, first release | let others check you | a second person passes V1 and V3 on three entries | 4 weeks |
| S8 | **Mesh it.** Mesh reader, weights, mesh diagnostics, 3D slices | second modality | entry 6 of 07 reproduced | 5 weeks |
| S9 | **Scale it.** SSH and Slurm hosts | use a cluster | same record from laptop and cluster at V3 | 3 weeks |

S0 to S3 are the product in its smallest honest form: about 14 weeks.

**What changed against M1 to M10.** M1 and M2 are in S1, M3 in S3, M4 moves to S7, M5 is split (rules in S1, OOD in S5, UQ in S6), M6 is S3 and S4, M7 is S2 and S6, M8 is S1 and S4, M9 is S9, M10 is S8.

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

Each has a recommendation, so "go with your recommendations" is a valid answer.

| # | Decision | Recommendation | If you choose otherwise |
| --- | --- | --- | --- |
| D1 | First user and first claim | You, replacing the evaluation code of the Navier-Stokes study | A public benchmark first would move S7 before S3 |
| D2 | Where hosts run | Install WSL2 (one admin command and a reboot). Core stays native | Native only: no SFNO, no PhysicsNeMo on this machine without friction, no real isolation, intermittent DLL blocks |
| D3 | v1 domain | 2D fields on grids, then one mesh | More domains multiply cases, references and rules |
| D4 | Interface | CLI, HTML report, then player. No Streamlit | Streamlit earlier is possible as a shell. It costs about two weeks and delays S2 |
| D5 | Configuration | OmegaConf for layers, Pydantic for validation | OmegaConf alone keeps your convention and loses typed errors |
| D6 | Licence and openness | Apache-2.0, public from S1 | Private until S7 is fine, but loses early feedback |
| D7 | Tests | `pytest` inside, `ses selftest` for users | One `smoke_test.py` fits a study, not a library with plugins |
| D8 | Dataset version 2 | Project `dataset.h5` before any further training on it | Keep version 1 for old results and mark it |

## 5. What to do first, when you say go

S0, and nothing else. It is a week of writing cards. It tests whether the language can describe your own data before any code depends on it.
