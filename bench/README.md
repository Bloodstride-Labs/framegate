# Framegate 0.1.3 measurements

[Profile](PROFILE.md) · [Matched call timings](CALLS.md) · [All workflows](CASES.md) · [Release comparison](PAIRED.md) · [v0.1.2 archive](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.2/bench)

All **95,400 timed calls** in the four runs matched the OpenCV pixel count and bounding rectangle on the same input pair. Each workload also matched the outputs saved with v0.1.2. Warmups and separate profiling calls are excluded from this total.

## Release comparison

These timings use the CPython 3.12 **cp311-abi3** wheel components on Windows x64. The comparison is against the published 0.1.2 ctypes wheel. Both call the same Blood source. The optional extension transports buffers, shapes and results. The original ctypes route remains available for compatibility and other layouts. The timing claims here do not extend to the py3-none compatibility wheel, the C SDK, WebAssembly, padded frames or tiles.

The two full runs use the same six workflows as the [previous release](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.2/bench) plus its released Windows wheel as a paired control. The other two runs isolate the two releases. Each number in the change columns is the median of 30 per-case changes from the old wheel to the candidate in the same run. Negative changes are faster.

| Run and raw data | Timed samples per method per case | Lower median | Median change | p95 change | Flags |
|---|---:|---:|---:|---:|---:|
| [Full comparison](results.json) | 30 | 25/30 | -12.76% | -14.04% | 4 |
| [Reverse starting order](repeat.json) | 30 | 30/30 | -8.42% | -6.42% | 6 |
| [Paired confirmation](confirmation.json) | 180 | 27/30 | -6.73% | -8.15% | 1 |
| [Extended pairs](extended.json) | 1,200 | 28/30 | -6.25% | -8.71% | 0 |

The existing thresholds flag a median increase over 15%, a p95 increase over 25% or greater explicit scratch requirements. The 180-pair run flagged 720p BGR patch motion for a 31.3% p95 increase. In the 1,200-pair run its p95 fell 19.3%. That run had no flags. We retained all samples, including short-run outliers. Comparing the two short runs of the candidate directly [flagged six cases](CASES.md), illustrating why the old and new releases were measured together.

In the extended comparison, median latency improved on 28 of 30 workloads. The p95 fell in 27, stayed flat on still 720p BGR and rose on 4K grayscale HoneyBee (+3.7%) and still 4K BGR (+8.0%). Two median estimates rose, both in 4K BGR. Still frames increased 1.5% and pan increased 0.3%. Their [paired 95% intervals](intervals.json) were −4.0% to +8.2% and −3.1% to +4.0%. All five 4K BGR median intervals included zero. The other 25 median intervals were below zero. No p95 interval was wholly above zero. These exploratory intervals use 5,000 paired resamples of 100 blocks of 12 successive rounds with no multiple-comparison correction. They cannot rule out smaller regressions.

In the two shorter full comparisons the accelerated public API recorded lower medians than Rust wide in **27 and 28 of 30** cases. The v0.1.2 control had 21 lower medians in both. Only 1080p BGR still frames favored wide in both new runs. See the separate [1,200-round focused comparison](PROFILE.md) for the three targeted grayscale workloads. Those additional 10,800 timed calls are excluded from the four-run total above.

## HoneyBee in the primary run

The table gives median milliseconds for each workflow. The p95 and throughput columns refer to 0.1.3. Every raw report includes individual nanoseconds, median and nearest-rank p95, frames/s, megapixels/s, reusable scratch bytes, shared process RSS and software versions. Frames/s is the reciprocal of median pair latency and excludes decoding and presentation.

| Size | Input | 0.1.3 | p95 | Frames/s | 0.1.2 | OpenCV | NumPy | Rust imageproc | Rust wide |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 720p | Gray | 0.121 | 0.483 | 8282 | 0.187 | 0.759 | 4.176 | 0.604 | 0.207 |
| 720p | BGR | 0.484 | 1.327 | 2067 | 0.504 | 3.420 | 12.996 | 3.394 | 0.518 |
| 1080p | Gray | 0.496 | 0.806 | 2015 | 0.497 | 1.860 | 10.198 | 1.729 | 0.495 |
| 1080p | BGR | 1.172 | 1.755 | 854 | 1.218 | 8.227 | 25.312 | 6.956 | 1.212 |
| 4K | Gray | 2.765 | 19.167 | 362 | 2.585 | 12.393 | 54.398 | 11.693 | 2.883 |
| 4K | BGR | 3.643 | 9.224 | 274 | 4.269 | 36.332 | 116.079 | 29.142 | 6.751 |

## Method and limitations

