from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from record import DEFAULT_WORK, OFFSCREEN, ROOT, SCRIPTS, Recorder, demo_env, prepare
from winconsole import Console

COLS, ROWS = 112, 34
FPS = 12


def script(rec: Recorder) -> None:
    rec.wait(0.6)
    rec.type("adperf")
    rec.wait(0.4)
    rec.press("enter", 4.0)
    rec.press("down", 1.0)
    rec.press("down", 1.0)
    rec.press("enter", 2.2)
    rec.type("l")
    rec.wait(1.6)
    rec.type("l")
    rec.wait(1.6)
    rec.press("esc", 1.2)
    rec.type("2")
    rec.wait(3.0)
    rec.type("3")
    rec.wait(3.5)
    rec.type("5")
    rec.wait(5.0)
    rec.type("q")
    rec.wait(1.0)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record the terminal interface into docs/media/tui.gif."
    )
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK)
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "media" / "tui.gif")
    args = parser.parse_args()
    prepare(args.work)
    console = Console("cmd.exe /q /k cls", demo_env(args.work), COLS, ROWS, *OFFSCREEN)
    try:
        rec = Recorder(console, FPS)
        script(rec)
        rec.save(args.work / "frames-tui")
    finally:
        console.close()
        subprocess.run(
            [str(SCRIPTS / "adperf-engine.exe"), "service", "stop"],
            env=demo_env(args.work),
            check=False,
            capture_output=True,
        )
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).with_name("make_gif.py")),
            str(args.work / "frames-tui"),
            str(args.out),
        ],
        check=True,
    )


if __name__ == "__main__":
    main()
