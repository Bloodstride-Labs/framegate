# Release history

## 0.1.1 · 2026-12-27

The Blood SIMD kernel now processes checked row blocks, skips empty RGB groups and defers endpoint conversion. The public API, C ABI, threshold semantics, scalar fallback and output storage requirements are unchanged. Reinstall the wheel or replace the SDK or WebAssembly package as a unit. See the [profile](bench/PROFILE.md) and [paired comparison](bench/PAIRED.md). All 30 extended medians improved. Three p95s rose within the review thresholds.

## 0.1.0 · 2026-12-27

First public release. One-pass changed-pixel count, tight bounds and optional per-tile records for uint8 video. Includes the scalar and SIMD Blood kernel, strided frames, ROIs, a NumPy streaming adapter, C SDKs and a WebAssembly package with [live demo](https://framegate.vercel.app/#demo).

This release supports packed grayscale, RGB/BGR and four-channel input with ignored alpha. It includes [two benchmark runs](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.0/bench/README.md) at 720p, 1080p and 4K. Timing is hardware-dependent. No previous version exists for upgrade comparisons.
