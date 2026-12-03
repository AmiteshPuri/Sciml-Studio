# System design

Status: design only. Nothing here is built. Evidence codes refer to [02-evidence](02-evidence.md).

## 1. Requirements

**Functional**

| # | The system must |
| --- | --- |
| F1 | Register a dataset by reference, without copying or loading it, and describe it in a sidecar card |
| F2 | Audit a dataset and produce a credibility card: floors, resolved band, duplicates, defects |
| F3 | Accept stored predictions from any framework or language |
| F4 | Run a model in its own environment when the user wants that |
| F5 | Merge four levels of configuration, validate the result, record where each value came from |
| F6 | Check validity before running: pass, caveat, block, each with a rule id and a reason |
| F7 | Certify the protocol with canaries and list its blind spots |
| F8 | Infer in chunks, resume after any interruption, keep failures |
| F9 | Score out of core and keep per-case results |
| F10 | Compare runs only when comparable, paired by case |
| F11 | Produce a self-contained report and an immutable record |
| F12 | Verify a record at a stated level |

**Non-functional, with numbers**

| # | Requirement | Target |
| --- | --- | --- |
| N1 | Memory of the core while scoring | 2 GB or less |
| N2 | Work lost when killed at any moment | one shard or less |
| N3 | Rescoring from stored predictions | relative difference 1e-9 or less |
| N4 | Re-inference, same machine and settings | bitwise, else 1e-5 or less per sample (A10) |
| N5 | First result from a stored prediction file | five minutes with `ses quick`, no adapter, no card, no server |
| N6 | Code from a model repository in the core process | never |
| N7 | Playback | 30 fps for four panels at 256², 2D |
| N8 | Runs natively on Windows and Linux | core yes, model hosts where their environment allows |
| N9 | Cost | free and open-source only |

**Assumptions.** One developer, one main machine (16 GB RAM, 8 GB VRAM), datasets from megabytes to about 100 GB, hundreds of cases, one GPU job at a time.

## 2. The shape

```
 notebook     CLI      HTTP API     CI gate      viewer
     \         |          |           |           /
      +--------+----------+-----------+----------+
                          |
                   Plan  (resolved, hashed)
                          |
        Checker ----------+---------- Audit and canaries
                          |
   ============ narrow waist: three file formats ============
     Cards (YAML)      Prediction Set (Zarr)     Record (JSON)
   ===========================================================
            |                  |                  |
        Readers          Model hosts           Scorers
     HDF5 Zarr NetCDF   one process per      per-case tables,
     npz Parquet mesh   environment          statistics, reports
```

Everything above and below the waist can change without touching the other side. The waist changes only with a version number.

### Processes

```
+---------------- core environment (Python 3.12, no torch) -----------------+
|  ses CLI / API --> job queue (SQLite) --> supervisor --> scorer           |
|                                              |                            |
+----------------------------------------------|----------------------------+
                 JSON lines over stdin/stdout  |  arrays in shared memory
                                               |  (files when the host is remote)
   +------------------------+   +--------------v---------+   +------------------+
   | host: your py3.11      |   | host: py3.13 + JAX     |   | host: solver     |
   | torch 2.8 env          |   |                        |   | (exponax, OpenFOAM)|
   +------------------------+   +------------------------+   +------------------+
```

A solver is a host like any other. Baselines, OOD references, twin runs and coarse "cheap" competitors then use the same code path as neural models.

## 3. Objects

| Object | Identity | Holds | Written by |
| --- | --- | --- | --- |
| **Case** | dataset id + case id | one independent physical experiment: a trajectory, a parameter draw, a geometry | dataset |
| **Dataset card** | id, version, content id | variables, quantities, units, axes, grid and registration, boundaries, equation and parameters, splits, regime axes | user, assisted |
| **Reference card** | dataset id + audit id | solver, scheme, resolution, resolved band, floors, defects, semantics, credibility level | `ses audit`, then user |
| **Task** | id, version | inputs, outputs, history, stride, horizon, initial offsets, region masks, what is claimed | user |
| **Model card** | id, weights hash, code hash, environment lock | signature, time step, capabilities, normalisation owner, training lineage and support, licences, trust tier | user, assisted |
| **Protocol** | hash of the resolved profile | metrics, diagnostics, shifts, UQ target, statistics, acceptance rules, retention | four levels merged |
| **Prediction Set** | fingerprint | arrays, per-case status, timings, seeds, precision | host or user |
| **Score table** | fingerprint + metric ids | one row per case, lead, variable, region, metric | scorer |
| **Record** | run id, hash | everything above by reference, rules fired, environment, verification results | runner |
| **Scenario** | id, version | a family of cases a solver can generate: generator, parameter ranges, quantities of interest, benchmark values | user (added in S0) |
| **Plan** | id, version | one evaluation: task, model or none, protocol, overrides with written reasons | user (added in S0) |

