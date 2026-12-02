# Tools

Registry facts were queried on 2026-12-01 from PyPI and ecosyste.ms (snapshot in [`evidence/registry/`](evidence/registry/)). Versions, dates, licences and Python ranges come from the snapshot. Verdicts are judgements. "Windows" says whether a wheel exists that installs there, which is not the same as being tested there.

Everything marked Adopt is free and open source.

**How the choice was made.** Permissive licence in the core, GPL and LGPL only behind a process boundary. Released in the last 18 months unless there is no alternative. Works on Windows and Linux for anything in the core. If a thing is short and scientifically critical, write and test it here instead of depending on an unmaintained package.

**Python.** Core on 3.12, tested on 3.13. Hosts on whatever the model needs.

**The short list for slice 1:** zarr, h5py, numpy, xarray, pyarrow, duckdb, pydantic, omegaconf, scipy, arch, scoringrules, Jinja2, plotly, psutil. Development: uv, pytest, hypothesis, nox, ruff, mypy, import-linter.

## 1. Data access

Read existing files in place, write sharded Zarr. Labelled arrays at the edges only.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| zarr | 3.4.2 (2026-10-27) | MIT | >=3.12 | pure python | **Adopt.** Prediction Sets, v3 with sharding |
| h5py | 3.16.0 (2026-03-06) | BSD-3-Clause | >=3.10 | native wheel | **Adopt.** Your data is HDF5. Read by case |
| xarray | 2026.9.0 (2026-09-29) | Apache-2.0 | >=3.11 | pure python | **Adopt** at the edge: labelled views, NetCDF |
| pyarrow | 26.0.1 (2026-11-03) | Apache-2.0 | >=3.11 | native wheel | **Adopt.** Score tables |
| duckdb | 2.0.1 (2026-11-20) | MIT | >=3.11.0 | native wheel | **Adopt.** Queries over score tables |
| fsspec | 2026.9.0 (2026-09-18) | BSD-3-Clause | >=3.10 | pure python | **Adopt** through zarr for remote stores |
| huggingface-hub | 2.5.0 (2026-11-26) | Apache-2.0 | >=3.10.0 | pure python | **Adopt.** Pinned revisions, selective download |
| rocrate | 0.16.0 (2026-10-06) | Apache-2.0 | >=3.9 | pure python | **Adopt** for record export |
| pyvista | 0.49.3 (2026-11-24) | MIT | >=3.10 | pure python | **Adopt** for meshes (slice 8) |
| pyplaid | 1.0.0 (2026-07-07) | BSD | <3.14,>=3.11 | pure python | Adopt as a reader for PLAID datasets, in its own host |
| dask | 2026.11.0 (2026-11-23) | BSD-3-Clause | >=3.10 | pure python | Optional backend, off by default |
| h5netcdf | 1.8.3 (2026-11-11) | BSD | >=3.9 | pure python | Optional NetCDF reader |
| netCDF4 | 1.7.5.1.post1 (2026-10-29) | MIT | >=3.11 | native wheel | Optional |
| hdf5plugin | 7.1.0 (2026-09-01) | see PyPI | >=3.9 | native wheel | Optional, for compressed files from others |
| kerchunk | 0.2.10 (2026-03-30) | MIT | >=3.11 | pure python | Optional. Virtual Zarr over HDF5 |
| datasets | 5.2.0 (2026-11-09) | Apache-2.0 | >=3.10.0 | pure python | Optional reader |
| mlcroissant | 1.1.1 (2026-10-05) | Apache-2.0 (repository) | not stated | pure python | Optional export of dataset cards |
| obstore | 0.12.1 (2026-10-27) | MIT | >=3.11 | native wheel | Watch. Faster object storage |
| virtualizarr | 2.8.0 (2026-10-14) | Apache-2.0 | >=3.12 | pure python | Watch |
| icechunk | 2.4.1 (2026-11-30) | Apache-2.0 (repository) | >=3.12 | native wheel | Watch. Versioned Zarr for a group store |
| meshio | 5.3.5 (2024-01-31) | MIT | >=3.8 | pure python | Convert only. Last release 2024-01 |
| tensorstore | 0.1.87 (2026-11-26) | Apache-2.0 | >=3.11 | native wheel | Not needed |
| uxarray | 2026.11.1 (2026-11-30) | Apache | >=3.12 | pure python | Not needed in v1 |

