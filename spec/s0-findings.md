# What S0 found

S0, the paper prototype, done on 2026-12-03. The goal was to argue about the card language while it is cheap: write cards for three of your datasets, one ODE, one SDE and the cylinder case, with tasks and one protocol per domain, and see where the language breaks. Exit test from [08](../docs/08-roadmap.md): every field of [10](../docs/10-all-domains.md) filled or marked unknown for all six examples.

## 1. Result

**The exit test passed.** 51 cards: 1,144 fields apply, 975 have a value, 56 are `unknown`, 113 are `none`, none is missing ([s0-coverage.md](s0-coverage.md)).

- **The checker is not vacuous.** `tools/s0_mutations.py` (since S1: `tests/test_cards.py`) plants eight known errors one at a time: a missing field, a wrong allowed value, a broken reference, a status claim stronger than its target, a time-step mismatch (T001), a block defect without an override, a time metric on a steady problem, and a fixture refused for the wrong reason. The checker catches all eight and passes the unmodified cards.
- **Rule readiness.** 39 rules of [05](../docs/05-science-rules.md) read card fields. Over the six examples, 179 rule-example pairs have every input they read, 34 hit an `unknown` and would report that they cannot decide, and 21 do not apply.
- **Two plans are refused for the right reason.** Pointwise error against the ensemble truth of an SDE (metric applicability), and pressure asked of a model that predicts only velocity (T004).

## 2. What changed in the language

| Change | Found while writing | Why |
| --- | --- | --- |
| The steady time type is `steady`, not `none`, and no allowed value may be spelled `unknown` or `none` | the checker's first run, on the Darcy card | `none` already means "known to be absent", so a steady problem read as a missing fact |
| New kind `scenario` | Lorenz-63, Ornstein-Uhlenbeck, Schäfer-Turek | the simulation lab of [09](../docs/09-experience.md) generates cases from templates with parameter ranges; nothing held them |
| New kind `plan` | every example | `ses check plan.yaml` checks a plan, but the object table of [04](../docs/04-system-design.md) had none |
| The task chooses `truth_used` | Lorenz-63 | the same trajectories are a pointwise truth for about nine Lyapunov times and a statistical truth after; a truth type on the dataset alone cannot say both |
| Two more claims: `reproduces-data`, `matches-statistics` | VQ-VAE reconstruction, Lorenz-63 climate, the SDE | rule R009 offered only "emulates this solver" and "solves this equation" |
| Two more floors: `convention` and `sampling`; `steady_convergence` for steady references | Darcy (B6, B6b), the SDE | [05](../docs/05-science-rules.md) described the convention floor in prose only, and an ensemble truth carries Monte Carlo error |
| Credibility `exact`, and the provider's `claimed` level beside the assessed one | the SDE (closed form), the Li et al. copy (provider shows convergence) | C0 to C4 grade numerical references, and a provider's claim is not a check |
| Registration `offset`, with its formula | Darcy | a stride-2 subsample of cell values is neither node- nor cell-registered |
| Model signatures name variables | VQ-VAE | a tensor called `state` gives T004 nothing to compare with the task's outputs |
| Metric ids declare what they need; published metrics get their own id | all; MeshGraphNet | `needs` is what refuses relative L2 against an ensemble truth. `mgn_rmse@1` weights nodes equally and averages per trajectory, unlike `rel_l2@1` |
| `uq.target: none` for an ensemble truth | the SDE | the three coverage targets of U003 assume a deterministic truth; for an SDE the samples are the prediction |
| Probe tasks carry a `readout`; reconstruction has stride 0 | I-JEPA probe, VQ-VAE | the frozen-representation probes of your I-JEPA study fit and score on different splits |
| Model cards hold `results` to reproduce, with their source | VQ-VAE, MeshGraphNet | the verified-entry candidates of [07](../docs/07-data-and-models.md) had nowhere to live |
| Local paths start with a root name | your datasets | public cards must not carry the layout of a disk |

## 3. Provenance is the weak part

Only 43 of 720 filled values carry a source (6%). Written by hand, sources went only to facts that took effort to find, and the planned examples have none. Hand-written provenance will not scale, so S1 changes in two ways: `ses data add` writes `sources:` itself for every fact it reads from a file, an attribute or a sidecar, and `ses check` requires a source for the fields that a rule reads, not for every field.

## 4. Facts found in the data