The card language for these objects, with every field and the rules that read it, is fixed in [spec/cards.md](../spec/cards.md). Real cards for six examples are in [cards/](../cards/). The YAML examples below predate S0 and show the idea; where they differ, the cards are the reference.

**Why Task is separate.** Your Navier-Stokes data can be one-step (1 frame in, 1 out), FNO-style (10 in, 40 out), reconstruction, or a generative next-step. These are four tasks on one dataset. Without the object, the adapter hard-codes the choice and models stop being comparable.

**Why Reference is separate.** The same arrays support two claims, "emulates this solver" and "solves this equation", with floors that differ by about six orders of magnitude (1.8e-7 in A1, 0.197 in A2).

### Dataset card, example written for your real file

```yaml
kind: dataset
id: ns2d-kolmogorov-64
version: 2                       # 2 = projected onto the resolved band, see A1
source: {path: dataset.h5, format: hdf5, layout: "{split}/{variable}[case,time,y,x]"}
content: {mode: per-case, algo: sha256, quick: "size+mtime+sampled blocks"}
variables:
  vorticity:  {quantity: vorticity_z, unit: "1", role: state}
  velocity_u: {quantity: velocity_x,  unit: "1", role: state, derived_from: vorticity, via: streamfunction}
  velocity_v: {quantity: velocity_y,  unit: "1", role: state, derived_from: vorticity, via: streamfunction}
grid: {type: uniform, shape: {y: 64, x: 64}, extent: {x: [0, 2pi], y: [0, 2pi]}, registration: node, periodic: [x, y]}
time: {step: 0.04, count: 120, origin: "after 4.0 time units of spin-up"}
physics:
  equation: navier-stokes-2d-vorticity
  parameters: {nu: 1.0e-3}
  forcing: {kind: kolmogorov, wavenumber: 4, amplitude: 1.0, acts_on: vorticity}
  conventions: {u: "d(psi)/dy", v: "-d(psi)/dx", omega: "dv/dx - du/dy"}
cases: {unit: trajectory, splits: {train: 500, val: 50, test: 50}, seeds: {train: 42, val: 1000042, test: 2000042}}
regime_axes: {nu: {scale: log}, forcing_wavenumber: {}, ic_std: {}}
license: own
```

The line `derived_from: vorticity` is what lets the checker say that a divergence diagnostic would be vacuous here.

### Reference card, produced by the audit

```yaml
kind: reference
dataset: ns2d-kolmogorov-64@1
semantics: direct simulation, truncated spectral (|k| <= 21 per axis)
solver: {method: pseudo-spectral RK4, resolution: 64, dt: 2.0e-3, dealias: "2/3 on inputs only"}
resolved_band: {kmax_per_axis: 21}
floors:
  operator_residual: {raw: 2.41, projected_4th_order: 0.0066, unit: "of rms(dw/dt)"}
  resolution_64_vs_128: {lead_10: 0.072, lead_50: 0.148, lead_100: 0.197, unit: "relative L2, vorticity"}
  predictability: {growth_rate: 0.335, one_percent_reaches_30_percent_after_frames: 254}
defects:
  - id: OUT-OF-BAND
    severity: block
    finding: 12.9% of enstrophy above the cutoff, passive aliasing products
    treatment: project before scoring, then publish as version 2
credibility: C1                  # provenance known, self-consistency failed
```

### Task, model, protocol

```yaml
kind: task
id: ns2d-next-40
dataset: ns2d-kolmogorov-64@2
inputs: {variables: [velocity_u, velocity_v, vorticity], history: 1}
outputs: {variables: [vorticity], horizon: 40, stride: 1, mode: autoregressive}
initial_offsets: [0, 40]         # two starts per case, clustered by case in the statistics
claim: emulates-solver           # or: solves-equation. Decides which floor applies
```

