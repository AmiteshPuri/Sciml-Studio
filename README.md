# SciML Studio

A testing ground for machine-learning models of physical systems: neural operators, mesh and graph networks, neural ODEs and SDEs, generative surrogates, and the numerical solvers they are meant to replace.

You bring a model (yours, someone else's or a public checkpoint), or only its stored predictions. You pick a dataset, or let a solver generate one. The studio checks that the evaluation is valid for that data and model, runs it, and lets you explore the results: accuracy, rollouts, out-of-distribution behaviour, uncertainty, physical consistency and cost against a real simulation. Every number links back to the cases, frames and settings that produced it.

## Status

**S0 and S1 done.** Decisions D1 to D11 are accepted. S0, the card language, passed its exit test ([spec/s0-findings.md](spec/s0-findings.md)). S1, scoring a stored prediction file, passed all three of its exit tests, including the reproduction of a published PDEBench result ([docs/13-s1-score-a-file.md](docs/13-s1-score-a-file.md)). No model is run yet: that is S3.

## Read this first

| File | What it answers |
| --- | --- |
| [docs/00-start-here.md](docs/00-start-here.md) | Summary and reading order |
| [docs/01-dissection.md](docs/01-dissection.md) | The original brief, part by part |
| [docs/02-evidence.md](docs/02-evidence.md) | Every measurement and source behind the design |
| [docs/03-concept.md](docs/03-concept.md) | What it is, who it is for, what is new, what is cut |
| [docs/04-system-design.md](docs/04-system-design.md) | Objects, processes, storage, security, interfaces |
| [docs/05-science-rules.md](docs/05-science-rules.md) | Validity rules, floors, canaries, metrics, statistics |
| [docs/06-tools.md](docs/06-tools.md) | Open-source tools with version, licence and verdict |
| [docs/07-data-and-models.md](docs/07-data-and-models.md) | Datasets, checkpoints, contamination |
| [docs/08-roadmap.md](docs/08-roadmap.md) | Slices, risks, decisions |
| [docs/09-experience.md](docs/09-experience.md) | How a model is tested and its results explored |
| [docs/10-all-domains.md](docs/10-all-domains.md) | One contract from neural ODEs and SDEs to CFD on meshes |
| [docs/11-build-with.md](docs/11-build-with.md) | PhysicsNeMo, OpenFOAM, Hugging Face, FAISS: build with them, not on them |
| [docs/12-maps.md](docs/12-maps.md) | Mind map, decision graph, system and journey |
| [docs/13-s1-score-a-file.md](docs/13-s1-score-a-file.md) | S1: what the code does, what it reproduced, what remains |
| [spec/cards.md](spec/cards.md) | The card language: seven kinds, values, unknowns, provenance |
| [spec/s0-findings.md](spec/s0-findings.md) | What writing 51 real cards changed, and what they found in the data |
| [cards/](cards/) | Cards for six examples: three study datasets, Lorenz-63, an Ornstein-Uhlenbeck process, cylinder flow |

`docs/overview.html` is a one-page visual summary with the mind map and graphs; open it in a browser (the diagrams load Mermaid from a CDN). `docs/evidence/` holds the scripts and registry snapshots behind the numbers.

## Use it

Python 3.10 or newer with NumPy, h5py, PyYAML and OmegaConf; pyarrow for Parquet tables. From the repository:

```
pip install -e .                      # or set PYTHONPATH=src
ses selftest                          # known-answer checks
ses quick preds.npz ref.h5           # score a file, no cards
ses check li2021-bring-predictions@1  # rules only, cards in ./cards
ses score preds.npz --plan li2021-bring-predictions@1
ses cards                             # validate every card
pytest                                # 69 tests; SES_ROOT_STUDIES and SES_ROOT_PUBLIC add the real-data reproductions
```

Each run writes `runs/<run_id>/` with a manifest, logs, per-case score tables and a self-contained HTML report.

## Licence

Apache-2.0, see [LICENSE](LICENSE). Adapters that link GPL code, such as an OpenFOAM adapter, will be separate packages under their own licence (decision D6).
