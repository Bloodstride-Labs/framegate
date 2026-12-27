"""Build the optional stable-ABI transport against each Blood library."""
from pathlib import Path
import json
import platform
import tempfile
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
    version = json.loads((root / "site/package.json").read_text())["version"]
    stem = "_framegate_" + version.replace(".", "_") + "_"
    for cpu in ("baseline", "v3"):
        name = stem + cpu
        cmd = ["clang", "-O3", "-shared", "-I" + inc, "-I" + str(root),
               str(root / "bindings/buffer.c")]
        if cpu == "v3":
            cmd.append("-DFG_V3")
        if sys.platform == "win32":
            suffix = ".pyd"
            # Generate an import library for the versioned copy. Blood's
            # own import libraries remain unchanged for native SDK users.
            with tempfile.TemporaryDirectory() as tmp:
                definition = Path(tmp) / "kernel.def"
                implib = Path(tmp) / "kernel.lib"
                definition.write_text(f"LIBRARY {name}.dll\nEXPORTS\n    fg_compare\n", encoding="ascii")
                subprocess.run(["lld-link", "/lib", "/machine:x64", "/def:" + str(definition),
                                "/out:" + str(implib)], check=True)
                cmd.extend([str(Path(sys.base_prefix) / "libs/python3.lib"), str(implib)])
                subprocess.run([*cmd, "-o", str(lib / ("_buffer_" + cpu + suffix))],
                               cwd=root, check=True)
        else:
            suffix = ".abi3.so"
            cmd.extend(["-fPIC", "-L" + str(lib), f"-l:{name}.so", "-Wl,-rpath,$ORIGIN"])
            subprocess.run([*cmd, "-o", str(lib / ("_buffer_" + cpu + suffix))],
                           cwd=root, check=True)
        print("Built buffer transport for", cpu)


if __name__ == "__main__":
    build()
