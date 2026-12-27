"""Balanced BGR pan and noise comparison with exact-output checks."""
import argparse
import hashlib
import itertools
import json
from pathlib import Path
import random
from time import perf_counter_ns

import cv2 as cv
import numpy as np
import psutil

from .profile import public
from .run import T, adapters, decode, describe, digest, fg, inputs, load_previous, load_rust
from .uncertainty import intervals

# Counts and bounds from the unchanged 0.1.4 input generator and fixture.
EXPECTED = {"pan": (1653975, 0, 0, 1920, 1080), "noise": (1170255, 0, 0, 1920, 1080)}


def coverage(a, b):
    """Structural profile outside timing, independent of Framegate's output."""
    hits = cv.absdiff(a, b).max(axis=2) > T
    occupied = hits.reshape(-1, 64).any(axis=1)
    both = np.maximum.accumulate(hits[:, 0]) & np.maximum.accumulate(hits[:, -1])
    return dict(active_blocks=int(occupied.sum()), blocks=occupied.size,
                rows_to_both_edges=int(np.flatnonzero(both)[0])+1 if both.any() else None)


def measure(a, b, previous, methods, rng, conf_rng, scene):
    expected = methods["OpenCV"][0](a, b)
    if expected != EXPECTED[scene]:
        raise AssertionError((scene, expected))
    wide = methods["wide"][0]
    calls = {"Framegate": public(fg, a, b), "Previous": public(previous, a, b),
             "wide": lambda: wide(a, b)}
    ns = {k: [] for k in calls}
    orders = list(itertools.permutations(calls))
    # Every six rounds each method goes first, second and last twice.
    for i in range(-6, 1200):
        if i % 6 == 0:
            rng.shuffle(orders)
        for key in orders[i % 6]:
            call = calls[key]
            start = perf_counter_ns()
            value = call()
            dt = perf_counter_ns() - start
            if value != expected:
                raise AssertionError((scene, key, i, value, expected))
            if i >= 0:
                ns[key].append(dt)
    stats = {k: describe(values, 0) for k, values in ns.items()}
    ci = {k: intervals(ns[k], ns["Framegate"], conf_rng).round(3).tolist()
          for k in ("Previous", "wide")}
    return dict(scene=scene, offsets=[a.ctypes.data % 64, b.ctypes.data % 64],
                output=expected, methods=stats, coverage=coverage(a, b), delta_pct_intervals=ci)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--core", type=int, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--video", type=Path, default=Path("work/bee.hevc"))
    parser.add_argument("--out", type=Path, default=Path("work/motion.json"))
    parser.add_argument("--seed", type=int, default=967)
    args = parser.parse_args()
    psutil.Process().cpu_affinity([args.core])
    cv.setNumThreads(1)
    previous = load_previous(args.previous)
    frames = decode(args.video)
    rust = load_rust()
    methods, scratch = adapters(1920, 1080, 3, rust)
    rng = random.Random(args.seed)
    conf_rng = np.random.default_rng(31415)
    report = dict(core=args.core, backend=fg.backend, threshold=T, warmups=6, samples=1200,
                  shuffle_seed=args.seed, w=1920, h=1080, channels=3,
                  framegate=fg.__version__, previous_version=previous.__version__,
                  binary_sha256=digest(fg), previous_sha256=digest(previous), cases=[])
    for prefix, module in [("", fg), ("previous_", previous)]:
        report[prefix+"binding"] = module.binding
        report[prefix+"buffer_sha256"] = hashlib.sha256(
            Path(module._buffer.__file__).read_bytes()).hexdigest()
    try:
        for scene, pairs in inputs(1920, 1080, 3, frames):
            if scene not in EXPECTED:
                continue
            case = measure(*pairs[0], previous, methods, rng, conf_rng, scene)
            report["cases"].append(case)
            print(scene, case["coverage"], {k: (m["median_ms"], m["p95_ms"])
                  for k, m in case["methods"].items()}, case["delta_pct_intervals"], flush=True)
    finally:
        rust.release_scratch(scratch)
    args.out.write_text(json.dumps(report)+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
