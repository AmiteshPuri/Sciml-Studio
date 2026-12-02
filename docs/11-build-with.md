# Build on it, or build with it?

Your question: is it fine to build on NVIDIA PhysicsNeMo, OpenFOAM and other open-source software and APIs? Short answer: **yes, build with them, and keep them out of the core.** Licences allow it with two conditions (GPL code stays in separate processes, the OpenFOAM name stays out of product names). Technically, depending on any one of them in the core would break the promise that every model can be tested on the same terms.

Facts below were read on 2026-12-01 and 2026-12-02 from the projects' own pages and package registries. Not legal advice.

## 1. The pattern

```
               core (Apache-2.0, Python, no torch, no solver)
   contracts . checker . scorer . statistics . records . viewer
                         |  host protocol (JSON lines + shared memory or files)
     +-------------------+---------------------+--------------------+
     |                   |                     |                    |
 PhysicsNeMo host   neuraloperator host   your model host     solver hosts
 (its own env)      (its own env)         (its own env)      OpenFOAM . SU2 . exponax . diffrax
```

- **Hosts** run other people's software in its own environment and speak one small protocol. Adding PhysicsNeMo never changes the core's dependencies.
- **Plugins** with a copyleft licence are separate packages with that licence, loaded only if installed.
- **Upstream first.** If PhysicsNeMo-CFD or PDECheck would accept a rule or metric, contribute it there and call it from a host. This was the stopping rule of [03](03-concept.md).

## 2. Decisions per platform

| Platform | Licence | What it is good for here | Constraint found | Decision |
| --- | --- | --- | --- | --- |
| NVIDIA PhysicsNeMo 2.3 | Apache-2.0 | large model zoo (FNO, MeshGraphNet, Transolver, DoMINO, diffusion), mesh tools, UQ scorers, datapipes | needs torch 2.13 or newer and Python below 3.15; its CUDA 12 backend is Linux-only (its README); pins `fsspec>=2026.9`, which conflicts with `the_well` (C3); parts are marked experimental and changed recently (guardrail wrappers were removed) | **Host.** Run PhysicsNeMo models and, where useful, its metrics inside a PhysicsNeMo environment, preferably in WSL2 or Linux |
| PhysicsNeMo-CFD | Apache-2.0 | a working benchmark harness with `CFDModel` wrappers, `DatasetAdapter`s returning a `CanonicalCase`, `register_metric`, one `FieldDistribution` for uncertainty | built around external aerodynamics and Hydra | **Interoperate.** Convert between its `CanonicalCase` and SES cases; offer rules upstream |
| OpenFOAM (Foundation v14, ESI v2606) | GPL-3.0 | the standard open finite-volume CFD solver for references and the simulation lab | GPL: code that includes it inherits the GPL. Trademark (C20): OpenCFD allows the name only to refer to its software, not in product, company or domain names, not shortened, and never implying endorsement; its guidelines discourage names like `hydrostaticFoam` | **Separate process.** Write case files, run the solver, read results. The adapter package is GPL-3.0 and its name does not contain "OpenFOAM" or "FOAM"; docs say "works with OpenFOAM® (a trademark of OpenCFD Ltd, no endorsement)" |
| foamlib | GPL-3.0 | reading and running OpenFOAM cases from Python | GPL | Only inside that GPL adapter package |
| SU2 8.6 | LGPL-2.1 | compressible aerodynamics, **native Windows binaries** | none for process use | Solver host |
| exponax, PhiFlow | MIT | fast periodic and grid PDE references in JAX or PyTorch | JAX or torch in the host | Solver hosts |
| scikit-fem | BSD-3 | elliptic problems with boundaries (Darcy, Poisson) | none | Solver host |
| diffrax, torchsde, SciPy, dysts | Apache-2.0, MIT, BSD | ODE and SDE references, 222 chaotic systems with reference Lyapunov spectra | torchsde last released 2023 | Solver hosts |
| NVIDIA NIM (for example DoMINO) | NVIDIA's own terms and keys, not checked in detail | hosted inference for large CFD models | not open source; terms and keys are per user | **Optional adapter**, user's own key, never bundled |
| Julia SciML | MIT | many neural ODE and hybrid models live there | another runtime | Host speaking the same protocol |

## 3. Hugging Face: what is free, and what that decides

