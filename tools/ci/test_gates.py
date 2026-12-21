import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from textwrap import dedent


class GateTests(unittest.TestCase):
    """Exercise the actual workflow shell blocks with simulated GitHub results."""

    def gate(self, workflow: str, **inputs: str) -> bool:
        file = Path(".github/workflows") / (workflow + ".yml")
        script = dedent(file.read_text(encoding="utf-8").rsplit("        run: |\n", 1)[1])
        shell = "bash"
        if os.name == "nt":
            shell = str(Path(os.environ["ProgramFiles"]) / "Git/bin/bash.exe")
        with tempfile.TemporaryDirectory() as root:
            result = subprocess.run(
                [shell, "--noprofile", "--norc", "-eo", "pipefail", "-c", script],
                cwd=root,
                env=dict(
                    os.environ, **inputs, GITHUB_OUTPUT="result", GITHUB_STEP_SUMMARY="summary"
                ),
                capture_output=True,
                text=True,
            )
            if result.returncode == 0 and workflow == "quality":
                self.assertEqual((Path(root) / "result").read_text().strip(), "passed=true")
            return result.returncode == 0

    def test_quality(self) -> None:
        ok = dict.fromkeys(("REPO", "DOCS", "LINT", "ENGINE", "WINDOWS"), "success")
        ok.update(REQUIRED="true", DOCS_ALLOWED="false")
        self.assertTrue(self.gate("quality", **ok))
        for key in ("REPO", "DOCS", "LINT", "ENGINE", "WINDOWS"):
            for result in ("failure", "cancelled", "skipped", ""):
                self.assertFalse(self.gate("quality", **{**ok, key: result}), (key, result))
        self.assertFalse(self.gate("quality", **{**ok, "REQUIRED": ""}))
        ok.update(REQUIRED="false", WINDOWS="skipped")
        self.assertFalse(self.gate("quality", **ok))
        ok.update(DOCS_ALLOWED="true")
        self.assertTrue(self.gate("quality", **ok))
        self.assertFalse(self.gate("quality", **{**ok, "ENGINE": "skipped"}))

    def test_rejected_source(self) -> None:
        workflow = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
        governance = workflow.split("\n  governance:\n", 1)[1].split("\n  verify:\n", 1)[0]
        self.assertIn("    name: janus-governance\n", governance)
        self.assertIn("    needs: source\n", governance)
        self.assertFalse(
            self.gate(
                "ci",
                GITHUB_EVENT_NAME="pull_request",
                SOURCE="failure",
                GOVERNANCE="skipped",
                VERIFY="skipped",
                PASSED="",
            )
        )

    def test_pr_gate(self) -> None:
        ok = dict.fromkeys(("SOURCE", "GOVERNANCE", "VERIFY"), "success")
        ok.update(PASSED="true", GITHUB_EVENT_NAME="pull_request")
        self.assertTrue(self.gate("ci", **ok))
        for key in ("SOURCE", "GOVERNANCE", "VERIFY", "PASSED"):
            self.assertFalse(self.gate("ci", **{**ok, key: "skipped"}))
        ok.update(SOURCE="skipped", GOVERNANCE="skipped", GITHUB_EVENT_NAME="push")
        self.assertTrue(self.gate("ci", **ok))
