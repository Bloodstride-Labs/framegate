# Release history

## 0.1.5 · 2026-12-27

The Blood SIMD kernel uses a count-only loop for dense packed BGR and RGB comparisons once the rectangle is fixed. Adjacent groups share a population count. The existing scalar path, ABI and output layout are unchanged.

[Issue #11](https://github.com/Bloodstride-Labs/framegate/issues/11) · [PR #13](https://github.com/Bloodstride-Labs/framegate/pull/13) · [Profile](bench/PROFILE.md) · [Paired timings](bench/PAIRED.md)

## 0.1.4 · 2026-12-27

The Blood SIMD path now checks groups of 64 BGR or RGB pixels before extracting masks. Python wheels isolate each release's native library so two accelerated versions can be compared in one process. API, SDK filenames, output records and change semantics are unchanged.

[Issue #9](https://github.com/Bloodstride-Labs/framegate/issues/9) · [PR #10](https://github.com/Bloodstride-Labs/framegate/pull/10) · [Profile](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/PROFILE.md) · [Paired timings](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.4/bench/PAIRED.md)

## 0.1.3 · 2026-12-27

The optional cp311-abi3 wheel reduces Python call overhead for packed full frames. Pixel processing stays in the unchanged Blood kernel. The py3-none compatibility wheels, ctypes fallback, C ABI, WebAssembly module and existing compare and stream interfaces are preserved. Use `framegate.binding` to check the transport.

[Issue #7](https://github.com/Bloodstride-Labs/framegate/issues/7) · [PR #8](https://github.com/Bloodstride-Labs/framegate/pull/8) · [Profile](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.3/bench/PROFILE.md) · [Paired timings](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.3/bench/PAIRED.md)

## 0.1.2 · 2026-12-27

The Blood kernel processes larger groups of grayscale and RGB pixels. The NumPy adapter marshals layout and result records in bulk and uses a borrowed buffer for writable, contiguous arrays. No public API or C ABI changes. Replace the wheel, SDK or WebAssembly package as a unit.

[Issue #3](https://github.com/Bloodstride-Labs/framegate/issues/3) · [Pull request #4](https://github.com/Bloodstride-Labs/framegate/pull/4) · [Profile](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.2/bench/PROFILE.md) · [Paired timings](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.2/bench/PAIRED.md)

## 0.1.1 · 2026-12-27

The Blood SIMD kernel now processes checked row blocks, skips empty RGB groups and defers endpoint conversion. The public API, C ABI, threshold semantics, scalar fallback and output storage requirements are unchanged. Reinstall the wheel or replace the SDK or WebAssembly package as a unit. See the [profile](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.1/bench/PROFILE.md) and [paired comparison](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.1/bench/PAIRED.md). All 30 extended medians improved. Three p95s rose within the review thresholds.

## 0.1.0 · 2026-12-27

First public release. One-pass changed-pixel count, tight bounds and optional per-tile records for uint8 video. Includes the scalar and SIMD Blood kernel, strided frames, ROIs, a NumPy streaming adapter, C SDKs and a WebAssembly package with [live demo](https://framegate.vercel.app/#demo).

This release supports packed grayscale, RGB/BGR and four-channel input with ignored alpha. It includes [two benchmark runs](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.0/bench/README.md) at 720p, 1080p and 4K. Timing is hardware-dependent. No previous version exists for upgrade comparisons.
