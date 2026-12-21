"""Build the source distribution and test its wheel outside the checkout."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def main() -> None:
    """Install only the built wheel into a disposable, isolated environment."""
    with tempfile.TemporaryDirectory(prefix="OrbitSync engine ") as temp:
        work = Path(temp)
        env = os.environ.copy()
        for key in ("VIRTUAL_ENV", "PYTHONPATH", "PYTHONHOME"):
            env.pop(key, None)

        def run(*command: str | Path) -> None:
            subprocess.run(command, cwd=work, env=env, check=True, timeout=180)

        run("uv", "build", ROOT, "--python", sys.executable, "--out-dir", "dist")
        (wheel,) = (work / "dist").glob("*.whl")
        run("uv", "venv", "--python", sys.executable, "venv")
        python = work / "venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        run("uv", "pip", "install", "--python", python, "--no-index", wheel)
        run(python, "-I", "-m", "unittest", "discover", "-s", ROOT / "python/tests", "-v")


if __name__ == "__main__":
    main()
