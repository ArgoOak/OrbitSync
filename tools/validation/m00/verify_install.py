"""Reconcile returned evidence with installation manifests without executing guest files."""

import argparse
import csv
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from pathlib import Path


def verify(logs, manifest):
    def read(name):
        return (logs / name).read_text(encoding="utf-8-sig")

    summary = read("summary.txt")
    assert "No development tools detected by preflight" in summary
    assert "M00 PROBE PASS" in summary and "FAIL" not in summary
    assert re.findall(r"elapsed_ms=\d+ status=(\S+)", summary) == ["0"] * 10
    for line in (
        "install revision 1 OK",
        "upgrade revision 2 OK",
        "rollback revision 1 OK",
        "Uninstall: shortcut + registry removed, user file retained",
    ):
        assert line in summary, line
    assert read("user.orbit") == "M00-SYNTHETIC"
    with manifest.open(encoding="utf-8-sig", newline="") as stream:
        files = list(csv.DictReader(stream))
    for stage, rev in [("install", "1"), ("upgrade", "2"), ("rollback", "1")]:
        log = read(stage + ".txt")
        assert "Installation process succeeded." in log
        dest = Counter(
            x.replace("\\", "/").casefold()
            for x in re.findall(r"Dest filename: .*?\\星座 协同验证\\([^\r\n]+)", log)
        )
        expected = Counter(r["path"].casefold() for r in files if r["revision"] == rev)
        expected["unins000.exe"] += 1
        print(
            stage,
            len(dest),
            "paths,",
            sum((expected - dest).values()),
            "missing,",
            sum((dest - expected).values()),
            "unexpected",
        )
        assert dest == expected, (
            list((expected - dest).keys())[:5],
            list((dest - expected).keys())[:5],
        )
    assert "Uninstallation process succeeded." in read("remove.txt") and "Removed all? Yes" in read(
        "remove.txt"
    )
    for stage in ("initial", "updated", "restored"):
        engine = read(stage + "-ipc.log")
        view = read(stage + "-view.log")
        for target in (
            "protocol complete",
            "all Python import paths internal",
            "V08 numerical smoke tests passed",
            "SQLite roundtrip true",
            "exit 0 ok true",
            "rejects 2 partial 2",
        ):
            assert target in engine
        assert "teardown made 5 released 5 live 0" in view and "faults 0" in view
        print(stage, *re.findall(r"[\d.]+s (?:imports|computation) complete", engine))
    assert (logs / "layout.json").read_bytes() == (logs / "restored.json").read_bytes()
    assert json.loads(read("layout.json")) == {
        "camera": 1.1,
        "floating": ["viewport"],
        "root": {"panel": "catalog"},
    }
    with closing(
        sqlite3.connect(
            (logs / "result.sqlite").resolve().as_uri() + "?mode=ro&immutable=1",
            uri=True,
        )
    ) as db:
        db.execute("pragma trusted_schema=OFF")
        assert db.execute("pragma integrity_check").fetchall() == [("ok",)]
        rows = db.execute("select key,value from result").fetchall()
        assert len(rows) == 1 and rows[0][0] == "radius" and abs(rows[0][1] - 7160.67393627) < 1e-7
        print("SQLite integrity ok, radius", rows[0][1])
    print("Installation, upgrade, rollback and uninstall checks passed.")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("logs", type=Path)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    verify(args.logs, args.manifest)
