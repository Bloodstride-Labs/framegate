"""Check focused timings, buffer alignment and the identity of both releases."""
import json
import math
from pathlib import Path
import statistics

from .check import read


def check_times(entry, samples, methods):
    assert set(entry["methods"]) == methods
    for m in entry["methods"].values():
        times = m["raw_ns"]
        assert len(times) == samples and min(times) > 0
        assert m["median_ms"] == statistics.median(times) / 1e6
        assert m["p95_ms"] == sorted(times)[math.ceil(.95 * len(times)) - 1] / 1e6
        assert m["fps"] == 1000 / m["median_ms"]
        assert m["scratch_bytes"] == 0


def verify(folder):
    focus = json.loads((folder / "focus.json").read_text())
    assert focus["samples"] == 1200 and len(focus["cases"]) == 3
    assert {c["scene"] for c in focus["cases"]} == {"still", "patch", "HoneyBee"}
    still = json.loads((folder / "still.json").read_text())
    assert (still["w"], still["h"], still["channels"]) == (1920, 1080, 3)
    assert len(still["cases"]) == 6
    assert still["cases"][0]["layout"] == "original"
    assert [r["offsets"] for r in still["cases"][1:]] == [
        [0, 0], [16, 16], [32, 0], [48, 16], [1, 33]]
    for i, entry in enumerate(still["cases"]):
        assert entry["output"] == [0] * 5
        check_times(entry, 1200 if i == 0 else 180, {"Framegate", "Previous", "wide"})
    alignment = json.loads((folder / "alignment.json").read_text())
    assert len(alignment["cases"]) == len(still["cases"])
    for i, case in enumerate(alignment["cases"]):
        if i > 0:
            assert case["offsets"] == still["cases"][i]["offsets"]
        assert case["output"] == [0] * 5
        check_times(case, 1200, {"Framegate", "Previous", "wide"})
    for name in ("results", "repeat", "confirmation", "extended"):
        report, cases = read(folder / (name + ".json"))
        assert report["binding"] == report["previous_binding"] == "abi3"
        for key in ("core", "threshold", "framegate", "previous_version", "backend",
                    "binary_sha256", "buffer_sha256", "previous_sha256", "previous_buffer_sha256"):
            assert report[key] == still[key] == alignment[key], key
        assert report["previous_buffer_sha256"] != report["buffer_sha256"]
        assert cases[1920, 1080, 3, "still"]["outputs"] == [still["cases"][0]["output"]]
        assert focus["version"] == report["framegate"]
        for key in ("core", "threshold", "backend", "binary_sha256", "buffer_sha256"):
            assert report[key] == focus[key], key
        for entry in focus["cases"]:
            full = cases[1280, 720, 1, entry["scene"]]
            assert full["outputs"] == entry["outputs"]
    for entry in focus["cases"]:
        check_times(entry, 1200, {"abi3", "ctypes", "wide"})
    print("Checked focused timings, outputs and binary identities")


if __name__ == "__main__":
    verify(Path(__file__).resolve().parent)
