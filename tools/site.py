"""Prepare a browser-upload folder. No deployment API is used."""
import json
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
site = root / "site"
rows = json.loads((root / "bench/results.json").read_text())["cases"]
for row in rows:
    for method in row["methods"].values():
        del method["raw_ns"]
(site / "cases.json").write_text(json.dumps(rows, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
out = root / "work/framegate"
out.mkdir(exist_ok=True, parents=True)
for name in ("index.html", "logo.svg", "app.mjs", "scene.mjs", "framegate.mjs",
             "framegate.wasm", "style.css", "cases.json", "LICENSE"):
    shutil.copyfile(site / name, out / name)
shutil.copytree(site / "fonts", out / "fonts", dirs_exist_ok=True)
print(out)
