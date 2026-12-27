# Maintaining Framegate

## Supported line and upgrades

The current line is 0.1.x. The API is pre-1.0. Reserve patches for compatible fixes and document breaking changes in a minor release. Keep wheels, C header, Blood package, browser wrapper and Wasm at the same version. Builds target Windows x64 and Ubuntu 24.04 x86-64, with WebAssembly SIMD as the browser distribution.

1. Before upgrading, preserve the installed version, configuration and a known pair of inputs. Read [the changelog](CHANGELOG.md) and compare the [ABI](framegate.h) with your binding.
2. Verify the package SHA-256 against SHA256SUMS.txt. Install the new release wheel in a fresh environment. For C, replace the header and library together. For JavaScript, pin the archive URL and update both the module and its Wasm file.
3. Verify a still pair, a one-channel change, a value exactly at threshold, padded rows and a clipped edge tile. Confirm count and global coordinates against the previous version. Inspect the selected backend. Reset streams before resuming.
4. Roll back by restoring the previous pinned environment or SDK. Restore the matching site archive through the Framegate project's Vercel dashboard if needed. Never retarget an existing tag.

## Routine checks

The Check workflow runs on push, pull request, manual dispatch and Mondays at 04:23 UTC. Investigate failures on the failing OS before changing pins. Check compiler releases, dependency advisories, open issues, installation links and browser behavior during release review. Do not silently update the committed benchmark baseline.

For a Blood upgrade, read the upstream release notes and UPGRADE.md, verify platform archives against SHA256SUMS.txt, update both CI pins and documentation, then rebuild both target variants and Wasm. Review the generated header, capability probes, alignment and tail behavior. Keep bindings/buffer.c on the CPython 3.11 limited API. Python libraries use versioned filenames. Make sure the accelerated wheel and the previous release both report abi3 and bind different Blood entry points before timing. Preserve the stable SDK filenames. With --buffers enabled, test both wheel tags using tools/test_wheels.py in a clean environment. Verify that the extension links the intended library for each CPU selection. Test the installed wheel and unpacked SDK on each platform. Re-run reference comparisons on controlled hardware. The [benchmark procedure](bench/README.md) explains the review thresholds and exclusions.

## Cutting a release

1. Branch under `harshitgupta31415/<description>`. Update native/package.blood, framegate/__init__.py, site/package.json, site/app.mjs, site/index.html, docs, example install links and CHANGELOG.md. Check the minimum Python and NumPy versions together.
2. Use the [build instructions](README.md#build) in a clean checkout. Review changes to the committed Wasm binary and framegate.h. Run the two benchmark passes with matched settings when kernel behavior or tooling changes. Inspect the slowest and most variable cases. For a performance patch, time the prior released wheel in the same process and record the actual binding and backend on both sides. Follow bench/README.md for matched runs, confirmation, the strict gate, profiling and intervals. Preserve prior data under the version tag. Update the raw files, CASES.md and PAIRED.md together. Run `python tools/site.py` and review site/cases.json.
3. Open a pull request against the default branch and merge through GitHub after checks pass. Require successful Linux, Windows and Rust checks on the release commit. Download platform artifacts from that run. Use one npm archive built against the committed Wasm. Confirm SDK sample linkage, installed Python tests and the npm archive in a separate directory. Check contents for temporary files or private paths.
4. Assemble four wheels (cp311-abi3 and py3-none for each platform), two SDK ZIPs, the npm archive and a static site ZIP with index.html at its root. Use `python tools/release.py` to verify the package inventory and write hashes. Create an annotated version tag with the configured Git identity. Publish a GitHub release with all eight files and SHA256SUMS.txt. Download it again to verify hashes, links and the tagged source. Do not replace a public archive in place.
5. Deploy **only through the Vercel browser dashboard**. Use the existing Framegate project for updates. Select the site ZIP, verify the file list and target, deploy and test the production link. Check the live threshold maximum, ROI, benchmark selectors, installation buttons and keyboard rotation. This project has no automatic Git deployment.

## Incident response

For a suspected wrong result, collect the dimensions, channel layout, strides, ROI, threshold, backend and a minimal synthetic reproducer. Compare scalar and automatic paths and reduce to the smallest failing row. Preserve raw samples before investigating performance. For a broken release, mark the affected version clearly, point users to the previous known-good version and ship a new patch with a regression test.
