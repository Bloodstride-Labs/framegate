# Framegate 0.1.1 measurements

[Profile](PROFILE.md) · [All workflows](CASES.md) · [Paired release deltas](PAIRED.md) · [First run](results.json) · [Reversed order](repeat.json) · [180 pairs](confirmation.json) · [1,200 pairs](extended.json) · [v0.1.0 archive](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.0/bench)

We reran the same 30 workloads against the actual v0.1.0 Windows wheel on the same laptop. All **95,400 timed calls** across the four runs returned the same count and rectangle as OpenCV. The outputs also match the historical recordings. The additional profiling calls and warmups are excluded from this total.

The original 28 wins for Rust wide were measured without CPU affinity. With both releases now running on one fixed performance core, v0.1.0 had lower median latency than wide in 4 of 30 primary cases and 3 of 30 repeats. The new version had lower medians than wide in **14 of 30** and **16 of 30** respectively. Use the [profile](PROFILE.md) for the effect of the checked blocks, mask reductions and calling overhead.

## Did the improvement hold?

The table reports the median across 30 per-case percentage changes from v0.1.0 to v0.1.1. Every comparison uses the old binary timed in the same process and round. Negative means faster. Each case receives equal weight.

| Run | Samples per version per case | Lower median in | Median change | p95 change | Cases flagged |
|---|---:|---:|---:|---:|---:|
| Six workflows plus old release | 30 | 30/30 | −15.75% | −5.11% | 6 |
| Reversed starting order | 30 | 27/30 | −9.38% | −7.41% | 8 |
| Paired confirmation | 180 | 30/30 | −17.02% | −13.18% | 1 |
| Extended paired check | 1,200 | 30/30 | −17.22% | −10.66% | 0 |

The existing review thresholds flag a median increase over 15%, a p95 increase over 25% or any increase in scratch bytes. The 30-sample runs showed large tail swings. Comparing the two candidate runs directly flagged 21 cases, one reason to use a concurrent old-version control. The 180-pair run left one flag, 720p grayscale HoneyBee at +39.8% p95. We therefore repeated **all** cases with 1,200 pairs and reversed the starting order. That case measured −19.9% p95 in the longer run. We retained all timings, including outliers.

In the extended run, medians fell by 5.1% to 42.7%. Three higher p95 observations remained. These were 1080p grayscale HoneyBee (+7.9%), 1080p BGR HoneyBee (+1.8%) and 4K grayscale patch (+4.3%). The other 27 p95s fell. [Paired 95% bootstrap intervals](intervals.json) included zero for those three p95 changes, and all median intervals were below zero. These are exploratory per-case intervals with no adjustment for multiple comparisons. They use 5,000 resamples of 100 non-overlapping blocks of 12 consecutive pairs to preserve local ordering. They cannot rule out smaller regressions or capture variation across machines.

## HoneyBee footage in the primary run

Median milliseconds by workflow. The p95 and throughput columns refer to Framegate 0.1.1. The JSON reports p95, frames/s, megapixels/s, explicit scratch bytes and individual nanosecond samples for every workflow. Throughput is the reciprocal of median pair latency and excludes decoding and presentation.

| Size | Input | 0.1.1 | p95 | Frames/s | 0.1.0 | OpenCV | NumPy | Rust imageproc | Rust wide |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 720p | Gray | 0.189 | 1.366 | 5292 | 0.242 | 0.703 | 4.391 | 0.561 | 0.180 |
| 720p | BGR | 0.502 | 6.048 | 1994 | 0.548 | 2.468 | 10.191 | 2.572 | 0.499 |
| 1080p | Gray | 0.266 | 0.391 | 3753 | 0.293 | 1.228 | 5.854 | 1.073 | 0.311 |
| 1080p | BGR | 1.102 | 2.204 | 908 | 1.221 | 6.114 | 23.628 | 6.667 | 1.056 |
| 4K | Gray | 1.655 | 11.124 | 604 | 2.073 | 9.647 | 37.976 | 9.378 | 1.621 |
| 4K | BGR | 4.546 | 19.014 | 220 | 5.782 | 36.333 | 119.119 | 30.839 | 4.541 |

## Method and limitations

- Windows 11 build 26300, Intel Core i5-13420H, 8 cores / 12 logical processors, 16,791,048,192 bytes RAM. Python 3.12.15, NumPy 2.5.5, OpenCV 5.1.0, Blood 0.0.25, Clang 20.1.8, rustc 1.95.0. Rust release mode with x86-64-v3, thin LTO and one codegen unit. Framegate used v3, optimization level 3. SIMD and scalar use the same public Python call.
- Single process and one comparison at a time. CV threads set to 1. We pinned the benchmark process to logical CPU 4 on a performance core. No clock control or exclusive access. Historical absolute times from the unpinned run are not directly comparable. These are measurements on one active laptop. Python overhead, cache state, scheduling and thermals matter. No GPU, multithreaded OpenCV, mobile or browser speed inference. Inputs are reused and may be cache-resident.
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
python -m pip install --no-deps --target work/old https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.0/framegate-0.1.0-py3-none-win_amd64.whl
$settings = @("--cpu","Intel Core i5-13420H","--core","4","--previous","work/old/framegate")
python -m bench.run @settings --out work/results.json
python -m bench.run @settings --reverse --out work/repeat.json
python -m bench.run @settings --pairs-only --samples 180 --out work/confirmation.json
python -m bench.run @settings --pairs-only --reverse --samples 1200 --out work/extended.json
python -m bench.gate work --strict --table work/PAIRED.md
python -m bench.uncertainty --data work/extended.json --out work/intervals.json
python -m bench.check work/repeat.json --baseline work/results.json --table work/CASES.md
```

Use the correct CPU name and an available logical CPU. Supply only trusted, unpacked release packages to --previous. The harness imports that package and records the binary hashes. The [gate](gate.py) checks output stability, memory, matching hardware and version metadata, overall median improvement on every pass and the original thresholds on the extended run. It reports the shorter-run flags separately. Review the full distributions and intervals as well. The CI checks validate the stored data and table generation. They do not compare live timing on hosted runners.
