# Scientific rules

The part that makes this more than a script runner. Every rule has an id, a severity, a reason and a piece of evidence. Severities: **block** (refuse, override needs a written reason that stays in the report), **caveat** (run, the sentence is attached to every affected number), **info**.

Evidence codes refer to [02-evidence](02-evidence.md). arXiv ids were read as abstracts, not as full papers, unless stated.

---

## 1. Reference credibility

**Levels**

| Level | Meaning | Evidence required |
| --- | --- | --- |
| C0 | unknown provenance | none |
| C1 | provenance known | solver, scheme, resolution, time step, boundary conditions, semantics recorded |
| C2 | self-consistent | equation residual at its expected floor in the declared band, budgets close, spectrum tail resolved, no duplicates |
| C3 | verified | order of accuracy shown, grid and time-step refinement, GCI or Eça-Hoekstra uncertainty on the quantities of interest |
| C4 | validated | compared with experiment or an accepted benchmark with stated uncertainty |

Modelled on NASA-STD-7009B and PCMM ideas, reduced to what one researcher can do.

**Floors.** Five separate numbers, never merged:

| Floor | How it is measured | Example here |
| --- | --- | --- |
| Operator | residual of the reference under the same discrete operator used on the prediction | 0.0066 to 0.19 of rms(dw/dt) depending on the time stencil (A1) |
| Representation | difference between the stored field and its projection or resampling onto the declared grid and band | 0.345 (A1) |
| Resolution | self-convergence between two resolutions | 0.197 at lead 100 (A2) |
| Predictability | twin run from a perturbed state | 1% reaches 30% after 254 frames (A3) |
| Precision | float32 against float64, device, batch | 1e-6; 0.18 for bf16 (A10) |

**How a floor is used.** Each error E is shown with the floor F that matches the task's claim. If E < 2F the cell reads "within reference error" and two models in that state are never ranked. The factor 2 is a heuristic and the floor is an estimate, not a bound. Both are printed.

**Convention floor.** When two reasonable discretisations of the same problem disagree, the disagreement is a floor too. On PDEBench Darcy at beta 1 a solver with a different but valid wall treatment scores 6 to 7% against the labels, worse than the best FNO (B6b).

**Added in S0.** Cards carry the convention floor as a sixth floor, a `sampling` floor for ensemble truths (the split-half null of each distributional metric), a `steady_convergence` entry for steady references (R011), and the credibility level `exact` for closed-form references, beside the level a provider claims ([spec/cards.md](../spec/cards.md)).

## 2. Rules

### Data and reference

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| R001 | block | Coordinates and registration (node, cell, offset) declared | one pixel = 43% error (A5); half a cell = 1.3% |
| R002 | caveat | Units or an explicit "nondimensional" for every variable | physics diagnostics need them |
| R003 | block | Operator floor measured for every residual-type diagnostic | without it the value means nothing (A1) |
| R004 | block | Spectral metrics restricted to the resolved band, k = 0 excluded, binning declared | A5 |
| R005 | block | No duplicate or near-duplicate cases across splits, checked **per variable** | B1, and B2 where only some channels leak |
| R006 | block | Splits are by case | A7 |
| R007 | block | Target semantics declared (instantaneous, filtered, averaged; DNS, LES, RANS) and equal on both sides | brief, section 12 |
| R008 | caveat | Reference level C2 or better for accuracy claims | A1, B6 |
| R009 | caveat | Task states its claim: emulates this solver, or solves this equation | A2, B12 |
| R010 | block | Derived variables use one declared operator for reference and prediction | convention errors |
| R011 | caveat | Steady references show convergence to steady state | B6 |

### Task and model

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| T001 | block | Model time step equals task stride times data step | silent wrong dynamics |
| T002 | block | Exactly one owner of normalisation | double or missing scaling |
| T003 | caveat | Inference resolution equals training resolution, otherwise labelled "resolution shift" | B11 |
| T004 | block | Capability requested by the protocol is declared by the model | no fake uncertainty |
| T005 | caveat | Training lineage known. If unknown, OOD labels read "unknown" | principle 6 |
| T006 | block | Evaluation cases not in the training lineage for any claim of generalisation | B1, Walrus on The Well |
| T007 | caveat | Licences of code, weights and data known and compatible with the stated use | catalogue |
| T008 | caveat | A claim about an *architecture* needs several training seeds. One checkpoint supports a claim about that checkpoint | B14 |

