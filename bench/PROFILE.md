# Where the time went

The [original v0.1.0 run](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.0/bench/results.json) favored Rust wide in 28 of 30 cases. That result compared the full NumPy adapter to a narrow Rust timing shim. No trace of the historical process was captured. To separate likely causes we reran its Windows binary, profiled matched calls and inspected the generated instructions.

## Fixed work versus work per pixel

The public adapter validates shape, strides, ROI, threshold, tile layout and output ownership, marshals the configuration and returns a Result. Rust's shim assumes packed inputs with width divisible by 32. On a 64×4 still grayscale pair the old public call took 17.8 µs versus 3.2 µs with pointers and configuration already bound. Rust's pre-bound call took 2.9 µs. The new public call also took 17.8 µs. Tiny workloads still pay for the same validation.

With pointers bound, the original code remained slower on most 1080p scenes. Each number below is the median of 60 timings in **microseconds**, after six warmups. The same six calls were shuffled each round. The native columns include ctypes dispatch, return handling and reading the five output words. All compared equal to the OpenCV result, with buffers allocated before timing. This separate profile reuses one pair per scene, including only the first HoneyBee pair. See [raw samples](profile.json) and [the harness](profile.py).

| 1080p scene | Old public | Old native | Blocks only | New native | Rust wide native | New public |
|---|---:|---:|---:|---:|---:|---:|
| Gray still | 237.8 | 201.7 | 175.6 | 172.2 | 173.4 | 209.3 |
| Gray patch | 230.7 | 194.3 | 170.0 | 166.2 | 168.3 | 196.6 |
| Gray pan | 264.2 | 224.6 | 178.4 | 170.4 | 260.9 | 206.7 |
| Gray noise | 266.0 | 229.1 | 181.7 | 171.5 | 243.8 | 207.7 |
| Gray HoneyBee | 223.4 | 195.4 | 168.3 | 166.1 | 167.5 | 194.8 |
| BGR still | 956.5 | 888.8 | 695.0 | 668.5 | 701.3 | 754.4 |
| BGR patch | 969.8 | 915.8 | 744.6 | 670.5 | 696.4 | 716.3 |
| BGR pan | 1297.2 | 1224.3 | 967.0 | 826.0 | 1125.5 | 887.0 |
| BGR noise | 1188.5 | 1118.6 | 886.0 | 763.1 | 1004.9 | 817.7 |
| BGR HoneyBee | 1009.6 | 929.1 | 770.0 | 688.1 | 723.1 | 759.2 |

## What changed

1. **Bounds checks and stack traffic.** The original span passed two whole frames and independent offsets to each vector load. In the Windows v3 DLL, the ordinary grayscale loop has eight conditional branches targeting bounds failures before the four loads per 64 pixels. The 32-pixel RGB loop has twelve before six loads. It also updates multiple offsets on the stack. Rust's chunks_exact loop uses fixed-size chunks and lacks those per-load branches. Moving the Blood span out of line and passing two checked, equally sized row slices, then taking complete fixed-size blocks, removes those inner failure branches. Input and output validation, checked slicing and scalar tails remain. With the old mask reduction this change alone lowered the median of the ten per-case native latency ratios by **19.6%** relative to the old native path.
2. **Less work to find bounds.** The RGB loop now skips empty groups of 32 pixels. For hits it counts two disjoint 48-bit groups and retains the first changed byte and final occupied mask. Only the span endpoints need conversion to pixel coordinates. Gray saves the last occupied mask too. The full change lowered the median of those ten ratios by **25.0%** relative to the same baseline. The difference between the two variants is a combined effect, including code generation and layout.
3. **Same vector arithmetic family.** Both Windows AVX2 kernels use paired unsigned saturated subtractions, OR, unsigned min, compare and movemask. Clang folds the new 32-byte threshold expression into the compare pattern. The evidence points to loop overhead and endpoint reduction. It gives no basis for a claim about language speed in general.

The first two items describe assembly inspection and timing experiments. No hardware cache-miss, cycle or branch-misprediction counters were collected. Cache state, OS scheduling and CPU load can dominate small margins. Compare the [full API runs](README.md) when selecting an implementation.

## Reproduce the profile

Use the [benchmark build](README.md) and unpack the old wheel into work/old. The intermediate build uses the v0.1.0 source and [a zero-context patch](blocks.patch) to isolate checked blocks and the span boundary while leaving the arithmetic and reductions intact. PowerShell from a checkout with the release tag and the build tools on PATH:

```powershell
git archive -o work/old-src.zip v0.1.0 native
Expand-Archive work/old-src.zip work/old-src
git apply --unidiff-zero --directory=work/old-src/native bench/blocks.patch
Push-Location work/old-src/native
$env:BLOOD_CPU="x86-64-v3"
blood build framegate --emit cdylib --opt 3 -o ../../blocks.dll
Pop-Location
python -m bench.profile --core 4 --previous work/old/framegate --blocks work/blocks.dll
llvm-objdump -d --no-show-raw-insn work/old/framegate/_v3.dll
llvm-objdump -d --no-show-raw-insn framegate/_v3.dll
llvm-objdump -d --no-show-raw-insn bench/rust/target/release/framegate_comparators.dll
```

Locate the two- and three-mask loops via vpmovmskb. In the released v0.1.0 Windows DLL the gray check sequence starts at RVA 0x44e8 and the BGR sequence at 0x48a6. Addresses vary by toolchain. Use the actual Cargo target directory if overridden.
