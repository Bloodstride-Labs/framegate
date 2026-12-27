"""Build from a pinned Blood installation. No downloads."""
import argparse
import json
import os
import shutil
from pathlib import Path
import platform
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
src = Path(os.environ.get("FRAMEGATE_SOURCE", root / "native")).resolve()
ext = {"win32": ".dll", "darwin": ".dylib"}.get(sys.platform, ".so")


def run(*args, cpu=None):
    env = os.environ.copy()
    env.pop("BLOOD_CPU", None)
    if cpu:
        env["BLOOD_CPU"] = cpu
    print(">", cpu or "default", "blood", *args, flush=True)
    subprocess.run(["blood", *args], check=True, cwd=src, env=env)


parser = argparse.ArgumentParser()
parser.add_argument("--wasm", action="store_true", help="also compile the browser module")
parser.add_argument("--buffers", action="store_true",
                    help="also build the CPython 3.11+ buffer transport")
args = parser.parse_args()
for action in ("check", "lint", "test"):
    run(action)
shared = ("build", "framegate", "--emit", "cdylib", "--opt", "3")
run(*shared, "--emit-header", str(root / "framegate.h"),
    "-o", str(root / "framegate" / ("_baseline" + ext)), cpu="generic")
if platform.machine().lower() in {"x86_64", "amd64"}:
    run(*shared, "-o", str(root / "framegate" / ("_v3" + ext)), cpu="x86-64-v3")
# Keep the SDK names stable and give the Python libraries distinct loader
# identities. Both copies contain exactly the same native build.
version = json.loads((root / "site/package.json").read_text())["version"]
stem = "_framegate_" + version.replace(".", "_") + "_"
for cpu in ("baseline", "v3"):
    lib = root / "framegate" / ("_" + cpu + ext)
    if lib.is_file():
        shutil.copyfile(lib, lib.with_name(stem + cpu + ext))
if args.wasm:
    run(*shared, "--target", "wasm32-unknown-unknown", "-o", str(root / "site/framegate.wasm"))
if args.buffers:
    from build_buffers import build
    build()