### Statistics

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| S001 | info | Smallest detectable difference printed before running | A7 |
| S002 | block | Comparisons pair the same cases, task, reference and metric ids | A6, A7 |
| S003 | caveat | Fewer than 20 cases in a cell: show the points, no interval | bootstrap unreliable |
| S004 | caveat | More than one comparison: adjusted intervals | multiplicity |
| S005 | block | Frames, pixels, windows or samples never counted as independent | A7 |
| S006 | caveat | Pointwise metrics beyond the predictable horizon are marked | A3 |
| S007 | block | Diverged cases stay in the denominator | survivorship |
| S008 | info | Test-set ledger count shown | adaptive reuse |
| S009 | caveat | "No significant difference" is not equivalence. Use a margin | 2610.23700 |
| S010 | block | Exactly one primary endpoint, fixed before the test split is scored | your `improvement_plan.md` |

### Uncertainty

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| U001 | block | Calibration unit is the case, and calibration cases are disjoint from training and test | exchangeability |
| U002 | caveat | Coverage transfers only to the regime it was calibrated on | shift |
| U003 | block | Coverage target named: pooled pixels, field fraction per case, or simultaneous | A8 |
| U004 | block | n at least ceil(1/alpha) - 1 calibration cases (9 for 90%, 19 for 95%) | finite threshold |
| U005 | info | Realised-coverage range from Beta(k, n+1-k) shown next to the nominal level | A8 |
| U006 | caveat | Sample-quantile intervals corrected for ensemble size, or replaced by t or fair scores | A9 |
| U007 | caveat | A calibration at one lead is not used at another | B15 |
| U008 | block | Uncertainty unavailable is shown as unavailable | principle 6 |
| U010 | block | The scale model that normalises residuals is fitted on data disjoint from calibration | exchangeability |
| U009 | caveat | MC dropout verified to be stochastic at inference (two passes differ) | it silently returns zero in eval mode |

### Physics

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| P001 | block | Divergence only on directly predicted velocity | A1, A5 |
| P002 | block | Conservation only for closed systems, otherwise a budget with forcing, dissipation and boundary flux | forced flows |
| P003 | caveat | Residual time stencil stated, with its floor | 0.0066 to 0.19 on the same data (A1) |
| P004 | caveat | Small residual is never reported as accuracy | A5, B13 |
| P005 | block | Non-periodic spectra need a window or a non-Fourier basis, declared | leakage |
| P006 | caveat | Interior and boundary errors reported separately for wall-bounded flow | averages hide walls |
| P007 | caveat | Metamorphic check admitted only if the symmetry holds for the equation, forcing, boundaries **and** data law, with tolerance above the floor | your `verify_physics.py`; 2606.17529 |

### Shift

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| O001 | block | Parameter shifts use generated or retrieved references, never edited arrays | brief, section 04 |
| O002 | block | The reference is re-verified at each shifted regime | floor grows from 2% to 44% across viscosity (A2) |
| O003 | block | A degradation ratio is shown with at least one model-free control at the same shift | A4 |
| O004 | caveat | Label is a relation: inside support, interpolation gap, extrapolation with distance, or unknown | principle 4 |
| O005 | info | Absolute errors shown beside ratios | denominators change |
| O006 | block | Detection performance and prediction performance reported separately | brief, section 07 |

### Cost and security

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| K001 | block | A speed-up names the solver, its resolution, its error, the hardware and whether training cost is included | B8 |
| K002 | caveat | Accuracy matched, or runtime matched, stated | 2407.07218, 2605.15399 |
| X001 | block | Loader allowed for the trust tier | C9, C10 |
| X002 | block | Hash of weights and code unchanged since the trust decision | tampering |

### Metrics

| Id | Severity | Rule | Why |
| --- | --- | --- | --- |
| M001 | block | Every metric's needs (truth, support, output, capability, time, band) are met by the task, the data and the model | docs/10, section 1 |

## 3. Canaries

**Definition.** A canary is a predictor built from the reference by a known defect. Before any model is scored, the protocol is run on all canaries. The output is a matrix (defect by metric) with three states: *seen*, *missed*, *wrong order* (the metric ranks this canary better than a worse one).

**Standard set** (none needs a solver): perfect copy, small bias, amplitude scale, smoothing, white noise, one-step lag, one-cell shift, mirror, wrong case, frozen, climatology, variable-inconsistent (velocity lags vorticity), compressible noise, one case diverges, spurious ripple. Domain plugins add their own, for example wrong wall value or a leaking inlet.

**Threshold for "seen".** For pointwise metrics: above the matching floor and above the user's tolerance. For distributional metrics: above the 95th percentile of the split-half null computed on the reference itself. In A5 that null is 0.137 for enstrophy with 50 cases, so a 9.8% enstrophy error from amplitude scaling is *not* detectable by that metric on this dataset. That sentence is the product.

