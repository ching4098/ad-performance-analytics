from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image
from winconsole import Console, clean_env

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = Path(sys.executable).parent
DEFAULT_WORK = Path(os.environ.get("TEMP", ".")) / "adperf-demo"
OFFSCREEN = (6000, 200)


def demo_env(work: Path) -> dict[str, str]:
    bin_dir = work / "bin"
    return clean_env(
        {
            "ADPERF_DATA_DIR": str(work / "data"),
            "PYTHONPATH": str(ROOT / "src"),
            "PYTHONUTF8": "1",
            "PATH": f"{bin_dir};{SCRIPTS};{os.environ['PATH']}",
            "PROMPT": "$G ",
        }
    )


def prepare(work: Path) -> None:
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "demo" / "build_ledger.py"), "--work", str(work)],
        check=True,
    )
    bin_dir = work / "bin"
    bin_dir.mkdir(parents=True, exist_ok=True)
    front = ROOT / "app" / "target" / "debug" / "adperf.exe"
    if not front.exists():
        raise SystemExit(
            f"build the front binary first: cd app && cargo build -p adperf-tui --bin adperf ({front})"
        )
    shutil.copy2(front, bin_dir / "adperf.exe")


class Recorder:
    def __init__(self, console: Console, fps: float):
        self.console = console
        self.interval = 1.0 / fps
        self.frames: list[tuple[Image.Image, float]] = []
        self.start = time.perf_counter()

    def wait(self, seconds: float) -> None:
        end = time.perf_counter() + seconds
        while True:
            now = time.perf_counter()
            self.frames.append((self.console.frame(), now - self.start))
            remaining = end - time.perf_counter()
            if remaining <= 0:
                return
            time.sleep(min(self.interval, remaining))

    def press(self, name: str, after: float = 1.2) -> None:
        self.console.press(name)
        self.wait(after)

    def type(self, text: str, delay: float = 0.07) -> None:
        for char in text:
            self.console.type_char(char)
            self.wait(delay)

    def quietly(self, text: str) -> None:
        for char in text:
            self.console.type_char(char)
            time.sleep(0.02)
        self.console.press("enter")
        time.sleep(0.5)

    def save(self, folder: Path) -> None:
        if folder.exists():
            shutil.rmtree(folder)
        folder.mkdir(parents=True)
        times = [t for _, t in self.frames]
        marks = []
        for index, (image, _) in enumerate(self.frames):
            image.save(folder / f"{index:04d}.png")
            nxt = times[index + 1] if index + 1 < len(times) else times[index] + self.interval
            marks.append(round((nxt - times[index]) * 1000))
        (folder / "durations.json").write_text(json.dumps(marks))
