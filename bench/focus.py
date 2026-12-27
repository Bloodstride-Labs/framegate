"""Isolate the buffer binding effect on the three 720p grayscale targets."""
import argparse
import ctypes as ct
from hashlib import sha256
import importlib.util
from itertools import permutations
import json
from pathlib import Path
import random
from time import perf_counter_ns

import cv2 as cv
import numpy as np
import psutil

from .profile import public
from .run import T, adapters, decode, describe, digest, fg, inputs, load_rust
from .uncertainty import intervals


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--core", type=int, required=True)
    parser.add_argument("--video", type=Path, default=Path("work/bee.hevc"))
    parser.add_argument("--out", type=Path, default=Path("work/focus.json"))
    args = parser.parse_args()
    if fg.binding != "abi3":
        raise RuntimeError("Build with --buffers or install the cp311-abi3 wheel")
    psutil.Process().cpu_affinity([args.core])
    cv.setNumThreads(1)

    # A second module object isolates the fallback switch. Both Python
    # adapters must call the same loaded Blood function in this process.
    spec = importlib.util.spec_from_file_location("control_framegate", fg.__file__)
    control = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(control)
    control._buffer = None
    control.binding = "ctypes"
    assert ct.cast(control._call, ct.c_void_p).value == fg._buffer.address()

    rust = load_rust()
    frames = decode(args.video)
    rng = random.Random(967)
    conf_rng = np.random.default_rng(31415)
    methods, scratch = adapters(1280, 720, 1, rust)
    report = dict(core=args.core, version=fg.__version__, backend=fg.backend,
                  samples=1200, warmups=6, threshold=T, shuffle_seed=967,
                  binary_sha256=digest(fg),
                  buffer_sha256=sha256(Path(fg._buffer.__file__).read_bytes()).hexdigest(),
                  cases=[])
    try:
        for scene, pairs in inputs(1280, 720, 1, frames):
            if scene not in ("still", "patch", "HoneyBee"):
                continue
            expected = [methods["OpenCV"][0](*p) for p in pairs]
            wide = methods["wide"][0]
            calls = [dict(abi3=public(fg, a, b), ctypes=public(control, a, b),
                          wide=lambda a=a, b=b: wide(a, b)) for a, b in pairs]
            times = {key: [] for key in calls[0]}
            # Every six rounds each method goes first, second and last twice.
            orders = list(permutations(times))
            for i in range(-6, 1200):
                if i % 6 == 0:
                    rng.shuffle(orders)
                j = i % len(pairs)
                for key in orders[i % 6]:
                    call = calls[j][key]
                    start = perf_counter_ns()
                    value = call()
                    elapsed = perf_counter_ns() - start
                    if value != expected[j]:
                        raise AssertionError((scene, key, value, expected[j]))
                    if i >= 0:
                        times[key].append(elapsed)
            rows = {k: describe(v, 0) for k, v in times.items()}
            ci = {k: intervals(times[k], times["abi3"], conf_rng).round(3).tolist()
                  for k in ("ctypes", "wide")}
            report["cases"].append(dict(scene=scene, outputs=expected, methods=rows,
                                        delta_pct_intervals=ci))
            print(scene, {k: round(r["median_ms"] * 1000, 2) for k, r in rows.items()}, ci)
    finally:
        rust.release_scratch(scratch)
    args.out.write_text(json.dumps(report) + "\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    main()
