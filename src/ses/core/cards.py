"""Cards: loading, indexing and reading them (docs/04, section 3; spec/cards.md of the repository).

A card is a YAML mapping with ``kind``, ``id``, ``version``, ``status`` and ``title``. Cards point to each
other as ``id@version``. Every field that applies, as listed in ``ses/spec/fields.yaml``, holds a value,
``unknown`` or ``none``. Validation lives in ``ses.plan.validate``.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from functools import lru_cache
from importlib import resources
from pathlib import Path
from typing import Any

import yaml

from ses.core.errors import SesError

STATES = ("unknown", "none")
RANK = {"example": 0, "planned": 1, "real": 2}
EXTERNAL = ("hf://", "http://", "https://", "arxiv:", "doi:")
REF = re.compile(r"([\w.-]+)@(\d+)")
ROOTED = re.compile(r"([a-z][a-z0-9_-]+):(?!//)(.+)")


class _Missing:
    """Marker for a field that is not in the card at all."""

    def __repr__(self) -> str:
        return "MISSING"


MISSING: Any = _Missing()


@lru_cache(maxsize=None)
def load_spec(name: str) -> dict:
    """Load one file of the packaged card language. Callers must not modify the result.

    Args:
        name: ``fields.yaml``, ``metrics.yaml`` or ``rules.yaml``.

    Returns:
        The parsed mapping.
    """
    text = resources.files("ses").joinpath("spec").joinpath(name).read_text(encoding="utf-8")
    return yaml.safe_load(text)


def get(data: Any, path: str) -> Any:
    """Read a dotted path from nested mappings.

    A parent set to ``unknown`` or ``none`` passes its state down to every child.

    Args:
        data: Nested mappings.
        path: Dotted path, for example ``support.grid.shape``.

    Returns:
        The value, a state string, or ``MISSING``.
    """
    cur = data
    for part in path.split("."):
        if isinstance(cur, str) and cur in STATES:
            return cur
        if not isinstance(cur, dict) or part not in cur:
            return MISSING
        cur = cur[part]
    return cur


def expand(data: Any, path: str) -> Iterator[tuple[str, Any]]:
    """Yield (concrete path, value) for a field path that may contain ``*`` for every key of a map.

    Args:
        data: Nested mappings.
        path: Dotted path, for example ``variables.*.unit``.

    Yields:
        The concrete path and its value, a state string or ``MISSING``.
    """
    parts = path.split(".")

    def rec(cur: Any, i: int, done: list[str]) -> Iterator[tuple[str, Any]]:
        if i == len(parts):
            yield ".".join(done), cur
            return
        if isinstance(cur, str) and cur in STATES:
            yield ".".join(done + parts[i:]), cur
            return
        part = parts[i]
        if part == "*":
            if isinstance(cur, dict):
                for key, val in cur.items():
                    yield from rec(val, i + 1, done + [str(key)])
            return
        if not isinstance(cur, dict) or part not in cur:
            yield ".".join(done + parts[i:]), MISSING
            return
        yield from rec(cur[part], i + 1, done + [part])

    yield from rec(data, 0, [])


def state(value: Any) -> str:
    """Classify a field value as ``value``, ``unknown``, ``none`` or ``missing``."""
    if value is MISSING or value is None:
        return "missing"
    if isinstance(value, str) and value in STATES:
        return value
    return "value"


def known(value: Any) -> bool:
    """True when a field holds a value, not a state and not missing."""
    return state(value) == "value"


@dataclass
class Card:
    """One card and where it came from."""

    data: dict
    path: Path | None = None
    group: str = ""

    @property
    def kind(self) -> Any:
        return self.data.get("kind")

    @property
    def id(self) -> Any:
        return self.data.get("id")

    @property
    def version(self) -> Any:
        return self.data.get("version")

    @property
    def status(self) -> Any:
        return self.data.get("status")

    @property
    def key(self) -> tuple[Any, Any]:
        return (self.id, self.version)

    @property
    def ref(self) -> str:
        return f"{self.id}@{self.version}"

    @property
    def label(self) -> str:
        return self.path.as_posix() if self.path else self.ref


class Registry:
    """An index of cards by ``id@version``."""

    def __init__(self, cards: Iterable[Card]) -> None:
        self.cards: list[Card] = list(cards)
        self.index: dict[tuple[Any, Any], Card] = {}
        self.duplicates: list[tuple[Card, Card]] = []
        for card in self.cards:
            if card.key in self.index:
                self.duplicates.append((card, self.index[card.key]))
            else:
                self.index[card.key] = card

    @classmethod
    def from_dirs(cls, *dirs: str | Path) -> Registry:
        """Load every ``*.yaml`` file below the given folders.

        Raises:
            SesError: A folder does not exist or a file is not a YAML mapping.
        """
        cards = []
        for d in dirs:
            root = Path(d)
            if not root.is_dir():
                raise SesError(f"the card folder {root} does not exist; pass --registry or set SES_REGISTRY")
            for p in sorted(root.rglob("*.yaml")):
                with open(p, encoding="utf-8") as f:
                    data = yaml.safe_load(f)
                if not isinstance(data, dict):
                    raise SesError(f"{p} is not a YAML mapping")
                cards.append(Card(data, p, p.parent.name))
        return cls(cards)

    @classmethod
    def from_mappings(cls, items: Iterable[dict]) -> Registry:
        """Build a registry from card mappings already in memory, as the tests do."""
        return cls(Card(dict(d), None, "memory") for d in items)

    def add(self, card: Card) -> None:
        """Add one card, for example a plan given as a file outside the registry."""
        if card.key in self.index:
            self.duplicates.append((card, self.index[card.key]))
        else:
            self.index[card.key] = card
        self.cards.append(card)

    def get(self, ref: Any, want: str | None = None) -> Card | None:
        """Return the card a reference names.

        Args:
            ref: ``id@version``. States, external URIs and malformed references give None.
            want: Expected kind; a card of another kind gives None.
        """
        if not isinstance(ref, str):
            return None
        m = REF.fullmatch(ref)
        if not m:
            return None
        card = self.index.get((m.group(1), int(m.group(2))))
        if card is None or (want is not None and card.kind != want):
            return None
        return card

    def of_kind(self, kind: str) -> list[Card]:
        return [c for c in self.cards if c.kind == kind]

    def references_for(self, dataset: Card) -> list[Card]:
        """Reference cards that audit this dataset version."""
        return [c for c in self.cards if c.kind == "reference" and c.data.get("dataset") == dataset.ref]


def resolve_location(text: str) -> Path:
    """Turn ``root:relative/path`` into a path on this machine.

    Roots are set per machine, never in a card: ``studies:x.h5`` reads the environment variable
    ``SES_ROOT_STUDIES``. Text without a root is returned as a path.

    Raises:
        SesError: The root is not set.
    """
    m = ROOTED.fullmatch(text)
    if not m:
        return Path(text)
    name, rel = m.groups()
    var = "SES_ROOT_" + re.sub(r"\W", "_", name).upper()
    base = os.environ.get(var)
    if not base:
        raise SesError(f"'{text}' uses the root '{name}'. Set {var} to the folder it stands for on this machine.")
    return Path(base) / rel
