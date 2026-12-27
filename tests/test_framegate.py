import ctypes as ct
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest
from hypothesis import given, settings, strategies as st

import framegate as fg


def oracle(a, b, t, x, y, w, h):
    d = np.abs(a[y:y+h, x:x+w].astype(np.int16) - b[y:y+h, x:x+w])
    mask = d > t if a.ndim == 2 else (d[..., :3] > t).any(axis=2)
    yy, xx = np.where(mask)
    if not xx.size:
        return (0,) * 5
    return len(xx), x + xx.min(), y + yy.min(), np.ptp(xx) + 1, np.ptp(yy) + 1


@settings(max_examples=250, deadline=None, derandomize=True)
@given(st.integers(0, 2**32-1), st.sampled_from([1, 3, 4]),
       st.sampled_from([0, 1, 7, 8, 15, 31, 32, 33, 63, 64, 65, 96, 127, 192, 321]),
       st.integers(0, 24), st.sampled_from([0, 1, 32, 100, 127, 128, 200, 254, 255]))
def test_roi(seed, c, w, h, threshold):
    rng = np.random.default_rng(seed)
    def array(pad):
        shape = (h, w + pad) + (() if c == 1 else (c,))
        return rng.integers(0, 256, shape, np.uint8)[:, :w]
    a, b = array(5), array(9)
    x, y = int(rng.integers(w+1)), int(rng.integers(h+1))
    rw, rh = int(rng.integers(w-x+1)), int(rng.integers(h-y+1))
    if seed % 2:
        x, y, rw, rh = 0, 0, w, h
    tw, th = int(rng.integers(1, 150)), int(rng.integers(1, 12))
    roi = x, y, rw, rh
    for scalar in [False, True]:
        for tile in [None, (tw, th)]:
            result = fg.compare(a, b, threshold, scalar=scalar, tile=tile, roi=roi)
            assert (result.count, *result.rect) == oracle(a, b, threshold, *roi)
            if tile:
                assert result.tiles.shape == ((rh+th-1)//th, (rw+tw-1)//tw, 5)
                assert result.tiles[..., 0].sum() == result.count
                for iy, row in enumerate(result.tiles):
                    for ix, record in enumerate(row):
                        expected = oracle(a, b, threshold, x+ix*tw, y+iy*th,
                                          min(tw, rw-ix*tw), min(th, rh-iy*th))
                        assert tuple(record) == expected


@pytest.mark.parametrize("c", [1, 3, 4])
def test_exact_pixels_and_threshold(c):
    a = np.zeros((3, 129, c), np.uint8)
    if c == 1:
        a = a[..., 0]
    for i in range(129*c):
        b = a.copy()
        b.reshape(-1)[129*c + i] = 255
        changed = i % c != 3
        r = fg.compare(a, b, 254)
        assert r.count == int(changed)
        assert r.rect == ((i//c, 1, 1, 1) if changed else (0,)*4)
        assert fg.compare(b, a, 255).count == 0


def test_stream():
    stream = fg.Stream(5, tile=(5, 5))
    a = np.zeros((7, 8, 3), np.uint8)
    assert stream.push(a) is None
    a[-1, -1] = 6
    first = stream.push(a)
    assert first.count == 1 and first.rect == (7, 6, 1, 1)
    with pytest.raises(ValueError):
        stream.push(a[:3])
    second = stream.push(a)
    assert second.count == 0 and not second.tiles.any()
    assert np.shares_memory(first.tiles, second.tiles)
    stream.reset()
    assert stream.push(a[:3]) is None


def test_validation():
    a = np.zeros((8, 8), np.uint8)
    for opts in [dict(roi=(1, 0, 8, 2)), dict(tile=(1, 0)), dict(threshold=-1),
                 dict(out=np.empty(4, np.uint64)), dict(out=a.view(np.uint64).ravel()),
                 dict(threshold=256), dict(scalar=2)]:
        with pytest.raises(ValueError):
            fg.compare(a, a, **opts)
    for b in (a.T, a[::-1], a[:, ::2], a[:, :4], np.zeros((8, 8, 2), np.uint8)):
        with pytest.raises(ValueError):
            fg.compare(a, b)
    with pytest.raises(TypeError):
        fg.compare(a, a.astype(np.float32))
    cfg = (ct.c_uint64 * 13)(8, 8, 1, 8, 8, 0, 0, 8, 8, 0, 0, 0, 0)
    out = (ct.c_uint64 * 5)()
    assert fg._call(a.ctypes.data, 63, a.ctypes.data, 64, cfg, 13, out, 5) == -1


def test_threads_and_reuse():
    a = np.zeros((64, 1024), np.uint8)
    b = np.full_like(a, 10)
    def compare(t):
        dst = np.full(11, 42, np.uint64)
        r = fg.compare(a, b, t, tile=(1024, 64), out=dst)
        assert dst[-1] == 42 and r.count == (a.size if t < 10 else 0)
        assert np.shares_memory(dst, r.tiles)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(compare, range(50)))


@pytest.mark.parametrize("channels", [1, 3, 4])
def test_every_threshold(channels):
    # All 65,536 ordered byte pairs in a padded frame. Alternate channels.
    a = np.zeros((256, 267, channels), np.uint8)[:, :256]
    b = np.zeros((256, 271, channels), np.uint8)[:, :256]
    row, col = np.indices(a.shape[:2])
    lane = (row + col) % min(channels, 3)
    a[row, col, lane] = row
    b[row, col, lane] = col
    if channels == 4:
        b[..., 3] = 255
    if channels == 1:
        a, b = a[..., 0], b[..., 0]
    out = np.empty(5, np.uint64)
    for t in range(256):
        r = fg.compare(a, b, t, out=out)
        assert r.count == (255-t)*(256-t)
        assert r.rect == ((0, 0, 256, 256) if t < 255 else (0,)*4)


def test_sparse_rgb_endpoints():
    a = np.zeros((4, 147, 3), np.uint8)
    # Select the low half, overlap or high half of separate 96-byte blocks.
    for first in (0, 31, 32, 47, 48, 63, 64, 95):
        for last in (0, 31, 32, 47, 48, 63, 64, 95):
            b = a.copy()
            b[2, 7:].reshape(-1)[[first, 288+last]] = 255
            r = fg.compare(a, b, 254, roi=(7, 1, 131, 2), tile=(129, 2))
            assert r.count == 2
            assert r.rect == (7+first//3, 2, 97+last//3-first//3, 1)
            assert tuple(r.tiles[0, 0]) == (2, *r.rect)
            assert not r.tiles[0, 1].any()


@pytest.mark.parametrize("channels", [1, 3, 4])
@pytest.mark.parametrize("readonly,pad", [(False, 0), (True, 0), (True, 11), (False, 5)])
def test_grouped_rows_and_buffer_access(channels, readonly, pad):
    rng = np.random.default_rng(channels * 215 + pad)
    for width in (63, 64, 95, 96, 127, 128, 129, 160, 191, 192, 224, 255, 256, 357):
        shape = (6, width+pad) + (() if channels == 1 else (channels,))
        a = rng.integers(0, 256, shape, np.uint8)[:, :width]
        # Complementing an arbitrary byte near 128 can change it by only
        # one. Anchor the two endpoints so both must cross the threshold.
        a[1, 1] = 0
        a[3, width-2] = 255
        b = np.array(a, copy=True)
        b[1, 1] ^= 255
        b[3, width-2] ^= 255
        if readonly:
            a.flags.writeable = False
            b.flags.writeable = False
        out = np.full(100, 2**63, np.uint64)
        r = fg.compare(a, b, 128, tile=(128, 4), out=out)
        assert (r.count, *r.rect) == oracle(a, b, 128, 0, 0, width, 6)
        assert r.tiles[..., 0].sum() == r.count and out[-1] == 2**63
        assert np.shares_memory(out, r.tiles)
        assert fg.compare(a, a, out=out).rect == (0, 0, 0, 0)
        assert r.rect == (1, 1, width-2, 3)


@pytest.mark.parametrize("channels", [1, 3, 4])
@pytest.mark.parametrize("scalar", [False, True])
def test_packed_dispatch_and_fallback(channels, scalar, monkeypatch):
    rng = np.random.default_rng(180 + channels)
    shape = (12, 301) + (() if channels == 1 else (channels,))
    a = rng.integers(0, 256, shape, np.uint8)
    b = a.copy()
    b[2:8, 100:180] ^= 129
    a.flags.writeable = False
    b.flags.writeable = False
    out = np.full(9, 999, np.uint64)
    other = np.empty_like(out)
    fast = fg._buffer
    for threshold in [0, 1, 12, 127, 128, 254, 255]:
        monkeypatch.setattr(fg, "_buffer", fast)
        result = fg.compare(a, b, threshold, scalar=scalar, out=out)
        assert isinstance(result, fg.Result)
        assert result == fg.compare(a, b, threshold, scalar=scalar)
        assert tuple(out[:5]) == (result.count, *result.rect)
        assert list(out[5:]) == [999] * 4
        if fast:
            assert fast.compare(a, b, out, threshold, scalar) == tuple(result)
        monkeypatch.setattr(fg, "_buffer", None)
        assert result == fg.compare(a, b, threshold, scalar=scalar, out=other)
        assert (result.count, *result.rect) == oracle(a, b, threshold, 0, 0, 301, 12)


def test_output_ownership_and_declined_layouts():
    full = np.zeros((16, 128), np.uint8)
    out = np.zeros(5, np.uint64)
    readonly = out.copy()
    readonly.flags.writeable = False
    unaligned = np.zeros(41, np.uint8)[1:].view(np.uint64)
    for invalid in (readonly, unaligned, full.ravel()[16:56].view(np.uint64),
                    np.zeros(10, np.uint64)[::2], np.zeros(5, '>u8')):
        with pytest.raises(ValueError):
            fg.compare(full, full, out=invalid)
    # Even aliasing after the first five output words violates the contract.
    buf = np.zeros(4096, np.uint8)
    with pytest.raises(ValueError):
        fg.compare(full, buf[256:2304].reshape(16, 128), out=buf.view(np.uint64))
    for a in [full[:, :50], full[:1], full[:, :1].copy(), full[:0]]:
        assert fg.compare(a, a, out=out).count == 0
        if fg._buffer:
            assert fg._buffer.compare(a, a, out, 0, 0) is None
    assert fg.compare(full, full, np.int64(12), out=out).count == 0
    with pytest.raises(ValueError):
        fg.compare(full, full, 2**70)
    assert not full.any()


def test_threaded_packed_outputs():
    a = np.zeros((72, 384), np.uint8)
    b = np.full_like(a, 128)
    def compare(t):
        out = np.empty(5, np.uint64)
        r = fg.compare(a, b, t, out=out)
        assert r.count == (a.size if t < 128 else 0)
        assert tuple(out) == (r.count, *r.rect)
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(compare, range(256)))


@pytest.mark.parametrize("t", [0, 1, 12, 127, 128, 254, 255])
def test_bgr_quiet_blocks(t):
    # Each of six 32-byte loads can independently supply the only hit.
    h, w = 8, 257
    a = np.zeros((h, w + 11, 3), np.uint8)[:, 2:2+w]
    b = np.full((h, w + 13, 3), t, np.uint8)[:, 3:3+w]
    out = np.full(100, 0xffff, np.uint64)
    for i in range(6):
        row = b[i + 1].reshape(-1)
        index = 3 + 192 + i*32 + 31
        row[index] = min(255, t+1)
        for left, right in [(a, b), (b, a)]:
            roi = (1, 1, 255, 6)
            r = fg.compare(left, right, t, roi=roi, tile=(128, 3), out=out)
            assert (r.count, *r.rect) == oracle(left, right, t, *roi)
            assert r.tiles[..., 0].sum() == r.count
        row[index] = t
        assert not fg.compare(a, b, t, tile=(128, 4), out=out).tiles.any()
    assert out[-1] == 0xffff


def test_distinct_1080p_bgr_buffers_are_not_cached():
    a = np.full((1080, 1920, 3), 85, np.uint8)
    b = a.copy()
    assert not np.shares_memory(a, b)
    out = np.empty(5, np.uint64)
    assert fg.compare(a, b, 12, out=out).count == 0
    b[1079, 1919, 2] += 13
    assert fg.compare(a, b, 12, out=out).rect == (1919, 1079, 1, 1)
    b[1079, 1919, 2] -= 1
    assert fg.compare(a, b, 12, out=out).count == 0
    assert not out.any()


@pytest.mark.parametrize("width", [63, 64, 65, 96, 128, 192, 257, 1920])
@pytest.mark.parametrize("threshold", [0, 12, 127, 128, 255])
def test_dense_rgb_reduction_and_bounds(width, threshold):
    rng = np.random.default_rng(31415 + width)
    a = np.zeros((19, width, 3), np.uint8)
    b = a.copy()
    b[2, :, :] = 255
    b[3:8] = rng.integers(0, 256, (5, width, 3), np.uint8)
    b[11, -1, 1] = 255
    b[10, 0, 0] = 255
    b[10:13, 1:-1, 2] = 255
    b[15, width//2] = 255
    buf = np.full(512, 999, np.uint64)
    for reverse in [False, True]:
        lhs, rhs = (b, a) if reverse else (a, b)
        for roi, tile in [((0, 0, width, 19), None), ((0, 1, width, 17), None),
                          ((0, 1, width, 17), (width, 9)), ((0, 1, width, 17), (64, 7))]:
            r = fg.compare(lhs, rhs, threshold, roi=roi, out=buf, tile=tile)
            ref = fg.compare(lhs, rhs, threshold, roi=roi, tile=tile, scalar=True)
            assert (r.count, *r.rect) == oracle(lhs, rhs, threshold, *roi)
            assert (r.count, r.rect) == (ref.count, ref.rect)
            if tile:
                np.testing.assert_array_equal(r.tiles, ref.tiles)


def test_dense_rgb_requires_actual_edges():
    a = np.zeros((12, 192, 3), np.uint8)
    b = np.zeros_like(a)
    b[:8, 1:-1] = 255
    assert fg.compare(a, b).rect == (1, 0, 190, 8)
    b[8, 0, 2] = 1
    assert fg.compare(a, b).rect == (0, 0, 191, 9)
    b[9, -1, 0] = 1
    assert fg.compare(a, b).rect == (0, 0, 192, 10)
    b[10, 3, :] = 1
    assert fg.compare(a, b) == (1523, (0, 0, 192, 11), None)


@pytest.mark.parametrize("width", [128, 256, 1920])
def test_packed_gray_dispatch_and_cutoffs(width):
    rng = np.random.default_rng(1182)
    a = rng.integers(0, 256, (11, width), np.uint8)
    b = a.copy()
    buf = np.full(6, 999, np.uint64)
    for t in (0, 12, 126, 127, 128, 255):
        for region in (np.s_[3, 65:66], np.s_[5:9, 1:-2], np.s_[0::2, :]):
            b[:] = a
            b[region] = 255 - a[region]
            actual = fg.compare(a, b, t, out=buf)
            assert (actual.count, *actual.rect) == oracle(a, b, t, 0, 0, width, 11)
            assert actual == fg.compare(a, b, t, scalar=True)
            assert buf[-1] == 999


@pytest.mark.parametrize("width", [64, 128, 192, 320])
def test_interleaved_rgb_interior_and_last_block(width):
    a = np.zeros((15, width, 3), np.uint8)
    b = a.copy()
    buf = np.full(6, 999, np.uint64)
    for height in (3, 4, 5, 8, 9, 15):
        # First and last rows fix the bounds. A single interior change
        # probes each block in either half and any odd final block.
        for block in range((height - 2) * (width // 64)):
            b.fill(0)
            b[0] = 13
            b[height-1, 0, 1] = 13
            b[1:height-1].reshape(-1, 3)[64*block+63, :] = (12, 13, 255)
            assert fg.compare(a, b, 12, out=buf) == (width+2, (0, 0, width, height), None)
            assert buf[-1] == 999
