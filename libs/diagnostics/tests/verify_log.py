"""Verify the desktop logger from outside its process, including destructor shutdown."""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

PROBE, CONFIG = sys.argv[1:] if __name__ == "__main__" else ("", "")


class DesktopLogTest(unittest.TestCase):
    def read_logs(self, directory: Path, limit: int, count: int) -> list[dict[str, Any]]:
        files = sorted(directory.glob("desktop.[1-9].jsonl"), reverse=True)
        self.assertTrue(files, "expected rotation")
        files.append(directory / "desktop.jsonl")
        self.assertLessEqual(len(files), count)
        records = []
        for path in files:
            data = path.read_bytes()
            self.assertLessEqual(len(data), limit)
            self.assertNotIn(b"PRIVATE", data)
            self.assertTrue(data.endswith(b"\n"))
            for line in data.decode("utf-8").splitlines():
                record = json.loads(line)
                self.assertTrue(record["timestamp"].endswith("Z"))
                datetime.fromisoformat(record["timestamp"])
                self.assertGreater(record["process"], 0)
                self.assertGreater(record["thread"], 0)
                self.assertIn(record["level"], ("INFO", "DEBUG", "ERROR"))
                records.append(record)
        return records

    def test_shutdown(self) -> None:
        with tempfile.TemporaryDirectory(prefix="OrbitSync logs ") as work:
            root = Path(work) / "日志 目录"
            events = root / "events"
            events.mkdir(parents=True)
            (root / "blocked").write_text("not a directory")
            unrelated = events / "other.jsonl"
            unrelated.write_text("keep")
            cleanup = root / "cleanup"
            cleanup.mkdir()
            expired = cleanup / "desktop.1.jsonl"
            (root / "alias").mkdir()
            os.link(unrelated, root / "alias" / "desktop.jsonl")
            expired.write_text("expired")
            old = time.time() - 31 * 86400
            for path in (expired, unrelated):
                os.utime(path, (old, old))
            subprocess.run([PROBE, root], check=True, timeout=60)
            self.assertFalse(expired.exists())
            self.assertEqual(unrelated.read_text(), "keep")
            self.assertTrue((root / "alias" / "desktop.jsonl").samefile(unrelated))

            rows = self.read_logs(events, 4096, 10)
            self.assertEqual(len(rows), 101 + (CONFIG == "Debug"))
            started = [row for row in rows if row["event"] == "run.started"]
            self.assertEqual(
                Counter(r["run_id"] for r in started), Counter(f"run-{i}" for i in range(1, 97))
            )
            self.assertEqual(len({r["thread"] for r in started}), 2)
            self.assertEqual(len({r["process"] for r in rows}), 1)
            self.assertTrue(all(r["module"] == "APP" and r["level"] == "INFO" for r in started))
            self.assertEqual(sum(r["level"] == "DEBUG" for r in rows), int(CONFIG == "Debug"))
            self.assertEqual(rows[-5]["run_id"], "demo-1")
            self.assertEqual(rows[-4]["run_id"], "12345678-1234-5678-9abc-0123456789ab")
            self.assertEqual(rows[-4]["code"], "CORE-1002")
            self.assertEqual(rows[-4]["level"], "ERROR")
            self.assertEqual(rows[-4]["module"], "CORE")
            self.assertIs(rows[-4]["retryable"], False)
            self.assertEqual(rows[-4]["params"], {"field": "version"})
            self.assertEqual(rows[-3]["params"], {})
            self.assertIsNone(rows[-3]["run_id"])
            self.assertIsNone(rows[-2]["run_id"])
            self.assertEqual(rows[-1]["run_id"], "run-97")
            limited = self.read_logs(root / "limited", 512, 2)
            self.assertLess(len(limited), 33)
            self.assertEqual(limited[-1]["run_id"], "run-32")
            print(f"{CONFIG}: {len(rows)} records, 96 unique runs, final flush verified")


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]])
