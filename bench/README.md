# Framegate 0.1.5 measurements

[Profile](PROFILE.md) · [Matched call timings](CALLS.md) · [All workflows](CASES.md) · [Release comparison](PAIRED.md) · [v0.1.4 archive](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.4/bench)

All **95,400 timed calls** in the four runs matched the OpenCV pixel count and bounding rectangle on the same input pair. Each workload also matched the outputs saved with v0.1.4. Warmups and separate profiling calls are excluded from this total.

## External comparisons

[Seven workflows on the six focused scenes](ALL-FOCUSED.md) adds a separate 1,200-sample run covering OpenCV, NumPy, Rust imageproc, Rust wide, the current and previous Framegate releases and the scalar path. Its 50,400 timed calls are additional to the four original runs. The site keeps the original experiments selectable and shows a separate full comparison wherever those experiments timed fewer methods.

## Release comparison

These measurements compare the accelerated Windows cp311-abi3 builds of 0.1.4 and 0.1.5. Both selected v3 and ran on the same logical CPU. The loader checks that each adapter calls its own Blood entry point, that the two addresses differ, and that both are using the accelerated transport. The JSON records the hashes of each adapter and kernel. The [1080p BGR motion study](PROFILE.md) adds two order-balanced comparisons for pan and noise.

The two full runs use the same six workflows as the [previous release](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.4/bench) plus its released Windows wheel as a paired control. The other two runs isolate the two releases. Each number in the change columns is the median of 30 per-case changes from the old wheel to the candidate in the same run. Negative changes are faster.

| Run and raw data | Timed samples per method per case | Lower median | Median change | p95 change | Flags |
|---|---:|---:|---:|---:|---:|
| [Full comparison](results.json) | 30 | 18/30 | -1.38% | -14.75% | 7 |
| [Reverse starting order](repeat.json) | 30 | 19/30 | -1.69% | -3.45% | 6 |
| [Paired confirmation](confirmation.json) | 180 | 15/30 | -0.16% | -6.08% | 6 |
| [Extended pairs](extended.json) | 1,200 | 21/30 | -0.42% | -1.15% | 0 |

The [strict check](gate.py) requires a negative median of per-case median changes in all four passes. The 1,200-pair pass must have no increases above 15% for a median or 25% for a p95 and no increase in explicit scratch. Each run must agree on the outputs and timing controls. The four runs passed. The two 30-sample passes raised seven and six review flags. The 180-pair pass flagged p95 for both 720p noise cases, 1080p BGR noise and HoneyBee, and both 4K still cases. The [per-case table](PAIRED.md) retains every flag.

In the extended run 21 of 30 medians and 17 p95s fell. The 1080p BGR pan median went from 0.8857 to 0.8111 ms and p95 from 2.2635 to 1.7583 ms. Noise went from 0.9075 to 0.8570 ms at the median and from 2.8257 to 2.5840 ms at p95.

Framegate had a lower median than Rust wide on 28 and 29 cases. The released v0.1.4 wheel did so on 29 and 28 cases in the same runs. The first comparison favored wide on 720p BGR patch and 4K grayscale still. The repeat favored wide on 4K BGR HoneyBee. Both releases had lower medians than wide on the two target scenes in both full comparisons. The [full matrix](CASES.md) shows run-to-run variation. These results cannot establish a general advantage over Rust or a change in that ranking caused by this patch.

Three extended medians tied and six rose. The largest increase was 1.28% on 4K grayscale still. The largest p95 increase was 19.12% on 4K grayscale HoneyBee. No [paired interval](intervals.json) for an extended median or p95 change lay wholly above zero. These exploratory 95% intervals resample 100 blocks of 12 consecutive rounds 5,000 times without correction for multiple comparisons. The data cannot rule out small slowdowns or changes in tail latency. No timings were dropped.

The same-build comparison between short runs raised 19 review flags. The [case table](CASES.md) shows this run-to-run variation. Those comparisons span separate processes and are different from the within-run wheel comparisons used for release decisions.

The [first](trials/02049ac/README.md) and [second](trials/44243d8/README.md) kernel revisions failed the same strict check. Their raw data remain separate from this release. See the [motion study](PROFILE.md) for the changes between revisions and both focused comparisons.

## HoneyBee in the primary run

The table gives median milliseconds for each workflow. The p95 and throughput columns refer to 0.1.5. Every raw report includes individual nanoseconds, median and nearest-rank p95, frames/s, megapixels/s, reusable scratch bytes, shared process RSS and software versions. Frames/s is the reciprocal of median pair latency and excludes decoding and presentation.

| Size | Input | 0.1.5 | p95 | Frames/s | 0.1.4 | OpenCV | NumPy | Rust imageproc | Rust wide |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 720p | Gray | 0.198 | 0.337 | 5047 | 0.182 | 0.949 | 4.610 | 0.743 | 0.230 |
| 720p | BGR | 0.490 | 0.763 | 2041 | 0.473 | 3.390 | 14.576 | 4.054 | 0.541 |
| 1080p | Gray | 0.362 | 0.553 | 2761 | 0.327 | 1.790 | 9.928 | 1.588 | 0.431 |
| 1080p | BGR | 1.135 | 1.913 | 881 | 1.242 | 8.551 | 27.008 | 7.510 | 1.459 |
| 4K | Gray | 1.678 | 3.706 | 596 | 1.657 | 7.445 | 31.336 | 7.025 | 1.815 |
| 4K | BGR | 5.538 | 43.297 | 181 | 5.671 | 43.380 | 159.380 | 43.712 | 5.797 |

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
python -m pip install --no-deps --target work/old https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.4/framegate-0.1.4-cp311-abi3-win_amd64.whl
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
python -m bench.motion --previous work/old/framegate --core 4 --out work/motion.json
python -m bench.motion --previous work/old/framegate --core 4 --seed 1791 --out work/motion-repeat.json
python -m bench.check_motion work
python -m bench.focus --core 4 --out work/focus.json
python -m bench.check work/repeat.json --baseline work/results.json --table work/CASES.md
```

Build with --buffers and check that framegate.binding is abi3 before timing. The reports record the kernel and buffer extension hashes separately. Use the correct CPU name and an available logical CPU. Supply only trusted, unpacked release packages to --previous. The harness imports that package and records the binary hashes. The [gate](gate.py) checks output stability, memory, matching hardware and version metadata, overall median improvement on every pass and the original thresholds on the extended run. It reports the shorter-run flags separately. Review the full distributions and intervals as well. The CI checks validate the stored data and table generation. They do not compare live timing on hosted runners.
