# Paths: set SES_EVIDENCE_ROOT to the folder that holds the two study repositories
# (spectral-patch-tokenization-1, ijepa-pde). The original runs used local copies on 2026-12-01.
import os
"""E15: which facts a physics-aware evaluation needs are machine-readable in the three local datasets (file attributes or sidecar JSON), versus only in prose or code?"""
import json, h5py
P = os.environ.get("SES_EVIDENCE_ROOT", ".")
files = {"ns2d dataset.h5": os.path.join(P, "spectral-patch-tokenization-1", "data", "dataset.h5"), "li2021 ns.h5": os.path.join(P, "ijepa-pde", "data", "ns.h5"), "pdebench darcy.h5": os.path.join(P, "ijepa-pde", "data", "darcy.h5")}
facts = ["variable names", "variable meaning / quantity", "units or explicit nondimensional", "axis order", "domain extents", "grid registration (node/cell, offsets)", "boundary conditions",
         "time step or time values", "governing equation id", "physical parameters (nu, beta)", "forcing / source definition", "relations and sign conventions between variables",
         "solver and scheme", "solver resolution and time step", "resolved band / filtering", "initial or coefficient distribution", "per-case parameters or ids", "target semantics (DNS, filtered, averaged)", "split definition", "reference error estimate"]
# 1 = machine-readable in the file or its JSON sidecar, 0 = not (established from the attribute dumps and metadata.json read earlier)
have = {"ns2d dataset.h5": {"variable names", "time step or time values", "physical parameters (nu, beta)", "forcing / source definition", "solver resolution and time step", "initial or coefficient distribution", "split definition"},
        "li2021 ns.h5": {"variable names", "time step or time values", "physical parameters (nu, beta)", "split definition"},
        "pdebench darcy.h5": {"variable names", "physical parameters (nu, beta)", "split definition"}}
for n, p in files.items():
    with h5py.File(p, "r") as f:
        print(n, "file attrs:", list(f.attrs.keys()), "| dims labelled:", any(len(d.dims[0].keys()) if d.ndim else 0 for g in f.values() for d in g.values()))
out = {n: dict(present=len(h), of=len(facts), missing=[x for x in facts if x not in h]) for n, h in have.items()}
json.dump(out, open("exp11.json", "w"), indent=1)
for n, o in out.items(): print(n, f"{o['present']}/{o['of']}", "missing:", o["missing"])
