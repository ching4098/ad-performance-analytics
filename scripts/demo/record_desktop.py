from __future__ import annotations

import argparse
import ctypes
import socket
import subprocess
import sys
import time
from pathlib import Path

from record import DEFAULT_WORK, OFFSCREEN, ROOT, SCRIPTS, demo_env, prepare
from winconsole import (
    PROCESS_INFORMATION,
    STARTF_USESHOWWINDOW,
    STARTUPINFOW,
    kernel32,
    user32,
    windows_of,
)

SW_SHOWMINNOACTIVE = 7
SW_SHOWNOACTIVATE = 4
SWP_NOACTIVATE = 0x10
SWP_NOZORDER = 0x4
APP = ROOT / "app" / "target" / "debug" / "adperf-app.exe"
WIDTH, HEIGHT = 1200, 780


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def launch(env: dict[str, str]) -> PROCESS_INFORMATION:
    si = STARTUPINFOW()
    si.cb = ctypes.sizeof(si)
    si.dwFlags = STARTF_USESHOWWINDOW
    si.wShowWindow = SW_SHOWMINNOACTIVE
    pi = PROCESS_INFORMATION()
    block = "\0".join(f"{k}={v}" for k, v in env.items()) + "\0\0"
    ok = kernel32.CreateProcessW(
        None,
        ctypes.create_unicode_buffer(f'"{APP}"'),
        None,
        None,
        False,
        0x00000400 | 0x00000008,
        ctypes.create_unicode_buffer(block),
        None,
        ctypes.byref(si),
        ctypes.byref(pi),
    )
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return pi


def park(pid: int) -> None:
    for _ in range(100):
        for hwnd in windows_of(pid):
            if user32.IsWindowVisible(hwnd) or user32.IsIconic(hwnd):
                buf = ctypes.create_unicode_buffer(64)
                user32.GetClassNameW(hwnd, buf, 64)
                if buf.value.startswith("Tauri"):
                    user32.SetWindowPos(
                        hwnd,
                        0,
                        OFFSCREEN[0],
                        OFFSCREEN[1],
                        WIDTH,
                        HEIGHT,
                        SWP_NOACTIVATE | SWP_NOZORDER,
                    )
                    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
                    return
        time.sleep(0.1)
    raise RuntimeError("app window not found")


def stop(pi: PROCESS_INFORMATION, work: Path) -> None:
    subprocess.run(
        ["taskkill", "/F", "/T", "/PID", str(pi.dwProcessId)], capture_output=True, check=False
    )
    kernel32.CloseHandle(pi.hProcess)
    subprocess.run(
        [str(SCRIPTS / "adperf-engine.exe"), "service", "stop"],
        env=demo_env(work),
        check=False,
        capture_output=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record the desktop app into docs/media/desktop.gif."
    )
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK)
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "media" / "desktop.gif")
    parser.add_argument(
        "--driver", type=Path, default=Path(__file__).with_name("record-desktop.mjs")
    )
    args = parser.parse_args()
    prepare(args.work)
    if not APP.exists():
        raise SystemExit(
            f"build the app first: cd app && pnpm tauri build --debug --no-bundle ({APP})"
        )
    port = free_port()
    env = demo_env(args.work)
    env["WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS"] = f"--remote-debugging-port={port}"
    env["WEBVIEW2_USER_DATA_FOLDER"] = str(args.work / "webview")
    frames = args.work / "frames-desktop"
    pi = launch(env)
    try:
        park(pi.dwProcessId)
        subprocess.run(
            ["node", str(args.driver), str(port), str(frames), str(WIDTH), str(HEIGHT)], check=True
        )
    finally:
        stop(pi, args.work)
    maker = Path(__file__).with_name("make_gif.py")
    subprocess.run([sys.executable, str(maker), str(frames), str(args.out)], check=True)


if __name__ == "__main__":
    main()
