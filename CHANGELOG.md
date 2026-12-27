# Release history

## 0.1.0 · 2026-12-27

First public release. One-pass changed-pixel count, tight bounds and optional per-tile records for uint8 video. Includes the scalar and SIMD Blood kernel, strided frames, ROIs, a NumPy streaming adapter, C SDKs and a WebAssembly package with [live demo](https://framegate.vercel.app/#demo).

This release supports packed grayscale, RGB/BGR and four-channel input with ignored alpha. It includes [two benchmark runs](bench/README.md) at 720p, 1080p and 4K. Timing is hardware-dependent. No previous version exists for upgrade comparisons.
