"""Run from repository root with python -m bench.run. No network access."""
import argparse
import ctypes as ct
import hashlib
import importlib.util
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


def load_previous(package):
    """Explicit path to the trusted, unpacked release wheel's framegate directory."""
    name = "previous_framegate"
    if name in sys.modules:
        raise RuntimeError("Use a fresh process for each comparison")
    spec = importlib.util.spec_from_file_location(name, package.resolve() / "__init__.py")
    previous = importlib.util.module_from_spec(spec)
    # Relative imports inside the old package must find its own extension.
    sys.modules[name] = previous
    spec.loader.exec_module(previous)
    if previous.backend != fg.backend or previous.__version__ == fg.__version__:
        raise ValueError("Need a different version with the same backend")
    if previous.binding != fg.binding or fg.binding != "abi3":
        raise ValueError("Both release controls must use the accelerated wheels")
    for module in (fg, previous):
        if module._buffer.address() != ct.cast(module._call, ct.c_void_p).value:
            raise ValueError("The buffer adapter is using the wrong Blood library")
    if previous._buffer.address() == fg._buffer.address():
        raise ValueError("Both adapters resolved to one kernel")
    return previous


def describe(times, scratch):
    ms = statistics.median(times) / 1e6
    return dict(median_ms=ms, p95_ms=sorted(times)[math.ceil(.95*len(times))-1]/1e6,
                fps=1000/ms, scratch_bytes=scratch, raw_ns=times)


def digest(module):
    return hashlib.sha256(Path(module._lib._name).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", type=Path, default=Path("work/bee.hevc"))
    parser.add_argument("--out", type=Path, default=Path("work/results.json"))
    parser.add_argument("--samples", type=int, default=30)
    parser.add_argument("--cpu", required=True)
    parser.add_argument("--previous", type=Path, help="trusted previous framegate package directory")
    parser.add_argument("--core", type=int, help="logical CPU for this process only")
    parser.add_argument("--reverse", action="store_true", help="reverse paired starting order")
    parser.add_argument("--pairs-only", action="store_true", help="long paired confirmation run")
    parser.add_argument("--focused-scenes", action="store_true",
                        help="time all workflows on 1080p BGR still/pan/noise and 720p gray still/patch/HoneyBee")
    args = parser.parse_args()
    if args.focused_scenes and (args.pairs_only or not args.previous):
        parser.error("--focused-scenes needs --previous and all workflows")
    if args.samples < 1 or (args.pairs_only and not args.previous):
        parser.error("positive sample count and a previous package for pairs-only are required")
    proc = psutil.Process()
    if args.core is not None:
        proc.cpu_affinity([args.core])
    previous = load_previous(args.previous) if args.previous else None
    cv.setNumThreads(1)
    frames = decode(args.video)
    rust = load_rust()
    rng = random.Random(31415)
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
    report.update(binding=fg.binding,
                  buffer_sha256=(hashlib.sha256(Path(fg._buffer.__file__).read_bytes()).hexdigest()
                                 if fg._buffer else None),
                  previous_binding=getattr(previous, "binding", "ctypes") if previous else None)
    report.update(core=args.core, reverse=args.reverse, pairs_only=args.pairs_only,
                  binary_sha256=digest(fg), warmups=3, shuffle_seed=31415)
    if previous:
        report.update(previous_version=previous.__version__, previous_sha256=digest(previous),
                      previous_buffer_sha256=hashlib.sha256(
                          Path(previous._buffer.__file__).read_bytes()).hexdigest())
    if args.focused_scenes:
        report.update(focused_scenes=True, rust_binary_sha256=hashlib.sha256(
            Path(rust._name).read_bytes()).hexdigest())
    for w, h in [(1280, 720), (1920, 1080), (3840, 2160)]:
        for c in (1, 3):
            scenes = {(720, 1): ("still", "patch", "HoneyBee"),
                      (1080, 3): ("still", "pan", "noise")}.get((h, c))
            if args.focused_scenes and not scenes:
                continue
            methods, buf = adapters(w, h, c, rust)
            if previous:
                storage = np.empty(5, np.uint64)

                def prior(a, b):
                    result = previous.compare(a, b, T, out=storage)
                    return result.count, *result.rect

            for label, pairs in inputs(w, h, c, frames):
                if args.focused_scenes and label not in scenes:
                    continue
                expected = [methods["OpenCV"][0](*p) for p in pairs]
                order = ["Framegate"] if args.pairs_only else list(methods)
                calls = {k: methods[k][0] for k in order}
                if previous:
                    calls["Previous"] = prior
                ns = {k: [] for k in calls}
                for i in range(-3, args.samples):
                    rng.shuffle(order)
                    j = i % len(pairs)
                    a, b = pairs[j]
                    # Keep the original six-way shuffle. Place the previous release
                    # adjacent to the candidate and balance which runs first.
                    sequence = order.copy()
                    if previous:
                        after = (i + int(args.reverse)) % 2
                        sequence.insert(order.index("Framegate") + after, "Previous")
                    for key in sequence:
                        fn = calls[key]
                        start = time.perf_counter_ns()
                        value = fn(a, b)
                        elapsed = time.perf_counter_ns() - start
                        if value != expected[j]:
                            raise AssertionError((label, w, h, c, key, i, value, expected[j]))
                        if i >= 0:
                            ns[key].append(elapsed)
                results = {}
                for key, times in ns.items():
                    stats = describe(times, 0 if key == "Previous" else methods[key][1])
                    stats["mpix_s"] = w*h/stats["median_ms"]/1000
                    results[key] = stats
                report["cases"].append(dict(w=w, h=h, channels=c, scene=label,
                                             outputs=expected, process_rss_bytes=proc.memory_info().rss,
                                             methods=results))
                args.out.write_text(json.dumps(report, indent=2), encoding="utf-8", newline="\n")
                print(w, c, label, *(f"{k}={v['median_ms']:.3f}" for k,v in results.items()), flush=True)
            rust.release_scratch(buf)
            del methods


if __name__ == "__main__":
    main()