```yaml
kind: model
id: vqvae-dit-vit
weights: {path: latest.pt, hash: sha256:..., format: torch-zip, loader: weights_only}
runtime: {env: envs/pinns.lock, python: "3.11", adapter: adapters/vqvae_dit.py, device: cuda}
signature: {inputs: {state: [C, y, x]}, outputs: {state: [C, y, x]}, dt: 0.04, resolution: 64}
capabilities: [step, sample]
normalisation: adapter
training: {dataset: ns2d-kolmogorov-64@1, split: train, support: {nu: [1.0e-3, 1.0e-3]}}
licences: {code: own, weights: own}
trust: T2
```

```yaml
kind: protocol
extends: [global/default, domain/incompressible-2d, dataset/ns2d-kolmogorov-64]
inference: {precision: fp32, tf32: false, batch: 16, seed: 7, samples: 32}
retention: {samples: summary, keep_full_cases: 4}
metrics: [rel_l2@1, vrmse@1, spectrum_log_error@2, valid_time@1, worst_case@1]
diagnostics: [residual_over_floor@1, enstrophy_budget@1, velocity_vorticity_compat@1]
controls: [persistence, climatology, coarse-solver-32, twin-1pct]
uq: {representation: samples, target: field-fraction-per-case, level: 0.9, calibrate_on: val}
statistics: {unit: case, interval: bca-bootstrap, pairs: by-case, multiplicity: holm}
primary: {metric: rel_l2@1, variable: vorticity, lead: 10, region: all}
accept: {rule: non-inferior, margin: 0.02}
```

### How the four levels merge

1. Order: global, domain, dataset, run. Later levels override earlier ones.
2. Maps merge by key. Lists replace, unless written as `{add: [...], remove: [...]}`.
3. A level can mark keys `locked`. Overriding a locked key is an error, as in your `load_experiment_config`. Domain profiles lock the rules of physics, not preferences.
4. Every value in `resolved_protocol.yaml` carries its origin: level, file, line. `ses explain plan.yaml uq.level` prints the chain.
5. A protocol names exactly one **primary endpoint** (metric, variable, lead, region). Everything else is exploratory and is labelled so in the report.

## 4. A run, step by step

```
resolve --> check --> audit* --> canaries* --> smoke --> infer --> score --> analyse --> report --> verify
              |                                            |          |
            block                                     shard k     shard k
       (reason, override)                          done / failed   (no model needed)

* cached: runs once per dataset version and protocol
```

Each step is idempotent and has a fingerprint. Rerunning the same command skips finished steps. A new metric reruns `score` onward only. New weights rerun `smoke` onward.

**Fingerprint of a Prediction Set** = hash of {dataset content id, cases, task, weights hash, adapter code hash, environment lock hash, precision flags, seed, sample count, host protocol version}. Batch size is recorded and left out, because it changes results by about 1e-6 (A10). Precision and TF32 are in, because they do not.

**Seeds** are derived per (case, offset, sample) with a counter-based generator, so a sample does not depend on batch order, shard order or which worker ran it.

**Job states.** `queued -> leased -> running -> scoring -> completed`, with `failed` (exception), `killed` (lease expired), `cancelled`. Execution is **at-least-once**: in one of 14 crash tests a live worker outlasted its lease and a job ran twice (C8). Three things make that harmless: a lease several times longer than the heartbeat that renews it, the attempt number as a fencing token on every commit, and shard commits that are create-if-absent renames, so a late worker cannot overwrite a finished shard. A worker that dies loses its lease and the job is requeued with a new run id whose `parent_run_id` is the old one, following your provenance convention.

## 5. Model host

**Contract.** A small package with no dependency beyond the standard library and NumPy, installed into the model's environment. It must work on Python 3.9 to 3.15, because that is where models live.

```python
class Adapter:
    def load(self, card, device): ...
    def describe(self): ...                       # signature, capabilities, parameter count
    def predict(self, batch): ...                 # {name: array} in physical units -> {name: array}
    # optional, declared in capabilities:
    def init_state(self, batch): ...
    def step(self, state, t): ...
    def sample(self, batch, n, seeds): ...
    def members(self): ...
    def encode(self, batch): ...
```

The shim runs the rollout loop, so arrays do not cross the boundary at every step. A rollout writes frames progressively and reports each lead.

**Transport.** JSON lines on stdin and stdout for control (38 µs a round trip), arrays in named shared memory (1.0 GB/s round trip), or memory-mapped files when the host is in WSL, a container or another machine (0.3 GB/s) (C6). No ports, no HTTP, no firewall prompt.

