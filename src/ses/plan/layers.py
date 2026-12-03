"""Protocol layers: global, domain, dataset and run levels merged in order (docs/04, section 3).

Maps merge by key; lists and single values are replaced; the card's own values come last. The merge is
OmegaConf's (decision D5). Every resolved value keeps the card that set it, so ``ses explain`` can say
where a value came from.
"""

from __future__ import annotations

from typing import Any

from omegaconf import OmegaConf

from ses.core.cards import Card, Registry, get

NOT_MERGED = ("notes",)


def _layers(registry: Registry, card: Card, seen: frozenset = frozenset()) -> list[Card]:
    """The cards a protocol is built from, first to last, without cycles."""
    out: list[Card] = []
    ext = card.data.get("extends")
    if isinstance(ext, list):
        for ref in ext:
            parent = registry.get(ref, "protocol")
            if parent is not None and parent.key not in seen and parent.key != card.key:
                for c in _layers(registry, parent, seen | {card.key}):
                    if c.key not in {x.key for x in out}:
                        out.append(c)
    out.append(card)
    return out


def _leaves(data: Any, prefix: str = "") -> list[str]:
    """Dotted paths of every leaf; lists are leaves."""
    if not isinstance(data, dict):
        return [prefix] if prefix else []
    paths = []
    for key, val in data.items():
        path = f"{prefix}.{key}" if prefix else str(key)
        paths.extend(_leaves(val, path) if isinstance(val, dict) and val else [path])
    return paths


def resolve_protocol(registry: Registry, card: Card) -> tuple[dict, dict[str, list[str]]]:
    """Merge a protocol with the levels it extends.

    Args:
        registry: Where the extended protocols are looked up.
        card: The protocol card.

    Returns:
        The merged mapping, and for every leaf path the cards that set it, in order (the last one wins).
    """
    layers = _layers(registry, card)
    own = [{k: v for k, v in c.data.items() if k not in NOT_MERGED} for c in layers]
    merged = OmegaConf.to_container(OmegaConf.merge(*[OmegaConf.create(d) for d in own]))
    for key in ("kind", "id", "version", "status", "title", "level", "extends"):
        if key in card.data:
            merged[key] = card.data[key]
    origins: dict[str, list[str]] = {}
    for layer, data in zip(layers, own):
        for path in _leaves(data):
            origins.setdefault(path, []).append(layer.ref)
    return merged, origins


def explain(merged: dict, origins: dict[str, list[str]], key: str) -> list[str]:
    """Lines saying what a resolved key holds and which cards set it.

    Args:
        merged: The resolved protocol.
        origins: From ``resolve_protocol``.
        key: Dotted path, for example ``statistics.unit``.
    """
    value = get(merged, key)
    chain = [refs for path, refs in origins.items() if path == key or path.startswith(key + ".")]
    lines = [f"{key} = {value!r}"]
    if not chain:
        lines.append("  set by no card")
    for path, refs in sorted((p, r) for p, r in origins.items() if p == key or p.startswith(key + ".")):
        lines.append(f"  {path}: " + " -> ".join(refs) + "  (the last one wins)")
    return lines
