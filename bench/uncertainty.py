"""Paired block bootstrap for the extended run. No deletion of outliers."""
import argparse
import json
from pathlib import Path

import numpy as np

from .check import read


def intervals(old, new, rng):
    # Twelve successive rounds preserve the alternating order and all
    # three footage pairs. Sample the same block indices for both builds.
    pair = np.asarray([old, new], dtype=np.float64).reshape(2, 100, 12)
    changes = []
    for _ in range(50):
        indices = rng.integers(0, 100, size=(100, 100))
        data = pair[:, indices, :].reshape(2, 100, 1200)
        data.partition((599, 600, 1139), axis=-1)
        medians = (data[:, :, 599] + data[:, :, 600]) * 0.5
        tails = data[:, :, 1139]
        changes.append(100 * np.stack([medians[1]/medians[0]-1, tails[1]/tails[0]-1], axis=1))
    return np.percentile(np.concatenate(changes), [2.5, 97.5], axis=0).T


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("bench/extended.json"))
    parser.add_argument("--out", type=Path, default=Path("work/intervals.json"))
    args = parser.parse_args()
    report, cases = read(args.data)
    assert report["samples"] == 1200 and report["pairs_only"]
    rng = np.random.default_rng(31415)
    rows = []
    for (w, h, c, scene), row in cases.items():
        m = row["methods"]
        bounds = intervals(m["Previous"]["raw_ns"], m["Framegate"]["raw_ns"], rng)
        if m["Framegate"]["p95_ms"] > m["Previous"]["p95_ms"] or bounds[0, 1] >= 0:
            print(h, c, scene, bounds.round(2).tolist())
        rows.append(dict(w=w, h=h, channels=c, scene=scene,
                         median_pct=bounds[0].round(3).tolist(), p95_pct=bounds[1].round(3).tolist()))
    args.out.write_text(json.dumps(rows, indent=2)+"\n", encoding="utf-8", newline="\n")
    print("Median intervals below zero", sum(row["median_pct"][1] < 0 for row in rows))
    print("p95 intervals above zero", sum(row["p95_pct"][0] > 0 for row in rows))


if __name__ == "__main__":
    main()
