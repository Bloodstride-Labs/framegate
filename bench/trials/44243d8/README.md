# Packed scan trial for 1080p BGR motion

[Revision 44243d8](https://github.com/Bloodstride-Labs/framegate/commit/44243d8387b51584ac8d1cebfeb20df86b2e23d2) · [Issue #11](https://github.com/Bloodstride-Labs/framegate/issues/11) · [PR #13](https://github.com/Bloodstride-Labs/framegate/pull/13) · [First candidate](../02049ac/README.md)

**Release check failed.** The extended 720p grayscale noise p95 rose from 0.255 to 0.350 ms (+37.37%) against the accelerated v0.1.4 wheel. That crosses the existing +25% limit. The [interval](intervals.json) is wide (−12.51% to +70.51%), so it does not establish a persistent slowdown. The largest extended median increase was 2.00% on 4K grayscale pan (95% interval +0.26% to +3.75%). There was no change to the [decision rule](../../gate.py).

## Release comparison

Each change column is the median of the 30 per-case percentage changes from the previous wheel to this candidate, within the same pass. The extended pass had 24 lower medians and 11 lower p95s. The two short runs each raised 13 review flags. The 180-pair pass flagged 1080p grayscale HoneyBee and 4K grayscale still p95s. [All per-case deltas](PAIRED.md) and the [comparison across workflows](CASES.md) include the unfavorable results.

| Run | Samples per method per case | Median change | p95 change | Flags |
|---|---:|---:|---:|---:|
| [results](results.json) | 30 | -2.93% | +18.21% | 13 |
| [repeat](repeat.json) | 30 | -5.49% | +1.16% | 13 |
| [confirmation](confirmation.json) | 180 | -0.17% | -6.14% | 2 |
| [extended](extended.json) | 1,200 | -0.53% | +2.25% | 1 |

All 95,400 timed calls in the four passes matched the OpenCV count and rectangle, including all three pairs from licensed HoneyBee footage. Each case also matched the stored v0.1.4 outputs. Scratch space did not grow. Each JSON file includes all raw samples, memory, throughput, versions and hardware. The runner used the same released Rust comparison code with wide 1.8.0 and imageproc 0.27.0.

## Target measurements

Both releases beat wide on both 1080p BGR targets in the two short runs. The candidate had lower median latency than wide on 26 and 25 of 30 cases. The previous release did so on 25 and 26 cases. Only 4K grayscale HoneyBee favored wide against the candidate in both short runs.

The pan median fell versus v0.1.4 in all six comparisons. The extended interval for the change was −4.06% to +0.83%. Noise improved in both balanced comparisons but worsened in the 180- and 1,200-pair passes. The extended noise interval was −1.39% to +3.26%. Neither target has an unambiguous improvement over the previous wheel in the extended run.

All latency cells show median / nearest-rank p95 in milliseconds. Deltas compare the two Framegate builds.

| Scene | Measurement | Candidate | v0.1.4 | Rust wide | Median change | p95 change |
|---|---|---:|---:|---:|---:|---:|
| pan | Full | 2.1631 / 8.9532 | 2.6969 / 20.5474 | 3.0842 / 19.3719 | -19.79% | -56.43% |
| pan | Reverse | 1.3691 / 2.9592 | 1.4599 / 5.4149 | 2.0434 / 10.2390 | -6.22% | -45.35% |
| pan | 180 pairs | 1.4826 / 4.7117 | 1.5794 / 5.9683 | — | -6.13% | -21.05% |
| pan | 1,200 pairs | 1.2933 / 5.1798 | 1.3205 / 5.3145 | — | -2.06% | -2.53% |
| pan | Balanced | 1.4173 / 5.7173 | 1.4812 / 6.6139 | 1.8711 / 6.7147 | -4.32% | -13.56% |
| pan | Balanced repeat | 1.3645 / 3.5231 | 1.3841 / 3.8046 | 1.9232 / 4.3597 | -1.41% | -7.40% |
| noise | Full | 1.7688 / 17.5213 | 1.9888 / 8.7432 | 2.7466 / 11.6418 | -11.06% | +100.40% |
| noise | Reverse | 1.4152 / 4.6872 | 1.4853 / 3.1953 | 1.8441 / 6.4293 | -4.72% | +46.69% |
| noise | 180 pairs | 1.4039 / 5.5205 | 1.3862 / 5.4737 | — | +1.27% | +0.85% |
| noise | 1,200 pairs | 1.3600 / 4.9801 | 1.3476 / 4.7252 | — | +0.93% | +5.39% |
| noise | Balanced | 1.5003 / 6.3434 | 1.5135 / 6.4711 | 1.8950 / 6.6561 | -0.88% | -1.97% |
| noise | Balanced repeat | 1.3133 / 1.9970 | 1.3341 / 2.0150 | 1.8197 / 2.5641 | -1.56% | -0.89% |

### Focused median changes and 95% intervals

[First 1,200 rounds](motion.json) · [Second 1,200 rounds](motion-repeat.json) · [Native and API profiles](CALLS.md) · [Raw profiles](profile.json)

| Scene | Seed | vs v0.1.4 | vs wide |
|---|---:|---:|---:|
| pan | 967 | -4.32% [-7.40%, -1.48%] | -24.25% [-26.64%, -21.91%] |
| pan | 1791 | -1.41% [-3.20%, +0.44%] | -29.05% [-30.23%, -27.54%] |
| noise | 967 | -0.88% [-3.81%, +1.82%] | -20.83% [-23.40%, -18.24%] |
| noise | 1791 | -1.56% [-3.45%, -0.20%] | -27.83% [-28.89%, -27.08%] |

The 60-round native profile pre-binds ctypes arguments and includes the result read. Both the native and public calls favored the candidate over v0.1.4 on pan and noise in that short profile. The longer controls show why the profile alone cannot support a release.

## Why change the kernel

In the first [v0.1.4 comparison](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/results.json), Rust wide led on 1080p BGR camera pan (2.993 vs 3.274 ms) and noise (2.189 vs 2.264 ms). Both rankings reversed on the [second pass](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/repeat.json). Absolute timings from those runs cannot establish the effect of this change.

At threshold 12 the 1080p pan changes 1,653,975 pixels in 32,399 of 32,400 64-pixel blocks. Noise changes 1,170,255 pixels in all 32,400 blocks. The first row establishes both x edges on pan. Noise needs eight rows. The exact rectangle on both inputs is (0, 0, 1920, 1080). The previous quiet-block test could skip detailed reductions on at most one block across these two scenes. It still computed horizontal endpoints throughout each frame.

The Blood kernel packs two groups of 16 triplets into disjoint bit positions for a single population count. For an untiled, tightly packed full RGB or BGR frame, the new path requires a width divisible by 64, threshold at most 127 and automatic dispatch. It waits for observations at both x edges and a cumulative count at least equal to the width. That count is a cost heuristic, never a bound. If at least two rows remain, the kernel counts from the bottom up until it finds the last changed row. Only then can it count the contiguous unvisited interior without further bounds or empty-block tests. Empty suffixes cannot extend the rectangle. Prefix, suffix and interior are disjoint, so every pixel is visited once.

The [first candidate](../02049ac/README.md) checked the layout in the general scan and failed the release criteria. The revision dispatches once per frame. Packed grayscale can also inline the existing row scan for widths divisible by 128 at thresholds up to 127 when the wider path is unavailable. Tiled and cropped inputs, padded rows, forced scalar execution and remaining layouts keep the general scan. The output ABI and scratch requirements are unchanged.

## Reproduction

The [v0.1.4 protocol](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/README.md#method-and-limitations) defines the fixtures, reusable scratch, Rust build flags, comparator workflows and hardware controls. Use the accelerated [v0.1.4 Windows wheel](https://github.com/Bloodstride-Labs/framegate/releases/download/v0.1.4/framegate-0.1.4-cp311-abi3-win_amd64.whl) unpacked into `work/old` as the previous release. Build the candidate with `--buffers`. The two accelerated modules must bind different kernel addresses. Keep CPU 4 on this Intel Core i5-13420H for reproduction on the same host. The four primary passes use the original commands with this previous wheel. For the added measurements run the following commands from the repository root.

```powershell
python -m bench.motion --core 4 --previous work/old/framegate --out work/motion.json
python -m bench.motion --core 4 --previous work/old/framegate --seed 1791 --out work/motion-repeat.json
python -m bench.check_motion work
```

Each focused run times both accelerated public APIs and the Rust wide adapter on the same two inputs with separate reusable buffers. All six permutations of the three methods appear once per six rounds in shuffled order. Each method runs 400 times in each position per scene after six warmups. The harness checks every timed output against OpenCV. The 95% intervals resample 100 paired blocks of 12 rounds 5,000 times using the same block indices for both methods. They are exploratory per-case intervals without multiple-comparison adjustment. A negative change means less latency. An interval spanning zero leaves the direction uncertain. These measurements cover one Windows laptop and two synthetic inputs. They do not establish a speedup across platforms or camera feeds.

To verify the saved results, run these commands from the repository root. The final command is expected to exit with status 1 for the stated p95 flag.

```powershell
python -m bench.check_motion bench/trials/44243d8
python -m bench.gate bench/trials/44243d8 --strict
```
