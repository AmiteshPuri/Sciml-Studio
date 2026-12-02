"""Build 06-tools.md from the registry snapshot (pypi.json, github.json) and curated verdicts.

Facts (version, date, licence, Python range, Windows wheel) come from the snapshot taken on 2026-12-01.
Verdicts and roles are judgements written in this file.
"""
import json
import os

here = os.path.dirname(os.path.abspath(__file__))
P = {r["name"].lower(): r for r in json.load(open(os.path.join(here, "pypi.json"), encoding="utf-8")) if r.get("status") == "ok"}
for line in open(os.path.join(here, "extra.tsv"), encoding="utf-8"):
    n, v, d, py, lic, win = line.rstrip("\n").split("\t")
    P[n.lower()] = dict(name=n, version=v, released=d, requires_python=py, license=lic, windows=win)

LIC = {"icechunk": "Apache-2.0 (repository)", "rerun-sdk": "Apache-2.0 (repository)", "huey": "MIT (repository)",
       "exponax": "MIT (repository)", "apebench": "MIT (repository)", "torch-harmonics": "BSD-style (licence text)",
       "torchcp": "see repository", "alibi-detect": "proprietary (see PyPI)", "gcm-filters": "LGPL-3.0", "deepxde": "LGPL-2.1",
       "dramatiq": "LGPL-3.0", "deepchecks": "AGPL-3.0", "fickling": "LGPL-3.0", "foamlib": "GPL-3.0", "fluidfoam": "GPL-3.0+",
       "gmsh": "GPL-2.0+", "arch": "NCSA (permissive)", "the-well": "BSD-3-Clause", "hdf5plugin": "see PyPI",
       "mlcroissant": "Apache-2.0 (repository)", "puncc": "MIT", "fipy": "public domain (NIST), see repository"}


def row(n, role):
    r = P.get(n.lower())
    if not r:
        return f"| {n} | not in the snapshot | | | | {role} |"
    lic = LIC.get(n.lower()) or (r["license"] or "not stated").replace("Apache Software License", "Apache-2.0").replace(" License", "")
    return f"| {r['name']} | {r['version']} ({r['released']}) | {lic} | {r['requires_python'] or 'not stated'} | {r['windows']} | {role} |"


H = "| Tool | Version (released) | Licence | Python | Windows | Role here |\n| --- | --- | --- | --- | --- | --- |"
S = []


def sec(title, intro, items):
    S.append(f"## {title}\n\n{intro}\n\n{H}\n" + "\n".join(row(n, r) for n, r in items) + "\n")


sec("1. Data access", "Read existing files in place, write sharded Zarr. Labelled arrays at the edges only.", [
    ("zarr", "**Adopt.** Prediction Sets, v3 with sharding"), ("h5py", "**Adopt.** Your data is HDF5. Read by case"),
    ("xarray", "**Adopt** at the edge: labelled views, NetCDF"), ("pyarrow", "**Adopt.** Score tables"),
    ("duckdb", "**Adopt.** Queries over score tables"), ("fsspec", "**Adopt** through zarr for remote stores"),
    ("huggingface-hub", "**Adopt.** Pinned revisions, selective download"), ("rocrate", "**Adopt** for record export"),
    ("pyvista", "**Adopt** for meshes (slice 8)"), ("pyplaid", "Adopt as a reader for PLAID datasets, in its own host"),
    ("dask", "Optional backend, off by default"), ("h5netcdf", "Optional NetCDF reader"), ("netCDF4", "Optional"),
    ("hdf5plugin", "Optional, for compressed files from others"), ("kerchunk", "Optional. Virtual Zarr over HDF5"),
    ("datasets", "Optional reader"), ("mlcroissant", "Optional export of dataset cards"),
    ("obstore", "Watch. Faster object storage"), ("VirtualiZarr", "Watch"), ("icechunk", "Watch. Versioned Zarr for a group store"),
    ("meshio", "Convert only. Last release 2024-01"), ("tensorstore", "Not needed"), ("uxarray", "Not needed in v1")])