## 2. Contracts and configuration

OmegaConf merges the four levels, Pydantic validates the result, every value keeps its origin.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| pydantic | 2.14.4 (2026-11-19) | MIT | >=3.10 | pure python | **Adopt.** Cards and resolved protocols |
| omegaconf | 2.4.0 (2026-10-09) | BSD | >=3.10 | pure python | **Adopt.** Layering. Already your convention |
| jsonschema | 4.26.0 (2026-01-07) | MIT | >=3.10 | pure python | **Adopt.** Published schemas for other languages |
| Pint | 0.26.2 (2026-10-19) | BSD-3-Clause | >=3.12 | pure python | **Adopt** in cards only, never on arrays |
| import-linter | 2.17 (2026-11-18) | BSD | >=3.11 | pure python | **Adopt.** Enforces module boundaries |
| pandera | 0.36.0 (2026-11-10) | MIT | >=3.10 | pure python | Optional for score tables |
| jaxtyping | 0.3.11 (2026-06-13) | MIT | >=3.11 | pure python | Optional |
| msgspec | 0.23.0 (2026-11-28) | BSD-3-Clause | >=3.10 | native wheel | Watch |
| hydra-core | 1.3.8 (2026-10-25) | MIT | not stated | pure python | Not needed. Takes over the program entry point |
| pluggy | 1.7.0 (2026-10-15) | MIT | >=3.10 | pure python | Not needed. Entry points are enough |

## 3. Model hosts and environments

One locked environment per model. JSON lines for control, shared memory for arrays.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| uv | 0.13.10 (2026-11-24) | MIT OR Apache-2.0 | >=3.8 | native wheel | **Adopt.** Builds and locks environments |
| appose | 0.12.0 (2026-07-28) | BSD-2-Clause | >=3.9 | pure python | **Spike, then adopt or copy.** Worker contract over stdio with shared memory |
| safetensors | 0.8.0 (2026-06-09) | Apache-2.0 | >=3.10 | native wheel | **Adopt.** The safe weight format, complex and real tensors |
| psutil | 7.2.2 (2026-01-28) | BSD-3-Clause | >=3.6 | native wheel | **Adopt.** Process and memory accounting |
| onnxruntime | 1.32.0 (2026-11-13) | MIT | >=3.11 | native wheel | Optional host for code-free models |
| onnx | 1.23.2 (2026-10-06) | Apache-2.0 | >=3.10 | native wheel | Optional. FFT operators need a check per model |
| umbridge | 1.2.10 (2026-09-23) | MIT | not stated | pure python | Borrow the idea: a solver behind a small protocol |
| tesseract-core | 1.16.1 (2026-11-22) | Apache-2.0 | <4,>=3.10 | pure python | Watch. Container based components |
| mlflow-skinny | 3.18.0 (2026-11-03) | Apache-2.0 | >=3.10 | pure python | Exporter only |
| ray | 2.60.1 (2026-11-23) | Apache 2.0 | >=3.10 | native wheel | Not needed |
| bentoml | 1.4.40 (2026-10-23) | Apache-2.0 | >=3.9 | pure python | Not needed. A serving tool |
| cog | 0.23.1 (2026-10-20) | Apache | >=3.10 | pure python | Not needed. Docker based |
| conda-lock | 4.1.0 (2026-11-10) | MIT | >=3.11 | pure python | Not needed if pixi is used |
| executorch | 1.6.0 (2026-11-04) | BSD-3-Clause | <3.16,>=3.11 | native wheel | Not needed |

## 4. Jobs

