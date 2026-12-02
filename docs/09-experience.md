# The testing experience

How someone tests a model and understands the result. Design only. Evidence codes refer to [02-evidence](02-evidence.md).

## 1. What "best experience" has to mean

Satisfaction is not the target. A researcher who leaves happy with a wrong conclusion has had a bad experience. The goals are therefore measurable and include correctness:

| # | Goal | Target | How it is checked |
| --- | --- | --- | --- |
| G1 | First trustworthy result from a predictions file | 5 minutes | timed usability sessions |
| G2 | First result from your own PyTorch checkpoint | 30 minutes, adapter included | timed sessions, 5 people per round |
| G3 | First result from a verified public model on its public data | 10 minutes plus download time | timed sessions |
| G4 | From an open run to the worst regime's worst case | 3 clicks, 30 seconds | task test |
| G5 | Every number on screen has its interval, case count, floor and caveats one click away | 100% | automated UI test over all views |
| G6 | First partial results after starting a run | 60 seconds | instrumented runs |
| G7 | Open a finished run of 1,000 cases | 2 seconds | performance test |
| G8 | Playback of four 2D panels at 256² | 30 frames per second | performance test (C12 shows the data path allows it) |
| G9 | People draw the right conclusion | 4 of 5 participants state the correct verdict and its main caveat | comprehension test after each session |

G9 is the one most tools never measure and the one that matters most.

## 2. Four doors in

People arrive with different things. Each door ends at the same compatibility and validity check, so nobody can skip it.

| Door | You have | You do | The studio does |
| --- | --- | --- | --- |
| **Predictions** | arrays from any framework or language | `ses quick preds.npz ref.h5`, or drop the files on the Studio home page | infers the layout, asks only what it cannot infer (which axis is time, what the variables are), scores, and marks everything "uncarded" until a dataset card exists |
| **Your model** | a checkpoint and the code that builds it | pick an adapter template (PyTorch, JAX, Julia, ONNX), fill four functions, run the smoke test | builds a locked environment, runs one case, checks shapes, units and range against the reference, then the full run |
| **A public model** | a name from the catalogue or the Hub | choose it | downloads only what is needed, at a pinned revision, in its own environment. Unverified entries say so before you start |
| **A new simulation** | a question: what happens at Re 180? | pick a scenario, set parameters inside the declared range, choose models | runs the solver and the models, checks the new reference's floors, caches it in the reference bank |

When the studio cannot run something itself (a heavy GPU model on a laptop, a research repository that is not packaged), it prints the exact command to run elsewhere and a way to bring the predictions back. PINNeAPPle's arena does the same, and it is the honest answer to "I can't run it here".

## 3. Five levels of a result

Readers come with different questions (Evaluation Cards, arXiv 2606.09809, makes the same point). The answer to all of them is one record viewed at five depths, never five different reports.

```
 VERDICT     one sentence and three bullets, generated from rules and numbers, never free text
   |
 SCORECARD   accuracy . rollout . shift . uncertainty . physics . cost . reproducibility
   |         value, interval, floor, baseline skill, status chip
 EXPLORERS   regimes, rollouts, uncertainty, physics, cost, protocol
   |
 CASE        playback, probes, linked plots, similar cases
   |
 EVIDENCE    metric definition, case count, interval method, rules fired, floors, settings and their origin, hashes,
             the command that reproduces it
```

**Verdict** (example from a real kind of run):

> Usable for viscosity 5e-4 to 2e-3 at 10% one-step error with 90% confidence. Not tested beyond. Uncertainty under-covers after 20 steps (78% for a nominal 90%). This protocol cannot see compressible errors in velocity.

**Status chips** use shape and words as well as colour: pass, caveat, fail, not tested, unknown. "Unknown" is a first-class state (principle 6 of [03](03-concept.md)).

## 4. The explorers

