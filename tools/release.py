"""Validate release payloads, pack the public site and produce SHA-256 sums."""
import hashlib
import json
from pathlib import Path
import tarfile
import zipfile

root = Path(__file__).resolve().parents[1]
dist = root / "dist"
version = json.loads((root / "site/package.json").read_text())["version"]
prefix = f"framegate-{version}"
files = []
for platform, ext in (("win_amd64", ".dll"), ("linux_x86_64", ".so")):
    wheel = dist / f"{prefix}-py3-none-{platform}.whl"
    sdk = dist / f"{prefix}-sdk-{platform}.zip"
    with zipfile.ZipFile(wheel) as wh, zipfile.ZipFile(sdk) as kit:
        assert wh.testzip() is None and kit.testzip() is None
        for name in ("_baseline", "_v3"):
            assert wh.read("framegate/" + name + ext) == kit.read(name + ext)
        for file, member, archive in (("framegate/__init__.py", "framegate/__init__.py", wh),
                                      ("framegate.h", "framegate.h", kit), ("LICENSE", "LICENSE", kit)):
            assert (root / file).read_bytes() == archive.read(member)
    files.extend([wheel, sdk])
npm = dist / f"bloodstride-labs-framegate-{version}.tgz"
with tarfile.open(npm) as archive:
    for name in ("framegate.wasm", "framegate.mjs", "LICENSE", "README.md", "package.json"):
        assert archive.extractfile("package/" + name).read() == (root / "site" / name).read_bytes()
files.append(npm)
site = dist / f"{prefix}-site.zip"
with zipfile.ZipFile(site, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in sorted((root / "work/framegate").rglob("*")):
        if not path.is_file():
            continue
        name = path.relative_to(root / "work/framegate")
        if (root / "site" / name).read_bytes() != path.read_bytes():
            raise ValueError(f"Stale site file {name}")
        archive.write(path, name.as_posix())
    assert {"index.html", "framegate.wasm", "framegate.mjs", "app.mjs", "cases.json"} <= set(archive.namelist())
files.append(site)
lines = [hashlib.sha256(f.read_bytes()).hexdigest() + "  " + f.name for f in sorted(files)]
(dist / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="ascii", newline="\n")
print("\n".join(lines))