**Output in the report.**

```
This protocol cannot notice:
  one case in 50 diverging late (mean and median metrics). Add worst_case@1.
  compressible noise in velocity. Add divergence@1 on predicted velocity.
  wrong trajectory with right statistics, if only spectra are reported.
```

## 4. Metrics: definitions that cannot drift

For a case c, variable v, lead t, quadrature weights w:

```
rel_l2@1        sqrt(sum_x w e^2) / sqrt(sum_x w u^2)     per (c, v, t), no epsilon
                undefined if the denominator is below its declared floor: shown as undefined, not as zero
vrmse@1         sqrt(mean_x w e^2) / std_x(u)             per (c, v, t)
spectrum_log_error@2   rms over k in [1, k_res] of log10 E_pred(k) - log10 E_ref(k)
                shells by rounded |k|, energy per unit k, band from the reference card
valid_time@1    first t where rel_l2 exceeds 0.3, in frames, time units and growth times
worst_case@1    max over cases, and the 95th percentile
fail_rate@1     fraction of cases that diverged or produced NaN
residual_over_floor@1  rms of the residual of the prediction divided by that of the reference, same operator
skill@1         1 - E_model / E_control                    per control
```

Aggregation order is fixed: space, then variable, then lead, then case. Interval: bias-corrected bootstrap over cases, clustered when a case has several starts.

**Generative models:** fair CRPS, energy score, variogram score, spread-skill with the (n+1)/n correction, rank histograms, and diversity measured against the reference's own conditional spread when twins exist.

## 5. Uncertainty

**Five representations.** Point, Samples(n), Quantiles(levels), Interval(level), Gaussian(mean, sd, optional split into epistemic and noise). Every method reduces to one. Conversions lose information and are named.

**Default target.** "At least 90% of the field inside, for at least 90% of cases." Calibrate with the per-case quantile of the normalised residual (2608.28515). On your data it costs 13% in width over pooled pixels and answers a question someone might ask. Simultaneous bands cost 508% and are offered for scalar quantities of interest, where they are cheap and useful.

**Under shift.** Report empirical coverage per regime with no guarantee. Group-conditional calibration only where each group has enough cases.

## 6. Shift and the operating envelope

1. Declare regime axes and their scale (log for viscosity).
2. Read the training support from the model card.
3. Build a ladder of regimes: inside, edge, one step out, two steps out, plus a hold-out corner.
4. For each, generate a reference and re-verify it (O002). If it fails, raise resolution or drop the regime.
5. Score the model and the controls: persistence, coarse solver at several resolutions, twin.
6. Report *excess degradation* = (model ratio) / (control ratio), with intervals.
7. Envelope: the set of regimes where the one-sided upper confidence limit of the QoI error is below the user's tolerance. Between tested regimes the envelope is drawn as "not tested", not interpolated. Each regime's statement holds on its own. "All of these regimes pass" needs no adjustment (intersection-union). "At least one passes" does.

## 7. Dynamics

Four levels, reported separately, with the level that applies chosen from the predictability floor.

| Level | Question | Tools |
| --- | --- | --- |
| Instantaneous | is the field right? | rel_l2, vrmse, spectra |
| Trajectory | for how long? | valid time in growth times, error growth against the twin ceiling |
| Dynamical | right stability and frequencies? | shedding frequency, growth rates of linearised modes, periodic-orbit measures, semigroup consistency |
| Statistical | right long-time distribution? | spectra, moments, autocorrelation, Wasserstein-1 of observables against the split-half null |

Lyapunov estimates of learned models are offered only where the reference estimate is itself stable across segments.

## 8. Statistics, default procedure

1. Unit is the case. Differences are paired.
2. Two checkpoints: BCa bootstrap interval of the mean paired difference over cases.
3. Two training recipes: two-level resampling, seeds then cases. At least five seeds to speak about a recipe.
4. "As good as": two one-sided tests against a margin fixed in the protocol.
5. Several models: Holm adjustment. Performance profiles over cases instead of a single rank.
6. Planning: smallest detectable difference = 2.8 x SE of paired differences (80% power, 5% two-sided), from a pilot of 10 cases.
7. Test-set ledger counts distinct protocol-model combinations scored on the split. Above a declared budget the report says so. Thresholdout-style mechanisms are an option, not a default.

## 9. What SES will not claim

It will not certify a model. It will not turn a small residual into accuracy, a covered calibration set into a guarantee elsewhere, agreement with a solver into agreement with nature, or an average over cases into safety for one case. These sentences are printed where they apply.