A hand-written SQLite lease queue recovered from a crash in 14 of 14 test runs here, with at-least-once execution (C8). Everything below is heavier than one machine needs.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| submitit | 1.5.4 (2025-12-17) | MIT | >=3.8 | pure python | **Later.** Slurm |
| huey | 3.5.4 (2026-11-01) | MIT (repository) | not stated | pure python | Fallback if the queue grows |
| parsl | 2026.11.30 (2026-11-30) | Apache-2.0 | >=3.10.0 | pure python | Alternative for clusters |
| skypilot | 0.14.3 (2026-11-16) | Apache-2.0 | not stated | pure python | Later, cloud |
| distributed | 2026.11.0 (2026-11-23) | BSD-3-Clause | >=3.10 | pure python | Optional |
| rq | 3.0.1 (2026-11-28) | BSD-2-Clause | >=3.10 | pure python | Needs Redis |
| celery | 5.7.0 (2026-11-05) | BSD-3-Clause | >=3.10 | pure python | Needs a broker |
| dramatiq | 2.2.1 (2026-09-02) | LGPL-3.0 | >=3.10 | pure python | LGPL, needs a broker |
| procrastinate | 3.12.0 (2026-11-19) | MIT | >=3.11 | pure python | Needs PostgreSQL |
| prefect | 3.9.6 (2026-11-30) | Apache-2.0 | <3.16,>=3.11 | pure python | Too much for one machine |
| dagster | 1.13.31 (2026-11-19) | Apache-2.0 | <3.15,>=3.11 | pure python | Too much for one machine |

## 5. Records and tracking

Files are the truth. These are exporters or ideas.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| mlflow | 3.18.0 (2026-11-03) | Apache-2.0 | >=3.10 | pure python | Exporter only. Defaults to its own SQLite store |
| trackio | 0.45.1 (2026-11-12) | MIT | >=3.10 | pure python | Optional exporter |
| wandb | 0.31.2 (2026-11-21) | MIT | >=3.10 | native wheel | Optional exporter |
| prov | 3.3.1 (2026-11-24) | MIT | >=3.10.7 | pure python | Optional |
| dvc | 3.67.1 (2026-03-31) | Apache-2.0 | >=3.9 | pure python | Not needed. Content ids cover it |
| clearml | 2.3.0 (2026-11-29) | Apache-2.0 | not stated | pure python | Not needed |
| sacred | 0.8.7 (2024-11-26) | MIT | >=3.8 | pure python | Not needed |
| aim | 3.29.1 (2025-05-08) | Apache-2.0 | >=3.7.0 | no Windows wheel | **Avoid.** No Windows wheel, last release 2025-05 |
| lakefs | 0.17.0 (2026-11-19) | BUSL-1.1 | >=3.10 | pure python | **Avoid.** BUSL licence |

## 6. Viewer, reports, documentation

Report first. One viewer component, three shells.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| Jinja2 | 3.1.6 (2025-03-05) | BSD | >=3.7 | pure python | **Adopt.** HTML and LaTeX reports |
| plotly | 7.2.0 (2026-11-24) | MIT | >=3.10 | pure python | **Adopt** for report plots (your convention) |
| anywidget | 0.11.0 (2026-04-27) | MIT | >=3.10 | pure python | **Adopt.** Same component in Jupyter and marimo |
| fastapi | 0.165.0 (2026-11-18) | MIT | >=3.11 | pure python | **Adopt** in slice 4 |
| uvicorn | 0.55.0 (2026-11-28) | BSD-3-Clause | >=3.11 | pure python | With FastAPI |
| typst | 0.15.2 (2026-11-05) | not stated | >=3.9 | native wheel | **Adopt** for PDF export |
| zensical | 0.1.4 (2026-11-27) | MIT | >=3.11 | native wheel | **Adopt** for documentation |
| matplotlib | 3.11.2 (2026-09-11) | Python Software Foundation | >=3.11 | native wheel | Optional for LaTeX figures |
| marimo | 0.26.0 (2026-11-24) | Apache-2.0 | >=3.11 | pure python | Good notebook for examples |
| trame | 4.0.0 (2026-09-09) | Apache-2.0 | >=3.10 | pure python | For 3D in slice 8 |
| streamlit | 1.67.0 (2026-11-05) | Apache-2.0 | >=3.11 | pure python | Optional shell later, not for playback |
| panel | 1.11.1 (2026-11-25) | BSD | >=3.12 | pure python | Alternative shell |
| nicegui | 4.1.0 (2026-11-24) | MIT | <4,>=3.11 | pure python | Alternative shell |
| rerun-sdk | 0.44.0 (2026-11-25) | Apache-2.0 (repository) | >=3.11 | native wheel | Watch. Strong timeline, tensor view marked unstable |
| jupyter-book | 2.2.0 (2026-11-25) | BSD | >=3.9 | pure python | Alternative |
| mkdocs-material | 9.8.2 (2026-11-19) | MIT | >=3.11 | pure python | **Avoid.** End of life 2027-05-05, Zensical is the successor |

