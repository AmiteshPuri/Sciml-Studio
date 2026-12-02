# Concept

## The problem in one paragraph

A researcher has a trained surrogate and a dataset. They write an evaluation script. It reports a relative error, a spectrum, a coverage figure and a nice animation. Each of these can be wrong in a way that nothing in the script can notice: the reference may be one third debris (A1), the error bar 89 times too small (A7), the metric may rank a frozen field above a nearly perfect one (A5), the test set may be a copy of the training set (B1), and the "generalisation gap" may exist without any model (A4). The numbers are then compared across papers that define them differently (A6).

## What SES is

**SES is a test bench for learned simulators.** You give it predictions, the reference they should match, and a protocol. It checks that the protocol is valid for that data and that model. It runs it. It returns a record that states what was found, how sure it is, what it could not have noticed, and how to check it.

Three sentences that define its boundary:

- It judges models. It does not train, serve or improve them.
- It is strict about validity and flexible about everything else.
- It would rather say "unknown" than print a number.

## Who it is for

| User | Job to be done | What they need first | When |
| --- | --- | --- | --- |
| You | Replace the evaluation folders in two or more repositories, and never again train on a defective dataset | Dataset audit, scoring, paired comparison | Slices 1 to 3 |
| A SciML researcher writing or reviewing a paper | Defensible tables, a supplement a reviewer can re-run | Bring-your-own-predictions, LaTeX export, `ses verify` | Slices 1 to 4 |
| A research group | The same protocol for every student's model, regressions caught | Gates in CI, shared registry folder | Slice 5 on |
| An engineer choosing a surrogate | "Is it good enough for this design range?" | Operating envelope, QoI tolerances | Slice 5 on |
| Anyone browsing the field | "Which models are verified on which data, and where do they break?" | The public hub and its verified records | Slice 7 on |

What would make them not use it: needing to write an adapter before seeing anything, needing a server, being blocked without explanation, or numbers that disagree with their own and no way to see why.

## Principles

1. **Predictions are the interface.** Inference and scoring meet only at a stored Prediction Set.
2. **A reference is an instrument with an error bar.** Every error is reported next to a floor.
3. **No number travels alone.** Each carries metric id, unit, number of independent cases, interval, floor, baseline and caveats.
4. **OOD is a relation** between a model's training support and a case. It is not a property of a dataset.
5. **A protocol must prove it can fail.** Canaries run before models.
6. **Unknown is a value.** Training data, licence, uncertainty and provenance may be unknown, and then the report says so.
7. **A failure is a result.** Diverged, NaN and timed-out cases stay in the denominator.
8. **Files are the truth.** Databases, caches and dashboards can be deleted and rebuilt.

## What is new and what is not

Stated plainly so that nobody has to discover it later.

| Idea in this design | Nearest existing work | What remains ours |
| --- | --- | --- |
| Score stored predictions from any framework | WeatherBench-X, PDECheck | Doing it for grids and meshes with one layout and per-case scores |
| Validity rules that block or qualify | StatClaim, Tacet (statistics); validity-gated metamorphic tests (surrogates); Croissant policy profiles (data) | A physics-aware rule set over data, reference, task, model and statistics together |
| Reference floors | arXiv 2610.09255, 2510.23111, 2610.17483; verification practice in CFD | Making it a default column in every table |
| Canary predictors that certify a protocol | Mutation testing of benchmarks in other fields (2608.12635, 2608.27100); manufactured defects in PDECheck | Applying it to the *user's* protocol on the *user's* reference, and printing the blind spots |
| Difficulty-controlled OOD | Baseline-normalised degradation (2601.11428), persistence floors (2611.39709) | Same-shift controls from solvers, persistence and twins |
| Operating envelope | Applicability domain (materials), excursion sets | Combining tolerance, confidence and floors for fields |
| Non-regression gates | ease.ml/ci, slice-wise certification (2609.13714) | Trajectory-paired gates for rollouts |
| Coverage as "fraction of field, per case" | 2608.28515 | Using it as the default target and refusing unlabelled coverage |
| Solver as a model | UM-Bridge, Tesseract | One interface for baselines, references and twins |

The value is integration, defaults and the record. If that turns out not to be enough, the stopping rule below applies.

