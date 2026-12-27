# Framegate 0.1.2 measurements

[Profile](PROFILE.md) · [Matched call timings](CALLS.md) · [All workflows](CASES.md) · [Release comparison](PAIRED.md) · [v0.1.1 archive](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.1/bench)

All **95,400 timed calls** in the four runs matched the OpenCV pixel count and bounding rectangle on the same input pair. Each workload also matched the outputs saved with v0.1.1. Warmups and separate profiling calls are excluded from this total.

## Release comparison

The two full runs use the same six workflows as the [previous release](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.1/bench) plus its released Windows wheel as a paired control. The other two runs isolate the two releases. Each number in the change columns is the median of 30 per-case changes from the old wheel to the candidate in the same run. Negative changes are faster.

| Run and raw data | Timed samples per method per case | Lower median | Median change | p95 change | Flags |
|---|---:|---:|---:|---:|---:|
| [Full comparison](results.json) | 30 | 29/30 | -9.85% | -4.31% | 6 |
| [Reverse starting order](repeat.json) | 30 | 27/30 | -9.51% | -10.58% | 3 |
| [Paired confirmation](confirmation.json) | 180 | 29/30 | -8.12% | -9.57% | 0 |
| [Extended pairs](extended.json) | 1,200 | 30/30 | -7.70% | -8.54% | 0 |

The existing review thresholds flag a median increase over 15%, a p95 increase over 25%, or increased scratch requirements. We kept these unchanged. Two full runs tested all methods, followed by 180 and 1,200 matched pairs per workload to check the shorter-run fluctuations. In the full runs Framegate 0.1.2 recorded lower medians than Rust wide in **22 and 25** cases, compared with **15 and 17** for the 0.1.1 control. The original 0.1.1 measurements favored Framegate in 14 and 16 cases. Near ties can change with the run.

No case exceeded a review threshold in either longer comparison. The most important slowdown to investigate was 4K BGR noise. The candidate median was 25.3% higher in the second full run and 5.1% higher at 180 pairs. At 1,200 pairs it was 2.9% lower, with a 6.0% higher p95. All raw measurements are retained. Comparing the two 30-sample candidate runs directly also flagged 4K BGR pan, noise and footage. [Detailed deltas](PAIRED.md) separate same-run release differences from [run-to-run variation](CASES.md).

In the extended comparison, all 30 medians fell. The median reduction across workloads was 7.70%. The median of the p95 reductions was 8.54%. Two p95 values rose, both at 4K BGR. Still frames were up 2.3% and noise was up 6.0%. Their [paired 95% bootstrap intervals](intervals.json) were −7.5% to +15.7% and −4.1% to +16.1%, respectively. Both include zero. All median intervals were below zero. These are exploratory per-case intervals with 5,000 resamples of 100 non-overlapping 12-pair blocks and no adjustment for multiple comparisons. The data cannot rule out smaller regressions, especially in tail latency or on other hardware.

## HoneyBee in the primary run

The table gives median milliseconds for each workflow. The p95 and throughput columns refer to 0.1.2. Every raw report includes individual nanoseconds, median and nearest-rank p95, frames/s, megapixels/s, reusable scratch bytes, shared process RSS and software versions. Frames/s is the reciprocal of median pair latency and excludes decoding and presentation.

| Size | Input | 0.1.2 | p95 | Frames/s | 0.1.1 | OpenCV | NumPy | Rust imageproc | Rust wide |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 720p | Gray | 0.117 | 0.303 | 8580 | 0.146 | 0.606 | 2.693 | 0.474 | 0.113 |
| 720p | BGR | 0.355 | 0.608 | 2819 | 0.421 | 2.192 | 8.913 | 2.479 | 0.382 |
| 1080p | Gray | 0.256 | 0.445 | 3909 | 0.292 | 1.241 | 6.036 | 1.110 | 0.290 |
| 1080p | BGR | 1.021 | 1.189 | 980 | 1.056 | 5.868 | 20.205 | 5.640 | 1.044 |
| 4K | Gray | 1.096 | 4.748 | 913 | 1.169 | 5.307 | 24.157 | 4.948 | 1.242 |
| 4K | BGR | 3.617 | 4.107 | 276 | 3.688 | 25.240 | 82.013 | 23.038 | 3.708 |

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
python -m pip install --no-deps --target work/old https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.1/framegate-0.1.1-py3-none-win_amd64.whl
$settings = @("--cpu","Intel Core i5-13420H","--core","4","--previous","work/old/framegate")
python -m bench.run @settings --out work/results.json
python -m bench.run @settings --reverse --out work/repeat.json
python -m bench.run @settings --pairs-only --samples 180 --out work/confirmation.json
python -m bench.run @settings --pairs-only --reverse --samples 1200 --out work/extended.json
python -m bench.gate work --strict --table work/PAIRED.md
python -m bench.uncertainty --data work/extended.json --out work/intervals.json
python -m bench.profile --core 4 --previous work/old/framegate --out work/profile.json
python -m bench.check work/repeat.json --baseline work/results.json --table work/CASES.md
```

Use the correct CPU name and an available logical CPU. Supply only trusted, unpacked release packages to --previous. The harness imports that package and records the binary hashes. The [gate](gate.py) checks output stability, memory, matching hardware and version metadata, overall median improvement on every pass and the original thresholds on the extended run. It reports the shorter-run flags separately. Review the full distributions and intervals as well. The CI checks validate the stored data and table generation. They do not compare live timing on hosted runners.
