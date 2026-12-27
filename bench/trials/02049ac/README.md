# First 0.1.5 candidate

[Kernel revision 02049ac](https://github.com/Bloodstride-Labs/framegate/commit/02049ac893fcc0abaa357f139d91b74e40d6b2e3) · [Issue #11](https://github.com/Bloodstride-Labs/framegate/issues/11) · [PR #13](https://github.com/Bloodstride-Labs/framegate/pull/13)

This build put an extra check in the general row loop. It failed the [existing release check](../../gate.py). The median of per-case median changes was positive on the 180-pair run. In the extended run 720p BGR patch p95 rose 26.2% against the v0.1.4 wheel, above the 25% review limit. The 1080p BGR pan and noise medians fell 2.56% and about 0.05% respectively on that run. The noise result was too small to rely on.

| Run | Rounds per case | Median change | p95 change | Flags |
|---|---:|---:|---:|---:|
| [Full](results.json) | 30 | -1.75% | -9.53% | 6 |
| [Reverse](repeat.json) | 30 | -1.92% | +8.91% | 11 |
| [Paired](confirmation.json) | 180 | +0.17% | +1.07% | 5 |
| [Extended](extended.json) | 1,200 | -0.04% | +1.66% | 1 |

The change columns show the median percentage change across 30 cases relative to the accelerated v0.1.4 wheel in the same pass. Positive means slower. The [benchmark protocol at v0.1.4](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/README.md#method-and-limitations) and input pairs are unchanged. The four runs had identical outputs to that release and no increase in explicit scratch. Each JSON file contains all raw samples and the exact kernel hash. No samples were discarded.

[Version deltas](PAIRED.md) · [Workflow comparison](CASES.md) · [Focused pan and noise measurements](motion.json)

Run `python -m bench.gate bench/trials/02049ac --strict` from the repository root to reproduce the rejected decision. The expected exit status is 1.
