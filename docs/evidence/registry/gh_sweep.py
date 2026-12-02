import json, sys, time, urllib.request, urllib.parse, concurrent.futures as cf
REPOS = """pdebench/PDEBench PolymathicAI/the_well PolymathicAI/walrus PolymathicAI/multiple_physics_pretraining camlab-ethz/poseidon thu-ml/DPOT tum-pbs/apebench Ceyron/exponax
pdearena/pdearena luo-yining/CFDBench AI4Science-WestlakeU/RealPDEBench erichson/SuperBench i207M/PINNacle tumaer/lagrangebench blastnet/blastnet2_sr_benchmark baskargroup/flowbench baskargroup/FlowBench
google-research/weatherbenchX google-research/weatherbench2 NVIDIA/earth2studio NVIDIA/physicsnemo NVIDIA/physicsnemo-cfd NVIDIA/physicsnemo-curator NVIDIA/physicsnemo-sym NVIDIA/modulus
ecmwf/anemoi-inference nci/scores xarray-contrib/xskillscore frazane/scoringrules PLAID-lib/plaid lightning-uq-box/lightning-uq-box torch-uncertainty/torch-uncertainty Trustworthy-AI-Group/OpenOOD Jingkang50/OpenOOD kkirchheim/pytorch-ood SeldonIO/alibi-detect
UKGovernmentBEIS/inspect_ai EleutherAI/lm-evaluation-harness stanford-crfm/helm polaris-hub/polaris mlcommons/croissant codalab/codabench great-expectations/great_expectations unionai-oss/pandera google-research/rliable
neuraloperator/neuraloperator lululxvi/deepxde pyg-team/pytorch_geometric NVIDIA/torch-harmonics microsoft/aurora google-deepmind/graphcast emmi-ai/noether Emmi-AI/noether thuml/Transolver thuml/Neural-Solver-Library ml-jku/UPT camlab-ethz/rigno
zarr-developers/zarr-python manzt/zarrita.js google/neuroglancer hms-dbmi/viv Kitware/vtk-js Kitware/trame rerun-io/rerun visgl/deck.gl streamlit/streamlit holoviz/panel quarto-dev/quarto-cli jupyter-book/mystmd earth-mover/icechunk zarr-developers/VirtualiZarr
astral-sh/uv prefix-dev/pixi coleifer/huey facebookincubator/submitit mlflow/mlflow gradio-app/trackio pola-rs/polars nschloe/meshio pyvista/pyvista
FEniCS/dolfinx firedrakeproject/firedrake tum-pbs/PhiFlow google/jax-cfd DedalusProject/dedalus kinnala/scikit-fem su2code/SU2 OpenFOAM/OpenFOAM-dev OpenFOAM/OpenFOAM-13 OpenFOAM/OpenFOAM-14 gerlero/foamlib damogranlabs/classy_blocks Kitware/ParaView Autodesk/XLB tumaer/JAXFLUIDS PyFR/PyFR lettucecfd/lettuce tum-pbs/PICT
williamgilpin/dysts PyDMD/PyDMD dynamicslab/pysindy dynamicslab/pykoopman MathEXLab/PySPOD CSchoel/nolds JuliaDynamics/DynamicalSystems.jl
barbagroup/CFDPython barbagroup/jupyter-cfd mmaelicke/scikit-gstat protectai/modelscan mmaitre314/picklescan trailofbits/fickling sigstore/model-transparency ResearchObject/ro-crate-py""".split()
def get(r):
    u = "https://repos.ecosyste.ms/api/v1/hosts/GitHub/repositories/" + urllib.parse.quote(r, safe="")
    for a in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "python-requests/2.32"}), timeout=40) as x: d = json.load(x)
            lt = d.get("latest_tag_name") or ""
            return dict(repo=r, full_name=d.get("full_name"), archived=d.get("archived"), license=d.get("license"), stars=d.get("stargazers_count"),
                        pushed=(d.get("pushed_at") or "")[:10], tag=lt, tag_date=(d.get("latest_tag_published_at") or "")[:10], synced=(d.get("last_synced_at") or "")[:10], desc=(d.get("description") or "")[:100])
        except urllib.error.HTTPError as e:
            if e.code == 404: return dict(repo=r, error="404")
            time.sleep(2)
        except Exception as e: time.sleep(2); err = repr(e)[:60]
    return dict(repo=r, error="fetch")
with cf.ThreadPoolExecutor(6) as ex: rows = list(ex.map(get, dict.fromkeys(REPOS)))
json.dump(rows, open(sys.argv[1], "w"), indent=0)
for r in rows:
    if r.get("error"): print(f"{r['repo'][:46]:46s} ERROR {r['error']}")
    else: print(f"{r['full_name'][:46]:46s} {'ARCHIVED' if r['archived'] else 'active  '} pushed {r['pushed']} tag {r['tag'][:14]:14s} {r['tag_date']} lic {str(r['license'])[:16]:16s} stars {r['stars']} (synced {r['synced']})")