| Fact (Hub documentation, 2026-12-02) | Consequence |
| --- | --- |
| Static Spaces are free for everyone | the public hub is a static Space |
| Gradio and Docker Spaces need a paid plan to create; free accounts in good standing can host 2 ZeroGPU Spaces | a hosted scoring server is not free; ZeroGPU only for two curated demos |
| Hub dataset files answer range requests from any web origin, through the CDN (tested, C16) | the hub front-end reads Zarr and Parquet straight from Hub datasets in the browser, no server |
| Public storage is free within anti-abuse limits | records, reference banks and benchmark cards live on the Hub |
| Jobs need a positive credit balance | verification on free CI instead (V1 rescoring needs no GPU) |

The result is a public surface that costs nothing to run and never executes anyone's code: people publish predictions and records, the browser renders them, and free CI rescores them.

## 4. FAISS, Rust and other suggestions

| Suggestion | Verdict | Reason |
| --- | --- | --- |
| **FAISS** (faiss-cpu 1.16.0, MIT, Windows wheel exists) | **Adopt, optional** | similar cases, nearest training cases, near-duplicates across splits. Windows blocked its compiled library on this machine at the time of testing (C17), so the core keeps an exact NumPy fallback, which is what the flat index computes. Experiment A14 showed the distance detects shift but does not predict error, so it is shown as novelty, never as a risk score |
| usearch (Apache-2.0), LanceDB (Apache-2.0) | Later | persistent vector store if case indexes outgrow memory |
| **Rust** for core or kernels | **Not now** | three reasons. Windows Smart App Control blocks unsigned compiled code it does not recognise, and it blocked even a freshly installed NumPy here (C17); a new native extension would fail the same way for Windows users, and signing certificates cost money. NumPy, PyTorch and JAX already provide the kernels. A second compiled language slows a single developer. Rust compiled to WebAssembly in the browser avoids the Windows issue and is the one place it could help later |
| Gradio Blocks | Demos only | see 09, section 11 |
| Signature kernels (pysiglib 4.1.0, Apache-2.0) | Adopt in the SDE pack | path-law distances for stochastic models |
| MCP server (PINNeAPPle ships one) | Later | lets AI assistants list benchmarks and start runs; cheap once the API exists |

## 5. What PINNeAPPle's own build teaches

PINNeAPPle (Apache-2.0, v0.8.0) was read at the source: its repository tree, its architecture and decision records, its arena, hub and app packages.

| Observation | Source in its repository | Lesson for SES |
| --- | --- | --- |
| 15,314 files, 48 top-level `pinneapple_*` packages and 68 app folders, 64 of them with their own Dockerfile | repository tree, read on 2026-12-02 | breadth multiplies maintenance; SES keeps one core and one front-end |
| Its own notes record formula errors found late (a wrong Laplacian factor in a meshfree kernel, a sign error), a solver mode that loses mass, and about 74 pre-existing failing tests | `.agent/ARCHITECTURE.md`, `.agent/DECISIONS.md` | correctness work must scale with scope; SES gates every pack item by the listed, exercised, validated ladder |
| A catalogue item counts as validated only if a test compares it with an independent reference in the same test; overrides need a written reason | `.agent/DECISIONS.md` D1, D2 | adopted unchanged |
| Cards are refused when no computable check ran | `pinneapple_hub/verified_card.py` | adopted; and SES records also carry the hashes needed to re-run, which its notes say its cards cannot |
| When the hosted app cannot run a model, it returns the exact local command | `pinneapple_arena/external/local_command.py` | adopted (09, section 2) |
| A "battle" board records where each model leaves its validated domain, step by step, not a mean | `pinneapple_arena/battle.py` | same idea as SES's rollout explorer and envelope |
| Models are installed with `pip install` into the running environment | `pinneapple_arena/external/installer.py` | avoided; SES isolates each model's environment (C2, C3) |
| Several AI coding sessions overwrote each other's files | `.agent/DECISIONS.md` D8 | one writer per set of files, as in this project's own working rules |

## 6. What could go wrong with this choice

- PhysicsNeMo or PhysicsNeMo-CFD could grow into the same product. Then SES contributes its rules and becomes a thin layer, which the stopping rule already allows.
- Process isolation costs startup time (0.14 to 0.25 s measured, C6) and a second copy of large arrays when shared memory is unavailable.
- A GPL adapter package must be kept strictly separate. The core's licence check in CI fails if any GPL package becomes a core dependency.
