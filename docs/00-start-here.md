# SciML Studio: concept and system design

## Update, 2026-12-03: S1 done

S1 is done and all three exit tests pass: `ses quick`, `ses score`, `ses check`, `ses cards`, `ses selftest`, with 69 tests. It reproduces evidence A1 on your data to 1e-9 and a published PDEBench result (3.45e-4) with all 1000 stored per-sample scores. Its persistence control showed that published model to be 10 times worse than copying the last input frame (B21). See [13](13-s1-score-a-file.md).

## Update, 2026-12-03: S0 done

Decisions D1 to D11 were accepted as recommended. S0, the paper prototype, is done and its exit test passed: the card language is in [spec/cards.md](../spec/cards.md), 51 cards for six examples are in [cards/](../cards/), and what writing them changed and found is in [spec/s0-findings.md](../spec/s0-findings.md). The repository is licensed Apache-2.0.

---

## Update, 2026-12-02

The goal widened: one testing ground for everyone, for every kind of AI-for-science model (neural ODEs, SDEs, PDE operators, CFD surrogates, chaotic systems), with the experience of testing and reading results at the centre. Four new documents answer that:

| File | Question it answers |
| --- | --- |
| [09-experience](09-experience.md) | How does someone test a model and understand the result? Goals that can be measured, four ways in, five levels of a result, explorers, the simulation lab, how it is validated |
| [10-all-domains](10-all-domains.md) | Can one contract cover ODE to CFD? What applies where, known-answer tests, domain packs |
| [11-build-with](11-build-with.md) | Is it fine to build on PhysicsNeMo, OpenFOAM and others? Licences, trademarks, Hugging Face limits, FAISS, Rust, what PINNeAPPle's build teaches |
| [12-maps](12-maps.md) | Mind map of the problem, the graph used to reach decisions, the system and the journey |

Three findings from today changed the plan. Windows blocked torch in both of your environments and a freshly installed NumPy (C17), so compute moves to WSL2. Distance from the training data detects shifts but correlates negatively with error (A14), so the interface shows novelty and difficulty separately. Hugging Face now charges for Gradio and Docker Spaces but static pages are free and can read Hub data directly (C16, C18), so the public hub is a static page.

The roadmap and decisions in [08](08-roadmap.md) and the scope in [03](03-concept.md) were revised to match.

---


Date: 2026-12-01. Phase: concept, system design and thinking. **Nothing has been built.** Building waits for your permission.

## The short version

The brief describes a good idea that is too wide and one level too shallow. The wide part is easy to fix: fewer domains, vertical slices, no hosted mode. The shallow part matters more. The brief mostly asks "how accurate is the model?". The evidence collected here says the first question must be **"would this evaluation have noticed if something were wrong?"**.

Four findings from your own files made that concrete:

1. The vorticity in your 3 GB Navier-Stokes dataset is about **one third numerical debris** (relative L2 0.345). A perfect model would score 0.33 on it. The fix is a projection. No simulation has to be re-run.
2. One of your metrics rates a nearly perfect prediction (0.5% bias) **eight times worse than a frozen field**.
3. Treating frames as independent makes your error bars **7.6 times too small**. Treating pixels that way, 89 times.
4. Halving the viscosity raises the error of predictors that have **no training data at all** by 1.02 to 1.31 times, so the brief's OOD ratio cannot be read on its own.

Public benchmarks have the same problems: copied test trajectories, checkpoints that do not reproduce, labels whose error is larger than the best model's.

So the proposed product is a **test bench with a checker and an evidence record**. You give it predictions, the reference and a protocol. It checks that the protocol is valid, proves what it could and could not notice, scores, and writes a record that someone else can verify.

## What to read

| File | Question it answers | Minutes |
| --- | --- | --- |
| [01-dissection](01-dissection.md) | What does each part of the brief really require, and what is missing or wrong? | 15 |
| [02-evidence](02-evidence.md) | How do you know? Every number, with its script or source | 15 |
| [03-concept](03-concept.md) | What is it, who is it for, what is new, what is cut, when to stop | 10 |
| [04-system-design](04-system-design.md) | Objects, processes, contracts, storage, security, interfaces, failure modes | 20 |
| [05-science-rules](05-science-rules.md) | The rules, floors, canaries, metric definitions, uncertainty, shift, statistics | 15 |
| [06-tools](06-tools.md) | Which open-source tools, with version, licence, Python range, Windows support and verdict | reference |
| [07-data-and-models](07-data-and-models.md) | Which datasets and checkpoints, what can be verified, contamination | 10 |
| [08-roadmap](08-roadmap.md) | Slices with exit tests, the CFD track bound to them, risks, decisions | 10 |
| [09-experience](09-experience.md) to [12-maps](12-maps.md) | The update of 2026-12-02 (above) | 40 |

If you only read two: 01 and 04. The decisions that need you are at the end of 08.

## The eight ideas that carry the design

1. **Predictions are the interface.** Any framework, any language, no adapter needed to start.
2. **The reference has an error bar.** Five floors, shown next to every error.
3. **Rules that block or qualify**, with ids, reasons and tests.
4. **Canaries:** the protocol is tested before the model is.
5. **OOD is a relation**, and always shown with a control that has no training data.
6. **The unit is the case.** Scores are kept per case, averages are queries.
7. **One process per environment**, because the libraries cannot share one.
8. **Permitted claims:** the report says what you may and may not say.

Most of these exist somewhere as a 2026 paper. [03](03-concept.md) lists which. The contribution is putting them into one maintained tool that applies them by default.

## How this was done

- The whole brief was read. Your two repositories here were read. Twelve experiments were run on your data and one checkpoint, read-only.
- 261 packages and about 100 repositories were looked up in registries. Claims used for decisions were read at their source.
- Four research agents collected literature and engineering tests. They were stopped before writing final reports. Their saved evidence was harvested, and what was not re-run is marked *agent-measured*. The agent tests that drive design decisions were re-run: five were confirmed and one was wrong (the job queue, C8), which changed the design.
- **Not done:** no user interviews, no external review of this design, no benchmark of any proposed component beyond the small tests in 02. Papers from 2026 were read as abstracts unless stated.

## Things found in your repositories (not changed)

| Where | What | Why it matters |
| --- | --- | --- |
| `spectral-patch-tokenization-1/datasets/ns2d_solver.py` and the torch version | product not masked, full spectrum saved | training data carries about 34% debris in vorticity (A1) |
| `spectral-patch-tokenization-1/evaluation/rollout_eval.py` | residual averaged over the batch, then written into each trajectory's row | per-trajectory statistics on it are invalid |
| same file, `spectral_drift` | includes the empty k = 0 bin | ranks predictors wrongly (A5) |
| `spectral-patch-tokenization-1/evaluation/frequency_analysis.py` | wavenumber axis starts at 1 for bin 0 | shifted spectra plots |
| the `pinns`, conda base and Python 3.14 environments | DLLs blocked intermittently by Smart App Control | imports can fail at random (C1) |
