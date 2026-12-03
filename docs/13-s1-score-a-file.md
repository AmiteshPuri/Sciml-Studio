# S1: score a file

Status on 2026-12-03: started and mostly built. Two of the three exit tests pass; the third needs one public file downloaded. The exit test from [08](08-roadmap.md): *reproduces a public prediction file; known-answer tests of grid and ODE packs pass; a pixel-level split is blocked.*

## 1. Exit test

| Item | Status | Evidence |
| --- | --- | --- |
| Known-answer tests of the grid and ODE packs pass | **passed** | `ses selftest`: 15 checks. Relative L2, RMSE and VRMSE against closed forms for advection, heat and a harmonic oscillator, to about 1e-16. Spectra against Parseval and scaling. Valid time against its closed form. Lorenz-63 leading Lyapunov exponent 0.9054 against the reference 0.906. BCa coverage 93% at nominal 95%. Frames treated as independent shrink the interval by 3.10, close to the predicted √10 (evidence A7) |
| A pixel-level split is blocked | **passed** | Rules R006 (a task scoring a split of pixels or frames, or a split the dataset does not have), S005 (statistics over frames or pixels) and U001 (calibration on pixels, or on the scored split). Each has a fixture that must fire and one that must not, in `tests/test_rules.py` |
| Reproduces a public prediction file | **open** | The PDEBench FNO re-evaluation stores predictions, targets and per-sample scores (MIT licence). Reproducing its scores needs one file downloaded; nothing has been downloaded yet |

## 2. Checked on your data

- **Evidence A1, reproduced by the product code.** A perfect in-band model (the stored NS2D vorticity projected onto |k| ≤ 21 per axis), scored with `ses score` through the reconstruction task and protocol of S0, gives 0.33286249452501143 on the 192 frames of exp7. exp7 computed that number with its own code a day earlier; the two agree to 1e-9. This exercises the HDF5 reader, frame selection by offset, the scorer, the reduction order and the summary.
- **The regenerated Li et al. data.** Persistence predictions for the 100 test trajectories, scored through the S0 plan `li2021-bring-predictions@1`, take 2 seconds. Persistence reaches 0.78 relative L2 at lead 40 (95% BCa 0.768 to 0.796), and its median valid time is 6 time units.
- **The rule engine caught a protocol written in S0.** The Li et al. protocol asked for a spectral metric while the reference card leaves the resolved band unknown. Rule R004 blocked the plan; the metric was removed rather than a band invented.

## 3. What exists

| Command | Does |
| --- | --- |
| `ses quick PRED REF` | scores a predictions file against a reference with no cards. It infers the axes when the shape leaves no doubt and otherwise says which flag answers the question. Adds a persistence control when the predictions start after frame 0, groups frames into cases on request, and marks everything uncarded |
| `ses score PRED --plan PLAN` | scores stored predictions for a plan of cards. It runs the rules first and scores nothing if a block is not overridden with a written reason |
| `ses check PLAN` | runs the rules only |
| `ses explain PROTOCOL KEY` | shows which protocol level set a value |
| `ses cards` | validates every card against the card language |
| `ses selftest` | runs the known-answer checks |

Every run is a directory `runs/<run_id>/` with `manifest.json` (written as running, then completed or failed, with the code commit and whether the tree was dirty), `eval.log`, `metrics.jsonl`, one Parquet score table per predictor (one row per case, offset, lead, variable and metric), `summary.json`, and `report.html`, which is self-contained and opens offline.

**Prediction files, version 0.** An npz, npy or HDF5 file with one array per output variable of the task, named after it, with axes case, then offset (when the task has several starts), then lead (when it rolls out), then the dataset's spatial axes. An optional `case_index` array gives the dataset case of each row. Zarr prediction sets come in S3.

**Tests.** `pytest` runs 67 tests in about 10 seconds: known answers, an independent check of the BCa interval against SciPy, two fixtures per rule, the S0 planted errors, end-to-end runs on synthetic files, and the two reproductions on your data (they skip unless `SES_ROOT_STUDIES` is set).

## 4. Decisions taken while building

- **D5, amended.** Protocol layers merge with OmegaConf, as decided. Cards are validated by the field list `src/ses/spec/fields.yaml` itself, not by generated Pydantic models: S0 showed the card language is conditional (a field applies only for some supports) and three-valued (value, unknown, none). A Pydantic layer would duplicate the field list and give worse messages. Say if you want Pydantic anyway.
- **A new rule, M001.** Every metric's needs (truth, support, output, capability, time, band) must be met by the task, the data and the model. It is what refuses pointwise error against an SDE's ensemble truth.
- **The report draws inline SVG** instead of embedding Plotly, which [06](06-tools.md) had adopted for report plots. A Plotly page needs megabytes of script inlined to open offline; the SVG report is a few hundred kilobytes and has no script at all.
- **The spec moved into the package** (`src/ses/spec/`), so the installed tool and the cards share one definition. `tools/s0_check.py` now runs on the package; the planted-error test moved to `tests/test_cards.py`.
- **Cards gained `source.key` and `source.dims`,** so a dataset file can be read without guessing its layout.

## 5. What remains in S1

1. Download one prediction file of the PDEBench re-evaluation, add its two nRMSE definitions as metric ids (the per-timestep one is SES's relative L2 with its reduction order; the global one is a joint norm), and reproduce the stored per-sample scores.
2. `ses data add`: write a draft dataset card from a file, with `sources:` filled automatically (S0 finding, section 3).
3. LaTeX tables, locked protocol keys, and per-case content hashes.

## 6. Limits

- No model is run yet; S1 scores stored predictions. Running models in their own environments is S3.
- `ses quick` asks rather than guesses for three-axis arrays, which could be one 2D field per case, a 1D rollout or an ODE trajectory.
- A vector state stored as separate variables (x, y, z) is scored per variable and then averaged; stored as one array with a component axis, it is scored as one vector. Which the ODE pack should prefer is open.
- Only Python and the libraries already installed were used; nothing was downloaded or installed.
