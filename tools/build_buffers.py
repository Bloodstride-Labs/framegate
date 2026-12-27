"""Build the optional stable-ABI transport against each Blood library."""
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig

root = Path(__file__).resolve().parents[1]
lib = root / "framegate"


def build():
    if (sys.implementation.name != "cpython" or sys.version_info < (3, 11)
            or sysconfig.get_config_var("Py_GIL_DISABLED")
            or sys.platform not in ("win32", "linux")
            or platform.machine().lower() not in ("x86_64", "amd64")):
        raise SystemExit("Use a standard x64 CPython 3.11+ build for the buffer extension")
    inc = sysconfig.get_path("include")
    for cpu in ("baseline", "v3"):
        cmd = ["clang", "-O3", "-shared", "-I" + inc, "-I" + str(root),
               str(root / "bindings/buffer.c")]
        if cpu == "v3":
            cmd.append("-DFG_V3")
        if sys.platform == "win32":
            suffix = ".pyd"
            cmd.extend([str(Path(sys.base_prefix) / "libs/python3.lib"),
                        str(lib / f"_{cpu}.lib")])
        else:
            suffix = ".abi3.so"
            cmd.extend(["-fPIC", "-L" + str(lib), f"-l:_{cpu}.so", "-Wl,-rpath,$ORIGIN"])
        subprocess.run([*cmd, "-o", str(lib / ("_buffer_" + cpu + suffix))],
                       cwd=root, check=True)
        print("Built buffer transport for", cpu)


if __name__ == "__main__":
    build()
