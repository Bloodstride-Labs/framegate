"""Pack platform-specific wheels and C SDKs from tested build outputs."""
import argparse
import json
from pathlib import Path
import re
import sys
import sysconfig
import zipfile

from wheel.wheelfile import WheelFile

root = Path(__file__).resolve().parents[1]
dist = root / "dist"
dist.mkdir(exist_ok=True)
version = json.loads((root / "site/package.json").read_text())["version"]
for path in ["framegate/__init__.py", "native/package.blood"]:
    if not re.search(r'(?:version: |__version__ = )"' + re.escape(version) + '"',
                     (root / path).read_text(encoding="utf-8")):
        raise ValueError(f"version mismatch in {path}")
plat = sysconfig.get_platform().replace("-", "_").replace(".", "_")
if plat not in ("win_amd64", "linux_x86_64"):
    raise SystemExit("Release packaging supports Windows x64 and Linux x86_64")
parser = argparse.ArgumentParser()
parser.add_argument("--buffers", action="store_true", help="also package the stable ABI wheels")
args = parser.parse_args()
ext = ".dll" if sys.platform == "win32" else ".so"
stem = "framegate/_framegate_" + version.replace(".", "_") + "_"
files = ["framegate/_" + cpu + ext for cpu in ("baseline", "v3")]
libraries = [stem + cpu + ext for cpu in ("baseline", "v3")]
info = f"framegate-{version}.dist-info/"


def pack(python_tag, minimum, extra):
    tag = python_tag + "-" + plat
    with WheelFile(str(dist / f"framegate-{version}-{tag}.whl"), "w") as wheel:
        for path in ["framegate/__init__.py", *libraries, *extra]:
            wheel.write(str(root / path), path)
        wheel.write(str(root / "LICENSE"), info + "LICENSE")
        wheel.writestr(info + "METADATA", f"""Metadata-Version: 2.1
Name: framegate
Version: {version}
Summary: One-pass frame differencing in Blood
Home-page: https://github.com/Bloodstride-Labs/framegate
License: MIT
Requires-Python: >={minimum}
Requires-Dist: numpy>=2.0,<3

""")
        wheel.writestr(info + "WHEEL", f"""Wheel-Version: 1.0
Generator: framegate
Root-Is-Purelib: false
Tag: {tag}

""")
    print("Built", tag)


pack("py3-none", "3.10", [])
if args.buffers:
    suffix = ".pyd" if sys.platform == "win32" else ".abi3.so"
    pack("cp311-abi3", "3.11", ["framegate/_buffer_" + cpu + suffix
                               for cpu in ("baseline", "v3")])

with zipfile.ZipFile(dist / f"framegate-{version}-sdk-{plat}.zip", "w", zipfile.ZIP_DEFLATED) as z:
    if sys.platform == "win32":
        files += ["framegate/_baseline.lib", "framegate/_v3.lib"]
    for path in [*files, "framegate.h", "LICENSE", "examples/pair.c", "API.md"]:
        z.write(root / path, Path(path).name)
print("Built SDK", plat)