sec("2. Contracts and configuration", "OmegaConf merges the four levels, Pydantic validates the result, every value keeps its origin.", [
    ("pydantic", "**Adopt.** Cards and resolved protocols"), ("omegaconf", "**Adopt.** Layering. Already your convention"),
    ("jsonschema", "**Adopt.** Published schemas for other languages"), ("Pint", "**Adopt** in cards only, never on arrays"),
    ("import-linter", "**Adopt.** Enforces module boundaries"), ("pandera", "Optional for score tables"), ("jaxtyping", "Optional"),
    ("msgspec", "Watch"), ("hydra-core", "Not needed. Takes over the program entry point"), ("pluggy", "Not needed. Entry points are enough")])
sec("3. Model hosts and environments", "One locked environment per model. JSON lines for control, shared memory for arrays.", [
    ("uv", "**Adopt.** Builds and locks environments"), ("appose", "**Spike, then adopt or copy.** Worker contract over stdio with shared memory"),
    ("safetensors", "**Adopt.** The safe weight format, complex and real tensors"), ("psutil", "**Adopt.** Process and memory accounting"),
    ("onnxruntime", "Optional host for code-free models"), ("onnx", "Optional. FFT operators need a check per model"),
    ("umbridge", "Borrow the idea: a solver behind a small protocol"), ("tesseract-core", "Watch. Container based components"),
    ("mlflow-skinny", "Exporter only"), ("ray", "Not needed"), ("bentoml", "Not needed. A serving tool"), ("cog", "Not needed. Docker based"),
    ("conda-lock", "Not needed if pixi is used"), ("executorch", "Not needed")])
sec("4. Jobs", "A hand-written SQLite lease queue recovered from a crash in 14 of 14 test runs here, with at-least-once execution (C8). Everything below is heavier than one machine needs.", [
    ("submitit", "**Later.** Slurm"), ("huey", "Fallback if the queue grows"), ("parsl", "Alternative for clusters"), ("skypilot", "Later, cloud"),
    ("distributed", "Optional"), ("rq", "Needs Redis"), ("celery", "Needs a broker"), ("dramatiq", "LGPL, needs a broker"),
    ("procrastinate", "Needs PostgreSQL"), ("prefect", "Too much for one machine"), ("dagster", "Too much for one machine")])
sec("5. Records and tracking", "Files are the truth. These are exporters or ideas.", [
    ("mlflow", "Exporter only. Defaults to its own SQLite store"), ("trackio", "Optional exporter"), ("wandb", "Optional exporter"),
    ("prov", "Optional"), ("dvc", "Not needed. Content ids cover it"), ("clearml", "Not needed"), ("sacred", "Not needed"),
    ("aim", "**Avoid.** No Windows wheel, last release 2025-05"), ("lakefs", "**Avoid.** BUSL licence")])
sec("6. Viewer, reports, documentation", "Report first. One viewer component, three shells.", [
    ("Jinja2", "**Adopt.** HTML and LaTeX reports"), ("plotly", "**Adopt** for report plots (your convention)"),
    ("anywidget", "**Adopt.** Same component in Jupyter and marimo"), ("fastapi", "**Adopt** in slice 4"), ("uvicorn", "With FastAPI"),
    ("typst", "**Adopt** for PDF export"), ("zensical", "**Adopt** for documentation"), ("matplotlib", "Optional for LaTeX figures"),
    ("marimo", "Good notebook for examples"), ("trame", "For 3D in slice 8"), ("streamlit", "Optional shell later, not for playback"),
    ("panel", "Alternative shell"), ("nicegui", "Alternative shell"), ("rerun-sdk", "Watch. Strong timeline, tensor view marked unstable"),
    ("jupyter-book", "Alternative"), ("mkdocs-material", "**Avoid.** End of life 2027-05-05, Zensical is the successor")])
