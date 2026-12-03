"""Content identities for files and configurations.

Full hashes of large data files are slow (about 33 minutes per terabyte here, evidence C13), so a quick id
covers the size and three 1 MiB blocks. Text is hashed with normalised line endings, because git on
Windows changes them.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

BLOCK = 1 << 20


def quick_id(path: str | Path) -> str:
    """Hash the size and the first, middle and last MiB of a file.

    Args:
        path: The file.

    Returns:
        ``quick:`` followed by 32 hex digits.
    """
    size = os.path.getsize(path)
    h = hashlib.sha256(str(size).encode())
    with open(path, "rb") as f:
        for offset in sorted({0, max(0, size // 2 - BLOCK // 2), max(0, size - BLOCK)}):
            f.seek(offset)
            h.update(f.read(BLOCK))
    return "quick:" + h.hexdigest()[:32]


def file_sha256(path: str | Path) -> str:
    """Hash a whole file.

    Args:
        path: The file.

    Returns:
        ``sha256:`` followed by the hex digest.
    """
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(BLOCK), b""):
            h.update(chunk)
    return "sha256:" + h.hexdigest()


def config_sha256(config: Any) -> str:
    """Hash a configuration given as JSON-serialisable data, independent of key order.

    Args:
        config: Mappings, lists and scalars.

    Returns:
        ``sha256:`` followed by the hex digest of the canonical JSON text.
    """
    text = json.dumps(config, sort_keys=True, separators=(",", ":"), default=str)
    return "sha256:" + hashlib.sha256(text.replace("\r\n", "\n").encode("utf-8")).hexdigest()
