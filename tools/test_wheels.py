"""Exercise both installed wheel variants in isolated directories in CI."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
version = json.loads((root / "site/package.json").read_text())["version"]
for tag, expected in (("cp311-abi3", "abi3"), ("py3-none", "ctypes")):
    wheel, = (root / "dist").glob(f"framegate-{version}-{tag}-*.whl")
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        subprocess.run([sys.executable, "-m", "pip", "install", "--no-deps", "--target",
                        tmp, str(wheel)], check=True, cwd=tmp)
        shutil.copyfile(root / "tests/test_framegate.py", stage / "test_framegate.py")
        check = (f"import framegate as f; print(f.__version__, f.binding, f.backend); "
                 f"assert f.binding == '{expected}' and f.__version__ == '{version}'")
        subprocess.run([sys.executable, "-c", check], check=True, cwd=tmp)
        subprocess.run([sys.executable, "-m", "pytest", "-q", "test_framegate.py"],
                       check=True, cwd=tmp)
