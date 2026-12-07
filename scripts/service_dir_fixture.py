from __future__ import annotations

import hashlib
import json
import ntpath
import os
import posixpath
import sys
import types
from pathlib import Path

from adperf.config import Settings
from adperf.service import state

OUT = (
    Path(__file__).resolve().parents[1] / "app" / "crates" / "adperf-client" / "tests" / "fixtures"
)
WINDOWS_INPUTS = [
    r"C:\adperf-fixture\data\ledger.duckdb",
    r"C:\adperf-fixture\data\..\ledger.duckdb",
    r"C:\adperf-fixture\.\data\ledger.duckdb",
    r"C:\adperf-fixture\データ\ledger.duckdb",
]
POSIX_INPUTS = [
    "/srv/adperf/data/ledger.duckdb",
    "/srv/adperf/data/../ledger.duckdb",
    "/srv/adperf/./data/ledger.duckdb",
    "/srv/adperf/データ/ledger.duckdb",
]
HOME = {"windows": r"C:\Users\Someone", "mac": "/Users/someone", "other": "/home/someone"}


def digest_of(resolved: str) -> str:
    return hashlib.sha1(resolved.encode()).hexdigest()[:8]


def case(platform: str, text: str) -> dict[str, str]:
    on_host = (platform == "windows") == (sys.platform == "win32")
    if on_host:
        resolved = str(Path(text).resolve())
    else:
        resolved = (ntpath if platform == "windows" else posixpath).normpath(text)
    return {
        "platform": platform,
        "input": text,
        "resolved": resolved,
        "digest": digest_of(resolved),
    }


def state_dir_for(platform: str, ledger: str) -> dict[str, str]:
    saved = dict(os.environ)
    fake = {"windows": "win32", "mac": "darwin", "other": "linux"}[platform]
    os.environ.update(
        LOCALAPPDATA=r"C:\Users\Someone\AppData\Local",
        USERPROFILE=HOME[platform],
        HOME=HOME[platform],
        XDG_STATE_HOME="/var/state/someone",
    )
    real_sys = state.sys
    state.sys = types.SimpleNamespace(platform=fake)
    try:
        settings = Settings(ledger_path=Path(ledger), service_dir=None)
        resolved_ledger = str(settings.ledger.resolve())
        where = state.state_dir(settings)
    finally:
        state.sys = real_sys
        os.environ.clear()
        os.environ.update(saved)
    return {
        "platform": platform,
        "local_app_data": r"C:\Users\Someone\AppData\Local",
        "home": HOME[platform],
        "xdg_state_home": "/var/state/someone",
        "ledger": resolved_ledger,
        "dir": str(where).replace("\\", "/"),
    }


def main() -> None:
    cases = [case("windows", t) for t in WINDOWS_INPUTS] + [case("posix", t) for t in POSIX_INPUTS]
    dirs = [state_dir_for("windows", WINDOWS_INPUTS[0])]
    dirs += [state_dir_for(p, "/srv/adperf/data/ledger.duckdb") for p in ("mac", "other")]
    OUT.mkdir(parents=True, exist_ok=True)
    text = json.dumps({"cases": cases, "dirs": dirs}, indent=2, ensure_ascii=False) + "\n"
    (OUT / "service_dir.json").write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
