# One contract for every kind of model

The question for this file: can neural ODEs, SDE emulators, PDE operators on grids, CFD surrogates on meshes and models of chaotic systems be tested by one system without each becoming a shallow special case? Yes, if the contract describes **what a case is, where its state lives, how time is sampled and what kind of truth exists**, and if metrics declare what they need. Everything below is designed to be checked by the rule engine of [05](05-science-rules.md).

Status of this file: design. The domain packs in section 6 do not exist yet.

## 1. Five questions decide everything

| Question | Options | Why it matters |
| --- | --- | --- |
| Where does the state live? | **vector** (ODE, SDE, reduced models), **grid** (structured fields), **mesh** (unstructured, possibly different per case), **points** (particles, variable count), **graph** | decides weights, interpolation, viewers, symmetry tests |
| How is time sampled? | steady (no time axis), uniform, irregular per case, continuous (model can be queried at any t) | decides rollout metrics, horizon units, neural ODE tests |
| What kind of truth exists? | **deterministic** (one reference per case), **ensemble** (many reference realisations per case, as for an SDE or a chaotic flow with unresolved noise), **statistical** (only long-time statistics are meaningful) | decides whether pointwise error is even defined. The task picks which truth it uses, because one file can serve several: Lorenz-63 trajectories are a pointwise truth for about nine Lyapunov times and a statistical truth after (S0) |
| What does the model return? | point, samples, quantiles, Gaussian, interval, plus optional vector field, Jacobian or latent | decides uncertainty metrics, and which tests are possible |
| What is observed? | full state, some variables, sensor points, quantities of interest (drag, Strouhal number, exit time) | decides what "error" means to the user |

The rule engine refuses combinations that make no sense. Pointwise error against an ensemble truth is refused; an energy score or a path distance is offered instead.

## 2. The contract

```yaml
kind: dataset
support: {type: grid | mesh | vector | points | graph, ...}     # coordinates, registration, periodicity, mesh files
time: {type: steady | uniform | irregular | continuous, step: 0.04}
truth: {type: deterministic | ensemble | statistical, members: 256}
variables: {...}                                                 # quantity, unit, role, derived_from
inputs: {parameters: {Re: {unit: "1", scale: log}}, initial_state: true, forcing: "...", geometry: "..."}
observations: [full_state, {sensors: probes.csv}, {qoi: [drag, lift, strouhal]}]
cases: {unit: trajectory | parameter_draw | geometry | initial_condition}
```

```yaml
kind: model
capabilities: [predict, rollout, sample, vector_field, jacobian, continuous_time, noise_input]
```

Two capabilities exist because of this broader scope:

- `vector_field`: a neural ODE can be asked for f(x, t) at any state, so its vector field can be compared with the true one away from the training trajectories, and its fixed points and their stability compared too.
- `noise_input`: if an SDE emulator accepts the Brownian increments, the **strong** (pathwise) error can be measured with the same noise as the reference. If not, only **weak** (distributional) error is defined, and the report says so.

## 3. Which metrics apply where

| Family | Examples | Needs | ODE | SDE | PDE grid | CFD mesh | Chaos |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Pointwise | relative L2, RMSE, VRMSE | deterministic truth | yes | strong error only with `noise_input` | yes | yes, with cell or node weights | only before the predictability horizon |
| Trajectory | valid time, error growth against a twin, horizon in Lyapunov times | time | yes | weak version | yes | yes | yes, normalised by the Lyapunov time |
| Marginal distribution | CRPS, energy score, Wasserstein-1 per time, rank histograms | ensemble truth or sampled output | with sampled output | **yes** | with sampled output | with sampled output | yes |
| Path distribution | signature-kernel MMD, sliced Wasserstein on paths, autocovariance | ensemble truth, time | | **yes** | on observables | on observables | yes |
| Statistical | spectra, histograms of observables, autocorrelation, Lyapunov exponents, invariant measure | long trajectories | yes | yes | yes | yes | **yes** |
| Physics | residual over floor, budgets, invariants (energy of a Hamiltonian system), constraints, symmetries | equation, operator, floors | invariants | moments where known | yes | yes | invariants |
| Quantities of interest | drag, lift, Strouhal number, exit time, peak value | observation operator | yes | yes | yes | **yes** | yes |
| Vector field | error of f(x) off-trajectory, fixed points, their eigenvalues | `vector_field` | **yes** | drift and diffusion | | | yes |
| Cost | time to solution at matched error, against a solver ladder | timings | yes | yes | yes | yes | yes |

