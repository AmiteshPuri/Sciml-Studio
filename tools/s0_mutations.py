"""Mutation test of the S0 checker: plant one known error at a time and confirm the checker fails with it.

Usage:  python tools/s0_mutations.py

Each mutation copies spec/, cards/, tools/ and docs/05 to a temporary folder, edits one card, runs
tools/s0_check.py there and expects exit code 1 with the named error in its output. The unmutated copy
must pass. A checker that passes everything would fail this test.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

MUTATIONS = [
    ("a required field is missing", "cards/ns2d-kolmogorov/dataset-v1.yaml",
     "    registration: node\n", "", "MISSING support.grid.registration"),
    ("an allowed value is wrong", "cards/ns2d-kolmogorov/task-reconstruct.yaml",
     "claim: reproduces-data", "claim: guess", "ENUM claim"),
    ("a reference does not resolve", "cards/ns2d-kolmogorov/task-next-40.yaml",
     "dataset: ns2d-kolmogorov-64@2", "dataset: ns2d-kolmogorov-64@3", "REF ns2d-kolmogorov-64@3 not found"),
    ("a card claims more than it points to", "cards/ns2d-kolmogorov/model-vqvae.yaml",
     "status: real", "status: example", "STATUS status real is stronger than vqvae-vit-physics@1"),
    ("model time step and task stride disagree (T001)", "cards/cylinder-flow/model-meshgraphnet.yaml",
     "  dt: 0.01", "  dt: 0.02", "T001 model dt 0.02"),
    ("a block defect without an override", "cards/ns2d-kolmogorov/plan.yaml",
     "overrides:", "ignored_overrides:", "DEFECT OUT-OF-BAND"),
    ("a time metric on a steady problem", "cards/pdebench-darcy/protocol.yaml",
     "metrics: [rel_l2@1, worst_case@1]", "metrics: [rel_l2@1, worst_case@1, valid_time@1]", "APPLICABILITY valid_time@1 needs a time axis"),
    ("a fixture refused for the wrong reason", "cards/ou-process/plan-refused.yaml",
     "expect: [APPLICABILITY]", "expect: [T004]", "FIXTURE expected blocks ['T004']"),
]


def copy_tree(dst):
    for sub in ("spec", "cards", "tools"):
        shutil.copytree(ROOT / sub, dst / sub)
    (dst / "docs").mkdir()
    shutil.copy2(ROOT / "docs" / "05-science-rules.md", dst / "docs" / "05-science-rules.md")


def run(dst):
    p = subprocess.run([sys.executable, str(dst / "tools" / "s0_check.py")], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def main():
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "base"
        copy_tree(base)
        code, out = run(base)
        print(f"{'ok ' if code == 0 else 'BAD'} unmutated cards pass")
        failures += code != 0
        for i, (name, rel, old, new, expected) in enumerate(MUTATIONS):
            dst = Path(tmp) / f"m{i}"
            copy_tree(dst)
            f = dst / rel
            text = f.read_text(encoding="utf-8")
            if old not in text:
                print(f"BAD {name}: the text to mutate was not found in {rel}")
                failures += 1
                continue
            f.write_text(text.replace(old, new, 1), encoding="utf-8", newline="\n")
            code, out = run(dst)
            caught = code == 1 and expected in out
            print(f"{'ok ' if caught else 'BAD'} {name}: expected '{expected}'")
            if not caught:
                print("    " + out.replace("\n", "\n    ")[:800])
            failures += not caught
    print(f"{len(MUTATIONS) - failures + 1} of {len(MUTATIONS) + 1} checks behaved as expected")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
