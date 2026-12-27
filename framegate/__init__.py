"""NumPy views and streaming storage for the Framegate Blood kernel."""
import ctypes as ct
from importlib import import_module
from operator import index
import os
from pathlib import Path
from struct import Struct
import sys
from typing import NamedTuple

import numpy as np

__version__ = "0.1.4"
__all__ = ["compare", "Stream", "Result", "backend", "binding"]
_ext = {"win32": ".dll", "darwin": ".dylib"}.get(sys.platform, ".so")
_dir = Path(__file__).parent
# Use a release-specific dependency name so two accelerated versions can
# coexist in one process without the loader reusing the wrong Blood DLL.
_stem = "_framegate_" + __version__.replace(".", "_") + "_"
try:
    from numpy._core._multiarray_umath import __cpu_features__ as _cpu
except ImportError:
    _cpu = {}
# NumPy's X86_V3 includes OS support for saving AVX register state.
_v3 = (_cpu.get("X86_V3", False) and (_dir / (_stem + "v3" + _ext)).exists()
       and os.getenv("FRAMEGATE_BASELINE") != "1")
backend = "v3" if _v3 else "baseline"
_lib = ct.CDLL(str(_dir / (_stem + backend + _ext)))
_call = _lib.fg_compare
_call.argtypes = [ct.c_void_p, ct.c_size_t] * 4
_call.restype = ct.c_int32
_config = ct.c_uint64 * 13
_pack_config = Struct("=13Q").pack
_read_record = Struct("=5Q").unpack_from


def _transport():
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 11)
            or os.getenv("FRAMEGATE_CTYPES") == "1"):
        return None
    try:
        module = import_module("._buffer_" + backend, __name__)
    except ImportError:
        return None
    # Never call a different kernel if a same-named DLL was already loaded.
    return module if module.address() == ct.cast(_call, ct.c_void_p).value else None


_buffer = _transport()
binding = "abi3" if _buffer is not None else "ctypes"
_u8 = np.dtype(np.uint8)
_u64 = np.dtype(np.uint64)


def _address(array):
    # from_buffer borrows writable contiguous arrays. Retain the array at
    # the call site. Read-only, strided and empty inputs need NumPy's pointer.
    flags = array.flags
    if flags.c_contiguous and flags.writeable and array.size:
        return ct.addressof(ct.c_ubyte.from_buffer(array))
    return array.ctypes.data


class Result(NamedTuple):
    count: int
    rect: tuple[int, int, int, int]
    tiles: np.ndarray | None


def _frame(a):
    if not isinstance(a, np.ndarray) or a.dtype != np.uint8:
        raise TypeError("frames must be uint8 NumPy arrays")
    shape = a.shape
    if len(shape) == 2:
        h, w = shape
        c = 1
    elif len(shape) == 3 and shape[2] in (3, 4):
        h, w, c = shape
    else:
        raise ValueError("expected H×W, H×W×3 or H×W×4")
    if not a.size:
        return w, h, c, 0, 0
    strides = a.strides
    step = strides[0]
    if strides[-1] != 1 or strides[1] != c or step < w * c:
        raise ValueError("need packed pixels and a positive non-overlapping row stride")
    return w, h, c, step, (h - 1) * step + w * c


def compare(a, b, threshold=0, *, roi=None, tile=None, out=None, scalar=False):
    """Compare equal-shaped frames. ROI and returned rectangles are (x,y,w,h).

    A pixel changes if any of its first three channels differs by more than
    threshold. Alpha is ignored. tile=(width,height) enables a grid of
    [count,x,y,w,h] records. out supplies reusable flat uint64 storage.
    """
    if (_buffer is not None and roi is None and tile is None and
            type(a) is np.ndarray and type(b) is np.ndarray and
            a.dtype is _u8 and b.dtype is _u8 and
            (out is None or (type(out) is np.ndarray and out.dtype is _u64)) and
            type(threshold) is int and 0 <= threshold <= 255 and type(scalar) is bool):
        record = _buffer.compare(a, b, out, threshold, scalar)
        if record is not None:
            return Result(*record)

    w, h, c, sa, na = _frame(a)
    _, _, _, sb, nb = _frame(b)
    if a.shape != b.shape:
        raise ValueError("shapes differ")
    x, y, rw, rh = (0, 0, w, h) if roi is None else map(index, roi)
    tw, th = (0, 0) if tile is None else map(index, tile)
    threshold = index(threshold)
    values = (w, h, c, sa, sb, x, y, rw, rh, threshold, tw, th, index(scalar))
    if (min(values) < 0 or max(values) > 2**31 - 1 or threshold > 255 or
            x + rw > w or y + rh > h or values[-1] > 1 or
            (tile is not None and min(tw, th) < 1)):
        raise ValueError("invalid frame, threshold, ROI, tile or scalar flag")
    nx = (rw + tw - 1) // tw if tw else 0
    ny = (rh + th - 1) // th if th else 0
    size = 5 * (1 + nx * ny)
    if out is None:
        out = np.empty(size, np.uint64)
    elif (not isinstance(out, np.ndarray) or out.dtype != np.uint64 or
          out.ndim != 1 or not out.flags.c_contiguous or not out.flags.writeable or
          not out.flags.aligned or out.size < size or
          np.may_share_memory(a, out) or np.may_share_memory(b, out)):
        raise ValueError(f"need independent writable flat aligned uint64[{size}] or larger")
    # Pack the words in C byte order and copy into aligned, per-call storage.
    cfg = _config.from_buffer_copy(_pack_config(*values))
    rc = _call(_address(a), na, _address(b), nb, cfg, 13, _address(out), size)
    if rc != 1:
        raise RuntimeError(f"Blood rejected comparison (status {rc})")
    tiles = out[5:size].reshape(ny, nx, 5) if tw else None
    record = _read_record(out)
    return Result(record[0], record[1:], tiles)


class Stream:
    """Retain one owned previous frame. A subsequent push reuses tile storage."""

    def __init__(self, threshold=0, *, roi=None, tile=None, scalar=False):
        self._options = dict(threshold=threshold, roi=roi, tile=tile, scalar=scalar)
        self.reset()

    def reset(self):
        self._previous = None
        self._out = None

    def push(self, frame):
        """Snapshot the first frame and return None. Compare consecutive frames thereafter."""
        _frame(frame)
        if self._previous is None:
            self._previous = np.array(frame, copy=True, order="C")
            return None
        if self._out is None:
            # The first comparison owns a newly allocated buffer, retained through the view.
            result = compare(self._previous, frame, **self._options)
            self._out = result.tiles.base if result.tiles is not None else np.empty(5, np.uint64)
        else:
            result = compare(self._previous, frame, out=self._out, **self._options)
        np.copyto(self._previous, frame)
        return result
