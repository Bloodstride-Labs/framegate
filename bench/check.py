"""Check raw timings and compare paired runs. No network, dependencies or imports from the kernel."""
import argparse
import json
from pathlib import Path
import math
import statistics

SCENES = {"still", "patch", "pan", "noise", "HoneyBee"}
METHODS = {"Framegate", "Scalar", "OpenCV", "NumPy", "imageproc", "wide"}


def read(path):
    report = json.loads(path.read_text())
    cases = {}
    for r in report["cases"]:
        key = (r["w"], r["h"], r["channels"], r["scene"])
        assert key not in cases
        cases[key] = r
        methods = {"Framegate"} if report.get("pairs_only") else METHODS
        if report.get("previous_version"):
            methods = methods | {"Previous"}
        assert set(r["methods"]) == methods
        assert len(r["outputs"]) == (3 if r["scene"] == "HoneyBee" else 1)
        for count, x, y, w, h in r["outputs"]:
            assert 0 <= count <= w*h and 0 <= x <= x+w <= r["w"] and 0 <= y <= y+h <= r["h"]
            if not count:
                assert x == y == w == h == 0
        for m in r["methods"].values():
            raw = m["raw_ns"]
            assert len(raw) == report["samples"] and min(raw) > 0
            assert m["median_ms"] == statistics.median(raw) / 1e6
            assert m["p95_ms"] == sorted(raw)[math.ceil(.95 * len(raw))-1] / 1e6
            assert m["fps"] == 1000 / m["median_ms"]
            assert m["mpix_s"] == key[0] * key[1] / m["median_ms"] / 1000
            assert m["scratch_bytes"] >= 0
    assert set(cases) == {(w, h, c, label) for label in SCENES for c in [1, 3]
                          for w, h in [(1280,720), (1920,1080), (3840,2160)]}
    return report, cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--baseline", type=Path, default=Path("bench/results.json"))
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--table", type=Path)
    args = parser.parse_args()
    base, old = read(args.baseline)
    candidate, new = read(args.candidate)
    for name in ("threshold", "sha256", "cpu", "backend", "opencv_threads", "samples", "core"):
        if base.get(name) != candidate.get(name):
            raise ValueError(f"Incompatible {name}")
    if base.get("pairs_only") or candidate.get("pairs_only"):
        parser.error("use bench.gate for paired confirmation files")
    lines = ["# Per-case results", "",
             "The primary run gives median / p95 in milliseconds. Repeat columns show the percentage change in Framegate latency on the same build. Positive means slower. See [the protocol](README.md).", "",
             "| Pixels | Format | Scene | Framegate | Scalar | OpenCV | NumPy | imageproc | wide | Repeat median | Repeat p95 |",
             "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    flags = []
    for key, case in old.items():
        if case["outputs"] != new[key]["outputs"]:
            raise ValueError(f"Output drift for {key}")
        a = case["methods"]["Framegate"]
        b = new[key]["methods"]["Framegate"]
        md, tail = (100 * (b[n] / a[n] - 1) for n in ("median_ms","p95_ms"))
        if md > 15 or tail > 25 or a["scratch_bytes"] < b["scratch_bytes"]:
            flags.append((key, md, tail))
        w, h, c, label = key
        cells = [f"{w}×{h}", "Gray" if c == 1 else "BGR", label]
        for name in ("Framegate", "Scalar", "OpenCV", "NumPy", "imageproc", "wide"):
            m = case["methods"][name]
            cells.append(f"{m['median_ms']:.3f} / {m['p95_ms']:.3f}")
        cells += [f"{md:+.1f}%", f"{tail:+.1f}%"]
        lines.append("| " + " | ".join(cells) + " |")
    print(f"Validated {len(old)} paired cases. Review flags: {len(flags)}")
    for key, md, tail in flags:
        print(key, f"median {md:+.1f}%, p95 {tail:+.1f}%")
    if args.table:
        args.table.write_text("\n".join(lines)+"\n", encoding="utf-8", newline="\n")
    if flags and args.strict:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
