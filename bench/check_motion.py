"""Recompute the targeted comparison from the saved 1,200-round samples."""
import argparse
import json
from pathlib import Path

import numpy as np

from .check import read
from .check_focus import check_times
from .uncertainty import intervals


def verify(folder, name, seed):
    reference, cases = read(folder / "results.json")
    data = json.loads((folder / name).read_text())
    for key in ("core", "backend", "threshold", "framegate", "previous_version",
                "binary_sha256", "buffer_sha256", "previous_sha256", "previous_buffer_sha256"):
        assert reference[key] == data[key], key
    assert data["binding"] == data["previous_binding"] == "abi3"
    assert (data["w"], data["h"], data["channels"]) == (1920, 1080, 3)
    assert (data["shuffle_seed"], data["warmups"], data["samples"]) == (seed, 6, 1200)
    assert [case["scene"] for case in data["cases"]] == ["pan", "noise"]
    rng = np.random.default_rng(31415)
    for case, active, rows in zip(data["cases"], (32399, 32400), (1, 8)):
        check_times(case, 1200, {"Framegate", "Previous", "wide"})
        assert cases[1920, 1080, 3, case["scene"]]["outputs"] == [case["output"]]
        assert case["coverage"] == dict(active_blocks=active, blocks=32400, rows_to_both_edges=rows)
        methods = case["methods"]
        for key in ("Previous", "wide"):
            bounds = intervals(methods[key]["raw_ns"], methods["Framegate"]["raw_ns"], rng)
            assert bounds.round(3).tolist() == case["delta_pct_intervals"][key]
    print(f"Verified {name} outputs, measurements, paired intervals and binary hashes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--single", action="store_true", help="only verify the first focused run")
    args = parser.parse_args()
    verify(args.folder, "motion.json", 967)
    if not args.single:
        verify(args.folder, "motion-repeat.json", 1791)
