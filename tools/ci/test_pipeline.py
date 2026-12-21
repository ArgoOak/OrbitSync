"""Run the repository and workflow scope checks in disposable Git trees."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent

CHECK = Path(__file__).with_name("check.py").resolve()
WORKFLOW = Path(".github/workflows/quality.yml")


class PipelineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.git("init", "-q")
        (self.root / "tools/ci").mkdir(parents=True)
        shutil.copyfile(CHECK, self.root / "tools/ci/check.py")
        (self.root / "docs").mkdir()
        for name in (
            "docs/README.md",
            "README.md",
            "LICENSE",
            "NOTICE",
            "CHANGELOG.md",
            "source.cpp",
        ):
            (self.root / name).write_text("fixture\n", encoding="utf-8")
        self.base = self.commit()

    def git(self, *args: str) -> str:
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def commit(self) -> str:
        self.git("add", "-f", ".")
        self.git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=ci@example.invalid",
            "-c",
            "commit.gpgsign=false",
            "commit",
            "-qm",
            "test: synthetic tree",
        )
        return self.git("rev-parse", "HEAD")

    def scope(self, allowed: bool, expected: str, *, base: str | None = None) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")
        block = (
            workflow.split("      - id: scope\n", 1)[1]
            .split("        run: |\n", 1)[1]
            .split("\n\n", 1)[0]
        )
        shell = (
            str(Path(os.environ["ProgramFiles"]) / "Git/bin/bash.exe")
            if os.name == "nt"
            else "bash"
        )
        output = self.root / "output"
        output.write_text("", encoding="utf-8")
        result = subprocess.run(
            [shell, "--noprofile", "--norc", "-eo", "pipefail", "-c", dedent(block)],
            env=dict(
                os.environ,
                BASE_SHA=base or self.base,
                DOCS_ALLOWED=str(allowed).lower(),
                GITHUB_OUTPUT="output",
            ),
            cwd=self.root,
            capture_output=True,
            text=True,
            timeout=30,
        )
        result_text = output.read_text(encoding="utf-8").strip()
        output.unlink()
        self.assertEqual(result.returncode == 0, bool(expected), result.stderr)
        self.assertEqual(result_text, expected)

    def test_docs_skip_only_when_allowed_and_base_matches(self) -> None:
        (self.root / "docs/README.md").write_text("changed\n", encoding="utf-8")
        self.commit()
        self.scope(True, "windows=false")
        self.scope(False, "windows=true")
        self.scope(True, "", base="0" * 40)

    def test_move_to_docs_cannot_hide_source_deletion(self) -> None:
        (self.root / "source.cpp").rename(self.root / "docs/example.md")
        self.commit()
        self.scope(True, "windows=true")

    def verify(self, mode: str, diagnostic: str = "") -> None:
        self.git("add", "-f", ".")
        result = subprocess.run(
            [sys.executable, CHECK, mode], cwd=self.root, text=True, capture_output=True, timeout=30
        )
        self.assertEqual(result.returncode, int(bool(diagnostic)), result.stdout + result.stderr)
        self.assertIn(diagnostic, result.stdout)

    def test_release_boundary_and_negative_fixtures(self) -> None:
        self.verify("release")
        (self.root / "empty").mkdir()
        placeholder = self.root / "empty/.gitkeep"
        placeholder.touch()
        self.verify("repository")
        self.verify("release", "Forbidden or redundant placeholder")
        (placeholder.parent / "new.py").touch()
        self.verify("repository", "Forbidden or redundant placeholder")
        placeholder.unlink()
        (self.root / "README.md").write_text("[bad](missing.md)", encoding="utf-8")
        self.verify("docs", "Broken local link")
        (self.root / "README.md").write_text("[good](docs/README.md)", encoding="utf-8")
        self.verify("docs")
        if os.name != "nt":
            (self.root / "aux.txt").touch()
            self.verify("repository", "Invalid Windows path")
