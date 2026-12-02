# SciML Studio

A testing ground for machine-learning models of physical systems: neural operators, mesh and graph networks, neural ODEs and SDEs, generative surrogates, and the numerical solvers they are meant to replace.

You bring a model (yours, someone else's or a public checkpoint), or only its stored predictions. You pick a dataset, or let a solver generate one. The studio checks that the evaluation is valid for that data and model, runs it, and lets you explore the results: accuracy, rollouts, out-of-distribution behaviour, uncertainty, physical consistency and cost against a real simulation. Every number links back to the cases, frames and settings that produced it.

## Status

**Design phase. No code yet.** Building starts after the open decisions in [docs/08-roadmap.md](docs/08-roadmap.md) are settled.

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

`docs/overview.html` is a one-page visual summary with the mind map and graphs; open it in a browser (the diagrams load Mermaid from a CDN). `docs/evidence/` holds the scripts and registry snapshots behind the numbers.

## Licence

Not chosen yet (decision D6). Until a licence file is added, the default copyright rules apply.
