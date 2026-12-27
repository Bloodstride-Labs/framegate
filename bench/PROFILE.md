# Why Rust wide still led on some frames

[Issue #3](https://github.com/Bloodstride-Labs/framegate/issues/3) · [All call timings](CALLS.md) · [Release comparison](PAIRED.md) · [Before tuning](before.json) · [Matched profile](profile.json)

## Which workloads mattered?

In the [v0.1.1 primary measurements](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.1/bench/results.json) and [repeat](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.1/bench/repeat.json), Rust wide had lower medians in 16 and 14 cases. Nine were common to both. We profiled all 21 that favored wide at least once, keeping the other nine as controls.

| Where wide led in the v0.1.1 data | Cases | Old API vs Rust shim, before tuning | Old native vs Rust native, before tuning | New API vs old API, matched profile | New native vs old native, matched profile |
|---|---:|---:|---:|---:|---:|
| Both runs | 9 | +4.04% | +0.45% | −5.83% | −3.50% |
| One run | 12 | +7.35% | −0.87% | −7.83% | −3.88% |
| Neither run | 9 | −15.51% | −23.97% | −7.83% | −7.32% |

Each percentage is the median across individual case changes, using the right-hand method as denominator. Negative means the left-hand call took less time. Pre-bound measurements include ctypes dispatch and reading five output words. They exclude array inspection, pointer lookup and configuration setup. The public API validates layout, ROI, output storage and aliasing. The Rust shim assumes packed benchmark inputs and a width divisible by 32.

The nine repeatable wins were 720p grayscale still, patch and noise, 1080p BGR still and HoneyBee, 4K grayscale still, noise and HoneyBee, and 4K BGR HoneyBee. Across the wider set of 21, the original public API was 7.09% slower than the Rust shim at the median in a fresh profile. With arguments pre-bound, the old native call was 0.09% faster than the corresponding Rust call. This near tie and the changes in ranking show why improving both argument handling and native throughput matters. The profile cannot reconstruct the timing of an individual historical sample.

## What changed

- **Argument and result handling.** Pack thirteen native-order words at once, copy into aligned storage, borrow a writable contiguous buffer when possible and unpack the five output words together. The adapter retains the NumPy pointer path for read-only, empty and strided inputs. Validation still runs on each call. On the 64×4 grayscale control the old and new public medians were 17.7 and 11.3 µs. The pre-bound calls took 3.1 and 3.2 µs. The Rust shim took 6.6 µs.
- **Thresholding.** The 32-lane path moves the unsigned cutoff to 127 with two saturating biases. Only one can be nonzero. The high bit is set exactly when the absolute difference exceeds the original threshold. In the Windows v3 disassembly this gives saturated byte subtraction and addition followed by movemask. The old sequence used min, equality, movemask and a scalar inversion.
- **Fewer block decisions.** The main grayscale loop handles 128 pixels using two 64-bit masks. The RGB loop groups six 32-byte vectors into four 16-pixel windows and tests the block for changes once. Each window counts only its 48 payload bits. Earliest-first and latest-last selection preserve exact bounds even where the windows overlap. Smaller vector groups and scalar tails handle leftovers. The kernel still makes one pass without a scratch image.
- **Alternatives tested.** An extra equality check helped some still frames but slowed mixed scenes. Larger RGB groups avoided the extra check. The final result measures the combined changes. No hardware performance counters were collected.

## Which cases remain?

The new public API had a lower median than the Rust shim in 22 of 30 cases in the first full run and 25 in the second. Only 720p grayscale still, patch and HoneyBee favored wide in both. In the separate matched profile these three new pre-bound calls took 74.0, 72.8 and 75.3 µs compared with 75.1, 73.6 and 76.3 µs for Rust. The new public calls still took 88.8, 88.8 and 94.0 µs versus 81.5, 80.7 and 86.5 µs through the Rust shim. These are small native differences on one active laptop. The result depends on which interface the caller uses.

## Reproduction

Use the [benchmark setup](README.md) and [profile harness](profile.py). The pre-change capture has four shuffled methods (old API, old native, Rust native and Rust shim). The matched capture adds both new methods and reruns all six. The two captures use 60 rounds per case after six warmups, CPU 4, threshold 12, seed 967 and reusable buffers. Footage rotates over all three pairs. Each timed call is checked against OpenCV outside the timer. The 64×4 controls use a resized still frame. These profiling rounds are separate from the four release runs.

```powershell
python -m bench.profile --baseline-only --core 4 --previous work/old/framegate --out work/before.json
python -m bench.profile --core 4 --previous work/old/framegate --out work/profile.json
llvm-objdump -d --no-show-raw-insn work/old/framegate/_v3.dll
llvm-objdump -d --no-show-raw-insn framegate/_v3.dll
llvm-objdump -d --no-show-raw-insn bench/rust/target/release/framegate_comparators.dll
```

Use the actual Cargo target directory if overridden. Inspect the instructions around vpmovmskb in each native image. The [0.1.1 profile](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.1/bench/PROFILE.md) documents the earlier checked-block experiment.
