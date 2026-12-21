"""Offline tests of CI boundaries, including negative paths."""

import hashlib
import os
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from check import SENSITIVE, docs_only, markdown, path_errors, repository
from package_core import package


class RepositoryTests(unittest.TestCase):
    def test_docs_only(self) -> None:
        self.assertTrue(docs_only(["README.md", "docs/a.md", "docs/images/ui.png"]))

    def test_require_full_build(self) -> None:
        for paths in (
            [],
            ["uv.lock"],
            ["docs/a.md", "libs/code.cpp"],
            ["docs/tool.py"],
            [".github/workflows/ci.yml"],
        ):
            self.assertFalse(docs_only(paths))

    def test_invalid_windows_paths(self) -> None:
        for name in ("a/con.txt", "a/foo.", "a:b", "../a", "a/LPT2", "a/a?", "a/foo "):
            self.assertTrue(path_errors({name}, False), name)
        self.assertTrue(path_errors({"Code/a", "code/b"}, False))

    def test_private_files(self) -> None:
        for path in ("research/data.csv", "docs/report.docx", "key.p12", "a/.env.prod"):
            self.assertTrue(path_errors({path}, False))
        self.assertTrue(SENSITIVE.search("ghp_" + "a" * 36))
        self.assertTrue(SENSITIVE.search("----" + "-BEGIN PRIVATE KEY-----"))

    def test_portable_lock(self) -> None:
        lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
        for entry in lock["package"]:
            with self.subTest(package=entry["name"]):
                if entry["name"] == "orbitsync-engine":
                    self.assertEqual(entry["source"], {"editable": "."})
                    continue
                self.assertEqual(entry["source"], {"registry": "https://pypi.org/simple"})
                artifacts = list(entry.get("wheels", []))
                if "sdist" in entry:
                    artifacts.append(entry["sdist"])
                self.assertTrue(artifacts)
                for artifact in artifacts:
                    self.assertTrue(artifact["url"].startswith("https://files.pythonhosted.org/"))
                    self.assertRegex(artifact["hash"], r"^sha256:[0-9a-f]{64}$")

    def test_lock_conflict(self) -> None:
        with patch.object(Path, "read_text", return_value="<" * 7 + " HEAD"):
            self.assertTrue(repository({"uv.lock"}, False))

    def test_placeholder_policy(self) -> None:
        self.assertFalse(path_errors({"src/.gitkeep"}, False))
        self.assertTrue(path_errors({"src/.gitkeep", "src/tests/test.cpp"}, False))
        self.assertTrue(path_errors({"src/.gitkeep"}, True))

    def test_invalid_utf8(self) -> None:
        error = UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")
        with (
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "read_text", side_effect=error),
        ):
            self.assertEqual(repository({"bad.md"}, False), ["Invalid UTF-8 in 'bad.md' at byte 0"])

    def test_invalid_json(self) -> None:
        with (
            patch.object(Path, "is_file", return_value=True),
            patch.object(Path, "read_text", return_value="{\ninvalid}"),
        ):
            self.assertEqual(repository({"bad.json"}, False), ["Invalid JSON in 'bad.json' at 2:1"])

    def test_links(self) -> None:
        files = {"README.md", "docs/README.md"}
        for dest, valid in (
            ("docs/README.md#test", True),
            ("docs/README.md#missing", False),
            ("Docs/README.md", False),
            ("../private", False),
        ):
            with patch.object(Path, "read_text", return_value=f"# Test\n[link]({dest})"):
                errors = markdown(files)
                self.assertEqual(not any("'README.md'" in e for e in errors), valid)

    def test_nonempty_and_conflict(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            old = Path.cwd()
            try:
                os.chdir(root)
                Path("placeholder").mkdir()
                Path("placeholder/.gitkeep").write_bytes(b"x")
                Path("x.md").write_text("<" * 7 + " HEAD")
                self.assertTrue(repository({"placeholder/.gitkeep"}, False))
                self.assertTrue(repository({"x.md"}, False))
            finally:
                os.chdir(old)


class DeliveryTests(unittest.TestCase):
    def test_inputs_and_digest(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            src, out = Path(root) / "src", Path(root) / "out"
            args = (src, out, "v0.1.0-rc.1", "a" * 40)
            for name in (
                "LICENSE",
                "NOTICE",
                "build/windows-msvc-release/libs/core/OrbitSyncCore.lib",
            ):
                with self.assertRaises(ValueError):
                    package(*args)
                path = src / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"fixture")
            for header in ("BuildInfo.hpp", "Error.hpp"):
                with self.assertRaisesRegex(ValueError, f"Missing Core API: {header}"):
                    package(*args)
                path = src / "libs/core/include/OrbitSync/Core" / header
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"fixture")
            manifest = src / "build/windows-msvc-release/generated/version.json"
            manifest.parent.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError, "Incomplete SDK"):
                package(*args)
            manifest.write_text(
                '{"product":"OrbitSync","version":"0.1.0","windowsVersion":"0.1.0.0"}',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Release tag"):
                package(src, out, "v0.1.1", args[3])
            self.assertFalse(out.exists())
            (src / ".env").write_bytes(b"not distributed")
            archive = package(*args)
            self.assertEqual(
                (out / "SHA256SUMS").read_text().split()[0],
                hashlib.sha256(archive.read_bytes()).hexdigest(),
            )
            with ZipFile(archive) as bundle:
                self.assertEqual(bundle.read("version.json"), manifest.read_bytes())
                self.assertEqual(bundle.read("include/OrbitSync/Core/Error.hpp"), b"fixture")
                self.assertNotIn(".env", bundle.namelist())
                self.assertEqual(bundle.read("VERSION.txt"), b"v0.1.0-rc.1\n" + b"a" * 40 + b"\n")

    def test_reject_untrusted_inputs(self) -> None:
        for tag, commit in (("../tag", "a" * 40), ("v1.0.0", "0" * 40)):
            with self.assertRaises(ValueError):
                package(Path("."), Path("."), tag, commit)