```
-> {"op":"hello","protocol":1}
<- {"ok":true,"python":"3.11.15","torch":"2.8.0+cu129","device":"cuda:0"}
-> {"op":"load","card":"...","precision":"fp32"}
<- {"ok":true,"params":1283595,"peak_mb":268}
-> {"op":"rollout","block":"shm://b17","cases":[0,1,2,3],"leads":40,"out":"shm://b18"}
<- {"event":"lead","case":0,"lead":1} ...
<- {"ok":true,"status":["ok","ok","diverged@23","ok"],"seconds":4.1,"peak_mb":1460}
```
(Message values are illustrative.)

**Adopt before writing.** Appose 0.12 (BSD-2, Python 3.9+) already implements a worker contract over stdin/stdout, shared-memory arrays and environment building with uv or pixi. A two-day spike decides: use Appose, or copy its contract.

**Environments.** `uv` builds and locks one environment per model card. `pixi` for those that need conda packages. The lock file hash is part of identity.

**Where hosts run.**

| Place | Use it for | Why |
| --- | --- | --- |
| WSL2 Linux on this machine | default for new models, PhysicsNeMo, SFNO, OpenFOAM | not subject to Smart App Control (C1), Linux-only wheels work (C15), the CFD track needs it anyway |
| Native Windows process | environments you already have, and the core itself | works today, but DLLs are blocked intermittently (C1) |
| SSH or Slurm | later | same protocol, files instead of shared memory |

**Two supported layouts.** (a) Everything native on Windows. (b) Everything in WSL2, with only the browser on Windows. A mixed layout (core native, host in WSL2) works through files and is meant for a single awkward model: shared memory cannot cross the boundary and `/mnt/c` is slow. Pick one layout per SES_HOME and keep the store on that side's native disk.

Error `WinError 4551` (Application Control) is reported as "environment blocked by Windows policy, not a model failure", with retry. The tool never suggests disabling protection.

## 6. Storage

```
SES_HOME/                       outside OneDrive, for example C:\ses or ~/ses in WSL
  registry/                     text only, can be a git repository
    datasets/ references/ tasks/ models/ protocols/
  store/
    predictions/<fingerprint>.zarr     write once
    scores/<fingerprint>.parquet
    playback/<fingerprint>/            derived, can be deleted
  runs/<run_id>/                your convention, unchanged
    manifest.json metrics.jsonl eval.log
    resolved_protocol.yaml  check.json  report/  plots/
  cache/                        bounded, least recently used
  index.sqlite  queue.sqlite    rebuildable: `ses index rebuild`
```

**Prediction Set layout.** Zarr v3 with sharding. Dimensions `case, offset, lead, sample, variable, *space`. Chunk about 1 to 4 MB, shard 64 to 256 MB. A shard is the unit of commit and resume. Meshes use one group per case because sizes differ. Why sharding: 10,000 small files write at 14 MB/s here, shards at 545 MB/s (C7).

**Retention** is declared in the protocol: `full`, `summary` (mean, variance, seven quantiles, per-case energy-score terms computed while samples are in memory) or `scores-only`. Example for 50 cases, 100 leads, 3 variables, 64²: deterministic 0.25 GB, 100 full samples 24.6 GB, summary about 2.2 GB.

**Reading data.** `h5py` and `zarr` directly, wrapped in labelled arrays only at the edge. A reader returns one case at a time. Dask is an optional backend. Existing HDF5 stays where it is.

**Hashing.** Per case, on first read, cached with size and modification time. Full files are never hashed up front (33 minutes per TB, C13). Text is hashed with normalised line endings, because git on Windows changes them.

## 7. Scoring

- The scorer reads a shard, the matching reference cases and the protocol. It never imports torch.
- Per-case rows are kept forever. Averages are queries, not data. 500 cases x 100 leads x 4 variables x 30 metrics is 6 million rows, about 50 MB of Parquet, queried with DuckDB.
- A metric is a function plus a **metric id**: name, version, and parameters that change its value (norm, axes, weights, order of averaging). Two results share a column only if the ids match.
- Derived variables (vorticity, kinetic energy) are computed for reference and prediction with the *same* declared operator.
- Order of reduction is fixed and visible: space, then variable, then lead, then case.
- A diverged case contributes its divergence lead and counts as a failure. It is never dropped.

## 8. Security

