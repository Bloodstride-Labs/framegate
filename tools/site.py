"""Prepare a browser-upload folder. No deployment API is used."""
import json
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
site = root / "site"


def cases(name):
    rows = json.loads((root / "bench" / name).read_text())["cases"]
    for row in rows:
        for method in row["methods"].values():
            del method["raw_ns"]
    return rows


rows = cases("results.json")
for key in ("repeat", "extended"):
    for row, trial in zip(rows, cases(key + ".json"), strict=True):
        if any(row[k] != trial[k] for k in ("w", "h", "channels", "scene", "outputs")):
            raise ValueError("Mismatched benchmark case")
        row[key] = trial["methods"]
for case in cases("all-focused.json"):
    target, = (r for r in rows if all(r[k] == case[k] for k in ("w", "h", "channels", "scene")))
    if case["outputs"] != target["outputs"] or case["methods"].keys() != target["methods"].keys():
        raise ValueError("Mismatched comparison")
    target["allFocused"] = case["methods"]
focus = cases("focus.json")
for case in focus:
    row, = (r for r in rows if r["h"] == 720 and r["channels"] == 1 and r["scene"] == case["scene"])
    if row["outputs"] != case["outputs"]:
        raise ValueError("Mismatched focused output")
    row["focus"] = case["methods"]
still = cases("still.json")[0]
target, = (r for r in rows if r["h"] == 1080 and r["channels"] == 3 and r["scene"] == "still")
if [still["output"]] != target["outputs"]:
    raise ValueError("Mismatched 1080p still-frame output")
target["still"] = still["methods"]
for run, source in (("motion", "motion.json"), ("motion-repeat", "motion-repeat.json")):
    for case in cases(source):
        target, = (r for r in rows if r["h"] == 1080 and r["channels"] == 3
                   and r["scene"] == case["scene"])
        if [case["output"]] != target["outputs"]:
            raise ValueError("Mismatched 1080p motion output")
        target[run] = case["methods"]
(site / "cases.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
out = root / "work/framegate"
out.mkdir(exist_ok=True, parents=True)
for name in ("index.html", "family.js", "family.css", "github-stars.js", "logo.svg", "app.mjs", "scene.mjs", "framegate.mjs",
             "framegate.wasm", "style.css", "cases.json", "LICENSE"):
    shutil.copyfile(site / name, out / name)
shutil.copytree(site / "fonts", out / "fonts", dirs_exist_ok=True)
print(out)
