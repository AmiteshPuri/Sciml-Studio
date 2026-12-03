# Card language 0.1

Status: written in S0, the paper prototype, on 2026-12-03. Cards are the text part of the narrow waist ([04](../docs/04-system-design.md), section 3). This page says how they are written. [fields.yaml](../src/ses/spec/fields.yaml) lists every field, when it applies and which rules read it; [metrics.yaml](../src/ses/spec/metrics.yaml) lists the metric ids with what each needs; [rules.yaml](../src/ses/spec/rules.yaml) lists every rule; [s0-findings.md](s0-findings.md) says what writing real cards changed; [s0-coverage.md](s0-coverage.md) is the generated report of the exit test.

## 1. Seven kinds

| Kind | One card per | Points to |
| --- | --- | --- |
| dataset | version of a dataset | what it was derived from, or the scenario that generates it |
| reference | audit of a dataset version: what the truth is and how far to trust it | dataset |
| scenario | family of cases a solver can generate, with declared parameter ranges | nothing |
| task | way of using a dataset: inputs, outputs, horizon, claim, truth used | dataset |
| model | set of weights and code, with signature, capabilities and training lineage | its training dataset |
| protocol | one level of the evaluation profile: global, domain, dataset or run | the levels it extends |
| plan | one evaluation to check and run | task, model (or `none` for stored predictions), protocol |

`scenario` and `plan` are new in S0. The other five are the objects of [04](../docs/04-system-design.md).

## 2. Every applicable field has a value, `unknown` or `none`

- `unknown`: the fact exists but is not known. The reason goes under `unknowns:`, keyed by field path. A rule that needs the fact reports that it cannot decide instead of guessing.
- `none`: known to be absent (no forcing) or meaningless for this case (no predictability floor for a single path of an SDE).
- A field whose condition does not hold is left out: grid fields on a mesh dataset, a time step on a steady problem.
- Leaving out a field that applies is an error. This is the S0 exit test.
- No allowed value may be spelled `unknown` or `none`. The steady time type is `steady` for that reason.

## 3. Identity, status, references, roots

- Every card has `kind`, `id`, `version` (an integer), `status` and `title`.
- `status` is `real` (the thing exists), `planned` (it will be produced) or `example` (illustrative, nothing exists). A card may not claim a stronger status than any card it points to: a plan that uses an example model is an example.
- A reference is `id@version`. Things outside the registry are URIs: `hf://datasets/owner/name@revision`, `doi:...`, `arxiv:...`.
- Local paths start with a root name, as in `studies:spectral-patch-tokenization-1/data/dataset.h5`. Roots are set per machine in SES_HOME, never in a card, so a card can be published without the layout of anyone's disk.
- A dataset version is a snapshot: a new version is a new card, linked by `lineage.derived_from` and `lineage.transform`. Cards do not inherit from each other, except protocols.

## 4. Provenance

`sources:` maps a field path to where the fact came from: the file (an attribute or the layout read from it), a sidecar file, code (file and function), a Hub card, a paper, an evidence code of [02-evidence](../docs/02-evidence.md), or an inference with its reasoning. The checker reports how many filled values carry a source. In S0 that was 43 of 720, and why that matters is in [s0-findings.md](s0-findings.md), section 3.

## 5. The five questions of docs/10, as fields

| Question | Field |
| --- | --- |
| Q1 where does the state live? | `support.type` (vector, grid, mesh, points, graph) and its block: grid shape, extent, registration (node, cell or offset with its formula), periodic axes, array axis order; mesh element, per-case meshes, node count, markers, weights; vector dimension and components |
| Q2 how is time sampled? | `time.type` (steady, uniform, irregular, continuous), step, count, origin |
| Q3 what kind of truth exists? | the dataset's `truth.type` (deterministic, ensemble with members and whether the noise is stored, statistical), and the task's `truth_used`, because one file can be read as several truths |
| Q4 what does the model return? | `output_representation` (point, samples, quantiles, gaussian, interval) and `capabilities` (predict, rollout, step, sample, members, quantiles, vector_field, jacobian, continuous_time, noise_input, encode) |
| Q5 what is observed? | the dataset's `observations` and the task's `outputs.variables` |

## 6. Protocols merge; nothing else does

A run-level protocol lists the levels it `extends`, in order. Maps merge by key, lists and single values are replaced, and the card's own values come last. `none` replaces a parent's value, as when a reconstruction protocol drops the persistence control. Locked keys and the origin of every value ([04](../docs/04-system-design.md), section 3) are left to S1.

## 7. Checking

```
ses cards                            # validates every card in ./cards
ses check PLAN                       # runs the rules on one plan
python tools/s0_check.py --write     # the S0 exit test and spec/s0-coverage.md
pytest tests/test_cards.py           # the planted-error test of S0
```

Since S1 the field list lives in the package (`src/ses/spec/`), and the rules run in the rule engine of `ses check` ([13](../docs/13-s1-score-a-file.md)).
