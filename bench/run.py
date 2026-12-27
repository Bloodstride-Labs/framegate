"""Run from repository root with python -m bench.run. No network access."""
import argparse
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time
import tomllib

import cv2 as cv
import numpy as np
import psutil
import framegate as fg

URL = "https://ultravideo.fi/video/HoneyBee_3840x2160_120fps_420_8bit_HEVC_RAW.hevc"
DIGEST = "e2cdd709ff0e8df51c4c0a639ce32bb975f4a26e116115b62fcc6f840c5b62a1"
LABELS = ("still", "patch", "pan", "noise", "HoneyBee")
T = 12


def decode(path):
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Unexpected video. See bench/README.md")
    stream = cv.VideoCapture(str(path))
    frames = []
    for k in range(25):
        ok, frame = stream.read()
        assert ok and frame.shape == (2160, 3840, 3)
        if k in (0, 1, 12, 13, 23, 24):
            frames.append(frame)
    stream.release()
    return frames


def inputs(w, h, c, frames):
    def resize(frame):
        f = cv.resize(frame, (w, h), interpolation=cv.INTER_AREA)
        return f if c == 3 else cv.cvtColor(f, cv.COLOR_BGR2GRAY)
    shots = list(map(resize, frames))
    a = shots[0]
    yield "still", [(a, a.copy())]
    b = a.copy()
    b[h//4:h//3, w//3:w//2] ^= 255
    yield "patch", [(a, b)]
    yield "pan", [(a, np.roll(a, (5, 17), (0, 1)))]
    noise = np.random.default_rng(139).integers(-16, 17, a.shape, np.int16)
    yield "noise", [(a, np.clip(a + noise, 0, 255).astype(np.uint8))]
    yield "HoneyBee", list(zip(shots[::2], shots[1::2]))


def adapters(w, h, c, rust):
    shape = (h, w) if c == 1 else (h, w, 3)
    out = np.empty(5, np.uint64)
    def blood(a, b, scalar=False):
        result = fg.compare(a, b, T, out=out, scalar=scalar)
        return result.count, *result.rect

    diff = np.empty(shape, np.uint8)
    mask = np.empty((h, w), np.uint8)
    tmp = np.empty_like(mask) if c == 3 else None
    def opencv(a, b):
        cv.absdiff(a, b, dst=diff)
        if c == 3:
            cv.extractChannel(diff, 0, dst=mask)
            for k in (1, 2):
                cv.extractChannel(diff, k, dst=tmp)
                cv.max(mask, tmp, dst=mask)
        cv.threshold(diff if c == 1 else mask, T, 255, cv.THRESH_BINARY, dst=mask)
        return cv.countNonZero(mask), *cv.boundingRect(mask)

    # Widen before subtraction. For BGR, reduce channels using two pairwise maxima.
    d = np.empty(shape, np.int16)
    hit = np.empty((h, w), bool)
    cols, rows = np.empty(w, bool), np.empty(h, bool)
    peak = np.empty((h, w), np.int16) if c == 3 else d
    def numpy(a, b):
        np.subtract(a, b, out=d, dtype=np.int16)
        np.abs(d, out=d)
        if c == 3:
            np.maximum(d[..., 0], d[..., 1], out=peak)
            np.maximum(peak, d[..., 2], out=peak)
        np.greater(peak, T, out=hit)
        n = np.count_nonzero(hit)
        if not n:
            return (0,)*5
        np.any(hit, axis=0, out=cols)
        np.any(hit, axis=1, out=rows)
        x, y = int(cols.argmax()), int(rows.argmax())
        return n, x, y, w-int(cols[::-1].argmax())-x, h-int(rows[::-1].argmax())-y

    buf = rust.scratch(w, h)
    result = (ct.c_uint64 * 5)()
    def native(a, b, buf=None):
        rust.measure(a.ctypes.data, b.ctypes.data, w, h, c, T, buf, result)
        return tuple(result)
    return ({
        "Framegate": (blood, 0),
        "Scalar": (lambda a, b: blood(a, b, True), 0),
        "OpenCV": (opencv, diff.nbytes + mask.nbytes + (tmp.nbytes if c == 3 else 0)),
        "NumPy": (numpy, d.nbytes + hit.nbytes + w + h + (peak.nbytes if c == 3 else 0)),
        "imageproc": (lambda a, b: native(a, b, buf), w*h),
        "wide": (native, 0),
    }, buf)


def load_rust():
    target = Path(os.environ.get("CARGO_TARGET_DIR", "bench/rust/target"))
    name = "framegate_comparators.dll" if sys.platform == "win32" else "libframegate_comparators.so"
    lib = ct.CDLL(str((target / "release" / name).resolve()))
    p, size = ct.c_void_p, ct.c_size_t
    lib.measure.argtypes = [p, p, size, size, size, ct.c_uint8, p, p]
    lib.measure.restype = None
    lib.scratch.argtypes = [ct.c_uint32, ct.c_uint32]
    lib.scratch.restype = p
    lib.release_scratch.argtypes = [p]
    lib.release_scratch.restype = None
    return lib


def version(cmd):
    return subprocess.check_output(cmd.split(), text=True).splitlines()[0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=Path, default=Path("work/bee.hevc"))
    parser.add_argument("--out", type=Path, default=Path("work/results.json"))
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--cpu", required=True)
    args = parser.parse_args()
    cv.setNumThreads(1)
    frames = decode(args.video)
    rust = load_rust()
    rng = random.Random(31415)
    proc = psutil.Process()
    crates = tomllib.loads(Path("bench/rust/Cargo.lock").read_text())["package"]
    report = dict(cpu=args.cpu, os=platform.platform(), ram_bytes=psutil.virtual_memory().total,
                  logical_cpus=psutil.cpu_count(), cores=psutil.cpu_count(logical=False),
                  python=platform.python_version(), numpy=np.__version__, opencv=cv.__version__,
                  opencv_threads=cv.getNumThreads(), features=cv.getCPUFeaturesLine(),
                  rustc=version("rustc -V"), rustflags=os.environ.get("RUSTFLAGS", ""),
                  crates={x["name"]: x["version"] for x in crates
                          if x["name"] in ("image", "imageproc", "wide")},
                  blood=version("blood --version"), clang=version("clang --version"),
                  framegate=fg.__version__, backend=fg.backend, threshold=T,
                  footage=URL, sha256=DIGEST, samples=args.samples, cases=[])
    for w, h in [(1280, 720), (1920, 1080), (3840, 2160)]:
        for c in (1, 3):
            methods, buf = adapters(w, h, c, rust)
            for label, pairs in inputs(w, h, c, frames):
                expected = [methods["OpenCV"][0](*p) for p in pairs]
                ns = {k: [] for k in methods}
                order = list(methods)
                for i in range(-3, args.samples):
                    rng.shuffle(order)
                    j = i % len(pairs)
                    a, b = pairs[j]
                    for key in order:
                        fn = methods[key][0]
                        start = time.perf_counter_ns()
                        value = fn(a, b)
                        elapsed = time.perf_counter_ns() - start
                        if value != expected[j]:
                            raise AssertionError((label, w, h, c, key, i, value, expected[j]))
                        if i >= 0:
                            ns[key].append(elapsed)
                results = {}
                for key, times in ns.items():
                    ms = statistics.median(times)/1e6
                    results[key] = dict(median_ms=ms, p95_ms=sorted(times)[math.ceil(.95*len(times))-1]/1e6,
                                        fps=1000/ms, mpix_s=w*h/ms/1000, scratch_bytes=methods[key][1],
                                        raw_ns=times)
                report["cases"].append(dict(w=w, h=h, channels=c, scene=label,
                                             outputs=expected, process_rss_bytes=proc.memory_info().rss,
                                             methods=results))
                args.out.write_text(json.dumps(report, indent=2), encoding="utf-8")
                print(w, c, label, *(f"{k}={v['median_ms']:.3f}" for k,v in results.items()), flush=True)
            rust.release_scratch(buf)
            del methods


if __name__ == "__main__":
    main()
