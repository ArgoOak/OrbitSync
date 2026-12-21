"""Exercise the maintained-file boundary and read-only lint commands."""

import json
import subprocess
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch

import lint


class QualityTests(unittest.TestCase):
    def setUp(self) -> None:
        work = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(work))
        Path("src").mkdir()
        Path("src/main.cpp").touch()
        Path("src/test.py").touch()

    def test_directory_components_not_substrings(self) -> None:
        Path("src/builders").mkdir()
        Path("src/builders/a.hh").touch()
        ignored = {
            "third_party",
            "Out",
            "build",
            "vcpkg_installed",
            "dist",
            ".venv",
            "CMakeFiles",
            "Panel_autogen",
            "generated",
            "__pycache__",
        }
        files = {f"src/{folder}/vendor.cpp" for folder in ignored}
        files.update({"src/main.cpp", "src/builders/a.hh", "src/test.py"})
        self.assertEqual(lint.sources(files, lint.CPP), ["./src/builders/a.hh", "./src/main.cpp"])

    def test_missing_source_does_not_silently_disappear(self) -> None:
        with self.assertRaisesRegex(ValueError, "Missing"):
            lint.sources({"src/deleted.py"}, lint.PYTHON)

    def test_git_inventory_modes(self) -> None:
        subprocess.run(["git", "init", "-q"], check=True)
        Path(".gitignore").write_text("ignored.py\n", encoding="utf-8")
        Path("ignored.py").touch()
        subprocess.run(["git", "add", "-f", "src/main.cpp"], check=True)
        self.assertEqual(lint.inventory(), {"src/main.cpp"})
        self.assertIn("src/test.py", lint.inventory(local=True))
        self.assertNotIn("ignored.py", lint.inventory(local=True))

    def test_compilation_database_is_intersected_with_git(self) -> None:
        build = Path("out")
        build.mkdir()
        Path("src/untracked.cpp").touch()
        Path("src/other.cpp").touch()
        files = {"src/main.cpp", "src/other.cpp", "out/generated.cpp", "src/test.py"}
        entries = [
            {"directory": str(build.resolve()), "file": "../src/main.cpp"},
            {"directory": str(build.resolve()), "file": str(Path("src/main.cpp").resolve())},
            {"directory": str(build.resolve()), "file": "../src/untracked.cpp"},
            {"directory": str(build.resolve()), "file": "generated.cpp"},
            {"directory": str(build.resolve()), "file": "../../external.cpp"},
        ]
        (build / "compile_commands.json").write_text(json.dumps(entries), encoding="utf-8")
        self.assertEqual(lint.translation_units(build, files), ["./src/main.cpp"])
        with patch("lint.subprocess.run") as run:
            lint.check_tidy(build, "clang-tidy", files)
            run.assert_called_once()
            args = run.call_args.args[0]
            self.assertEqual(args[-1], str(Path("src/main.cpp").resolve()))
            self.assertNotIn("--fix", args)
            self.assertTrue(run.call_args.kwargs["check"])

    def test_no_inputs_is_an_error_for_each_mode(self) -> None:
        Path("compile_commands.json").write_text("[]", encoding="utf-8")
        with self.assertRaises(ValueError):
            lint.check_tidy(Path("."), "clang-tidy", {"src/main.cpp"})
        with self.assertRaises(ValueError):
            lint.check_qml(Path("qt"), set())
        for files in [{"src/test.py"}, {"src/main.cpp"}]:
            with self.assertRaises(ValueError):
                lint.check_portable(files)

    def test_portable_tools_cannot_apply_fixes(self) -> None:
        with patch("lint.subprocess.run") as run:
            lint.check_portable({"src/test.py", "src/main.cpp", "out/a.cpp", "build/a.py"})
        calls = [call.args[0] for call in run.call_args_list]
        self.assertEqual([c[0] for c in calls], ["ruff", "ruff", "mypy", "clang-format"])
        self.assertIn("--no-fix", calls[0])
        self.assertIn("--no-fix-only", calls[0])
        self.assertIn("--check", calls[1])
        self.assertIn("--dry-run", calls[3])
        self.assertIn("--Werror", calls[3])
        self.assertTrue(all(c.kwargs["check"] for c in run.call_args_list))
        self.assertEqual(
            [arg for cmd in calls for arg in cmd if arg.startswith("./")],
            ["./src/test.py"] * 3 + ["./src/main.cpp"],
        )

    def test_qml_mismatch_does_not_rewrite_source(self) -> None:
        view = Path("View.qml")
        original = b"Item{}\n"
        view.write_bytes(original)
        with patch("lint.subprocess.check_output", return_value="Item {}\n") as fmt:
            with self.assertRaisesRegex(ValueError, "qmlformat"):
                lint.check_qml(Path("qt"), {view.name})
            self.assertNotIn("--inplace", fmt.call_args.args[0])
        self.assertEqual(view.read_bytes(), original)

    def test_qml_warnings_are_fatal(self) -> None:
        view = Path("View.qml")
        view.write_bytes(b"Item {}\r\n")
        with (
            patch("lint.subprocess.check_output", return_value="Item {}\n"),
            patch("lint.subprocess.run") as run,
        ):
            lint.check_qml(Path("qt"), {view.name})
            args = run.call_args.args[0]
            self.assertEqual(args[args.index("--max-warnings") + 1], "0")
            self.assertTrue(run.call_args.kwargs["check"])