| Example | Finding | Source | Consequence |
| --- | --- | --- | --- |
| Li et al. Navier-Stokes | The Hub copy is a regeneration with another solver (pseudo-spectral ETDRK4 at 128x128, dt 5e-2), not the original data (Crank-Nicolson at 256x256, dt 1e-4) | Hub card; Li et al. 2021, appendix A.3.3 | Published numbers such as FNO-3D 0.0086 were measured on other samples. The provider's convergence study (4.0e-8) is a claimed C3; SES says C1 until it audits |
| Li et al. Navier-Stokes | Which array axis is x is stated nowhere | file, Hub card | The sign of velocity derived from vorticity is undetermined; R001 and R010 read unknown |
| PDEBench Darcy | The 64x64 values sit at (i + 0.25)/64, a quarter of a coarse cell from 64x64 cell centres, and coordinates are not carried | the copy's CellData; `download_data.py` takes every second cell | Declared as an offset; a cell-centred 64x64 solve compared with it sees a shift |
| PDEBench Darcy | The download is not pinned to a Hub revision (the Navier-Stokes one is) | `download_data.py` | The copy can change under the same name; pin it |
| PDEBench Darcy | Its reference reaches only C0 here: the scheme and time-marching settings are not in the card | reference card | C1 after reading the PDEBench generator; the 3.4% convergence floor and the 6 to 7% convention floor are already known |
| Your Navier-Stokes data | The file does not record whether the NumPy path (float64) or the torch GPU path produced it | `metadata.json`, `generate_dataset.py` | The precision floor is unknown. Recording the path and dtype in the metadata would close it |
| Your Navier-Stokes data | Only the VQ-VAE stage has a checkpoint; there is no DiT | `outputs/` of the study | The roadmap's S3 exit test named "your DiT rollout"; it now names the VQ-VAE, or the DiT once trained |
| Your Navier-Stokes data | The VQ-VAE was trained and evaluated on raw fields | `train_vqvae.py`, `exp7.py` | Normalisation owner is none (T002); the 0.480 of A10 is consistent |
| Cylinder flow | Viscosity, inflow profile, Reynolds range and units are not stated in the paper | Pfaff et al. 2021, appendix A.1 | Reference C0. Regime axes unknown, so out-of-distribution labels for this model read unknown (T005, O004) |
| Cylinder flow | The public reimplementation matches the paper at 1 step (2.35 ± 0.09 against 2.34 ± 0.12) and 50 steps (6.67 ± 0.30 against 6.3 ± 0.7). At 600 steps it reports 55.83 ± 3.97 against 40.88 ± 7.2, 1.8 combined standard errors apart | its model card; Pfaff et al. 2021, Table 1 | Neither reproduced nor refuted at 600 steps. The S8 verified entry starts with 1 and 50 steps |
| Cylinder flow | That model does not predict pressure | its model card | Drag and lift cannot be scored for it |

## 5. Changes to the roadmap

- **S1** starts from this language. As built: [fields.yaml](../src/ses/spec/fields.yaml) drives validation directly instead of generated Pydantic models (decision D5 amended, [13](../docs/13-s1-score-a-file.md)), `tools/s0_check.py` grew into `ses cards` and `ses check`, and the mutation test became the two-fixture rule of [05](../docs/05-science-rules.md).
- **S1** adds automatic provenance to `ses data add` (section 3).
- **S3** exit test: the VQ-VAE (or the DiT once trained) survives a random kill with byte-identical scores.
- **Before S8**: choose and pin one copy of `cylinder_flow`; copies differ in licence.

## 6. What S0 does not show

- I wrote the cards from code, files, Hub cards and papers. You have not yet reviewed the facts about your own three datasets, and those are the first thing to check.
- Lorenz-63, the Ornstein-Uhlenbeck process and the two example models are planned or illustrative. Their numbers are intentions, not measurements.
- The checker previews six rules. For the others it shows only that their inputs exist.
- Nothing was computed: no data generated, no model loaded.

## 7. Open questions

1. **Strong error for SDEs.** The planned paths draw the exact transition's normal variables, not Brownian increments on a finer grid. A model that consumes Brownian increments cannot be scored path by path against them. Either store increments on a fine grid (large), or define strong error only against the same discretisation.
2. **Inheritance between dataset versions.** Version 2 of your dataset repeats most of version 1. S0 keeps versions as standalone snapshots for immutability; revisit if copies drift.
3. **Writing cost.** 184 applicable fields per example on average. Writing them by hand took most of S0, so prefilling from files matters more than any interface.