## 7. Testing and quality

All in the development environment only.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| pytest | 9.2.0 (2026-10-27) | MIT | >=3.10 | pure python | **Adopt** |
| hypothesis | 6.170.27 (2026-11-30) | MPL-2.0 | >=3.11 | native wheel | **Adopt.** Property tests |
| nox | 2026.10.20 (2026-10-20) | Apache-2.0 | >=3.10 | pure python | **Adopt.** 3.12 and 3.13, Windows and Linux |
| ruff | 0.17.6 (2026-11-19) | MIT | >=3.7 | native wheel | **Adopt** |
| mypy | 2.4.1 (2026-10-28) | MIT | >=3.10 | native wheel | **Adopt** on core and cards |
| pytest-regressions | 2.11.0 (2026-05-25) | MIT | >=3.10 | pure python | **Adopt.** Golden records |
| pip-licenses | 5.5.5 (2026-03-28) | MIT | >=3.9 | pure python | **Adopt** in CI |
| pip-audit | 2.10.1 (2026-06-10) | Apache-2.0 | >=3.10 | pure python | **Adopt** in CI |

## 8. Uncertainty

Scores from libraries. Conformal calibration is written here because the unit of exchangeability is the case.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| scoringrules | 0.12.0 (2026-11-08) | Apache-2.0 | >=3.12 | pure python | **Adopt.** CRPS, energy, variogram |
| scores | 2.7.0 (2026-09-05) | Apache-2.0 | >=3.10 | pure python | **Adopt** as a cross-check |
| xskillscore | 0.0.29 (2026-02-18) | Apache-2.0 | >=3.9 | pure python | Cross-check |
| MAPIE | 1.6.0 (2026-10-19) | BSD-3-Clause | >=3.10 | pure python | Reference implementation for tests |
| puncc | 0.9.3 (2026-06-23) | MIT | >=3.9 | pure python | Reference |
| crepes | 0.9.1 (2026-06-12) | BSD | >=3.10 | pure python | Reference |
| lightning-uq-box | 0.4.0 (2026-09-28) | Apache-2.0 | >=3.12 | pure python | Adapter target |
| torch-uncertainty | 0.13.0 (2026-07-22) | Apache-2.0 | <3.14,>=3.10 | pure python | Adapter target |
| laplace-torch | 0.5.1 (2026-11-10) | MIT | >=3.11 | pure python | Adapter target |
| uncertainty-toolbox | 0.1.1 (2023-01-18) | MIT | >=3.6 | pure python | Borrow plots. Last release 2023 |
| torchcp | 1.2.1 (2025-10-14) | see repository | not stated | pure python | Not needed |
| aws-fortuna | 0.2.0 (2024-12-08) | Apache-2.0 | <3.12,>=3.9 | pure python | **Avoid.** Last release 2024-12 |
| properscoring | 0.1 (2015-11-12) | Apache-2.0 | not stated | pure python | **Avoid.** Last release 2015 |

## 9. Shift, OOD, statistics

Distances and detectors are optional and run inside a host. Statistics stay in the core.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| scipy | 1.18.1 (2026-08-21) | BSD | >=3.12 | native wheel | **Adopt** |
| arch | 9.0.0 (2026-11-11) | NCSA (permissive) | >=3.10 | native wheel | **Adopt.** Block and clustered bootstrap |
| statsmodels | 0.15.0 (2026-08-30) | BSD-3-Clause | >=3.10 | native wheel | Optional |
| POT | 0.9.7.post1 (2026-07-29) | MIT | >=3.7 | native wheel | Optional. Optimal transport distances |
| pytorch-ood | 0.4.0 (2026-10-05) | Apache 2.0 | >=3.8 | pure python | Optional, inside a host |
| baycomp | 1.0.3 (2023-07-22) | MIT | >=3 | sdist only | Optional |
| evidently | 0.7.23 (2026-09-11) | Apache-2.0 | >=3.10 | pure python | Borrow report ideas |
| rliable | 1.2.0 (2024-08-12) | Apache-2.0 | not stated | sdist only | Borrow the method. Repository archived |
| frouros | 0.9.0 (2024-10-05) | BSD | <3.13,>=3.9 | pure python | Not needed |
| alibi-detect | 0.13.0 (2025-12-11) | proprietary (see PyPI) | >=3.9 | pure python | **Avoid.** Not open source any more |
| pingouin | 0.7.0 (2026-09-26) | GPL-3.0 | >=3.11 | pure python | **Avoid** in core. GPL |
| deepchecks | 0.19.1 (2024-12-15) | AGPL-3.0 | not stated | pure python | **Avoid.** AGPL |