| Tier | What is loaded | Where | Protects against |
| --- | --- | --- | --- |
| T0 | stored predictions (Zarr, npz without pickle, HDF5) | core | everything except parser bugs |
| T1 | safetensors plus an architecture from a known package | host process | hostile weights |
| T2 | your own checkpoints and code, `weights_only=True` | host process, job limits | accidents |
| T3 | third-party code or pickles you reviewed, hash pinned | WSL2 or container, no network, read-only mounts | most hostile code |
| T4 | anything else | refused | |

- `.pt2` counts as T3. It executed code on load in both torch versions here (C10).
- Natively on Windows Home a process can be stopped from writing, not from reading or sending (C9). So T3 does not exist natively. This is stated in the UI rather than implied.
- A trust decision is a line in the model card: tier, date, weights hash, code hash. A changed hash resets it.
- Tokens come from the environment or the Hub's own store and are never written to cards, logs or records.
- Pickle scanners (picklescan, modelscan, fickling) are a filter, not a boundary.

## 9. Interfaces

**Command line** (the primary interface)

```
ses quick pred.npz ref.h5             no cards: basic metrics, every claim marked "uncarded"
ses init                              create SES_HOME, refuse if inside a synced folder
ses data add dataset.h5               write a draft card, list the facts that are missing
ses audit ns2d-kolmogorov-64          credibility card
ses check plan.yaml                   rules only, no compute
ses explain plan.yaml KEY             where a resolved value came from
ses canary plan.yaml                  blind spots of this protocol
ses run plan.yaml                     everything, resumable
ses score preds.zarr --plan ...       bring your own predictions
ses compare RUN_A RUN_B               paired, refuses if not comparable
ses report RUN --to html|latex|json
ses verify RECORD --level 2
ses gate BASE NEW --margin 0.02       exit code for CI
ses ledger ns2d-kolmogorov-64         how many configurations have seen the test split
```

**Python**: the same verbs as functions that return plain objects. **HTTP** (FastAPI, only when the viewer needs it): read-only over runs, scores and playback tiles, plus job submission and cancellation, bound to localhost with a per-session token.

**What a check looks like** (mock-up; the two sample-size numbers come from A7)

```
$ ses check plan.yaml
  BLOCK   P001  divergence diagnostic on a state derived from a streamfunction
                velocity_u, velocity_v are derived_from vorticity: the value is zero by construction
  BLOCK   R003  no operator floor for residual@1
                run: ses audit ns2d-kolmogorov-64
  CAVEAT  U002  calibration and test share nu = 1e-3 only
                coverage will be reported as valid for this regime and empirical elsewhere
  CAVEAT  S001  50 test cases: the smallest paired difference you can expect to see
                at this lead is 0.0013 (paired), 0.024 (unpaired), 80% power
  PASS    27 rules
```

## 10. Viewer and report

- **Report first.** One self-contained HTML file per run: summary, permitted claims, tables with floors and intervals, plots, failure gallery, rules fired, environment. It opens without a server in ten years.
- **Player.** A small TypeScript component (WebGL, no framework) that shows reference, prediction, error and uncertainty with one clock, linked colour scales and a probe. It reads *playback packs*: uint8 or float16 tiles with the value range stored beside them, zstd or raw. The probe asks for exact float32 values. Measured: 256² float32 from 53 to 210 fps, 512² uint8 from 48 to 270 fps, over local HTTP, before drawing (C12).
- **One component, three shells:** embedded in the report for small cases, wrapped with `anywidget` for notebooks, served by `ses ui`.
- **Streamlit is not used for playback.** If you want a form-based dashboard later, it can wrap the same component.
- Colour scales are computed from the reference only and fixed over time. A per-frame autoscale hides divergence.
- When uncertainty is unavailable, its panel says why. It is never filled with a substitute.

## 11. Verification levels

| Level | What is repeated | Passes when |
| --- | --- | --- |
| V0 | nothing, hashes only | every referenced file matches |
| V1 | scoring from stored predictions | 1e-9 relative |
| V2 | inference, same machine and lock | bitwise, or per-sample 1e-5 |
| V3 | inference on another machine | per-sample tolerance measured by the record itself (batch, device and precision probes) and metric within its interval |
| V4 | independent implementation | conclusions unchanged |

A record states the highest level it has passed and who passed it.

## 12. Testing the evaluator

