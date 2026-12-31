"""Python bindings for terrio-blood via ctypes (C ABI) and CLI subprocess helper."""

from __future__ import annotations

import ctypes
import os
import shutil
import struct
import subprocess
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class TerrioNative:
    """Thin ctypes wrapper over the `terrio_wasm` C ABI shared library."""

    def __init__(self, lib_path: Optional[str | os.PathLike[str]] = None) -> None:
        if lib_path is None:
            env_path = os.environ.get("TERRIO_BLOOD_LIB")
            if env_path:
                lib_path = env_path
            else:
                raise FileNotFoundError(
                    "Set TERRIO_BLOOD_LIB or pass lib_path to libterrio_blood.so/.dylib/.dll "
                    "(built with `blood build terrio_wasm --emit cdylib`)."
                )
        self._lib = ctypes.CDLL(str(lib_path))
        self._lib.terrio_detect_magic4.argtypes = [ctypes.c_uint32]
        self._lib.terrio_detect_magic4.restype = ctypes.c_int32
        self._lib.terrio_transform_epsg.argtypes = [
            ctypes.c_uint32,
            ctypes.c_uint32,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
        ]
        self._lib.terrio_transform_epsg.restype = ctypes.c_int32
        self._lib.terrio_transform_bounds_epsg.argtypes = [
            ctypes.c_uint32,
            ctypes.c_uint32,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.c_double,
            ctypes.POINTER(ctypes.c_double),
            ctypes.c_size_t,
        ]
        self._lib.terrio_transform_bounds_epsg.restype = ctypes.c_int32

    def detect_magic4(self, head: bytes) -> int:
        if len(head) < 4:
            return 0
        magic = struct.unpack("<I", head[:4])[0]
        return int(self._lib.terrio_detect_magic4(magic))

    def transform_epsg(
        self, src_epsg: int, dst_epsg: int, x: float, y: float, z: float = 0.0
    ) -> Tuple[float, float, float]:
        out = (ctypes.c_double * 3)()
        rc = self._lib.terrio_transform_epsg(src_epsg, dst_epsg, x, y, z, out, 3)
        if rc != 0:
            raise ValueError(f"terrio_transform_epsg failed with code {rc}")
        return (float(out[0]), float(out[1]), float(out[2]))

    def transform_bounds_epsg(
        self,
        src_epsg: int,
        dst_epsg: int,
        min_x: float,
        min_y: float,
        max_x: float,
        max_y: float,
    ) -> Tuple[float, float, float, float]:
        out = (ctypes.c_double * 4)()
        rc = self._lib.terrio_transform_bounds_epsg(
            src_epsg, dst_epsg, min_x, min_y, max_x, max_y, out, 4
        )
        if rc != 0:
            raise ValueError(f"terrio_transform_bounds_epsg failed with code {rc}")
        return (float(out[0]), float(out[1]), float(out[2]), float(out[3]))


def run_cli(args: List[str], binary: Optional[str] = None) -> str:
    """Run the compiled `terrio` CLI binary and return stdout."""
    exe = binary or os.environ.get("TERRIO_BLOOD_BIN") or shutil.which("terrio")
    if not exe:
        raise FileNotFoundError("Could not find `terrio` binary; set TERRIO_BLOOD_BIN.")
    proc = subprocess.run([exe, *args], capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"terrio exited with {proc.returncode}")
    return proc.stdout


def info(path: str | Path, binary: Optional[str] = None) -> str:
    """Inspect any geospatial dataset via `terrio info`."""
    return run_cli(["info", str(path)], binary=binary)


def check(path: str | Path, binary: Optional[str] = None) -> str:
    """Validate a geospatial dataset via `terrio check`."""
    return run_cli(["check", str(path)], binary=binary)