## Build, adopt, or leave alone

- **Build:** contracts, checker, audit and canaries, per-case score tables, shift and envelope logic, records and verification, the host protocol glue, the viewer.
- **Adopt:** probabilistic scores (`scoringrules`, `scores`), Gaussian-process or ensemble metrics already in PhysicsNeMo-CFD for meshes, semigroup and generator diagnostics (`PDECheck`, MIT), grid convergence (`CFDverify`, MIT), chaotic test systems (`dysts`), solvers (`exponax`, `scikit-fem`, OpenFOAM), storage (`zarr`, `h5py`, `xarray`), statistics (`scipy`, `arch`).
- **Leave alone:** model training, hyperparameter search, experiment tracking, weather, model hosting, dataset hosting.

## Scope

Revised on 2026-12-02: the goal is one testing ground for everyone and for every kind of AI-for-science model, with the testing experience at the centre ([09](09-experience.md), [10](10-all-domains.md), [11](11-build-with.md)).

**The contract covers everything from the start:** vector states (ODEs, neural ODEs, SDEs, chaotic systems), grids (PDE fields), meshes (CFD), with deterministic, ensemble and statistical truth.

**Packs arrive one at a time:** grid PDEs and ODEs, then SDEs and chaos, then CFD on meshes. Each item is listed, exercised or validated, and only validated items appear on the public hub.

**For everyone:** a local Studio that anyone installs, and a public hub that costs nothing to run because it is a static page reading Hub datasets. Other people's models run on their own machines; only predictions and records are published.

**Later, on demand:** probes of frozen representations (your I-JEPA work needs this), particles, detection benchmarks, inverse problems, an MCP server for AI assistants.

**Not planned:** running other people's models on our servers, multi-user accounts, training, climate, a model zoo of our own.

## Ideas worth keeping in view

Core (in the slices):

1. Dataset audit that produces a credibility card before any model is scored.
2. Canary matrix and a printed list of blind spots.
3. "You may claim / you may not claim" section generated from the rules that fired.
4. Minimal detectable difference shown before running.
5. Twin experiments for the predictability ceiling.
6. Test-set ledger: how many configurations have seen this split.
7. Comparability key: two results enter one table only if task, cases, reference and metric ids match.
8. Failure gallery: the worst cases, extracted automatically, with clips.

Next:

9. Metamorphic checks that need no reference: symmetries, Galilean shifts, linearity (Darcy in the forcing), semigroup, positivity, maximum principle. They work exactly where references run out (A11).
10. Operating envelope with an exportable runtime guard (parameter box, kNN score on features, conformal threshold).
11. Cost-accuracy plot against a solver ladder, with breakeven count (2605.15399).
12. Active search for failures in parameter space with a solver in the loop and a budget.
13. `ses gate` for CI, with non-inferiority rather than "not significantly worse".
14. Diff of two checkpoints: in which regime did the new one get worse?

Later:

15. Paper importer: turn a published table into target numbers to reproduce.
16. Sequential evaluation for expensive samplers: stop when the interval is narrow enough.
17. Pre-registered protocol files with a timestamped hash.
18. Numerical-provenance probe (Fourier symbol) to ask whether a model learned the PDE or the scheme.

## Success criteria

| # | Criterion | Measured by |
| --- | --- | --- |
| 1 | It finds a real defect in a dataset you are using | The audit flags A1 without being told |
| 2 | It reproduces published numbers from stored predictions | Table of a public prediction dataset within the stated rounding |
| 3 | It replaces code | The `evaluation/` folder of one repository is deleted |
| 4 | A second person gets the same numbers | `ses verify` passes on another machine |
| 5 | It refuses something wrong | A pixel-level calibration split is blocked with a readable reason |
| 6 | It is used in a paper | A supplement contains an SES record |

## Stopping rule

After slice 3, ask two questions. Did the audit, canaries and checker change a decision in your own research? Would PhysicsNeMo-CFD or PDECheck accept them as contributions? If the answers are no and yes, contribute upstream and stop building a platform. That would be a good outcome, not a failure.

## Name

"SES" collides with Amazon SES, and "SciML" is strongly tied to the Julia SciML organisation. Fine as a working title. Choose a public name before the first release.