1. **Known-answer tests**, numbered, also runnable as `ses selftest` in the style of your `smoke_test.py`:
   exact advection-diffusion and Taylor-Green decay; Cole-Hopf Burgers; manufactured Darcy; NASA grid-convergence example (p = 1.786170, f_h0 = 0.97130, GCI12 = 0.103083%); Kolmogorov stability threshold (9.9669 at alpha = 1); Schäfer-Turek cylinder at Re 20 (C_D = 5.57953523384, C_L = 0.010618948146, dp = 0.11752016697); Gaussian CRPS closed form; interval coverage for perfect ensembles (A9); Beta-distributed conformal coverage (A8).
2. **Order-of-accuracy tests** for every differential operator.
3. **Cross-checks** against `scoringrules`, `scores`, `the_well` metrics, with disagreements explained rather than averaged.
4. **Property tests** (hypothesis): invariance under case permutation, chunking, batch size, unit change.
5. **Every rule has two fixtures:** one that must fire and one that must not.
6. **Crash tests:** kill the worker at random points, resume, compare byte for byte.
7. **Conformance kits** for readers and adapters, run by plugin authors.

`pytest` for the package, because it is a library that others extend. `ses selftest` for users. This departs from your one-`smoke_test.py` convention on purpose (decision D7).

## 13. Package layout

```
src/ses/
  core/        ids, hashing, units, errors, cards (pydantic), no I/O
  data/        readers, per-case access, content ids
  audit/       floors, bands, duplicates, credibility
  check/       rule engine, rules/*.py
  plan/        layering (omegaconf), resolution, fingerprints
  host/        client, transports, environment builder
  jobs/        queue, supervisor, resources
  score/       metrics, diagnostics, reductions
  stats/       pairing, bootstrap, equivalence, power
  uq/ shift/ canary/ reference/
  record/ report/ cli/ api/
packages/ses-host/     stdlib + numpy, Python 3.9+
packages/viewer/       TypeScript
```

Import rules are enforced in CI with `import-linter`: `core` imports nothing from the project, `score` never imports `host`, nothing imports torch. Plugins register through entry points: readers, metrics, diagnostics, rules, adapters, solvers.

## 14. Failure modes

| Failure | Detection | Response |
| --- | --- | --- |
| Host killed, out of memory | lease expires, Job Object reports | requeue from last committed shard, halve batch once, record it |
| VRAM busy | NVML free memory against the smoke-test peak plus 20% | wait in queue, do not start |
| Model diverges | NaN, Inf or declared bound | case marked `diverged@lead`, run continues |
| DLL blocked by Windows | WinError 4551 | classify as environment, retry, suggest WSL host |
| Two OpenMP runtimes | separate processes | cannot occur in the core by construction |
| Worker slower than its lease | attempt number differs at commit | its result is discarded, the first committed shard stays |
| Disk full | reserve check before run | stop before starting, show what to delete |
| Dataset changed under a run | per-case hash mismatch | stop, mark the run invalid |
| OneDrive or antivirus locks a file | write to temp, rename, retry with backoff | fail with the path named |
| Adapter returns wrong units or shape | smoke test on one case, range check against the reference | block before the long run |
| User edits a protocol after seeing results | hash differs | new protocol id, ledger shows both |

## 15. Trade-offs

| Decision | Gain | Cost | Revisit when |
| --- | --- | --- | --- |
| Predictions as the interface | any framework, rescoring, safety | disk space | stores exceed 1 TB |
| One process per environment | no conflicts, isolation | startup seconds, one more package | never, probably |
| No Dask by default | simple, predictable memory | no automatic parallelism | a single case exceeds RAM |
| SQLite lease queue | no server, recovers from crashes (C8) | one machine, at-least-once | second worker machine |
| Files as truth | survives everything | index can lag | never |
| YAML plus CLI before UI | fast to build, scriptable | less friendly | a non-programmer needs it |
| Report before dashboard | permanent, shareable | not interactive beyond the player | people ask to browse many runs |
| Blocks with override | trust | friction | a rule is overridden in most runs: fix the rule |
| MLflow as exporter only | no second source of truth | MLflow users see a copy | a group already runs an MLflow server |
| Apache-2.0 core, GPL tools as separate processes | free reuse | foamlib, gmsh, fluidfoam stay optional | never |

## 16. What I would revisit as it grows

A registry shared by a group needs locking and review, probably a git repository with CI rather than a server. More than one GPU needs lanes per device. Above about 1 TB of predictions, stores should move to object storage with the same layout. Only then does a database server earn its place.
