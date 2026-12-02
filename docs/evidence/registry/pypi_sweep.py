import json, re, sys, time, urllib.request, concurrent.futures as cf
GROUPS = {
 "data": "xarray zarr h5py h5netcdf netCDF4 dask fsspec obstore s3fs kerchunk virtualizarr icechunk xbatcher cubed-xarray tensorstore pyarrow pandas polars duckdb meshio pyvista vtk cgnsutilities uxarray xugrid pyplaid numcodecs cf-xarray pint pint-xarray xrft gcm-filters flox datasets huggingface-hub h5coro hdf5plugin croissant mlcroissant ro-crate-py rocrate",
 "contracts_config": "pydantic omegaconf hydra-core hydra-zen jsonargparse msgspec jsonschema linkml pandera xarray-schema pluggy stevedore import-linter beartype jaxtyping",
 "runtime_env": "uv pixi-pycharm conda-lock pip-tools mlflow mlflow-skinny cog bentoml ray onnxruntime onnxruntime-gpu onnx executorch safetensors picklescan modelscan fickling model-signing sigstore",
 "jobs": "huey procrastinate rq dramatiq celery taskiq apscheduler prefect dagster temporalio distributed parsl submitit skypilot dstack psutil persist-queue",
 "tracking": "aim clearml dvc lakefs trackio swanlab sacred guildai wandb openlineage-python prov simvue",
 "ui_viewer": "streamlit panel holoviews hvplot dash nicegui solara marimo gradio trame trame-vtk trame-vuetify rerun-sdk fastapi uvicorn plotly bokeh matplotlib datashader lonboard anywidget ipywidgets vizro k3d fury napari",
 "reports_docs": "quarto-cli jupyter-book myst-parser sphinx mkdocs-material weasyprint typst nbconvert jinja2 great-tables",
 "test_quality": "pytest hypothesis nox pre-commit ruff mypy pyright syrupy pytest-regressions pytest-benchmark pytest-xdist pip-licenses pip-audit",
 "uq": "mapie torchcp puncc crepes torch-uncertainty lightning-uq-box laplace-torch aws-fortuna scoringrules scores xskillscore properscoring uncertainty-toolbox bayesian-torch blitz-bayesian-pytorch climpred netcal nonconformist venn-abers conformal-tights",
 "ood_shift": "pytorch-ood openood alibi-detect frouros torchdrift evidently deepchecks nannyml POT geomloss ot",
 "stats": "arch scipy statsmodels rliable baycomp pingouin scikit-posthocs autorank deepsig bootstrapped",
 "dynamics": "dysts pydmd pykoopman pysindy pyspod nolds neurokit2 antropy pynamical modred flowtorch reservoirpy diffrax jaxopt",
 "sciml_models": "neuraloperator nvidia-physicsnemo physicsnemo physicsnemo-cfd physicsnemo-curator earth2studio the_well deepxde torch-geometric torch-harmonics pina-mathlab apebench exponax pdequinox pdearena phiflow jax-cfd jax jraph lagrangebench continuity torchdiffeq torchsde neuromancer pykeen sciann modulus weatherbench2 weatherbenchX anemoi-inference anemoi-training anemoi-datasets aurora microsoft-aurora e3nn scikit-fem fenics-dolfinx fipy findiff py-pde dedalus devito warp-lang xlb pyfr clawpack pyclaw jaxfluids numba finitediffx",
 "cfd_tools": "foamlib fluidfoam PyFoam classy_blocks gmsh pygmsh pyvista Ofpp foam2py pygcs pyGCS fluidsim fluiddyn openfoam-residuals su2 ntrfc casefoam turbulucid",
}
UA = {"User-Agent": "python-requests/2.32"}
def get(n):
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"https://pypi.org/pypi/{n}/json", headers=UA), timeout=30) as r: return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(1)
        except Exception: time.sleep(1)
    return "ERR"
def rec(args):
    g, n = args; d = get(n)
    if d is None: return dict(group=g, name=n, status="NOT ON PYPI")
    if d == "ERR": return dict(group=g, name=n, status="fetch error")
    i, u = d["info"], d["urls"]; fn = [x["filename"] for x in u]
    lic = i.get("license_expression") or ""
    cl = [c.split("::")[-1].strip() for c in (i.get("classifiers") or []) if c.startswith("License")]
    if not lic: lic = "; ".join(cl) or (i.get("license") or "").strip().split("\n")[0][:60]
    win = any("win_amd64" in f for f in fn); pure = any(f.endswith("none-any.whl") for f in fn); wheels = any(f.endswith(".whl") for f in fn)
    up = max((x["upload_time"][:10] for x in u), default=None)
    return dict(group=g, name=i["name"], version=i["version"], released=up, requires_python=i.get("requires_python"), license=lic,
                windows=("native wheel" if win else "pure python" if pure else "no Windows wheel" if wheels else "sdist only"),
                yanked=bool(i.get("yanked")), cp314=any("cp314" in f for f in fn), summary=(i.get("summary") or "")[:120], status="ok")
jobs = [(g, n) for g, s in GROUPS.items() for n in dict.fromkeys(s.split())]
with cf.ThreadPoolExecutor(12) as ex: rows = list(ex.map(rec, jobs))
json.dump(rows, open(sys.argv[1], "w"), indent=0)
print(len(rows), "queried;", sum(r["status"] == "ok" for r in rows), "found")
for r in rows:
    if r["status"] == "ok": print(f"{r['group'][:8]:8s} {r['name'][:24]:24s} {r['version'][:12]:12s} {r['released']} py{(r['requires_python'] or '?')[:14]:14s} {r['windows'][:16]:16s} {r['license'][:44]}")
    else: print(f"{r['group'][:8]:8s} {r['name'][:24]:24s} -- {r['status']}")
