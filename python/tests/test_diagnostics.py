"""Exercise engine logging from both the installed wheel and editable source."""

import io
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import CancelledError, ThreadPoolExecutor
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime
from pathlib import Path
from typing import Any

from orbitsync_engine.diagnostics import EngineLog, EngineLogError

RUN_ID = "12345678-1234-5678-9abc-0123456789ab"


def read_rows(root: Path) -> list[dict[str, Any]]:
    paths = sorted(root.glob("engine.[1-9].jsonl"), reverse=True)
    paths.append(root / "engine.jsonl")
    return [json.loads(line) for path in paths for line in path.read_text("utf-8").splitlines()]


class EngineLogTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory(prefix="OrbitSync log ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "计算 日志"

    def test_async_cancel_preserves_protocol_bytes(self) -> None:
        # A real child process sends two opaque frames around a cancelled asyncio task.
        program = r"""
import asyncio
import logging
import sys
from pathlib import Path

logging.basicConfig(stream=sys.stdout, level=logging.INFO)
from orbitsync_engine.diagnostics import EngineLog

async def exercise():
    ready = asyncio.Event()
    with EngineLog(Path(sys.argv[1])) as log:
        async def worker():
            with log.run("demo-1", request_id="r1") as run:
                ready.set()
                run.cancel_requested()
                await asyncio.Event().wait()

        task = asyncio.create_task(worker())
        await ready.wait()
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            return
        raise AssertionError("Cancellation swallowed")

sys.stdout.buffer.write(b'\x00\x00\x00\x02{}')
asyncio.run(exercise())
sys.stdout.buffer.write(b'\x00\x00\x00\x02[]')
"""
        child = subprocess.run(
            [sys.executable, "-I", "-c", program, str(self.root)],
            capture_output=True,
            timeout=20,
        )
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(child.stderr, b"")
        self.assertEqual(child.stdout, b"\0\0\0\2{}\0\0\0\2[]")
        rows = read_rows(self.root)
        self.assertEqual(
            [row["event"] for row in rows],
            ["run.started", "run.cancel_requested", "run.cancelled"],
        )
        for row in rows:
            self.assertEqual((row["run_id"], row["request_id"]), ("demo-1", "r1"))
            self.assertEqual((row["module"], row["level"]), ("ENG", "INFO"))
            self.assertGreater(row["thread"], 0)
            self.assertGreater(row["process"], 0)
            self.assertTrue(row["timestamp"].endswith("Z"))
            datetime.fromisoformat(row["timestamp"])

    def test_requested_is_not_cancelled(self) -> None:
        with EngineLog(self.root) as log:
            with log.run(RUN_ID) as run:
                run.heartbeat()
                run.cancel_requested()
            with self.assertRaises(EngineLogError):
                run.heartbeat()
        self.assertEqual(
            [(r["event"], r["run_id"]) for r in read_rows(self.root)],
            [(name, RUN_ID) for name in ("run.started", "run.cancel_requested", "run.finished")],
        )

    def test_failure_does_not_log_payloads_or_modify_root(self) -> None:
        root = logging.getLogger()
        before = root.level, list(root.handlers)
        failure = ValueError("PRIVATE payload")
        with EngineLog(self.root) as log:
            with self.assertRaises(ValueError) as caught:
                with log.run('run-1"\nPRIVATE', request_id="token=PRIVATE"):
                    raise failure
            self.assertIs(caught.exception, failure)
        self.assertEqual((root.level, root.handlers), before)
        rows = read_rows(self.root)
        self.assertEqual(len(rows), 2)
        self.assertEqual((rows[-1]["level"], rows[-1]["event"]), ("ERROR", "run.failed"))
        self.assertNotIn("PRIVATE", json.dumps(rows))
        for row in rows:
            self.assertIsNone(row["run_id"])
            self.assertIsNone(row["request_id"])

    def test_concurrent_runs_across_rotation(self) -> None:
        barrier = threading.Barrier(2, timeout=10)
        with EngineLog(self.root, debug=True, bytes_per_file=2048) as log:

            def worker(number: int) -> None:
                with log.run(f"run-{number}", request_id=f"r{number}") as run:
                    barrier.wait()
                    for _ in range(12):
                        run.heartbeat()

            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(worker, (1, 2)))
        self.assertTrue((self.root / "engine.1.jsonl").exists())
        rows = read_rows(self.root)
        self.assertEqual(len(rows), 28)
        self.assertEqual(len({r["thread"] for r in rows}), 2)
        for number in (1, 2):
            group = [r for r in rows if r["run_id"] == f"run-{number}"]
            self.assertEqual({r["request_id"] for r in group}, {f"r{number}"})
            self.assertEqual([r["level"] for r in group], ["INFO", *(["DEBUG"] * 12), "INFO"])
            self.assertEqual(group[-1]["event"], "run.finished")

    def test_retention_and_reopen(self) -> None:
        self.root.mkdir()
        old = time.time() - 31 * 86400
        unrelated = self.root / "desktop.jsonl"
        expired = self.root / "engine.1.jsonl"
        for path in (expired, unrelated):
            path.write_text("keep")
            os.utime(path, (old, old))
        with EngineLog(self.root, bytes_per_file=512, file_count=2) as log:
            self.assertFalse(expired.exists())
            with self.assertRaises(EngineLogError):
                EngineLog(self.root)
            for i in range(10):
                with log.run(f"run-{i}"):
                    pass
        log.close()
        with self.assertRaises(EngineLogError):
            with log.run("run-10"):
                pass
        self.assertEqual(unrelated.read_text(), "keep")
        files = list(self.root.glob("engine*.jsonl"))
        self.assertEqual(len(files), 2)
        self.assertTrue(all(path.stat().st_size <= 512 for path in files))
        self.assertEqual(read_rows(self.root)[-1]["run_id"], "run-9")
        with EngineLog(self.root):
            pass

    def test_write_failure_keeps_original_cancellation(self) -> None:
        output = io.StringIO()
        with redirect_stderr(output), redirect_stdout(output):
            with EngineLog(self.root, bytes_per_file=512, file_count=2) as log:
                (self.root / "engine.1.jsonl").mkdir()
                with self.assertRaises(CancelledError) as caught:
                    with log.run(RUN_ID, request_id="r1") as run:
                        run.cancel_requested()
                        raise CancelledError("PRIVATE")
                self.assertIn(
                    "Engine terminal event could not be written", caught.exception.__notes__
                )
                with self.assertRaises(EngineLogError):
                    with log.run("run-2"):
                        pass
        self.assertEqual(output.getvalue(), "")

    def test_file_safety_and_options(self) -> None:
        with self.assertRaises(ValueError):
            EngineLog(Path("relative"))
        with self.assertRaises(ValueError):
            EngineLog(self.root, file_count=1)
        self.root.mkdir()
        original = self.root / "preserve"
        original.write_text("original")
        for name in ("engine.jsonl", "engine.lock", "engine.1.jsonl"):
            with self.subTest(name=name):
                alias = self.root / name
                alias.unlink(missing_ok=True)
                os.link(original, alias)
                with self.assertRaises(EngineLogError):
                    EngineLog(self.root)
                self.assertTrue(alias.samefile(original))
                alias.unlink()
                self.assertEqual(original.read_text(), "original")
