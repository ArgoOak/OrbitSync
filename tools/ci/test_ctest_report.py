"""Verify that public CI evidence is useful, concise and fails closed."""

import os
import subprocess
import tempfile
import unittest
from contextlib import chdir
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

import ctest_report as report

COMPILER = "19.52.37032.0"


class ReportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.enterContext(chdir(self.enterContext(tempfile.TemporaryDirectory())))
        self.enterContext(
            patch.dict(os.environ, {"GITHUB_ACTIONS": "false", "GITHUB_STEP_SUMMARY": ""})
        )
        self.raw = Path("raw.xml")
        self.config = "debug"
        self.output = Path("build/windows-msvc-debug/ctest.xml")
        self.output.parent.mkdir(parents=True)
        self.source = ET.Element("testsuite", tests="4", hostname="private-host")
        for name in sorted(report.CORE):
            node = ET.SubElement(self.source, "testcase", name=name, status="run", time="0.001")
            ET.SubElement(node, "system-out").text = "private-output"

    def convert(self) -> ET.Element:
        ET.ElementTree(self.source).write(self.raw)
        return report.public_report(self.raw, report.CORE, COMPILER, self.config)

    def test_only_selected_fields_are_published(self) -> None:
        with patch.dict(
            os.environ,
            GITHUB_ACTIONS="true",
            GITHUB_SHA="a" * 40,
            GITHUB_RUN_ID="123",
            GITHUB_RUN_ATTEMPT="2",
        ):
            suite = self.convert()
        text = ET.tostring(suite, encoding="unicode")
        self.assertNotIn("private-", text)
        self.assertEqual(suite.get("failures"), "0")
        self.assertEqual(
            {p.get("name"): p.get("value") for p in suite.findall("properties/property")},
            {
                "MSVC": COMPILER,
                "GITHUB_SHA": "a" * 40,
                "GITHUB_RUN_ID": "123",
                "GITHUB_RUN_ATTEMPT": "2",
            },
        )

    def test_reject_missing_duplicate_and_inconsistent_tests(self) -> None:
        self.source.set("tests", "0")
        with self.assertRaises(ValueError):
            self.convert()
        self.source.set("tests", "4")
        self.source[0].set("name", self.source[1].attrib["name"])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.convert()
        self.source[0].set("name", "unrelated.test")
        with self.assertRaisesRegex(ValueError, "Missing required"):
            self.convert()

    def test_reject_invalid_metadata(self) -> None:
        with patch.dict(os.environ, GITHUB_ACTIONS="true", GITHUB_SHA="not-a-commit"):
            with self.assertRaisesRegex(ValueError, "GITHUB_SHA"):
                self.convert()
        self.source[0].set("name", "../private-path")
        with self.assertRaisesRegex(ValueError, "test name"):
            self.convert()

    def invoke(self, code: int, *, extended: bool = False) -> int:
        def ctest(args: list[str | Path], check: bool) -> subprocess.CompletedProcess[str]:
            self.assertFalse(check)
            self.assertIn("--no-tests=error", args)
            ET.ElementTree(self.source).write(Path(args[-1]))
            return subprocess.CompletedProcess(["ctest"], code)

        args = ["ctest_report.py", self.config, "--compiler", COMPILER]
        if extended:
            args.append("--extended")
        with patch("sys.argv", args), patch("ctest_report.subprocess.run", side_effect=ctest):
            return report.main()

    def test_failed_case_preserves_exit_code_without_output(self) -> None:
        ET.SubElement(self.source[0], "failure", message="private-reason").text = "private-trace"
        self.assertEqual(self.invoke(8), 8)
        self.assertNotIn("private-", self.output.read_text(encoding="utf-8"))
        self.assertEqual(ET.parse(self.output).getroot().get("failures"), "1")
        self.assertEqual(self.invoke(0), 1)

    def test_incomplete_extended_suite_cannot_reuse_previous_report(self) -> None:
        self.assertEqual(self.invoke(0), 0)
        self.assertTrue(self.output.exists())
        self.assertEqual(self.invoke(0, extended=True), 1)
        self.assertFalse(self.output.exists())

    def test_no_tests_and_skipped_cases_block_success(self) -> None:
        self.source[0].set("status", "notrun")
        self.assertEqual(self.invoke(0), 1)
        self.source.clear()
        self.source.set("tests", "0")
        self.assertEqual(self.invoke(8), 8)
        self.assertFalse(self.output.exists())
