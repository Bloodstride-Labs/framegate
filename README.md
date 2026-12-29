<img src="site/logo.svg" width="76" alt="Framegate">

# Framegate

[![Star framegate on GitHub](https://img.shields.io/github/stars/Bloodstride-Labs/framegate?style=flat&label=Star%20on%20GitHub&color=ef4b37)](https://github.com/Bloodstride-Labs/framegate)

[![CI](https://github.com/Bloodstride-Labs/framegate/actions/workflows/check.yml/badge.svg)](https://github.com/Bloodstride-Labs/framegate/actions/workflows/check.yml) · [Live demo](https://framegate.vercel.app/#demo) · [Release downloads](https://github.com/Bloodstride-Labs/framegate/releases/latest) · [API reference](API.md) · [Benchmarks](bench/README.md)

**Count changed pixels and get their tight bounding rectangle in one pass.** Framegate compares grayscale, RGB or BGR uint8 frames. The same [Blood kernel](native/lib.blood) powers native calls, NumPy and WebAssembly.

Use the count to decide whether to process a frame. Use the rectangle or optional tile grid to locate the changes. Framegate compares pixel values. It does not distinguish object motion from exposure changes or camera movement.

**Try it offline** · [Find motion inside a doorway](examples/first-run.mjs) · [Find an open starter task](https://github.com/Bloodstride-Labs/framegate/issues?q=is%3Aissue+is%3Aopen+no%3Aassignee+-linked%3Apr+label%3A%22good+first+issue%22)

Ignore changes outside the region of interest. Both grayscale frames are synthetic. From this checkout with Node.js 22+, run `node examples/first-run.mjs`. Expect `1 changed pixel at (2, 1)`.

**[Open the workbench · Compare two images](https://framegate.vercel.app/workbench/)**

Inspect the bounding box of a changed region and download a marked image or the exact pixel counts. Load two PNG, JPEG or WebP images of equal dimensions. The threshold is strict. Alpha is ignored. Limit 16 MiB and four megapixels per input.

For a local preview, run `python -m http.server 8000 --bind 127.0.0.1 --directory site` from this checkout and open [the local workbench](http://127.0.0.1:8000/workbench/). Run `node tests/workbench.mjs` to exercise the sample and error cases.

## Index motion events in raw video frames

Compare consecutive grayscale, RGB or RGBA frames. Emit frames that exceed a changed-pixel minimum with their bounding rectangles and group consecutive hits into events.

~~~sh
node tools/motion.mjs examples/input.raw 3 2 1 59 2
~~~

Run from the repository root with Node.js 22 or newer. The result goes to standard output. Redirect it to a new file to use it in another tool. The command accepts regular files up to 64 MiB. Arguments are width, height, channels, threshold and minimum changed pixels. Supply tightly packed raw frames in a single file. Convert compressed video to raw frames first. Events use zero-based frame numbers and exclusive ends. A pixel changes only above the threshold. Limit 250,000 frames.

Import the named function `run` from `./tools/motion.mjs` for programmatic use. See [the workflow tests](tests/workflow.mjs) for input and output examples.

## Install

For standard 64-bit CPython 3.11+ with NumPy 2.x, choose the **cp311-abi3** wheel. It adds a small optional buffer adapter for packed full-frame calls. The **py3-none** compatibility wheel retains the ctypes binding for Python 3.10+ on the same platforms. Choose one wheel per environment. When switching between wheel variants of the same version, use pip's `--force-reinstall --no-deps` with NumPy already installed. Linux was tested on Ubuntu 24.04 x86-64 with no manylinux claim.

```sh
# Windows x64, standard CPython 3.11+
python -m pip install https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.5/framegate-0.1.5-cp311-abi3-win_amd64.whl

# Linux x86-64, standard CPython 3.11+
python -m pip install https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.5/framegate-0.1.5-cp311-abi3-linux_x86_64.whl

# Browser or Node.js
npm install https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.5/bloodstride-labs-framegate-0.1.5.tgz
```

For Python 3.10 or a ctypes-only installation, download the [Windows](https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.5/framegate-0.1.5-py3-none-win_amd64.whl) or [Linux](https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.5/framegate-0.1.5-py3-none-linux_x86_64.whl) compatibility wheel. The same platform's two wheels ship identical Blood libraries. Check the active binding with `python -c "import framegate as fg; print(fg.binding, fg.backend)"`. See [v0.1.5](https://github.com/Bloodstride-Labs/framegate/releases/tag/v0.1.5) for hashes and all packages.

The [JavaScript package](site/README.md) uses WebAssembly SIMD and BigInt. The C SDK ZIPs include a generated header, libraries and [sample program](examples/pair.c). Run the example from the unpacked SDK directory with Clang on PATH.

```sh
# Windows with MSVC and Windows SDK
clang pair.c _baseline.lib -o pair.exe
# Linux
clang pair.c ./_baseline.so -o pair
```

## Compare frames

```python
import numpy as np
import framegate as fg

a = np.zeros((720, 1280, 3), np.uint8)
b = a.copy()
b[100:120, 200:205, 2] = 25
result = fg.compare(a, b, threshold=12, tile=(64, 64))
print(result.count, result.rect)    # 100 (200, 100, 5, 20)
print(result.tiles.shape)           # (12, 20, 5)

# A reusable global record plus four 64 × 64 tile records.
buf = np.empty(25, dtype=np.uint64)
r = fg.compare(a, b, 12, roi=(160, 64, 128, 128), tile=(64, 64), out=buf)
print(r.tiles[0, 0].tolist())       # [100, 200, 100, 5, 20]

stream = fg.Stream(12)
assert stream.push(a) is None
print(stream.push(b).rect)          # (200, 100, 5, 20)
```

- A pixel counts **once** when any corresponding non-alpha channel differs by **more than** the threshold. Keep the same channel order in both frames. Four-channel input ignores alpha.
- Rectangles are full-frame (x, y, width, height). Zero changes produce four zeros. Tile records hold count followed by the rectangle. Preserve reusable tile results with `.copy()` before the next write.
- Row padding is allowed. Both frames must have packed pixels, the same shape and positive row strides for nonempty inputs. See [layout and validation](API.md).
- `fg.backend` reports the selected native build. NumPy can select x86-64-v3 when the CPU and OS support it. A generic baseline ships in every wheel. Request `scalar=True` for the scalar algorithm.
- [Read a video stream](examples/stream.py) or [try the browser example](https://framegate.vercel.app/#demo). The browser can use its own sample, a local file or an opt-in camera.

## Motion clip generation benchmark

795 grayscale frames · 192 × 144 · 11 matching clips. On this workload, Framegate delivered **2.93× the throughput of OpenCV Python** and 2.42× that of the previous build. It finished ahead of the reference in 90 of 90 rotating-order rounds.

| Implementation | Median per pass |
| --- | ---: |
| Framegate | 12.326 ms |
| OpenCV Python | 36.101 ms |
| Previous Framegate | 29.810 ms |

Both paths produced the same clip boundaries, hit counts and peaks. Framegate used Node.js and WebAssembly. OpenCV used Python with one thread. The timing excludes video decoding and resizing. Results are specific to these inputs on a Windows x64 laptop with an Intel Core i5-13420H. [Reproduce the benchmark and inspect all samples](https://github.com/Bloodstride-Labs/.github/tree/main/benchmarks/field/optimized).

## Measurements

[Seven-workflow comparison](bench/ALL-FOCUSED.md) · [Raw samples](bench/all-focused.json) · [Interactive chart](https://framegate.vercel.app/#benchmarks)

The table gives median milliseconds per frame pair from one seven-workflow run, with 1,200 samples per workflow per scene. Hardware and setup match the release benchmark. All counts and bounding boxes matched. The release-only comparison below was timed separately.

| 1080p BGR | 0.1.5 | 0.1.4 | Rust wide | Rust imageproc | OpenCV | NumPy | Scalar |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Still | 0.8675 | 0.8672 | 0.9252 | 5.4260 | 5.7770 | 20.9528 | 5.7041 |
| Camera pan | 0.8908 | 0.9495 | 1.2094 | 5.5013 | 5.5167 | 21.3760 | 9.2765 |
| Noise | 0.9455 | 0.9696 | 1.1992 | 5.4805 | 5.7773 | 21.5307 | 22.7070 |

On still frames, 0.1.4 narrowly led the median and Rust wide had the lowest p95. The results above describe these specific inputs.

On a Windows laptop with an Intel Core i5-13420H, v0.1.5 reduced the median for 1080p BGR camera pan from 0.8857 to 0.8111 ms (8.42%) and noise from 0.9075 to 0.8570 ms (5.56%) against v0.1.4. Those numbers come from 1,200 paired measurements per case with reusable buffers and exact matching outputs. Across all 30 cases the median of the latency changes was -0.42%. The short reverse run favored v0.1.4 on noise. These measurements cover one CPU and specific inputs.

[Read the method and limitations](bench/README.md), [compare all 30 workloads](bench/CASES.md) or [inspect raw nanoseconds](bench/results.json). The test footage belongs to the Ultra Video Group and is excluded from the project.

## Build

Use [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25), Clang 16 or later, wasm-ld, Node.js 22+ and Python 3.12. Windows also needs MSVC Build Tools, Windows SDK and lld-link. Put the tools on PATH. The pinned compiler itself needs a supported build host. On x86-64 use a v3-capable build machine even when targeting the generic library.

```sh
python -m pip install -r requirements-dev.txt
python tools/build.py --wasm --buffers
python -m pytest -q
node tests/wasm.mjs
python tools/package.py --buffers
npm pack ./site --pack-destination dist --ignore-scripts
```

The `--buffers` option builds the CPython extension using the interpreter's development headers. On Windows it needs python3.lib as well. Omit this option from both commands for ctypes only. Omit `--wasm` to skip the browser build. Blood consumers can use the [native package](native/package.blood) directly. For local site testing run `python tools/site.py` followed by `python -m http.server 8764 --bind 127.0.0.1 --directory work/framegate`. Open [the local site](http://127.0.0.1:8764).

## Project

[Contribute](CONTRIBUTING.md) · [Upgrade and maintain](MAINTAINING.md) · [Release history](CHANGELOG.md) · [Security reports](SECURITY.md) · [MIT license](LICENSE)

The website bundles Space Grotesk and IBM Plex Mono with their [font licenses](site/fonts).

## More from Bloodstride Labs

[Explore all Bloodstride libraries](https://bloodstride-labs.vercel.app/#projects)

## Stream packed motion events

Import createFramegate and motionEvents from the current site/framegate.mjs. Pass the initialized session factory, an async iterable of byte chunks, width, height and options. For example:

~~~js
for await (const event of motionEvents(open, stream, 320, 240, {
  channels: 1, threshold: 20, minimum: 100, startHits: 2, endQuiet: 3
})) console.log(event)
~~~

Require consecutive hits to start. Once active, tolerate shorter quiet runs. The end is exclusive after the last hit. Each event reports the hit count, maximum changed pixels and first peak frame. EOF emits a qualified open run. A partial final frame throws, so treat earlier streamed events as provisional until completion. Memory is one frame plus the reusable comparison session and the caller’s current chunk. Use packed frames up to 64 MiB.

## Monitor independent zones

Import watchZones alongside createFramegate. With an initialized open function use `const monitor = watchZones(open,640,480,[{id:'door',roi:[0,0,160,240],threshold:18,minimum:30}])`. Push tightly packed grayscale bytes and increasing integer timestamps with `monitor.push(frame,time)`. The first frame initializes the baseline. Later results carry absolute-frame bounds, counts and an active flag for each region. Call monitor.close() in a finally block. Frame buffers can be reused immediately. Set channels to 3 or 4 for color. Two full frame copies per zone count against the default 128 MiB frame budget, with additional runtime overhead. Overlapping zones count independently.

## Detect events independently by zone

Import zoneEvents and feed `zoneEvents(open, frames, width, height, zones, {startHits:2,endQuiet:3,maxGap:500})` an iterable of objects with time and frame. Timestamps must increase. Use the same unit for maxGap. Active streaks start on the first qualifying comparison, end after the configured quiet count and report lastHit, peak pixel count, peak time and the peak bounding box. Gaps longer than maxGap flush confirmed events and reset the baseline. Each result reports quiet, gap or end. Pending streaks shorter than startHits are discarded. Breaking iteration closes the sessions.

## Summarize zone activity in fixed time windows

Use `zoneWindows(open,frames,width,height,zones,{interval:60000,maxGap:500})` for timestamped frames in milliseconds. Results include half-open bounds, frame and comparison counts, baseline resets, active comparisons, summed changed pixels and the earliest peak per zone. Comparisons count toward the newer frame’s window, even across a boundary. Only occupied windows are emitted. A gap exceeding maxGap resets the baseline. Empty time is never filled with synthetic motion.

## Separate distant motion regions

Pass a tiled comparison result to `regions(result,{minimum:3,connectivity:8})`. The function groups adjacent tiles that each have at least three changed pixels. The default four-neighbor rule excludes diagonals. Each group reports a pixel count, number of active tiles and bounding rectangle in original frame coordinates. It uses the rectangles computed by Blood and never expands the input into a mask. These groups describe connected tiles, so small objects in one tile can merge. Limit one million tiles.

## Choose region thresholds from a quiet recording

Use `await calibrateZones(open,frames,width,height,zones,{quantile:0.99,margin:1,limit:3000})` before starting a monitor. The input format matches zoneEvents. Blood counts the pixels changed at each zone’s intensity threshold. The nearest-rank quantile plus a positive margin becomes the suggested minimum changed-pixel count. A saturated zone returns minimum null and must be reviewed before reuse. Use a quiet representative sample and validate separately on actual motion. The fit retains one uint32 count per zone per comparison, with at most 50,000 comparisons. Cancellation closes every session.

## Build a motion highlight reel

Import motionClips alongside createFramegate. Supply the initialized factory, an iterable of raw packed byte chunks and the frame dimensions. The example keeps ten frames on either side of confirmed motion and joins clips separated by at most three frames.

~~~js
for await (const clip of motionClips(open, chunks, width, height,
  {channels: 1, threshold: 20, minimum: 50, preRoll: 10, postRoll: 10, mergeGap: 3})) {
  console.log(clip.start, clip.end, clip.peakFrame)
}
~~~

The start is inclusive and the end exclusive. Padding is clipped to the recording. The generator returns disjoint ranges with event counts, motion hits and the earliest peak frame. It holds one pending summary and reuses the Blood comparison session. Pass an AbortSignal as signal to stop between chunks. Treat results as provisional until the stream finishes because a truncated final frame is an error. This API produces an edit list and does not encode video.

## Count-only grayscale streaming

For full-frame, packed grayscale input, motionEvents and motionClips use the Blood SIMD count kernel. They skip the bounding rectangle and reuse the previous frame. Complete frames go directly to the module. Only a frame spanning chunks needs an assembly buffer. RGB, padded rows, cropped regions, tiles and scalar sessions retain the general path.

If the session exposes pushCount, it returns null on the first frame and the changed pixel count thereafter. It shares history with push and reset. The native fg_count_gray function takes two equally sized byte slices and a threshold from 0 through 255. It returns the number of absolute differences strictly above that threshold, or −1 for invalid inputs. An empty comparison returns zero.
