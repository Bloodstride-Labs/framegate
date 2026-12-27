# Framegate 0.1.4 measurements

[Profile](PROFILE.md) · [Matched call timings](CALLS.md) · [All workflows](CASES.md) · [Release comparison](PAIRED.md) · [v0.1.3 archive](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.3/bench)

All **95,400 timed calls** in the four runs matched the OpenCV pixel count and bounding rectangle on the same input pair. Each workload also matched the outputs saved with v0.1.3. Warmups and separate profiling calls are excluded from this total.

## Release comparison

These measurements compare the accelerated Windows cp311-abi3 builds of 0.1.3 and 0.1.4. Both selected v3 and ran on the same logical CPU. The loader checks that each adapter calls its own Blood entry point, that the two addresses differ, and that both are using the accelerated transport. The JSON records the hashes of each adapter and kernel. The [1080p still-frame study](PROFILE.md) adds balanced calls on independent allocations and five different alignment combinations.

The two full runs use the same six workflows as the [previous release](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.3/bench) plus its released Windows wheel as a paired control. The other two runs isolate the two releases. Each number in the change columns is the median of 30 per-case changes from the old wheel to the candidate in the same run. Negative changes are faster.

| Run and raw data | Timed samples per method per case | Lower median | Median change | p95 change | Flags |
|---|---:|---:|---:|---:|---:|
| [Full comparison](results.json) | 30 | 16/30 | -1.00% | +0.48% | 10 |
| [Reverse starting order](repeat.json) | 30 | 16/30 | -0.45% | -6.04% | 11 |
| [Paired confirmation](confirmation.json) | 180 | 18/30 | -0.15% | -0.50% | 2 |
| [Extended pairs](extended.json) | 1,200 | 22/30 | -0.32% | -1.31% | 0 |

The [release gate](gate.py) is unchanged. It requires an overall median improvement on all four passes and flags median increases above 15%, p95 increases above 25% or any growth in explicit scratch. The extended pass had **no flags**. The target 1080p BGR still-frame median fell 1.68% versus v0.1.3, from 1.1204 to 1.1016 ms. Its p95 fell 5.68%, from 1.8071 to 1.7044 ms. In the two balanced three-way comparisons the median improved 2.90% and 1.99% versus the same previous wheel. See [the profile and alignment study](PROFILE.md) for all samples and limitations.

The patch is narrow. In the extended check 22 medians fell, one tied and seven rose by at most 1.10%. The median reduction across 30 cases was just 0.32%. Eighteen p95 estimates fell. The largest increase was 19.26% for 720p BGR pan. No [paired interval](intervals.json) for a median or p95 increase lay wholly above zero. Only five median intervals lay wholly below zero. Intervals are exploratory per-case 95% estimates from 5,000 paired resamples of 100 blocks of 12 consecutive rounds without multiple-comparison correction. Smaller regressions, especially in the tails, remain possible.

Timing varied substantially in the 30-round runs. The release candidate beat Rust wide on median in 28 and 30 cases, while the previous wheel beat it in 28 on both passes. The first run favored wide on 1080p BGR pan and noise. The 180-pair comparison flagged the target p95 (+73.9%) and 1080p gray noise p95 (+46.3%). Both were below the review threshold in the extended run. The [paired report](PAIRED.md) retains all version deltas and the [full matrix](CASES.md) shows the variation between shorter runs. No timings were filtered.

## HoneyBee in the primary run

The table gives median milliseconds for each workflow. The p95 and throughput columns refer to 0.1.4. Every raw report includes individual nanoseconds, median and nearest-rank p95, frames/s, megapixels/s, reusable scratch bytes, shared process RSS and software versions. Frames/s is the reciprocal of median pair latency and excludes decoding and presentation.

| Size | Input | 0.1.4 | p95 | Frames/s | 0.1.3 | OpenCV | NumPy | Rust imageproc | Rust wide |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 720p | Gray | 0.182 | 2.010 | 5504 | 0.177 | 1.231 | 6.593 | 0.833 | 0.275 |
| 720p | BGR | 0.675 | 3.883 | 1482 | 0.670 | 4.004 | 17.106 | 4.795 | 0.810 |
| 1080p | Gray | 0.451 | 8.638 | 2219 | 0.483 | 2.150 | 11.572 | 2.077 | 0.537 |
| 1080p | BGR | 1.770 | 3.278 | 565 | 1.783 | 11.539 | 38.616 | 11.216 | 1.834 |
| 4K | Gray | 1.982 | 3.628 | 505 | 2.063 | 9.487 | 36.825 | 8.457 | 2.151 |
| 4K | BGR | 4.671 | 11.789 | 214 | 4.822 | 37.678 | 146.030 | 45.793 | 5.028 |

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
python -m pip install --no-deps --target work/old https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.3/framegate-0.1.3-cp311-abi3-win_amd64.whl
$settings = @("--cpu","Intel Core i5-13420H","--core","4","--previous","work/old/framegate")
python -m bench.run @settings --out work/results.json
python -m bench.run @settings --reverse --out work/repeat.json
python -m bench.run @settings --pairs-only --samples 180 --out work/confirmation.json
python -m bench.run @settings --pairs-only --reverse --samples 1200 --out work/extended.json
python -m bench.gate work --strict --table work/PAIRED.md
python -m bench.uncertainty --data work/extended.json --out work/intervals.json
python -m bench.profile --core 4 --previous work/old/framegate --out work/profile.json
python -m bench.profile --core 4 --previous work/old/framegate --baseline-only --out work/before.json
python -m bench.still --previous work/old/framegate --core 4 --out work/still.json
python -m bench.still --previous work/old/framegate --core 4 --long-offsets --out work/alignment.json
python -m bench.focus --core 4 --out work/focus.json
python -m bench.check work/repeat.json --baseline work/results.json --table work/CASES.md
```

Build with --buffers and check that framegate.binding is abi3 before timing. The reports record the kernel and buffer extension hashes separately. Use the correct CPU name and an available logical CPU. Supply only trusted, unpacked release packages to --previous. The harness imports that package and records the binary hashes. The [gate](gate.py) checks output stability, memory, matching hardware and version metadata, overall median improvement on every pass and the original thresholds on the extended run. It reports the shorter-run flags separately. Review the full distributions and intervals as well. The CI checks validate the stored data and table generation. They do not compare live timing on hosted runners.
