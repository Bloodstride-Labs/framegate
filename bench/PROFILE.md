# 720p grayscale call overhead

[Issue #7](https://github.com/Bloodstride-Labs/framegate/issues/7) · [Full call profiles](CALLS.md) · [Raw focused timings](focus.json) · [Release comparison](PAIRED.md)

## What changed

The [v0.1.2 measurements](https://github.com/Bloodstride-Labs/framegate/blob/v0.1.2/bench/PROFILE.md) favored the Rust wide wrapper in both full runs on three 1280×720 grayscale workloads. In a fresh [pre-change profile](before.json), pre-binding Framegate's arguments reduced its still-frame median from 82.3 to 67.0 µs. The pre-bound Rust call took 67.3 µs. Patch and HoneyBee showed similar patterns. Replacing the scan itself offered little room on those inputs. Experimental full-row and equality-check variants did not consistently improve all three workloads, so we left them out.

The optional [CPython extension](../bindings/buffer.c) holds validated buffer views across the native call, builds the 13 layout words on the stack and returns the global record in one call. This avoids repeated Python-level shape checks, ctypes address creation and argument marshalling on eligible frames. Python still returns the same Result. It uses the [CPython stable buffer ABI](https://docs.python.org/3/c-api/buffer.html#c.Py_buffer) available from 3.11. The C adapter reads metadata and output words. The [Blood kernel](../native/lib.blood) does all pixel processing. Its source, exported header and browser module match v0.1.2. The locally rebuilt Windows v3 DLL has a different file hash but identical disassembled instructions using LLVM 20.1.8 with `-d --no-show-raw-insn`.

## Isolating the binding

The [focused experiment](focus.py) uses two independent Python module objects and verifies that both resolve to the same loaded Blood entry point. One calls through the new adapter and the other through the existing ctypes path. The third workflow is the unchanged Rust benchmark shim. It assumes packed widths divisible by 32. All three workflows get the same input pair and their own reusable output. Each block of six rounds uses all six method orders, shuffled with seed 967. After six warmups per case, all 10,800 timed calls returned exactly the OpenCV count and coordinates. Timings include Python dispatch and result construction.

| 720p grayscale | 0.1.3 abi3 | 0.1.3 ctypes | Rust wide | Median change vs ctypes | Median change vs wide |
|---|---:|---:|---:|---:|---:|
| Still | 73.4 / 89.9 | 88.35 / 114.0 | 80.9 / 100.1 | −16.9% | −9.3% |
| Local patch | 75.1 / 90.1 | 89.3 / 112.7 | 82.0 / 98.1 | −15.9% | −8.4% |
| HoneyBee | 79.3 / 105.3 | 95.2 / 128.0 | 87.8 / 117.1 | −16.7% | −9.7% |

Times are median / p95 in microseconds over 1,200 rounds per case on one logical performance CPU of a Windows i5-13420H laptop. The paired block bootstrap intervals for the median changes versus Rust were −9.6% to −9.1%, −8.7% to −8.3% and −10.3% to −9.3%, respectively. See [the samples and interval endpoints](focus.json) and [method](README.md). Each interval is per case. This comparison is specific to the public Python calls and the Rust timing wrapper. It does not estimate a standalone language or kernel speed ratio.

## Cross-checking the full workflows

The first full run gave the following medians for abi3 / Rust wide in µs. The reverse run flips the order of Framegate and the released v0.1.2 wheel inside the same six-way shuffle. The longer release check compares against v0.1.2 only. Cache pressure differs substantially between the three experiments. Compare methods within the same run.

| 720p grayscale | First run | Reverse run | 1,200-pair median change vs v0.1.2 | 1,200-pair p95 change vs v0.1.2 |
|---|---:|---:|---:|---:|
| Still | 120.0 / 150.6 | 110.4 / 138.4 | −16.1% | −18.3% |
| Local patch | 109.45 / 127.85 | 114.5 / 137.55 | −14.5% | −15.0% |
| HoneyBee | 120.75 / 207.1 | 96.55 / 139.45 | −14.4% | −20.3% |

The separate [60-round profile](profile.json) times both public calls, the two pre-bound native calls, and the Rust wrapper and pre-bound entry point. The 64×4 grayscale control dropped from 11.1 to 2.8 µs through the public adapter. The pre-bound calls both took 3.0 µs. This control exposes fixed costs and includes ctypes dispatch for both pre-bound calls. It is not a pure kernel timer.

## Reproduce

Use the [benchmark build and footage instructions](README.md). Select an available logical CPU on the test machine. Check `framegate.binding` is `abi3`. The focus test requires the extension. The pre-change capture uses the same four calls as the baseline-only mode, on the 64×4 grayscale control and five grayscale 720p cases, with 180 rounds after six warmups.

```powershell
python -m bench.profile --core 4 --previous work/old/framegate --baseline-only --samples 180 --gray720 --out work/before.json
python -m bench.profile --core 4 --previous work/old/framegate --out work/profile.json
python -m bench.focus --core 4 --out work/focus.json
```