```
+---------------------------------------------------------------------------------------------+
| Run 20261202-141500  vqvae-dit on ns2d v2        [Compare] [Report] [Reproduce]             |
| VERDICT  Usable for nu 5e-4..2e-3 at 10%, 90% conf. Under-covers after 20 steps.            |
+-------------------+-------------------------------------------------------------------------+
| SCORECARD         |  REGIMES                                     ROLLOUT                     |
| accuracy   pass   |   nu  4e-3  2e-3  1e-3  5e-4  2.5e-4          error                      |
| rollout    caveat |       [  ] [ok ] [ok ] [ok ] [fail]           |      ....persistence     |
| shift      caveat |   training support: 1e-3                      |   ...                    |
| uncertainty fail  |   novelty  .   .   o   .   .                  | ..  model (median, 90%)   |
| physics    pass   |   difficulty (control) shown separately       |.  ----- twin ceiling      |
| cost       pass   |                                              +--------------- lead       |
| protocol   2 gaps |  click a cell -> its cases, worst first                                 |
+-------------------+-------------------------------------------------------------------------+
```

| Explorer | Answers | Built from |
| --- | --- | --- |
| Regimes | where does it work? | parameter map (1D or 2D grid, parallel coordinates above two parameters), training support drawn on it, envelope, novelty and difficulty as **separate** layers |
| Rollout | for how long? | error against lead with persistence, twin ceiling and floor lines; valid-time histogram; divergence markers that keep failed cases in view |
| Uncertainty | is the stated uncertainty honest? | reliability diagram, coverage against lead for the named target, rank histograms, spread-skill with ensemble-size correction, interval width |
| Physics | is it physical, compared with the reference? | residual over floor through time, budgets, spectra, symmetry checks |
| Cost | is it worth it? | error against time with a solver ladder, breakeven number of solves |
| Protocol | could this evaluation have noticed? | canary matrix, rules fired, smallest detectable difference, test-set ledger |

**Why novelty and difficulty are separate layers.** Experiment A14 (02-evidence) tested the obvious idea of colouring regimes by distance to the training data. The distance detected every shift (AUROC 0.85 to 1.0 against in-distribution cases) but correlated **negatively** with error (Spearman -0.43, 60 cases): the far-away high-viscosity flows are easier. A single "OOD score" colour would have told users the opposite of the truth. The regime explorer therefore shows three things side by side: novelty (distance), difficulty (error of model-free controls at the same regime) and excess degradation (model against control).

## 5. One case

```
+------------------------------------------------------------------------------------+
|  case 17   nu 1e-3   seed 2000059      worst 3% of the run        [similar cases]   |
|  reference        prediction        error             uncertainty                  |
|  [  field  ]      [  field  ]       [  field  ]       [  field  ]                  |
|  one clock -------------o-----------------------------------  frame 23 / 100        |
|  shared colour scale from the reference, fixed in time                            |
|  probe (x=0.31, y=0.70): ref 1.92  pred 1.47  error -0.45  band [1.21, 2.30]        |
|  error vs lead   spectrum at frame 23   residual over floor   quantities of interest |
+------------------------------------------------------------------------------------+
```

The view adapts to the system (table in [10](10-all-domains.md), section 4): phase portraits and vector-field differences for ODEs, fan charts and marginal histograms for SDEs, synchronised fields for grids, a mesh view with surface quantities for CFD, attractor overlays for chaotic systems.

**Similar cases** come from a nearest-neighbour index over model-free features (spectra, statistics, parameters), optionally over the model's own latent. Three uses: the closest training cases to this test case (is it really new?), other test cases that fail the same way (is it a pattern?), and near-duplicates across splits (leakage, rule R005). FAISS fits this, but on this machine Windows blocked its compiled library at the time of testing (C17), so the core keeps an exact NumPy fallback, which is also what FAISS's flat index computes.

## 6. While it runs

- Cases stream in as shards commit. Partial scores show with a visible **interim** label and intervals that narrow.
- Stopping early is allowed only under a stopping rule fixed in the protocol, using intervals that stay valid when you look repeatedly (anytime-valid confidence sequences). Watching a normal bootstrap interval and stopping when it looks good would bias every result.
- Failures appear as they happen: a diverged case is shown at its divergence step, not hidden until the end.
- Cancel and resume are one click each. Resume never repeats a committed shard (04, section 4).

## 7. Comparing two runs

1. **Comparability gate first.** Same cases, task, reference version and metric ids, or the comparison is refused with the list of differences.
2. **Who wins where:** the regime map coloured by the paired difference, with intervals. One average hides this; the map shows it.
3. Paired distributions per metric, and a difference playback (A's error minus B's error) for any case.
4. A non-inferiority answer when a margin is declared, never "not significantly different" (rule S009).