## 10. Dynamics

Most of these are optional diagnostics behind plugins.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| dysts | 1.0 (2026-11-09) | MIT | >=3.10 | pure python | **Adopt.** 222 chaotic systems with Lyapunov spectra, known-answer tests |
| PyDMD | 2025.8.1 (2025-08-01) | MIT | >=3.8 | pure python | Optional diagnostic |
| pykoopman | 1.2.4 (2026-11-25) | MIT | >=3.11 | pure python | Optional |
| pysindy | 2.1.0 (2026-01-08) | MIT | >=3.10 | pure python | Optional |
| nolds | 0.6.3 (2025-11-30) | MIT | not stated | pure python | Optional |
| pyspod | 2.0.0 (2023-09-21) | MIT | >=3.7 | pure python | Optional. Last release 2023 |
| xrft | 1.0.1 (2023-02-08) | MIT | >=3.6 | pure python | **Avoid.** Last release 2023. Spectra are short and must be tested here anyway |
| gcm-filters | 0.5.1 (2024-11-13) | LGPL-3.0 | >=3.9 | pure python | Not needed |

## 11. Solvers and CFD

GPL tools run as separate processes so that the core can stay Apache-2.0.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| exponax | 0.2.1 (2026-11-01) | MIT (repository) | ~=3.10 | pure python | **Adopt** as a solver host: 1D to 3D periodic, spectral |
| scikit-fem | 12.0.2 (2026-06-05) | BSD | >=3.10 | pure python | **Adopt** as a solver host: Darcy with boundaries and geometry |
| cfdverify | 0.0.3 (2026-08-19) | MIT | >=3.10 | pure python | **Adopt.** GCI and the 2014 Eca-Hoekstra procedure (ORNL) |
| foamlib | 1.10.6 (2026-11-24) | GPL-3.0 | >=3.12 | pure python | **Adopt** as a separate process. Reads and runs OpenFOAM cases |
| findiff | 0.16.1 (2026-11-14) | MIT | >=3.8 | pure python | Optional. Finite-difference operators |
| py-pde | 0.60.0 (2026-10-15) | MIT | <3.16,>=3.12 | pure python | Optional |
| FiPy | 4.0.3 (2026-06-18) | public domain (NIST), see repository | >=3.7 | pure python | Optional finite volume |
| phiflow | 3.4.0 (2025-08-02) | MIT | not stated | sdist only | Optional |
| classy-blocks | 1.12.2 (2026-10-07) | MIT | >=3.9 | pure python | Optional. blockMesh from Python |
| gmsh | 4.15.2 (2026-03-24) | GPL-2.0+ | not stated | native wheel | Separate process |
| fluidfoam | 0.3.1 (2026-10-10) | GPL-3.0+ | >=3.8 | pure python | Optional, separate process |
| pyfr | 3.1 (2026-03-13) | BSD | >=3.11 | pure python | Later. GPU high-order |
| xlb | 0.3.2 (2026-11-10) | Apache 2.0 | >=3.11 | pure python | Later. Lattice Boltzmann |
| dedalus | 3.0.5 (2026-01-31) | GPL3 | >=3.9 | sdist only | WSL if needed |
| jax-cfd | 0.2.1 (2024-05-13) | Apache 2.0 | >=3 | pure python | Not needed. Last release 2024 |
| pyGCS | 1.1.1 (2022-07-01) | MIT | >=3.6 | pure python | Superseded by cfdverify |

## 12. Models and evaluation neighbours

