from __future__ import annotations

import errno
from pathlib import Path

import duckdb

from adperf.contract.types import Code
from adperf.errors import Refusal

LOCKED = ("already open in", "being used by another process", "could not set lock")
FULL = ("no space left", "not enough space", "disk full", "disk is full")
DENIED = ("permission denied", "access is denied", "read-only", "read only")
FULL_ERRNOS = (errno.ENOSPC, errno.EDQUOT)
DENIED_ERRNOS = (errno.EACCES, errno.EPERM, errno.EROFS)
WINDOWS_DISK_FULL = 112


def _named(path: Path | None) -> str:
    return f"The ledger {path}" if path is not None else "The ledger"


def _full(path: Path | None) -> Refusal:
    return Refusal(Code.ledger_full, f"{_named(path)} could not be written.")


def _denied(path: Path | None) -> Refusal:
    return Refusal(Code.ledger_read_only, f"{_named(path)} cannot be written.")


def refusal_for(exc: BaseException, path: Path | None = None) -> Refusal | None:
    if isinstance(exc, Refusal):
        return exc
    if isinstance(exc, OSError):
        if exc.errno in FULL_ERRNOS or getattr(exc, "winerror", None) == WINDOWS_DISK_FULL:
            return _full(path)
        if isinstance(exc, PermissionError) or exc.errno in DENIED_ERRNOS:
            return _denied(path)
        return None
    if isinstance(exc, duckdb.Error):
        text = str(exc).lower()
        if any(marker in text for marker in LOCKED):
            return Refusal(Code.ledger_locked, f"{_named(path)} is in use by another process.")
        if any(marker in text for marker in FULL):
            return _full(path)
        if any(marker in text for marker in DENIED):
            return _denied(path)
        if isinstance(exc, duckdb.IOException):
            return Refusal(Code.ledger_corrupt, f"{_named(path)} could not be read.")
    return None