- Windows 11 build 26300, Intel Core i5-13420H, 8 cores / 12 logical processors, 16,791,048,192 bytes RAM. Python 3.12.15, NumPy 2.5.5, OpenCV 5.1.0, Blood 0.0.25, Clang 20.1.8, rustc 1.95.0. Rust release mode with x86-64-v3, thin LTO and one codegen unit. Framegate used v3, optimization level 3. SIMD and scalar use the same public Python call.
- Single process and one comparison at a time. CV threads set to 1. We pinned the benchmark process to logical CPU 4 on a performance core. No clock control or exclusive access. Use within-run comparisons. Even with fixed affinity, absolute timings can change with system load. These are measurements on one active laptop. Python overhead, cache state, scheduling and thermals matter. No GPU, multithreaded OpenCV, mobile or browser speed inference. Inputs are reused and may be cache-resident.
- Frames are packed uint8, 1280×720, 1920×1080 or 3840×2160. All use full-frame ROI, threshold 12, tiles off. The BGR decision is max channel difference > 12. Each sample includes the Python call through return of the count and rectangle, including FFI when applicable. Fixture preparation, scratch creation and correctness checks are outside timing. After three warmups, the original six methods are shuffled each round with a fixed seed. The previous public API is inserted immediately before or after Framegate, alternating each round to balance cache order. The repeat reverses the starting order. Confirmation runs time only the two versions with the same OpenCV checks outside timing. The p95 is the nearest-rank sample.
- Still is a copy of frame 0. Patch inverts a rectangular region. Pan translates the image 17 pixels right and 5 down with wraparound to simulate camera movement. Noise adds clipped seeded uniform noise from −16 to 16. HoneyBee cycles through decoded frame pairs 0/1, 12/13 and 23/24. OpenCV area resize and BGR-to-gray conversion precede timing. Only one real clip and three adjacent frame pairs were sampled.
- OpenCV calls absdiff, optional extractChannel and max, binary threshold, countNonZero and boundingRect. NumPy widens to int16 before subtraction, takes absolute values, reduces channels, counts and locates each axis with any and argmax. Rust uses released [image 0.25.10](https://crates.io/crates/image/0.25.10) storage and [imageproc 0.27.0](https://docs.rs/imageproc/0.27.0/imageproc/contrast/fn.threshold_mut.html) in-place thresholding with custom difference and bounds code. A second custom fused comparator uses [wide 1.8.0](https://crates.io/crates/wide/1.8.0) SIMD masks. These measure specific workflows using the crates. Neither custom Rust adapter is part of Framegate. The Rust harness assumes tightly packed frames with widths divisible by 32.
- Explicit reusable image scratch at 4K gray / BGR in MiB is 0 / 0 for Framegate and wide, 15.82 / 39.55 for OpenCV, 23.74 / 71.20 for NumPy and 7.91 / 7.91 for imageproc. This excludes input, output, small layout metadata, internal temporaries and runtime allocations. Each case also reports observed process RSS after timing with all methods loaded. RSS is shared and is neither a peak nor a per-library allocation. The stream wrapper separately retains one packed frame. A tile result uses 40 bytes per tile plus 40 bytes globally.

## Footage and reproduction

[Ultra Video Group, Tampere University, HoneyBee](https://ultravideo.fi/dataset.html), 3840×2160, 120 fps, 8-bit HEVC, [CC BY-NC](https://creativecommons.org/licenses/by-nc/3.0/). Credit A. Mercat, M. Viitanen and J. Vanne, “UVG dataset: 50/120fps 4K sequences for video codec analysis and development,” ACM MMSys, 2020. The footage is for noncommercial research and is excluded from the release and demo. The harness verifies its SHA-256 before use. The code license does not cover the footage.

From the root after [building](../README.md#build), use Python 3.12, Rust 1.95 and a v3-capable x86-64 CPU. PowerShell example.

```powershell
python -m pip install -r bench/requirements.txt
New-Item -ItemType Directory -Force work
curl.exe -fL https://ultravideo.fi/video/HoneyBee_3840x2160_120fps_420_8bit_HEVC_RAW.hevc -o work/bee.hevc
$env:RUSTFLAGS="-C target-cpu=x86-64-v3"
cargo build --release --locked --manifest-path bench/rust/Cargo.toml
python -m pip install --no-deps --target work/old https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.2/framegate-0.1.2-py3-none-win_amd64.whl
$settings = @("--cpu","Intel Core i5-13420H","--core","4","--previous","work/old/framegate")
python -m bench.run @settings --out work/results.json
python -m bench.run @settings --reverse --out work/repeat.json
python -m bench.run @settings --pairs-only --samples 180 --out work/confirmation.json
python -m bench.run @settings --pairs-only --reverse --samples 1200 --out work/extended.json
python -m bench.gate work --strict --table work/PAIRED.md
python -m bench.uncertainty --data work/extended.json --out work/intervals.json
python -m bench.profile --core 4 --previous work/old/framegate --out work/profile.json
python -m bench.focus --core 4 --out work/focus.json
python -m bench.check work/repeat.json --baseline work/results.json --table work/CASES.md
```

Build with --buffers and check that framegate.binding is abi3 before timing. The reports record the kernel and buffer extension hashes separately. Use the correct CPU name and an available logical CPU. Supply only trusted, unpacked release packages to --previous. The harness imports that package and records the binary hashes. The [gate](gate.py) checks output stability, memory, matching hardware and version metadata, overall median improvement on every pass and the original thresholds on the extended run. It reports the shorter-run flags separately. Review the full distributions and intervals as well. The CI checks validate the stored data and table generation. They do not compare live timing on hosted runners.
