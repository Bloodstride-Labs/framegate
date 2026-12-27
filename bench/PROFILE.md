# Dense 1080p BGR comparisons

[Issue #11](https://github.com/Bloodstride-Labs/framegate/issues/11) · [PR #13](https://github.com/Bloodstride-Labs/framegate/pull/13) · [Matched profile](CALLS.md) · [All release comparisons](PAIRED.md)

## What the earlier results showed

The [first v0.1.4 run](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/results.json) favored Rust wide on 1080p BGR pan and noise. The [v0.1.4 repeat](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/repeat.json) favored Framegate on both. For this patch the control is the published v0.1.4 accelerated wheel in the same process, with different native entry addresses, the same CPU selection and separate reusable output buffers.

At a strict threshold of 12 the synthetic pan changes 1,653,975 pixels (79.8%) and the seeded noise changes 1,170,255 (56.4%). Both exact rectangles cover all 1920×1080 pixels. Computing an independent threshold mask outside timing showed that 32,399 of 32,400 blocks in the pan contain changes, as do all 32,400 blocks in the noise case. The quiet-block check in v0.1.4 therefore seldom avoided work. Changes touched both horizontal edges after row one for the pan and row eight for noise.

## What changes in Blood

1. Traverse rows until actual hits fix both horizontal edges. Require at least one row's worth of changed pixels before switching. Count alone is never evidence of a full rectangle.
2. If the remaining rows are packed and eligible, count upward from the final row until the first nonempty row fixes the lower edge. If the suffix is entirely empty, retain the previous lower edge. The upper edge is already known.
3. The remaining interior cannot enlarge the rectangle. Count its packed pixels using two independent forward cursors on the same thread with no further endpoint updates or block peak tests. Two groups of 16 pixels use disjoint bits at positions 3k and 3k+1, so one population count covers 32 pixels. The cursors visit disjoint halves of the complete 64-pixel blocks. An odd final block is counted once after the loop. Each input byte belongs to one traversal only.

The specialized loop requires an untiled, uncropped frame with tightly packed rows, three channels, width divisible by 64, threshold at most 127, SIMD enabled and at least two rows left. The single saturating threshold bias works throughout that range. The general scan still handles narrow ROIs, padded rows, other formats, scalar calls and higher thresholds. The mask-count reduction also applies to RGB blocks on the general path. No frame cache, thread pool or scratch image is introduced.

### Earlier trials

The [first revision](trials/02049ac/README.md) failed the 180-pair aggregate check and had a flagged 720p BGR patch p95. The [second](trials/44243d8/README.md) moved the decision out of the row loop but crossed the p95 limit on 720p grayscale noise. Its 1080p BGR noise median rose 0.93% in the extended run. This revision leaves the grayscale scan on the general path and interleaves two disjoint portions of the packed RGB interval to expose independent loads. The links preserve both earlier runs, including the rejected measurements.

## Latency on the target workloads

Each time is median / p95 in milliseconds on a Windows laptop with an i5-13420H. Compare methods within a row. Both focused runs time the public adapters. Each group of six rounds uses all six orders of the three methods. Six warmups per scene precede 1,200 measured rounds. The [first](motion.json) and [second](motion-repeat.json) runs use independent processes with ordering seeds 967 and 1791. The full suite interleaves more workflows. The paired release runs time just the two releases.

| Scene | Run | v0.1.5 | v0.1.4 | Rust wide | Median Δ vs v0.1.4 | p95 Δ vs v0.1.4 |
|---|---|---:|---:|---:|---:|---:|
| pan | Full | 1.2973 / 3.5528 | 1.4027 / 6.3183 | 1.7945 / 5.3875 | -7.51% | -43.77% |
| pan | Reverse | 1.2023 / 1.9061 | 1.2868 / 2.3450 | 1.5070 / 2.3106 | -6.56% | -18.72% |
| pan | 180 pairs | 1.0811 / 3.1887 | 1.1695 / 3.7476 | — | -7.56% | -14.91% |
| pan | 1,200 pairs | 0.8111 / 1.7583 | 0.8857 / 2.2635 | — | -8.42% | -22.32% |
| pan | Balanced | 1.1363 / 1.7907 | 1.2172 / 1.9254 | 1.6741 / 2.5030 | -6.65% | -7.00% |
| pan | Balanced repeat | 1.2515 / 5.0932 | 1.3499 / 6.1155 | 1.6117 / 6.2946 | -7.29% | -16.72% |
| noise | Full | 1.3951 / 2.2579 | 1.4748 / 3.0138 | 1.5462 / 2.8597 | -5.40% | -25.08% |
| noise | Reverse | 1.5237 / 2.1998 | 1.4757 / 2.2860 | 1.7125 / 2.4652 | +3.26% | -3.77% |
| noise | 180 pairs | 1.2558 / 4.3969 | 1.3069 / 3.4745 | — | -3.91% | +26.55% |
| noise | 1,200 pairs | 0.8570 / 2.5840 | 0.9075 / 2.8257 | — | -5.56% | -8.55% |
| noise | Balanced | 1.1440 / 2.3506 | 1.1929 / 2.8262 | 1.6364 / 3.4459 | -4.10% | -16.83% |
| noise | Balanced repeat | 1.0825 / 3.1844 | 1.1148 / 3.1421 | 1.4232 / 3.7971 | -2.90% | +1.35% |

## Focused median intervals

Percentage changes for v0.1.5. A negative value means less time. The intervals use 5,000 paired bootstrap resamples of 100 non-overlapping blocks of 12 consecutive comparisons each. They describe these samples on one machine and have no multiple-comparison adjustment.

| Scene | Seed | Δ vs v0.1.4 [95% interval] | Δ vs wide [95% interval] |
|---|---:|---:|---:|
| pan | 967 | -6.65% [-8.22%, -5.31%] | -32.12% [-32.94%, -31.27%] |
| pan | 1791 | -7.29% [-11.96%, -4.80%] | -22.35% [-25.77%, -20.40%] |
| noise | 967 | -4.10% [-5.09%, -2.88%] | -30.09% [-31.05%, -29.00%] |
| noise | 1791 | -2.90% [-5.52%, -0.21%] | -23.94% [-25.97%, -22.23%] |

In both balanced runs the median improvements against v0.1.4 and wide have intervals wholly below zero. In the extended run the [median intervals](intervals.json) versus v0.1.4 were −10.18% to −6.55% for pan and −7.39% to −3.66% for noise. Absolute latencies varied across processes. Both releases also had lower medians than wide on both targets in both 30-round runs. Use the same-run v0.1.4 measurements to assess the kernel change.

Noise is less consistent in the tails. The 180-pair noise p95 rose 26.55%, the extended p95 fell 8.55% and the second balanced p95 rose 1.35%. The extended 95% interval for the noise p95 change includes zero (−24.82% to +5.99%). Pan p95 fell 22.32% on that pass (−34.02% to −2.25%). The evidence supports a median improvement on these two inputs, with no reliable direction for the noise p95.

The 60-round [matched profile](CALLS.md) gave native medians of 1,029.0 vs 1,136.7 µs on pan and 1,011.0 vs 1,050.2 µs on noise for the new and previous builds. The public API noise median rose in this profile from 1,040.1 to 1,082.5 µs. That short profile includes call overhead and scheduling variation. It cannot separate the cost of the Python wrapper by subtracting medians from separately timed calls.

### Earlier target cases

On the original 1080p BGR still pair, the extended two-version median rose 0.47% with a 95% interval of −0.89% to +1.97%. The [three-way still study](still.json) and [long alignment repeat](alignment.json) found a 1.20% and 2.78% reduction for the original layout. Those intervals also include zero. For the five extra offsets the median changes ranged from −4.41% to +3.25% at 180 samples and −1.95% to +0.28% at 1,200. The release keeps the quiet-block test. The [720p grayscale study](focus.json) retains the accelerated, ctypes and wide comparison on still, patch and HoneyBee.

The [independent baseline](before.json) and [six-method profile](profile.json) separate the public API calls from calls with pointers and metadata pre-bound. Even the pre-bound calls include foreign function dispatch and output handling. They do not measure hardware counters. See [the reproduction instructions](README.md) for all runs, including the retained 720p grayscale checks and 1080p still-frame alignment study.
