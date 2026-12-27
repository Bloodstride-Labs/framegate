"""Release comparison with a matched old-binary control and independent confirmation."""
import argparse
import statistics
from pathlib import Path

from .check import read


def delta(case, metric):
    m = case["methods"]
    return 100 * (m["Framegate"][metric] / m["Previous"][metric] - 1)


def flagged(case):
    return delta(case, "median_ms") > 15 or delta(case, "p95_ms") > 25


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path, help="directory containing results, repeat and confirmation JSON")
    parser.add_argument("--table", type=Path)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    runs = [read(args.folder / f"{name}.json") for name in ("results", "repeat", "confirmation", "extended")]
    primary, repeat, confirm, extended = [r for r, _ in runs]
    assert primary["reverse"] is False and repeat["reverse"] is True
    assert not primary["pairs_only"] and not repeat["pairs_only"] and confirm["pairs_only"]
    assert primary["samples"] == repeat["samples"] == 30 and confirm["samples"] >= 180
    assert extended["pairs_only"] and extended["samples"] == 1200 and extended["reverse"]
    assert primary["binary_sha256"] != primary["previous_sha256"]
    for r, cases in runs:
        for key in ("cpu", "core", "os", "sha256", "opencv", "opencv_threads", "numpy", "python",
                    "backend", "framegate", "previous_version", "binary_sha256", "previous_sha256",
                    "threshold", "warmups", "shuffle_seed", "rustc", "rustflags", "crates", "blood", "clang"):
            if r[key] != primary[key]:
                raise ValueError(f"Different controls for {key}")
        for key, case in cases.items():
            if case["outputs"] != runs[0][1][key]["outputs"]:
                raise ValueError(f"Different output in {key}")
            m = case["methods"]
            assert m["Framegate"]["scratch_bytes"] <= m["Previous"]["scratch_bytes"]
    lines = ["# Matched release comparison", "",
             "Each entry compares the candidate with the previous release in the same run. "
             "Negative deltas mean less time. A dagger marks a latency review flag. "
             "The last four columns use 1,200 pairs per case. "
             "See [method and limitations](README.md).", "",
             "| Height | Format | Scene | Run 1 Δ median / p95 | Run 2 Δ median / p95 | "
             "180 Δ median / p95 | 1,200 Δ median / p95 | Previous ms median / p95 | Candidate ms median / p95 | Candidate MiB scratch |",
             "|---:|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    overall = []
    for report, cases in runs:
        ds = [delta(c, "median_ms") for c in cases.values()]
        tails = [delta(c, "p95_ms") for c in cases.values()]
        overall.append(statistics.median(ds))
        print(f"{report['samples']} samples, reverse={report['reverse']}, "
              f"{sum(d<0 for d in ds)} lower medians, median delta {overall[-1]:+.2f}%, "
              f"median p95 delta {statistics.median(tails):+.2f}%, "
              f"{sum(map(flagged, cases.values()))} review flags")
    for key in runs[0][1]:
        _, h, c, scene = key
        cells = [f"{h}p", "Gray" if c == 1 else "BGR", scene]
        for _, cases in runs:
            row = cases[key]
            cells.append(f"{delta(row, 'median_ms'):+.1f}% / {delta(row, 'p95_ms'):+.1f}%" +
                         (" †" if flagged(row) else ""))
        for name in ("Previous", "Framegate"):
            stats = row["methods"][name]
            cells.append(f"{stats['median_ms']:.3f} / {stats['p95_ms']:.3f}")
        cells.append(f"{stats['scratch_bytes']/1048576:.2f}")
        lines.append("| " + " | ".join(cells) + " |")
    if args.table:
        args.table.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    # The original project limits apply to the extended measurement. Retain
    # and label all shorter-run flags, including the trigger for this rerun.
    issues = [key for key, case in runs[-1][1].items() if flagged(case)]
    if issues:
        print("Investigate confirmation flags", issues)
    if args.strict and (issues or max(overall) >= 0):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
