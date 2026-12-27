# 1080p BGR still frames

[Issue #9](https://github.com/Bloodstride-Labs/framegate/issues/9) · [PR #10](https://github.com/Bloodstride-Labs/framegate/pull/10) · [All cases](PAIRED.md) · [Public and pre-bound calls](CALLS.md)

## Why examine this case?

Rust wide had a slightly lower median on 1080p BGR still frames in both [v0.1.3 full runs](https://github.com/Bloodstride-Labs/framegate/tree/v0.1.3/bench). The gaps were 9.85 and 7.20 µs, about 0.75%. The workload reads 12,441,600 input bytes per call. Cache state, allocation alignment and timing order can outweigh a difference this small.

The previous RGB path produced six 32-bit masks before it could skip a group with no changes. Each 192-byte group contains 64 packed pixels. The revised Blood loop computes unsigned absolute differences once, takes maxima across corresponding lanes of the six vectors and tests whether any exceeds the threshold. This is exact because a maximum exceeds the cutoff if and only if at least one of its inputs does. Only then does the kernel extract masks from those same vectors. The existing triplet reduction and bounds logic, partial groups and scalar tails remain in force.

With Clang 20.1.8, the Windows v3 build emits five vpmaxub instructions followed by a threshold test and a conditional branch before the six vpmovmskb instructions. This avoids mask work on quiet blocks but adds work on hits. We also tried checking byte equality and using XOR as a bound. They were less consistent on moving scenes in exploratory trials. No hardware counters were collected. The instruction sequence explains which work is skipped. These measurements cannot attribute time to cache misses or stalls.

## Benchmark controls

The two input frames are independent arrays. Both versions use the accelerated CPython adapter and their own reusable output storage. In an initial loader check, Windows resolved an older adapter to another copy of a same-named DLL, causing a ctypes fallback. We fixed this before timing. Python's native dependencies now include the release version in the filename. The harness registers the old Python package for relative imports, checks both bindings are abi3, checks each function address against its selected library and rejects shared entry points. Both kernel and adapter hashes are recorded. The old hashes match the downloaded v0.1.3 wheel.

For each set of six calls per method the [targeted experiment](still.py) shuffles all six permutations of the candidate, the v0.1.3 release and the same Rust wide timing shim. This balances the three call positions. Each result must equal OpenCV's zero count and four zero coordinates. Setup, allocation and reference checks stay outside timing. There are six warmups per method before sampling. No outliers were discarded.

## Repeated 1080p still-frame comparisons

All times are milliseconds, median / p95. Compare methods within a row. The full runs interleave the other workflows, the paired runs time only the two Framegate releases, and the focused runs time three methods.

| Run | Samples per method | Candidate | v0.1.3 | Rust wide |
|---|---:|---:|---:|---:|
| Full | 30 | 2.0152 / 10.9011 | 1.6981 / 7.0013 | 2.3968 / 11.2603 |
| Reversed starting order | 30 | 1.0763 / 1.9564 | 1.1335 / 2.3872 | 1.2248 / 2.2892 |
| Paired confirmation | 180 | 1.1134 / 4.0527 | 1.1430 / 2.3303 | — |
| Extended pairs | 1,200 | 1.1016 / 1.7044 | 1.1204 / 1.8071 | — |
| [Balanced focus](still.json) | 1,200 | 1.2404 / 3.3381 | 1.2774 / 3.2803 | 1.3740 / 3.5804 |
| [Independent focus repeat](alignment.json) | 1,200 | 1.1679 / 3.2459 | 1.1916 / 3.6461 | 1.2816 / 3.9476 |

The first short run was 18.7% slower on median than the released wheel. The other short run improved 5.0%. The 180-pair p95 increased 73.9%, then dropped 5.7% in the 1,200-pair run. In both focused runs v0.1.3 itself also beat Rust wide, so the original ranking did not reproduce reliably. Only the **within-run change against v0.1.3** measures this patch's gain.

The focused median changes against the previous wheel were −2.90% and −1.99%. Paired 95% block bootstrap intervals were [−4.62%, −0.55%] and [−4.12%, −0.13%]. Against Rust wide the changes were −9.73% and −8.87%, with intervals [−11.63%, −7.80%] and [−10.66%, −7.25%]. The first focused p95 was 1.76% higher than v0.1.3 and the second was 10.98% lower. Both p95 intervals included zero. These are per-experiment estimates on one active laptop and do not guarantee a speedup elsewhere.

## Buffer alignment

The offset tests copy the same frame into two independent, packed byte arrays outside timing. Start addresses are shown modulo 64. The first pass used 180 timed comparisons per method at each offset. Because the 48 / 16 offset pair showed a +40.9% p95 increase versus v0.1.3, we extended every offset to 1,200 rounds. The table reports this second pass in milliseconds. All 27,900 timed calls in the two focused studies matched OpenCV, including the two original-layout runs.

| A / B offsets | Candidate median / p95 | v0.1.3 median / p95 | Rust wide median / p95 | Median Δ vs v0.1.3 | p95 Δ vs v0.1.3 |
|---|---:|---:|---:|---:|---:|
| 0 / 0 | 1.1758 / 3.8531 | 1.2206 / 3.5495 | 1.2871 / 4.5411 | -3.67% | +8.55% |
| 16 / 16 | 1.1986 / 3.4417 | 1.2302 / 3.3506 | 1.3336 / 3.4383 | -2.56% | +2.72% |
| 32 / 0 | 1.2607 / 3.5645 | 1.2801 / 3.9514 | 1.3636 / 4.1897 | -1.52% | -9.79% |
| 48 / 16 | 1.1810 / 3.4883 | 1.2180 / 3.0533 | 1.3226 / 3.3206 | -3.04% | +14.25% |
| 1 / 33 | 1.2803 / 4.1876 | 1.3127 / 4.4391 | 1.4550 / 4.5560 | -2.47% | -5.67% |

Across the controlled offsets the candidate medians were 1.5% to 3.7% lower than v0.1.3 in the longer run. Three p95 values rose, the largest by 14.3%. The timing distributions vary by run. The focus and [alignment raw data](alignment.json) include all samples. The confidence intervals for the original-layout runs use the same [paired block bootstrap](uncertainty.py) as the release comparison. Intervals are per case. Results cover the measured laptop only.

## Call profile and reproduction

The separate [60-round profile](profile.json) measured 924.7 µs for the new public call, 923.4 µs for the old one and 1,010.0 µs for the wide shim. The pre-bound native calls took 915.5, 927.0 and 1,022.5 µs respectively. The public calls were effectively tied in this small profile. The [control-only pass](before.json) is an independent run of the prior wheel and Rust wrapper. Compare approaches within a run.

Use the [benchmark setup and commands](README.md) to reproduce the two focused studies, the same six-workflow suite with the previous wheel as control, and the [720p grayscale checks](focus.json). The native code is in [lib.blood](../native/lib.blood). To inspect the generated code, run `llvm-objdump -d --no-show-raw-insn framegate/_framegate_0_1_4_v3.dll` on the Windows build. Look for vpmaxub and vptest before the six mask extractions.