sec("7. Testing and quality", "All in the development environment only.", [
    ("pytest", "**Adopt**"), ("hypothesis", "**Adopt.** Property tests"), ("nox", "**Adopt.** 3.12 and 3.13, Windows and Linux"),
    ("ruff", "**Adopt**"), ("mypy", "**Adopt** on core and cards"), ("pytest-regressions", "**Adopt.** Golden records"),
    ("pip-licenses", "**Adopt** in CI"), ("pip-audit", "**Adopt** in CI")])
sec("8. Uncertainty", "Scores from libraries. Conformal calibration is written here because the unit of exchangeability is the case.", [
    ("scoringrules", "**Adopt.** CRPS, energy, variogram"), ("scores", "**Adopt** as a cross-check"), ("xskillscore", "Cross-check"),
    ("MAPIE", "Reference implementation for tests"), ("puncc", "Reference"), ("crepes", "Reference"),
    ("lightning-uq-box", "Adapter target"), ("torch-uncertainty", "Adapter target"), ("laplace-torch", "Adapter target"),
    ("uncertainty-toolbox", "Borrow plots. Last release 2023"), ("torchcp", "Not needed"),
    ("aws-fortuna", "**Avoid.** Last release 2024-12"), ("properscoring", "**Avoid.** Last release 2015")])
sec("9. Shift, OOD, statistics", "Distances and detectors are optional and run inside a host. Statistics stay in the core.", [
    ("scipy", "**Adopt**"), ("arch", "**Adopt.** Block and clustered bootstrap"), ("statsmodels", "Optional"), ("POT", "Optional. Optimal transport distances"),
    ("pytorch-ood", "Optional, inside a host"), ("baycomp", "Optional"), ("evidently", "Borrow report ideas"), ("rliable", "Borrow the method. Repository archived"),
    ("frouros", "Not needed"), ("alibi-detect", "**Avoid.** Not open source any more"), ("pingouin", "**Avoid** in core. GPL"), ("deepchecks", "**Avoid.** AGPL")])
sec("10. Dynamics", "Most of these are optional diagnostics behind plugins.", [
    ("dysts", "**Adopt.** 222 chaotic systems with Lyapunov spectra, known-answer tests"), ("PyDMD", "Optional diagnostic"), ("pykoopman", "Optional"),
    ("pysindy", "Optional"), ("nolds", "Optional"), ("pyspod", "Optional. Last release 2023"),
    ("xrft", "**Avoid.** Last release 2023. Spectra are short and must be tested here anyway"), ("gcm-filters", "Not needed")])
sec("11. Solvers and CFD", "GPL tools run as separate processes so that the core can stay Apache-2.0.", [
    ("exponax", "**Adopt** as a solver host: 1D to 3D periodic, spectral"), ("scikit-fem", "**Adopt** as a solver host: Darcy with boundaries and geometry"),
    ("cfdverify", "**Adopt.** GCI and the 2014 Eca-Hoekstra procedure (ORNL)"), ("foamlib", "**Adopt** as a separate process. Reads and runs OpenFOAM cases"),
    ("findiff", "Optional. Finite-difference operators"), ("py-pde", "Optional"), ("FiPy", "Optional finite volume"), ("phiflow", "Optional"),
    ("classy-blocks", "Optional. blockMesh from Python"), ("gmsh", "Separate process"), ("fluidfoam", "Optional, separate process"),
    ("pyfr", "Later. GPU high-order"), ("xlb", "Later. Lattice Boltzmann"), ("dedalus", "WSL if needed"), ("jax-cfd", "Not needed. Last release 2024"),
    ("pyGCS", "Superseded by cfdverify")])
sec("12. Models and evaluation neighbours", "Adapter targets live in their own environments.", [
    ("neuraloperator", "Adapter target"), ("nvidia-physicsnemo", "Adapter target in WSL2 or Linux. Use this exact name, `physicsnemo` is a placeholder package"),
    ("torch-geometric", "Adapter target"), ("the-well", "Reader and metric cross-check, own host (pins fsspec)"),
    ("scirex", "Source of checkpoints with sample files. Python below 3.13"), ("DeepXDE", "Adapter target"),
    ("torch-harmonics", "SFNO needs it. Recent releases are Linux wheels only"), ("apebench", "Source of scenarios"),
    ("earth2studio", "Borrow the structure. Weather stays there"), ("inspect-ai", "Borrow: task, solver, scorer split and log viewer"),
    ("lm-eval", "Borrow: versioned YAML tasks and result caching"), ("geo-eval-harness", "Borrow: closest harness in a neighbouring field")])