Each family has its canaries (05, section 3). Examples specific to the new domains: for an SDE, a predictor with inflated variance, one with the right marginals but white-noise paths (correct one-time statistics, wrong path law), and one that is time-reversed. Only path metrics notice the second and third. For a neural ODE, a model that interpolates the training times perfectly and is wrong between them, which only irregular-time queries notice.

## 4. What each kind of system needs on screen

| System | Must see | Main views |
| --- | --- | --- |
| ODE, neural ODE | trajectories and phase portraits against the truth, behaviour between and beyond training times, vector field differences | trajectory lines with error band, 2D and 3D phase portraits, vector-field difference map, fixed-point table |
| SDE | spread, not just the mean; calibration of the whole path law | fan chart of quantiles against the reference ensemble, marginal histograms over time, rank histograms, path-distance over time |
| PDE on a grid | where and when the field goes wrong, at which scales | synchronised playback of reference, prediction, error and uncertainty; spectra; residual over floor |
| CFD on a mesh | the quantities engineers use, on the real geometry | mesh view with slices, surface pressure coefficient, forces and Strouhal number against the solver, interior against near-wall error |
| Chaotic system | short-term skill in Lyapunov times, then long-term statistics | error against a twin ceiling, attractor overlay, invariant-measure and spectrum comparison |

## 5. Known-answer tests per domain

| Domain | Test | Exact or published value |
| --- | --- | --- |
| ODE | harmonic oscillator | closed form, energy conserved |
| ODE, chaos | Lorenz-63 | leading Lyapunov exponent near 0.906 (dysts 1.0 reference spectra with error bars) |
| SDE | Ornstein-Uhlenbeck | closed-form mean, variance, autocovariance and transition density |
| SDE | geometric Brownian motion | closed-form log-normal marginals |
| PDE | heat and advection on a periodic grid | exact Fourier solution |
| PDE | Taylor-Green vortex | exact decay |
| CFD | Schäfer-Turek cylinder, Re 20 | C_D 5.57953523384, C_L 0.010618948146, dp 0.11752016697 |
| Chaos | Kolmogorov flow | linear stability threshold 9.9669 at alpha = 1 |

Every metric and diagnostic is checked on these before it is used on anything else. A pack is not released while any of its tests fail.

## 6. Domain packs

The core knows contracts, rules, statistics, storage and the viewer. Everything domain-specific is a pack with the same parts: readers, solvers, metrics, diagnostics, canaries, rules, views and known-answer tests.

| Pack | Solvers it brings | Metrics it adds | Status ladder |
| --- | --- | --- | --- |
| grid-pde | exponax (MIT), PhiFlow (MIT), your own spectral solver | spectra, residual operators, budgets | first |
| ode | SciPy, diffrax (Apache-2.0), dysts (222 systems) | vector field, fixed points, invariants, Lyapunov | second |
| sde | diffrax, torchsde (Apache-2.0) | energy score, signature MMD (pysiglib, Apache-2.0), autocovariance, exit times | second |
| cfd-mesh | OpenFOAM, SU2 (separate processes), scikit-fem | mesh weights, surface quantities, forces | third |
| chaos | dysts, twin runs | invariant measures, valid time in Lyapunov units | with ode |
| particles | later | permutation-invariant distances | later |

Each item in a pack carries a status: **listed** (exists), **exercised** (a test runs it), **validated** (a test compares it with an independent reference in the same test). The public hub shows only validated items. This rule is borrowed from PINNeAPPle's own catalogue, where it was introduced after false credit (11-build-with).

## 7. Models from other languages

SciML is not only Python. The Julia SciML ecosystem (DifferentialEquations.jl and the neural ODE libraries around it) and JAX models (diffrax) are common. The host protocol of [04](04-system-design.md) is JSON lines plus shared memory or files, so a host in Julia or JAX is a small program, not a port. PEtab SciML, a 2026 exchange format for hybrid ODE and ML models with Python, JAX and Julia support, is a candidate reader for neural ODE problems.

## 8. What this does not solve

- A model trained on one support cannot be tested on another without resampling. Resampling is allowed only as a declared, recorded step with its own floor (rule T003).
- Ensemble truth is expensive. An SDE benchmark with 256 reference paths per initial condition costs 256 solver runs per case. The reference bank on the Hub exists so that this is paid once.
- Statistical truth needs long runs. Short test trajectories cannot support claims about invariant measures, and the checker says so.
