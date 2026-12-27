"""Measure adapter overhead and matched native calls on the same data."""
import argparse
import ctypes as ct
import hashlib
import json
from pathlib import Path
import random
import statistics
from time import perf_counter_ns

import cv2 as cv
import numpy as np
import psutil

from .run import T, adapters, decode, digest, fg, inputs, load_previous, load_rust


def bound(library, a, b):
    """Prepare ctypes arguments before timing but include the native call and result read."""
    h, w = a.shape[:2]
    c = 1 if a.ndim == 2 else a.shape[2]
    out = (ct.c_uint64 * 5)()
    if hasattr(library, "fg_compare"):
        call = library.fg_compare
        call.argtypes, call.restype = fg._call.argtypes, fg._call.restype
        cfg = (ct.c_uint64 * 13)(w, h, c, w*c, w*c, 0, 0, w, h, T, 0, 0, 0)
        args = a.ctypes.data, a.nbytes, b.ctypes.data, b.nbytes, cfg, 13, out, 5
        status = 1
    else:
        call = library.measure
        args = a.ctypes.data, b.ctypes.data, w, h, c, T, None, out
        status = None

    def run():
        if call(*args) != status:
            raise RuntimeError("Native call failed")
        return tuple(out)
    return run


def public(module, a, b):
    out = np.empty(5, np.uint64)

    def run():
        result = module.compare(a, b, T, out=out)
        return result.count, *result.rect
    return run


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--core", type=int, required=True)
    parser.add_argument("--previous", type=Path, required=True)
    parser.add_argument("--blocks", type=Path, help="optional intermediate Blood build")
    parser.add_argument("--video", type=Path, default=Path("work/bee.hevc"))
    parser.add_argument("--out", type=Path, default=Path("work/profile.json"))
    args = parser.parse_args()
    psutil.Process().cpu_affinity([args.core])
    cv.setNumThreads(1)
    previous = load_previous(args.previous)
    blocks = ct.CDLL(str(args.blocks.resolve())) if args.blocks else None
    frames, rust = decode(args.video), load_rust()
    rng = random.Random(967)
    report = dict(core=args.core, binary_sha256=digest(fg), previous_sha256=digest(previous),
                  samples=60, warmups=6, threshold=T, cases=[])
    if args.blocks:
        report["blocks_sha256"] = hashlib.sha256(args.blocks.read_bytes()).hexdigest()
    for w, h in [(64, 4), (1920, 1080)]:
        for c in (1, 3):
            methods, scratch = adapters(w, h, c, rust)
            for scene, pairs in inputs(w, h, c, frames):
                if w == 64 and scene != "still":
                    continue
                # Single cached pair per scene. Use the first pair for footage.
                a, b = pairs[0]
                expected = methods["OpenCV"][0](a, b)
                calls = {"old_api": public(previous, a, b), "old_bound": bound(previous._lib, a, b),
                         "new_api": public(fg, a, b), "new_bound": bound(fg._lib, a, b),
                         "wide_bound": bound(rust, a, b)}
                if blocks:
                    calls["blocks_bound"] = bound(blocks, a, b)
                names = list(calls)
                times = {k: [] for k in names}
                for i in range(-report["warmups"], report["samples"]):
                    rng.shuffle(names)
                    for name in names:
                        fn = calls[name]
                        start = perf_counter_ns()
                        result = fn()
                        dt = perf_counter_ns() - start
                        if result != expected:
                            raise AssertionError((name, scene, expected, result))
                        if i >= 0:
                            times[name].append(dt)
                report["cases"].append(dict(w=w, h=h, channels=c, scene=scene,
                                            output=expected, raw_ns=times))
                print(w, c, scene, {k: round(statistics.median(v)/1000, 1)
                                    for k, v in times.items()}, flush=True)
            rust.release_scratch(scratch)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
