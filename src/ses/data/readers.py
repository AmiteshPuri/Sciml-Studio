"""Open stored arrays without loading them: HDF5, npz and npy.

Security tier T0 (docs/04, section 8): no pickles, so ``allow_pickle=False`` everywhere. HDF5 is read
with h5py, which slices on disk; an npz member is loaded whole on first use and kept.
"""

from __future__ import annotations

import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from ses.core.errors import SesError

HDF5 = (".h5", ".hdf5", ".he5", ".hdf")


@dataclass(frozen=True)
class ArrayInfo:
    name: str
    shape: tuple[int, ...]
    dtype: str


def _npz_member_info(path: Path, name: str) -> ArrayInfo:
    with zipfile.ZipFile(path) as zf, zf.open(name + ".npy") as f:
        version = np.lib.format.read_magic(f)
        read = np.lib.format.read_array_header_1_0 if version == (1, 0) else np.lib.format.read_array_header_2_0
        shape, _, dtype = read(f)
    return ArrayInfo(name, tuple(int(s) for s in shape), str(dtype))


class DataFile:
    """A file of arrays, opened read-only. Use as a context manager.

    Args:
        path: An ``.h5``/``.hdf5``, ``.npz`` or ``.npy`` file.

    Raises:
        SesError: The file is missing or of an unsupported format.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        if not self.path.is_file():
            raise SesError(f"{self.path} does not exist")
        self._h5: Any = None
        self._npz: Any = None
        self._npy: Any = None
        self._cache: dict[str, np.ndarray] = {}
        self.arrays: dict[str, ArrayInfo] = {}
        suffix = self.path.suffix.lower()
        if suffix in HDF5:
            import h5py

            self._h5 = h5py.File(self.path, "r")

            def visit(name: str, obj: Any) -> None:
                if isinstance(obj, h5py.Dataset) and obj.ndim >= 1 and obj.dtype.kind in "fiu":
                    self.arrays[name] = ArrayInfo(name, tuple(obj.shape), str(obj.dtype))

            self._h5.visititems(visit)
        elif suffix == ".npz":
            self._npz = np.load(self.path, allow_pickle=False)
            for name in self._npz.files:
                info = _npz_member_info(self.path, name)
                if np.dtype(info.dtype).kind in "fiu":
                    self.arrays[name] = info
        elif suffix == ".npy":
            self._npy = np.load(self.path, mmap_mode="r", allow_pickle=False)
            self.arrays["array"] = ArrayInfo("array", tuple(self._npy.shape), str(self._npy.dtype))
        else:
            raise SesError(f"cannot read {self.path.name}: the supported formats are .h5, .hdf5, .npz and .npy")

    def read(self, name: str, index: Any = ()) -> np.ndarray:
        """Read an array, or a part of it, as float64.

        Args:
            name: Array name as listed in ``arrays``.
            index: A NumPy index applied to the array.
        """
        if name not in self.arrays:
            raise SesError(f"{self.path.name} has no numeric array '{name}'; it has {sorted(self.arrays)}")
        if self._h5 is not None:
            out = self._h5[name][index]
        elif self._npz is not None:
            if name not in self._cache:
                self._cache[name] = self._npz[name]
            out = self._cache[name][index]
        else:
            out = self._npy[index]
        return np.asarray(out, dtype=np.float64)

    def close(self) -> None:
        if self._h5 is not None:
            self._h5.close()
        if self._npz is not None:
            self._npz.close()
        self._cache.clear()

    def __enter__(self) -> DataFile:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
