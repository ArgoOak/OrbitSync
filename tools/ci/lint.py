"""Run read-only linters against the maintained file list."""

import argparse
import subprocess
from pathlib import Path

from check import inventory


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--local", action="store_true")
    paths = sorted(
        "./" + p
        for p in inventory(parser.parse_args().local)
        if not p.startswith(("third_party/", "build/", "out/", "vcpkg_installed/"))
    )
    cpp = [p for p in paths if Path(p).suffix in {".cpp", ".hpp", ".h", ".cc", ".cxx", ".hxx"}]
    py = [p for p in paths if Path(p).suffix in {".py", ".pyi"}]
    if not cpp or not py:
        raise SystemExit("Missing C++ or Python quality inputs")
    print(f"Checking {len(py)} Python and {len(cpp)} C++ files", flush=True)
    for cmd in (
        ["ruff", "check", *py],
        ["ruff", "format", "--check", *py],
        ["mypy", *py],
        ["clang-format", "--dry-run", "--Werror", *cpp],
    ):
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