sec("13. Security tooling", "Filters, not boundaries.", [
    ("picklescan", "Optional filter"), ("modelscan", "Optional filter"), ("fickling", "Optional, separate process"), ("model-signing", "Later"), ("sigstore", "Later")])

G = {}
for r in json.load(open(os.path.join(here, "github.json"), encoding="utf-8")):
    if not r.get("error"):
        G[(r.get("full_name") or r["repo"]).lower()] = r


def g(n, role):
    r = G.get(n.lower())
    if not r:
        return f"| {n} | | | | {role} |"
    lic = r["license"] or "none stated"
    return f"| {n} | {r['pushed']} | {lic} | {'archived' if r['archived'] else 'active'} | {role} |"


repos = [
    ("NVIDIA/physicsnemo-cfd", "Closest neighbour. Candidate upstream for mesh metrics and rules"), ("pdebench/PDEBench", "Datasets and published numbers"),
    ("PolymathicAI/the_well", "Datasets. Check its issues before use (B1 to B5)"), ("google-research/weatherbenchX", "Borrow: chunked evaluation of stored forecasts"),
    ("AI4Science-WestlakeU/RealPDEBench", "Real measurements. Data CC BY-NC"), ("FEniCS/dolfinx", "Solver host"),
    ("su2code/SU2", "Solver with native Windows binaries (8.6.0)"), ("OpenFOAM/OpenFOAM-14", "Solver, WSL2"), ("Kitware/ParaView", "Viewing in the CFD track"),
    ("manzt/zarrita.js", "Viewer: read Zarr in the browser"), ("Kitware/vtk-js", "Viewer: meshes"), ("NVIDIA/physicsnemo-sym", "Archived, do not use"),
    ("google-research/rliable", "Archived, method still useful"), ("camlab-ethz/poseidon", "No code licence stated, weights CC BY-NC"), ("thu-ml/DPOT", "No licence stated")]
S.append("## 14. Repositories outside PyPI, or worth following there\n\n| Repository | Last push | Licence (as detected) | State | Role here |\n| --- | --- | --- | --- | --- |\n"
         + "\n".join(g(*x) for x in repos)
         + "\n\nAlso relevant: PDECheck (`lennonshikhman/diagnostics_for_physics`, MIT, v0.3.3, pushed 2026-10-22), GilpinLab/dysts (Apache-2.0 in its README file listing, MIT on PyPI: confirm before redistributing), ORNL/cfd-verify (MIT).\n")

head = """# Tools

Registry facts were queried on 2026-12-01 from PyPI and ecosyste.ms (snapshot in [`evidence/registry/`](evidence/registry/)). Versions, dates, licences and Python ranges come from the snapshot. Verdicts are judgements. "Windows" says whether a wheel exists that installs there, which is not the same as being tested there.

Everything marked Adopt is free and open source.

**How the choice was made.** Permissive licence in the core, GPL and LGPL only behind a process boundary. Released in the last 18 months unless there is no alternative. Works on Windows and Linux for anything in the core. If a thing is short and scientifically critical, write and test it here instead of depending on an unmaintained package.

**Python.** Core on 3.12, tested on 3.13. Hosts on whatever the model needs.

**The short list for slice 1:** zarr, h5py, numpy, xarray, pyarrow, duckdb, pydantic, omegaconf, scipy, arch, scoringrules, Jinja2, plotly, psutil. Development: uv, pytest, hypothesis, nox, ruff, mypy, import-linter.

"""
open(os.path.join(here, "..", "..", "06-tools.md"), "w", encoding="utf-8", newline="\n").write(head + "\n".join(S))
print("tables", len(S), "missing:", [l for x in S for l in x.split("\n") if "not in the snapshot" in l])
