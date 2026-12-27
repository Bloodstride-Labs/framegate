"""Verify the seven-way comparisons and produce the focused results table."""
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAMES = {"Framegate": "Framegate 0.1.5", "Previous": "Framegate 0.1.4",
         "wide": "Rust wide", "imageproc": "Rust imageproc", "OpenCV": "OpenCV",
         "NumPy": "NumPy", "Scalar": "Framegate scalar"}


def validated():
    trial = json.loads((ROOT / "all-focused.json").read_text())
    original = json.loads((ROOT / "results.json").read_text())
    for key in ("framegate", "binding", "binary_sha256", "previous_version", "previous_sha256",
                "backend", "threshold", "sha256", "opencv", "numpy", "crates"):
        if trial[key] != original[key]:
            raise ValueError(f"Unexpected {key}")
    if trial["samples"] != 1200 or trial["opencv_threads"] != 1 or trial["pairs_only"]:
        raise ValueError("Expected 1,200 samples per workflow on one core")
    expected = {(720,1,s) for s in ("HoneyBee","patch","still")} | {(1080,3,s) for s in ("pan","noise","still")}
    for row in trial["cases"]:
        key = row["h"], row["channels"], row["scene"]
        expected.remove(key)
        control, = (r for r in original["cases"] if (r["h"],r["channels"],r["scene"]) == key)
        if row["w"] != control["w"] or row["outputs"] != control["outputs"] or set(row["methods"]) != NAMES.keys():
            raise ValueError(f"Case mismatch {key}")
        for name, m in row["methods"].items():
            raw = sorted(m["raw_ns"])
            if len(raw) != 1200 or raw[0] <= 0:
                raise ValueError(f"Timing count mismatch {key} {name}")
            median = statistics.median(raw)/1e6
            if (median != m["median_ms"] or raw[1139]/1e6 != m["p95_ms"] or
                not math.isclose(1000/median, m["fps"]) or
                m["scratch_bytes"] != control["methods"][name]["scratch_bytes"]):
                raise ValueError(f"Invalid summary {key} {name}")
    if expected:
        raise ValueError(f"Missing cases {expected}")
    return trial


def write():
    report = validated()
    text = """# Framegate 0.1.5 · Seven workflows on the six focused scenes

Each cell gives the median and p95 in milliseconds per frame pair. Lower is better.
All seven methods ran in the same process on the same inputs, with a reusable output
and scratch buffers. The reference checks cover the changed-pixel count and rectangle
at threshold 12. The scalar path and previous release are internal controls.

| Scene | """ + " | ".join(NAMES.values()) + " |\n|" + "---|" * 8 + "\n"
    for r in report["cases"]:
        label = f"{r['h']}p {'BGR' if r['channels']==3 else 'grayscale'} · {r['scene']}"
        text += f"| {label} | " + " | ".join(
            f"{r['methods'][k]['median_ms']:.4f} / {r['methods'][k]['p95_ms']:.4f}" for k in NAMES) + " |\n"
    text += """
## Reproduce

Use the [release benchmark setup](README.md), the same HoneyBee fixture and the previous
0.1.4 accelerated wheel. Run these commands from the repository root.

```sh
python -m bench.run --focused-scenes --samples 1200 --core 4 --cpu "Intel Core i5-13420H" --previous work/old/framegate --video work/bee.hevc --out bench/all-focused.json
python -m bench.compare_focused
python tools/site.py
```

Windows 11, Intel Core i5-13420H, logical CPU 4, one OpenCV thread. Each scene used
three warmups followed by 1,200 shuffled rounds per method. The previous release ran
adjacent to 0.1.5 with alternating order. P95 uses nearest rank. The process checked all
50,400 timed outputs. Timings include Python dispatch and exclude fixture preparation.
The machine was shared. Compare within a row and keep the older focused and paired runs
separate. Changes in load, method order and cache state can change absolute times.

[Raw nanoseconds, versions and build identifiers](all-focused.json) · [Original 30-case matrix](CASES.md)
"""
    (ROOT / "ALL-FOCUSED.md").write_text(text,encoding="utf8",newline="\n")


if __name__ == "__main__":
    write()
