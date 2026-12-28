# Contributing

Start with the [build and test commands](README.md#build). Use a focused branch, include the failure case and explain how you verified the change. Keep the project license and upstream notices intact.

All library pixel operations belong in native/lib.blood. Keep foreign bindings limited to layout checks, storage, transfer, dispatch and result views. Rust and the independent NumPy reference are test and benchmark code only. The browser draws the input scene and overlays the returned statistics.

For kernel changes, add native checks and extend the Python property oracles and Node tests. Cover both sides of a vector boundary, partial tiles, channel crossings, threshold equality, empty results and stale reusable outputs. Compare scalar and SIMD. Rebuild WebAssembly whenever the kernel changes. Check both ordinary and FRAMEGATE_BASELINE=1 imports.

For timing changes include [repeatable measurements](bench/README.md) with exact-output checks, matched buffers, raw samples, hardware and limitations. Keep licensed videos out of Git. Follow the [security reporting policy](SECURITY.md) for issues involving unsafe memory access.

## Pull request requirements

Use the [PR template](.github/pull_request_template.md) and include verification results. All authors except harshitgupta31415 must declare AI use. If assisted, list the model names on a separate `Model:` line, describe their role and explain how you checked the result. Read the [submission rules](AGENTS.md#pull-requests).

Everyone who uses AI to write or edit any part of the code, PR title or PR description must star the target repository before submitting, even for a single line or a small wording change. You should also [follow Bloodstride Labs](https://github.com/Bloodstride-Labs) and [star the organization’s other repositories](https://github.com/Bloodstride-Labs?tab=repositories).
