# Measuring frame differencing

[All 30 cases and repeat deltas](CASES.md) · [Primary samples](results.json) · [Repeat samples](repeat.json) · [Harness](run.py) · [Rust adapters](rust/src/lib.rs)

The 0.1.0 primary run used 30 timed comparisons after three warmups per method and case. All 5,400 timed results matched in count and all rectangle coordinates. Framegate's automatic path had a lower median than the single-thread OpenCV, NumPy and imageproc workflows in 30 cases. The fused Rust wide implementation had a lower median than Framegate in 28. The two exceptions were 4K grayscale patch and pan. Small differences can reverse across runs.

## HoneyBee footage

Median milliseconds for each workflow. The p95 and throughput columns here refer to Framegate. The JSON reports p95, frames/s, megapixels/s, explicit scratch bytes and individual nanosecond samples for **every** workflow. Throughput is the reciprocal of median pair latency and excludes decoding and presentation.

| Size | Input | Framegate | p95 | Frames/s | OpenCV | NumPy | Rust imageproc | Rust wide |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 720p | Gray | 0.446 | 0.622 | 2244 | 1.167 | 7.240 | 1.068 | 0.302 |
| 720p | BGR | 1.228 | 1.559 | 814 | 4.923 | 23.605 | 5.486 | 0.780 |
| 1080p | Gray | 1.111 | 3.221 | 900 | 3.656 | 23.065 | 3.954 | 0.859 |
| 1080p | BGR | 2.699 | 3.555 | 371 | 12.654 | 55.257 | 12.586 | 2.094 |
| 4K | Gray | 3.082 | 7.437 | 324 | 10.910 | 66.902 | 11.461 | 2.610 |
| 4K | BGR | 11.245 | 16.097 | 89 | 57.466 | 232.366 | 53.402 | 9.665 |

## Method and limitations

- Windows 11 build 26300, Intel Core i5-13420H, 8 cores / 12 logical processors, 16,791,048,192 bytes RAM. Python 3.12.15, NumPy 2.5.5, OpenCV 5.1.0, Blood 0.0.25, Clang 20.1.8, rustc 1.95.0. Rust release mode with x86-64-v3, thin LTO and one codegen unit. Framegate used v3, optimization level 3. SIMD and scalar use the same public Python call.
- Single process and one comparison at a time. CV threads set to 1. No pinned affinity or clock control. These are measurements on one active laptop. Python overhead, cache state, scheduling and thermals matter. No GPU, multithreaded OpenCV, mobile or browser speed inference. Inputs are reused and may be cache-resident.
- Frames are packed uint8, 1280×720, 1920×1080 or 3840×2160. All use full-frame ROI, threshold 12, tiles off. The BGR decision is max channel difference > 12. Each sample includes the Python call through return of the count and rectangle, including FFI when applicable. Fixture preparation, scratch creation and correctness checks are outside timing. Methods are shuffled each round with a fixed seed. The p95 is the nearest-rank sample.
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
python -m bench.run --cpu "Intel Core i5-13420H" --out work/results.json
python -m bench.check work/results.json --baseline bench/results.json --strict
```

Use your actual CPU name. The checker requires a matching baseline CPU, backend, threshold, sample count, video hash and OpenCV thread count. For other machines create a local baseline first. Keep flags, software, power mode and background load fixed. A latency flag means median increased over 15% or p95 over 25%. An explicit scratch increase also flags a case. The checker rejects output drift. Investigate flagged workloads on repeat before treating them as regressions.

0.1.0 is the first release. No earlier version exists for a historical regression comparison. [The repeat](repeat.json) uses the same binaries as the primary run. The [per-case report](CASES.md) shows run-to-run variance, including slower results. The repeat flagged 19 of 30 cases by those review thresholds. The largest p95 increase was 267.3% on 720p BGR footage. Hardware load was uncontrolled. Use the distributions when planning latency budgets. CI checks report math and consistency. Hosted runners do not enforce performance thresholds.