## 8. The simulation lab

```
scenario  [cylinder wake v]   solver [ESI v2606 in WSL v]   models [MeshGraphNet] [mine]
Re  [====|=======] 180   (training support of "mine": 100..150, so this is outside)
                                  [Run]   est. solver 6 min, models 4 s
```

- Scenarios are templates with declared parameter ranges, meshes and the quantities engineers read (drag, lift, Strouhal number).
- Every new reference is audited before use: resolution check, budgets, comparison with a benchmark where one exists.
- Results are cached in a reference bank keyed by scenario, parameters, solver version and mesh, and can be published to the Hub so the next person does not pay for the same run.
- What the lab cannot do: run OpenFOAM in a browser, or quickly on a laptop at 3D production resolution. The lab says how long a run will take before it starts.

## 9. Sharing and verifying

- A report: self-contained HTML (opens offline), PDF, LaTeX tables with the record id in a footnote.
- A record bundle: manifest, scores and either summaries or full predictions, pushed to a Hugging Face dataset.
- A public page for that bundle on the hub, rendered in the reader's browser straight from the Hub's files. This was checked: Hub files answer range requests from any web origin through their CDN (C16). No server runs.
- A verification badge for a README, at the level reached (V0 to V4). V1 (rescoring from stored predictions) needs no GPU and can run on free CI for public repositories.

## 10. When something blocks

Every block names the cause, the rule or system that raised it, and the fastest fix. Examples:

| Situation | Message |
| --- | --- |
| Windows blocked a library | "Windows Smart App Control blocked torch\lib\asmjit.dll. This is a Windows security setting, not a model failure. Fastest fix: run this model's host in WSL2 (one command, below). We will not suggest turning the protection off." |
| Pixel-level calibration split | "Blocked by U001: calibration must use whole trajectories. Your split shares trajectories between calibration and test. Fix: use the case-level split (already prepared)." |
| Model trained on the test set | "Blocked by T006: Walrus lists this dataset in its training data. Results can be shown as in-distribution performance, not as generalisation." |
| Unknown units | "Units of `p` unknown. Physics diagnostics that need them are off. Set them in the dataset card to turn them on." |

## 11. Surfaces and technology

| Surface | For | Built with |
| --- | --- | --- |
| Studio (local web app) | daily work | React 19 and TypeScript on Vite 8; uPlot for time series, Observable Plot for statistics, WebGL (regl) for fields, vtk.js for meshes, DuckDB-wasm or hyparquet for score tables, zarrita for Zarr; served by FastAPI on localhost |
| Notebook widgets | Jupyter, marimo, Colab | the same components through anywidget |
| Command line | scripts and CI | Python |
| Public hub | browsing, leaderboards, verified records | the same front-end built as a static Hugging Face Space, reading Hub datasets directly |
| Try-a-model demos | curated public models | Gradio on ZeroGPU (two Spaces free per account, C18) |

All front-end libraries named are MIT, ISC, BSD or Apache-2.0 (registry check, 2026-12-02).

**Why not Streamlit or Gradio for the Studio.** Both rebuild the page from server state on interaction. The Studio needs linked views over thousands of cases and synchronised playback, which they make slow or impossible. Gradio stays where it is strong: small public demos.

**The cost of this choice.** A TypeScript front-end is a second language for a Python researcher. It is mitigated by building it after the Python core and keeping it thin: all statistics come from the core, the front-end only queries and draws.

## 12. How the experience will be validated

1. **Clickable mock first.** Before the front-end is built, a static mock with real numbers from 02-evidence (canary matrix, viscosity ladder, coverage table) is tested with five researchers on six tasks. Pass: G4 and G9 met. Two rounds at most before building.
2. **Task tests per release.** Five participants per round (a common rule of thumb for finding most usability problems in a round), think-aloud, timed tasks G1 to G4, comprehension G9.
3. **Performance budgets in CI.** G6 to G8 measured on a fixed dataset; a regression fails the build.
4. **Accessibility in CI.** Automated checks for contrast and keyboard access; every chart has a table view.
5. **Dogfooding.** Your own studies are the first runs. A view that you never open after a month is removed.
