# Framegate 0.1 API

For each pixel inside the ROI, count a change when the largest unsigned absolute difference of corresponding color channels is **strictly greater** than the threshold. Count a pixel at most once. Grayscale uses one byte. RGB and BGR use the first three bytes in the same order on both inputs. RGBA and BGRA skip alpha. No conversion, luma weighting or temporal filtering occurs. Threshold 0 detects any difference and 255 detects none.

Rectangles are (x, y, width, height), in full-frame pixel coordinates from the top left. The right and bottom edges are exclusive. Zero changes give count 0 and (0, 0, 0, 0). Empty frames and zero-area ROIs are valid. A positive tile size starts a grid at the ROI origin. Partial right and bottom tiles are clipped. Tile records use the same global coordinates and empty convention. Every pixel belongs to exactly one tile.

## NumPy

`compare(a, b, threshold=0, *, roi=None, tile=None, out=None, scalar=False)` accepts two equally shaped uint8 arrays, H×W or H×W×3/4. Pixels must be packed horizontally. Positive row strides may differ and include padding. Copy flipped, broadcast or channel-sliced views to contiguous storage. An ROI must fit fully within the given array. A cropped array establishes its own origin. Thresholds, sizes, strides and coordinates are integers. Layout fields are limited to 2³¹−1.

The `binding` attribute reports the available Python transport, either `abi3` or `ctypes`. It is independent of the `backend` CPU selection. The optional [CPython extension](bindings/buffer.c) requests buffer views for exact NumPy arrays on full-frame calls with packed rows, width and height above one, plain integer thresholds and a boolean scalar flag. It validates the views and output ownership, holds the buffers through the call, releases the GIL around the same Blood entry point, then constructs the output tuple. Read-only input is supported. No pixel computation happens in the adapter.

The ctypes path handles other inputs and options, including explicit ROIs, tiles, padded rows, integer-like thresholds and empty frames. It also handles calls when the extension is missing or when its Blood entry point differs from the selected library. Set FRAMEGATE_CTYPES=1 before importing to force the fallback. Both paths leave the public layout and output requirements in force.

The return value has `count`, `rect` and `tiles`. Pass `tile=(tw, th)` for a uint64 view of shape (ceil(rh/th), ceil(rw/tw), 5). Otherwise tiles is None. For reuse pass a flat writable aligned C-contiguous uint64 array with at least 5 × (1 + number of tiles) elements, or 5 with tiles off. Tiles alias that storage and survive only until its next write. Count and rect are independent values. Keep input and output storage valid, disjoint and unmodified during a call. Inputs may overlap each other. Invalid types and layouts raise TypeError or ValueError.

`Stream(threshold=0, *, roi=None, tile=None, scalar=False)` returns None on the first `push(frame)`, then compares adjacent frames and copies the new frame into owned storage. Options are validated at comparison. Copy tile results before the next push to preserve them. Call `reset()` before changing shape. Serialize calls on one stream. Independent streams can run concurrently.

## Blood and C

Use `framegate.compare(a, b, cfg, mut out)` from the native package or the generated `fg_compare` in framegate.h. The four slice lengths are element counts. cfg must contain exactly 13 unsigned 64-bit words in this order.

| Index | Meaning |
|---|---|
| 0–2 | Full width, height, channel count (1, 3 or 4) |
| 3–4 | A and B row strides in bytes |
| 5–8 | ROI x, y, width and height |
| 9 | Threshold, 0 through 255 |
| 10–11 | Tile width and height, both positive or both zero |
| 12 | 0 for automatic SIMD, 1 for scalar |

Supply at least (height−1) × stride + width × channels bytes for each nonempty input. out begins with five uint64 values (count, x, y, width, height), followed by five per tile, row-major. Extra capacity is untouched. Obey the header's pointer and aliasing contract. Blood returns false on invalid arguments. C returns 1 for success, −1 for invalid arguments and 0 on a trap. Discard outputs on failure. A length check cannot validate a foreign pointer.

Link the baseline library by default. Use the v3 library only on x86-64-v3 with OS AVX support. NumPy selects v3 when it reports X86_V3, falling back to baseline when unavailable. Set FRAMEGATE_BASELINE=1 before import to exercise the generic build. The Blood kernel uses saturated differences, lane masks and bit counts. It probes std.cpu.has_avx512_v4 for a 64-lane grayscale variant, otherwise combines 32-lane masks. Compiler lowering determines actual instruction width. Full blocks are checked slices of a row segment. Each main iteration covers 128 grayscale pixels or 64 RGB pixels. RGB screens each full 64-pixel block with the lane-wise maximum of six absolute-difference vectors. A block with no value above the threshold needs no masks. On a hit the kernel counts four groups of 16 pixels from six masks and converts occupied byte endpoints to pixel coordinates once per span. A smaller vector loop or block handles groups of 32 remaining pixels before the scalar tail. Four-channel input still processes eight pixels per vector and ignores alpha.

For tightly packed RGB or BGR frames without cropping or tiles, with widths divisible by 64 and thresholds up to 127, the kernel can switch to counting only. This requires actual changes at both horizontal edges, at least a row's worth of changed pixels in the frame so far and two or more unvisited rows. It counts rows from the bottom until the last change fixes the vertical limit. The remaining interior can no longer expand the rectangle, so the kernel traverses it with two forward cursors on the same thread. Each handles a separate half of the complete 64-pixel blocks. An odd final block is counted separately. Every pixel is visited once. All other layouts and thresholds retain the general scan. Tiling reduces each span once and merges tile bounds without rescanning pixels.

## WebAssembly

See [the JS package](site/README.md). The browser module is built from native/lib.blood. It needs SIMD128 and BigInt. The host only copies byte buffers, passes options and reads results.
