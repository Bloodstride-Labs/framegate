import ctypes as ct

import numpy as np
import framegate as fg


def test_packed_gray_count():
    count = fg._lib.fg_count_gray
    count.argtypes = [ct.c_void_p, ct.c_size_t, ct.c_void_p, ct.c_size_t, ct.c_uint32]
    count.restype = ct.c_int32
    rng = np.random.default_rng(263)
    for width in (0, 1, 15, 16, 31, 32, 33, 64, 127, 128, 129, 257, 1920):
        a, b = [rng.integers(0, 256, 3*width+1, dtype=np.uint8)[1:] for _ in range(2)]
        delta = np.abs(a.astype(np.int16)-b)
        args = a.ctypes.data, a.size, b.ctypes.data, b.size
        for cutoff in (0, 1, 20, 127, 128, 254, 255):
            assert count(*args, cutoff) == np.count_nonzero(delta > cutoff)
        assert count(*args, 256) == -1
        if width:
            assert count(*args[:3], b.size-1, 0) == -1
