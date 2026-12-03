"""The packaged card language agrees with the design documents."""

from __future__ import annotations

import re

from ses.core.cards import load_spec
from ses.score.metrics import IMPLEMENTED


def test_rules_yaml_matches_docs_05(root):
    text = (root / "docs" / "05-science-rules.md").read_text(encoding="utf-8")
    documented = dict(re.findall(r"^\| ([A-Z]\d{3}) \| (block|caveat|info) \|", text, re.M))
    packaged = {k: v["severity"] for k, v in load_spec("rules.yaml")["rules"].items()}
    assert documented == packaged


def test_every_implemented_metric_has_an_id_with_its_needs():
    metrics = load_spec("metrics.yaml")["metrics"]
    assert set(IMPLEMENTED) <= set(metrics)
    assert all("needs" in m and "defined_in" in m for m in metrics.values())


def test_no_allowed_value_is_a_reserved_word():
    spec = load_spec("fields.yaml")
    for group in [spec["header"], *spec["kinds"].values()]:
        for field in group:
            assert not {"unknown", "none"} & set(map(str, field.get("enum", []))), field["path"]
