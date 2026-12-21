"""Run read-only quality checks from the repository root."""

import argparse
import json
import os
import subprocess
from pathlib import Path

from check import inventory

EXCLUDED = {
    ".git",
    ".venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    "__pycache__",
    "build",
    "cmakefiles",
    "dist",
    "generated",
    "out",
    "third_party",
    "vcpkg_installed",
}
UNITS = {".cpp", ".cc", ".cxx"}
CPP = UNITS | {".hpp", ".h", ".hh", ".hxx", ".inl"}
PYTHON = {".py", ".pyi"}
QML = {".qml"}


def sources(files: set[str], suffixes: set[str]) -> list[str]:
    """Use Git paths, not a recursive scan or the absolute checkout prefix."""
    selected = []
    for name in sorted(files):
        path = Path(name)
        if path.suffix.lower() not in suffixes:
            continue
        if any(
            part.lower() in EXCLUDED or part.lower().endswith("_autogen")
            for part in path.parts[:-1]
        ):
            continue
        if (
            path.is_absolute()
            or ".." in path.parts
            or path.resolve() != Path.cwd() / path
            or not path.is_file()
        ):
            raise ValueError(f"Missing or redirected source: {name}")
        selected.append("./" + name)
    return selected


def translation_units(build: Path, files: set[str]) -> list[str]:
    """Resolve relative filenames against each compiler invocation's directory."""
    entries = json.loads((build / "compile_commands.json").read_text(encoding="utf-8-sig"))
    if not isinstance(entries, list):
        raise ValueError("Expected a compile_commands.json array")
    compiled = set()
    for entry in entries:
        directory = build / entry["directory"]
        compiled.add(Path(os.path.abspath(directory / entry["file"])))
    return [name for name in sources(files, UNITS) if Path.cwd() / name in compiled]


def check_tidy(build: Path, tool: str, files: set[str]) -> None:
    units = translation_units(build, files)
    if not units:
        raise ValueError("No maintained C++ translation unit to analyze")
    print(f"Checking {len(units)} translation units from {build}", flush=True)
    # LLVM 22's cl driver does not understand MSVC's -std:c++23 spelling.
    for unit in units:
        subprocess.run(
            [tool, "-p", str(build), "--extra-arg=/std:c++latest", str(Path.cwd() / unit)],
            check=True,
        )


def check_qml(kit: Path, files: set[str]) -> None:
    paths = sources(files, QML)
    if not paths:
        raise ValueError("No maintained QML sources to check")
    print(f"Checking {len(paths)} QML files", flush=True)
    for name in paths:
        formatted = subprocess.check_output(
            [kit / "bin/qmlformat.exe", "--ignore-settings", name],
            encoding="utf-8",
        )
        if formatted != Path(name).read_text(encoding="utf-8"):
            raise ValueError(f"qmlformat would change {name}")
        subprocess.run(
            [
                kit / "bin/qmllint.exe",
                "--ignore-settings",
                "--bare",
                "-I",
                kit / "qml",
                "--max-warnings",
                "0",
                name,
            ],
            check=True,
        )


def check_portable(files: set[str]) -> None:
    cpp = sources(files, CPP)
    py = sources(files, PYTHON)
    if not cpp or not py:
        raise ValueError("Missing C++ or Python quality inputs")
    print(f"Checking {len(py)} Python and {len(cpp)} C++ files", flush=True)
    for cmd in (
        ["ruff", "check", "--config", "ruff.toml", "--no-fix", "--no-fix-only", *py],
        ["ruff", "format", "--config", "ruff.toml", "--check", *py],
        ["mypy", "--config-file", "mypy.ini", *py],
        ["clang-format", "--style=file:.clang-format", "--dry-run", "--Werror", *cpp],
    ):
        subprocess.run(cmd, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true", help="Include non-ignored untracked files")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--tidy-build", type=Path, help="Only run clang-tidy using this CMake tree")
    mode.add_argument("--qt-root", type=Path, help="Only check QML with this Windows Qt kit")
    parser.add_argument("--clang-tidy", help="Path to the clang-tidy executable")
    args = parser.parse_args()
    if args.clang_tidy and not args.tidy_build:
        parser.error("--clang-tidy requires --tidy-build")
    if Path.cwd() != Path(__file__).resolve().parents[2]:
        parser.error("Run this command from the repository root")
    files = inventory(args.local)
    try:
        if args.tidy_build:
            check_tidy(args.tidy_build, args.clang_tidy or "clang-tidy", files)
        elif args.qt_root:
            check_qml(args.qt_root, files)
        else:
            check_portable(files)
    except subprocess.CalledProcessError as error:
        raise SystemExit(f"{error.cmd[0]} failed with exit code {error.returncode}") from error
    except (OSError, ValueError) as error:
        raise SystemExit(str(error)) from error


if __name__ == "__main__":
    main()
