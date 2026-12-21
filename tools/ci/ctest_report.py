"""Validate the Windows CTest run and export only public JUnit fields."""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

CORE = {"cmake.reject_mixed_qt", "core.build_info", "core.errors", "targets.shared_consumer"}
EXTENDED = {"core.gtest", "contracts.v1", "diagnostics.desktop_log"}


def public_report(raw: Path, required: set[str], compiler: str, config: str) -> ET.Element:
    """Rebuild the suite without runner hostnames, paths, diagnostics or captured streams."""
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2,3}", compiler):
        raise ValueError("Invalid MSVC version")
    source = ET.parse(raw).getroot()
    cases = source.findall("testcase")
    if source.tag != "testsuite" or not cases or source.get("tests") != str(len(cases)):
        raise ValueError("Missing or inconsistent CTest results")
    suite = ET.Element("testsuite", name=f"OrbitSync-{config}", tests=str(len(cases)))
    props = ET.SubElement(suite, "properties")
    ET.SubElement(props, "property", name="MSVC", value=compiler)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        for key, pattern in (
            ("GITHUB_SHA", "[0-9a-f]{40}"),
            ("GITHUB_RUN_ID", "[0-9]+"),
            ("GITHUB_RUN_ATTEMPT", "[0-9]+"),
        ):
            value = os.environ.get(key, "")
            if not re.fullmatch(pattern, value):
                raise ValueError(f"Invalid {key}")
            ET.SubElement(props, "property", name=key, value=value)

    seen: set[str] = set()
    failures = 0
    for case in cases:
        name = case.get("name", "")
        duration = case.get("time", "")
        if name in seen or not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
            raise ValueError("Invalid or duplicate test name")
        if not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", duration):
            raise ValueError(f"Invalid duration for {name}")
        seen.add(name)
        result = ET.SubElement(suite, "testcase", name=name, classname=name, time=duration)
        if case.get("status") != "run" or any(
            case.find(tag) is not None for tag in ("failure", "error", "skipped")
        ):
            failures += 1
            ET.SubElement(result, "failure", message="Test did not pass. See CTest logs.")
    if required - seen:
        raise ValueError(f"Missing required tests: {sorted(required - seen)}")
    if not failures and any(
        source.get(k, "0") != "0" for k in ("failures", "errors", "disabled", "skipped")
    ):
        raise ValueError("CTest counts disagree with test results")
    suite.set("failures", str(failures))
    return suite


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("config", choices=("debug", "release"))
    parser.add_argument("--compiler", required=True)
    parser.add_argument("--extended", action="store_true")
    args = parser.parse_args()
    preset = f"windows-msvc-{args.config}"
    build = Path("build", preset).resolve()
    report = build / "ctest.xml"
    report.unlink(missing_ok=True)
    required = CORE | EXTENDED if args.extended else CORE
    with TemporaryDirectory(dir=build) as scratch:
        raw = Path(scratch, "raw.xml")
        run = subprocess.run(
            [
                "ctest",
                "--preset",
                preset,
                "--no-tests=error",
                "--output-on-failure",
                "--output-junit",
                raw,
            ],
            check=False,
        )
        try:
            suite = public_report(raw, required, args.compiler, args.config)
        except (OSError, ET.ParseError, ValueError) as error:
            print(f"Invalid CTest report: {error}", file=sys.stderr)
            return run.returncode or 1
    ET.ElementTree(suite).write(report, encoding="utf-8", xml_declaration=True)
    summary = (
        f"MSVC {args.compiler} / {args.config} / CTest {suite.get('tests')} tests, "
        f"{suite.get('failures')} failures / exit {run.returncode}"
    )
    print(summary)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with Path(path).open("a", encoding="utf-8") as stream:
            print(summary, file=stream)
    return run.returncode or int(suite.get("failures") != "0")


if __name__ == "__main__":
    sys.exit(main())
