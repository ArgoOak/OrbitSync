"""File-only diagnostics for the standalone engine and its callers."""

import asyncio
import json
import logging
import os
import re
import stat
import sys
import threading
import time
from collections.abc import Iterator
from concurrent.futures import CancelledError
from contextlib import contextmanager
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from types import TracebackType
from typing import BinaryIO, Self

_UUID = r"[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}"
_RUN_ID = re.compile(rf"(?:{_UUID}|(?:run|demo)-[0-9]{{1,20}})")
_REQUEST_ID = re.compile(rf"(?:{_UUID}|r[0-9]{{1,20}})")
_MAX_FILES = 10
_LEVELS = {logging.DEBUG: "DEBUG", logging.INFO: "INFO", logging.ERROR: "ERROR"}


class EngineLogError(OSError):
    """A diagnostic file could not be opened, written or closed."""


class _FileHandler(RotatingFileHandler):
    def handleError(self, record: logging.LogRecord) -> None:
        # StreamHandler normally prints a traceback and the message on stderr.
        raise EngineLogError("Engine log write failed") from None

    def rotation_filename(self, default_name: str) -> str:
        base, index = default_name.rsplit(".", 1)
        return str(Path(base).with_suffix(f".{index}.jsonl"))


def _file_info(path: Path) -> os.stat_result | None:
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise EngineLogError("Unsafe engine log file")
    if sys.platform == "win32" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise EngineLogError("Unsafe engine log file")
    return info


def _lock_directory(directory: Path) -> BinaryIO:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "engine.lock"
    _file_info(path)
    lock = path.open("a+b")
    try:
        if sys.platform == "win32":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BaseException:
        lock.close()
        raise
    return lock


def _prepare_files(directory: Path, file_count: int) -> None:
    cutoff = time.time() - 30 * 86400
    for index in range(_MAX_FILES):
        path = directory / (f"engine.{index}.jsonl" if index else "engine.jsonl")
        info = _file_info(path)
        if info is not None and (index >= file_count or info.st_mtime < cutoff):
            path.unlink()


class EngineLog:
    """Own one engine log directory, shared by runs within a single process.

    Use as a context manager. File sizes are in bytes and the active file counts
    toward the retention limit. Close only after producers have stopped.
    """

    def __init__(
        self,
        directory: Path,
        *,
        debug: bool = False,
        bytes_per_file: int = 20 * 1024 * 1024,
        file_count: int = _MAX_FILES,
    ) -> None:
        if not directory.is_absolute() or bytes_per_file < 512 or not 2 <= file_count <= _MAX_FILES:
            raise ValueError("Expected an absolute directory, at least 512 bytes and 2-10 files")
        self._debug = debug
        self._mutex = threading.Lock()
        self._closed = False
        try:
            self._lock = _lock_directory(directory)
            try:
                _prepare_files(directory, file_count)
                self._handler = _FileHandler(
                    directory / "engine.jsonl",
                    maxBytes=bytes_per_file,
                    backupCount=file_count - 1,
                    encoding="utf-8",
                )
            except BaseException:
                self._lock.close()
                raise
        except OSError:
            raise EngineLogError("Engine log unavailable") from None

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            self.close()
        except EngineLogError:
            if exc is None:
                raise
            exc.add_note("Engine log close failed")

    def close(self) -> None:
        """Flush the file and release directory ownership. Repeated calls are safe."""
        with self._mutex:
            if self._closed:
                return
            self._closed = True
            try:
                try:
                    self._handler.close()
                finally:
                    self._lock.close()
            except OSError:
                raise EngineLogError("Engine log close failed") from None

    def _write(
        self, run: RunLog, event: str, level: int = logging.INFO, *, terminal: bool = False
    ) -> None:
        with self._mutex:
            if self._closed or not run._active:
                raise EngineLogError("Engine log or run is closed")
            if terminal:
                run._active = False
            if level == logging.DEBUG and not self._debug:
                return
            timestamp = datetime.now(UTC).isoformat(timespec="milliseconds")
            data = {
                "timestamp": timestamp.replace("+00:00", "Z"),
                "level": _LEVELS[level],
                "process": os.getpid(),
                "thread": threading.get_native_id(),
                "module": "ENG",
                "event": event,
                "run_id": run._run_id,
                "request_id": run._request_id,
            }
            # Bypass the host's logging configuration, handlers and record factory.
            message = json.dumps(data, separators=(",", ":"))
            self._handler.handle(logging.LogRecord("ENG", level, "", 0, message, (), None))

    @contextmanager
    def run(self, run_id: str, *, request_id: str | None = None) -> Iterator[RunLog]:
        """Record one run and its terminal outcome without consuming the caller's exception."""
        run = RunLog(self, run_id, request_id)
        self._write(run, "run.started")
        try:
            yield run
        except BaseException as exc:
            cancelled = isinstance(exc, (asyncio.CancelledError, CancelledError, KeyboardInterrupt))
            try:
                if cancelled:
                    self._write(run, "run.cancelled", terminal=True)
                else:
                    self._write(run, "run.failed", logging.ERROR, terminal=True)
            except EngineLogError:
                exc.add_note("Engine terminal event could not be written")
            raise
        else:
            self._write(run, "run.finished", terminal=True)


class RunLog:
    """A run-scoped event writer. Only non-sensitive correlation IDs are retained."""

    def __init__(self, log: EngineLog, run_id: str, request_id: str | None) -> None:
        self._log = log
        self._run_id = run_id if _RUN_ID.fullmatch(run_id) else None
        self._request_id = request_id if request_id and _REQUEST_ID.fullmatch(request_id) else None
        self._active = True

    def cancel_requested(self) -> None:
        """Record a request without assuming that the operation has stopped."""
        self._log._write(self, "run.cancel_requested")

    def heartbeat(self) -> None:
        """Record a progress heartbeat at debug level."""
        self._log._write(self, "engine.heartbeat", logging.DEBUG)
