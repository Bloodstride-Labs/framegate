"""Order-balanced 1080p BGR still-frame measurements. No same-array comparisons."""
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


def at_offset(frame, offset):
    backing = np.empty(frame.nbytes + 64, np.uint8)
    start = (offset - backing.ctypes.data) % 64
    result = backing[start:start + frame.nbytes].reshape(frame.shape)
    np.copyto(result, frame)
    return result


def measure(a, b, previous, methods, rng, samples):
    if np.may_share_memory(a, b):
        raise ValueError("The input allocations must be independent")
    expected = methods["OpenCV"][0](a, b)
    assert expected == (0, 0, 0, 0, 0)
    wide = methods["wide"][0]
    calls = {"Framegate": public(fg, a, b), "Previous": public(previous, a, b),
             "wide": lambda: wide(a, b)}
    ns = {key: [] for key in calls}
    orders = list(itertools.permutations(calls))
    for i in range(-6, samples):
        if i % 6 == 0:
            rng.shuffle(orders)
        for key in orders[i % 6]:
            fn = calls[key]
            start = perf_counter_ns()
            result = fn()
            dt = perf_counter_ns() - start
            if result != expected:
                raise AssertionError((key, i, result, expected))
            if i >= 0:
                ns[key].append(dt)
    stats = {k: describe(times, 0) for k, times in ns.items()}
    return dict(offsets=[a.ctypes.data % 64, b.ctypes.data % 64],
                samples=samples, output=expected, methods=stats)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--core", type=int, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--video", type=Path, default=Path("work/bee.hevc"))
    parser.add_argument("--out", type=Path, default=Path("work/still.json"))
    parser.add_argument("--long-offsets", action="store_true",
                        help="also take 1,200 samples at each controlled alignment")
    args = parser.parse_args()
    psutil.Process().cpu_affinity([args.core])
    cv.setNumThreads(1)
    previous = load_previous(args.previous)
    frames = decode(args.video)
    rust = load_rust()
    methods, scratch = adapters(1920, 1080, 3, rust)
    rng = random.Random(967)
    conf_rng = np.random.default_rng(31415)
    report = dict(core=args.core, backend=fg.backend, threshold=T, warmups=6, shuffle_seed=967,
                  w=1920, h=1080, channels=3, framegate=fg.__version__,
                  previous_version=previous.__version__, binary_sha256=digest(fg),
                  previous_sha256=digest(previous), cases=[])
    for prefix, module in [("", fg), ("previous_", previous)]:
        report[prefix + "binding"] = module.binding
        report[prefix + "buffer_sha256"] = hashlib.sha256(
            Path(module._buffer.__file__).read_bytes()).hexdigest()
    try:
        label, pairs = next(inputs(1920, 1080, 3, frames))
        assert label == "still"
        a, b = pairs[0]
        for layout in (None, (0, 0), (16, 16), (32, 0), (48, 16), (1, 33)):
            pair = (a, b) if layout is None else (at_offset(a, layout[0]), at_offset(b, layout[1]))
            rounds = 1200 if layout is None or args.long_offsets else 180
            case = measure(*pair, previous, methods, rng, rounds)
            case["layout"] = "original" if layout is None else "offset"
            report["cases"].append(case)
            print(case["layout"], case["offsets"],
                  {k: round(m["median_ms"], 5) for k, m in case["methods"].items()}, flush=True)
        main_times = report["cases"][0]["methods"]
        report["delta_pct_intervals"] = {
            k: intervals(main_times[k]["raw_ns"], main_times["Framegate"]["raw_ns"],
                         conf_rng).round(3).tolist() for k in ("Previous", "wide")}
        print(report["delta_pct_intervals"])
    finally:
        rust.release_scratch(scratch)
    args.out.write_text(json.dumps(report) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
