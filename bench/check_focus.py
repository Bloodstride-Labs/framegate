"""Check the three focused timings and the identity of each benchmarked build."""
import json
import math
from pathlib import Path
import statistics

from .check import read


def verify(folder):
    focus = json.loads((folder / "focus.json").read_text())
    assert focus["samples"] == 1200 and len(focus["cases"]) == 3
    assert {c["scene"] for c in focus["cases"]} == {"still", "patch", "HoneyBee"}
    for name in ("results", "repeat", "confirmation", "extended"):
        report, cases = read(folder / (name + ".json"))
        assert report["binding"] == "abi3" and report["previous_binding"] == "ctypes"
        assert focus["version"] == report["framegate"]
        for key in ("core", "threshold", "backend", "binary_sha256", "buffer_sha256"):
            assert report[key] == focus[key], key
        for entry in focus["cases"]:
            full = cases[1280, 720, 1, entry["scene"]]
            assert full["outputs"] == entry["outputs"]
    for entry in focus["cases"]:
        assert set(entry["methods"]) == {"abi3", "ctypes", "wide"}
        for m in entry["methods"].values():
            times = m["raw_ns"]
            assert len(times) == focus["samples"] and min(times) > 0
            assert m["median_ms"] == statistics.median(times) / 1e6
            assert m["p95_ms"] == sorted(times)[math.ceil(.95 * len(times)) - 1] / 1e6
            assert m["fps"] == 1000 / m["median_ms"]
            assert m["scratch_bytes"] == 0
    print("Checked focused timings, outputs and binary identities")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
