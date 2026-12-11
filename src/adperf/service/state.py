from __future__ import annotations

import getpass
import hashlib
import os
import stat
import subprocess
import sys
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from adperf.config import Settings
from adperf.contract.types import Code
from adperf.errors import Refusal

FILE = "service.json"
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
ERROR_ACCESS_DENIED = 5
STILL_ACTIVE = 259
PID_MAX = 2**32 - 1 if sys.platform == "win32" else 2**31 - 1
PORT_MAX = 65535


class StateError(RuntimeError):
    pass


class DamagedInfo(Refusal):
    pass


class ServiceInfo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pid: int = Field(ge=1, le=PID_MAX)
    port: int = Field(ge=1, le=PORT_MAX)
    token: str
    service_id: str
    engine: str
    contract: str


def state_dir(settings: Settings) -> Path:
    if settings.service_dir is not None:
        return settings.service_dir
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    where = hashlib.sha1(str(settings.ledger.resolve()).encode()).hexdigest()[:8]
    return base / "adperf" / where


def info_path(settings: Settings) -> Path:
    return state_dir(settings) / FILE


def _principals(path: Path) -> list[str]:
    out = subprocess.run(["icacls", str(path)], capture_output=True, text=True, check=True).stdout
    names = []
    for line in out.splitlines():
        entry = line.removeprefix(str(path)).strip()
        if entry and ":(" in entry:
            names.append(entry.split(":(")[0].strip())
    return names


def only_the_user_on_windows(path: Path) -> bool:
    me = getpass.getuser().lower()
    names = _principals(path)
    return bool(names) and all(n.lower().rsplit("\\", 1)[-1] == me for n in names)


def only_the_user(path: Path) -> bool:
    if sys.platform == "win32":
        return only_the_user_on_windows(path)
    mode = stat.S_IMODE(path.stat().st_mode)
    return mode & 0o077 == 0 and path.stat().st_uid == os.getuid()


def secure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        subprocess.run(
            ["icacls", str(path), "/inheritance:r", "/grant:r", f"{getpass.getuser()}:(OI)(CI)F"],
            capture_output=True,
            check=True,
        )
    else:
        path.chmod(0o700)
    if not only_the_user(path):
        raise StateError(f"{path} is open to other users and could not be restricted")


def write_info(settings: Settings, info: ServiceInfo) -> Path:
    directory = state_dir(settings)
    secure_dir(directory)
    target = directory / FILE
    partial = directory / f"{FILE}.{info.pid}.partial"
    fd = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(info.model_dump_json())
        f.flush()
        os.fsync(f.fileno())
    os.replace(partial, target)
    if not only_the_user(target):
        target.unlink(missing_ok=True)
        raise StateError(f"{target} is open to other users and could not be restricted")
    return target


def pid_alive(pid: int) -> bool:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return ctypes.get_last_error() == ERROR_ACCESS_DENIED
        code = wintypes.DWORD()
        known = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return not known or code.value == STILL_ACTIVE
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def read_info(settings: Settings) -> ServiceInfo | None:
    path = info_path(settings)
    try:
        written = path.read_bytes()
    except FileNotFoundError:
        return None
    except OSError:
        raise Refusal(
            Code.service_state_corrupt, f"{path} exists but it is not readable."
        ) from None
    try:
        return ServiceInfo.model_validate_json(written)
    except ValidationError:
        raise DamagedInfo(Code.service_state_corrupt, f"{path} does not parse.") from None


def remove_info(settings: Settings, service_id: str) -> None:
    try:
        current = read_info(settings)
    except Refusal:
        return
    if current is not None and current.service_id == service_id:
        info_path(settings).unlink(missing_ok=True)
