"""Verify the installed module, console script and public API together."""

import json
import os
import platform
import subprocess
import sys
import unittest
from dataclasses import asdict
from pathlib import Path

import orbitsync_engine as engine

VERSION = (Path(__file__).resolve().parents[2] / "VERSION").read_text(encoding="utf-8").strip()
SCRIPT = Path(sys.executable).with_name(
    "orbitsync-engine.exe" if os.name == "nt" else "orbitsync-engine"
)
COMMANDS = ([sys.executable, "-I", "-m", "orbitsync_engine"], [str(SCRIPT)])


class EntryPointTests(unittest.TestCase):
    def run_command(self, command: list[str], *args: str, code: int = 0) -> str:
        result = subprocess.run(
            [*command, *args], capture_output=True, text=True, timeout=15, check=False
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertFalse(result.stdout)
            self.assertTrue(result.stderr)
            self.assertNotIn("Traceback", result.stderr)
        else:
            self.assertFalse(result.stderr)
        return result.stdout.strip()

    def test_public_api(self) -> None:
        self.assertEqual(engine.__version__, VERSION)
        self.assertEqual(
            engine.get_engine_info(),
            engine.EngineInfo(
                "orbitsync-engine",
                VERSION,
                platform.python_implementation(),
                platform.python_version(),
            ),
        )

    def test_silent_import(self) -> None:
        output = self.run_command(
            [sys.executable, "-I", "-c"],
            "import sys, orbitsync_engine; "
            "assert not {'PyQt5', 'PyQt6', 'PySide2', 'PySide6'} & sys.modules.keys()",
        )
        self.assertEqual(output, "")

    def test_version_and_help(self) -> None:
        for command in COMMANDS:
            self.assertEqual(self.run_command(command, "--version"), f"orbitsync-engine {VERSION}")
            self.assertIn("info", self.run_command(command, "--help"))
            self.assertIn("--json", self.run_command(command, "info", "--help"))

    def test_info_matches_api(self) -> None:
        details = engine.get_engine_info()
        for command in COMMANDS:
            with self.subTest(command=command):
                self.assertEqual(
                    json.loads(self.run_command(command, "info", "--json")), asdict(details)
                )
                self.assertEqual(
                    self.run_command(command, "info").splitlines(),
                    [
                        f"orbitsync-engine {VERSION}",
                        f"{details.python_implementation} {details.python_version}",
                    ],
                )

    def test_usage_errors(self) -> None:
        for command in COMMANDS:
            for args in ((), ("unknown",), ("info", "--js")):
                with self.subTest(command=command, args=args):
                    self.run_command(command, *args, code=2)