Adapter targets live in their own environments.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| neuraloperator | 2.0.0 (2025-10-22) | MIT | >=3.9 | pure python | Adapter target |
| nvidia-physicsnemo | 2.3.0 (2026-11-21) | Apache-2.0 | <3.15,>=3.11 | pure python | Adapter target in WSL2 or Linux. Use this exact name, `physicsnemo` is a placeholder package |
| torch-geometric | 2.8.1 (2026-10-12) | MIT | >=3.10 | pure python | Adapter target |
| the-well | 1.2.0 (2025-12-01) | BSD-3-Clause | >=3.10 | pure python | Reader and metric cross-check, own host (pins fsspec) |
| scirex | 1.0.0 (2026-11-13) | LGPL-3.0 | <3.13,>=3.10 | pure python | Source of checkpoints with sample files. Python below 3.13 |
| DeepXDE | 1.15.1 (2026-11-02) | LGPL-2.1 | >=3.9 | pure python | Adapter target |
| torch-harmonics | 0.9.4 (2026-11-02) | BSD-style (licence text) | >=3.11 | no Windows wheel | SFNO needs it. Recent releases are Linux wheels only |
| apebench | 0.1.1 (2024-11-09) | MIT (repository) | ~=3.10 | pure python | Source of scenarios |
| earth2studio | 1.0.0 (2026-11-18) | Apache-2.0 | <3.15,>=3.11 | pure python | Borrow the structure. Weather stays there |
| inspect-ai | 0.3.292 (2026-11-23) | MIT | >=3.11 | pure python | Borrow: task, solver, scorer split and log viewer |
| lm-eval | 0.4.13 (2026-08-31) | MIT | >=3.10 | pure python | Borrow: versioned YAML tasks and result caching |
| geo-eval-harness | 0.5.0 (2026-11-23) | MIT | >=3.12 | pure python | Borrow: closest harness in a neighbouring field |

## 13. Security tooling

Filters, not boundaries.

| Tool | Version (released) | Licence | Python | Windows | Role here |
| --- | --- | --- | --- | --- | --- |
| picklescan | 1.0.5 (2026-07-01) | MIT | >=3.11 | pure python | Optional filter |
| modelscan | 0.8.8 (2026-02-18) | Apache-2.0 | <3.13,>=3.10 | pure python | Optional filter |
| fickling | 0.1.13 (2026-11-03) | LGPL-3.0 | >=3.11 | pure python | Optional, separate process |
| model-signing | 1.1.1 (2025-10-10) | Apache-2.0 | >=3.9 | pure python | Later |
| sigstore | 4.6.0 (2026-11-22) | Apache-2.0 | >=3.11 | pure python | Later |

## 14. Repositories outside PyPI, or worth following there

| Repository | Last push | Licence (as detected) | State | Role here |
| --- | --- | --- | --- | --- |
| NVIDIA/physicsnemo-cfd | 2026-11-19 | apache-2.0 | active | Closest neighbour. Candidate upstream for mesh metrics and rules |
| pdebench/PDEBench | 2026-03-30 | other | active | Datasets and published numbers |
| PolymathicAI/the_well | 2026-10-19 | bsd-3-clause | active | Datasets. Check its issues before use (B1 to B5) |
| google-research/weatherbenchX | 2026-11-27 | apache-2.0 | active | Borrow: chunked evaluation of stored forecasts |
| AI4Science-WestlakeU/RealPDEBench | 2026-07-16 | other | active | Real measurements. Data CC BY-NC |
| FEniCS/dolfinx | 2026-11-30 | lgpl-3.0 | active | Solver host |
| su2code/SU2 | 2026-11-23 | other | active | Solver with native Windows binaries (8.6.0) |
| OpenFOAM/OpenFOAM-14 | 2026-09-17 | other | active | Solver, WSL2 |
| Kitware/ParaView | 2026-11-29 | bsd-3-clause | active | Viewing in the CFD track |
| manzt/zarrita.js | 2026-11-19 | mit | active | Viewer: read Zarr in the browser |
| Kitware/vtk-js | 2026-11-30 | bsd-3-clause | active | Viewer: meshes |
| NVIDIA/physicsnemo-sym | 2026-04-28 | apache-2.0 | archived | Archived, do not use |
| google-research/rliable | 2024-08-12 | apache-2.0 | archived | Archived, method still useful |
| camlab-ethz/poseidon | 2025-04-10 | none stated | active | No code licence stated, weights CC BY-NC |
| thu-ml/DPOT | 2024-06-10 | none stated | active | No licence stated |

Also relevant: PDECheck (`lennonshikhman/diagnostics_for_physics`, MIT, v0.3.3, pushed 2026-10-22), GilpinLab/dysts (Apache-2.0 in its README file listing, MIT on PyPI: confirm before redistributing), ORNL/cfd-verify (MIT).
