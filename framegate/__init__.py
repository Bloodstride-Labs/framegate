"""NumPy views and streaming storage for the Framegate Blood kernel."""
import ctypes as ct
from operator import index
import os
from pathlib import Path
import sys
from typing import NamedTuple

import numpy as np

__version__ = "0.1.1"
__all__ = ["compare", "Stream", "Result", "backend"]
_ext = {"win32": ".dll", "darwin": ".dylib"}.get(sys.platform, ".so")
_dir = Path(__file__).parent
try:
    from numpy._core._multiarray_umath import __cpu_features__ as _cpu
except ImportError:
    _cpu = {}
# NumPy's X86_V3 includes OS support for saving AVX register state.
_v3 = (_cpu.get("X86_V3", False) and (_dir / ("_v3" + _ext)).exists()
       and os.getenv("FRAMEGATE_BASELINE") != "1")
backend = "v3" if _v3 else "baseline"
_lib = ct.CDLL(str(_dir / ("_" + backend + _ext)))
_call = _lib.fg_compare
_call.argtypes = [ct.c_void_p, ct.c_size_t] * 4
_call.restype = ct.c_int32


class Result(NamedTuple):
    count: int
    rect: tuple[int, int, int, int]
    tiles: np.ndarray | None


def _frame(a):
    if not isinstance(a, np.ndarray) or a.dtype != np.uint8:
        raise TypeError("frames must be uint8 NumPy arrays")
    if a.ndim != 2 and not (a.ndim == 3 and a.shape[2] in (3, 4)):
        raise ValueError("expected H×W, H×W×3 or H×W×4")
    h, w = a.shape[:2]
    c = a.shape[2] if a.ndim == 3 else 1
    step = a.strides[0]
    if a.size and (a.strides[-1] != 1 or a.strides[1] != c or step < w * c):
        raise ValueError("need packed pixels and a positive non-overlapping row stride")
    return w, h, c, step if a.size else 0, (h - 1) * step + w * c if a.size else 0


def compare(a, b, threshold=0, *, roi=None, tile=None, out=None, scalar=False):
    """Compare equal-shaped frames. ROI and returned rectangles are (x,y,w,h).

    A pixel changes if any of its first three channels differs by more than
    threshold. Alpha is ignored. tile=(width,height) enables a grid of
    [count,x,y,w,h] records. out supplies reusable flat uint64 storage.
    """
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
    cfg = (ct.c_uint64 * 13)(*values)
    rc = _call(a.ctypes.data, na, b.ctypes.data, nb, cfg, 13, out.ctypes.data, size)
    if rc != 1:
        raise RuntimeError(f"Blood rejected comparison (status {rc})")
    tiles = out[5:size].reshape(ny, nx, 5) if tw else None
    return Result(int(out[0]), tuple(map(int, out[1:5])), tiles)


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
