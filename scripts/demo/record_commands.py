from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from record import DEFAULT_WORK, OFFSCREEN, ROOT, SCRIPTS, Recorder, demo_env, prepare
from winconsole import Console

COLS, ROWS = 150, 42
FPS = 12
STEPS = (("adperf run --show 3", 5.5), ("adperf brief", 4.5), ("adperf changes", 5.5))


def script(rec: Recorder) -> None:
    rec.wait(0.8)
    for index, (command, hold) in enumerate(STEPS):
        if index:
            rec.type("cls", 0.05)
            rec.press("enter", 0.4)
        rec.type(command)
        rec.wait(0.5)
        rec.press("enter", hold)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record the script commands into docs/media/script-commands.gif."
    )
    parser.add_argument("--work", type=Path, default=DEFAULT_WORK)
    parser.add_argument("--out", type=Path, default=ROOT / "docs" / "media" / "script-commands.gif")
    args = parser.parse_args()
    prepare(args.work)
    console = Console("cmd.exe /q /k cls", demo_env(args.work), COLS, ROWS, *OFFSCREEN)
    try:
        rec = Recorder(console, FPS)
        script(rec)
        rec.save(args.work / "frames-commands")
    finally:
        console.close()
        subprocess.run(
            [str(SCRIPTS / "adperf-engine.exe"), "service", "stop"],
            env=demo_env(args.work),
            check=False,
            capture_output=True,
        )
    maker = Path(__file__).with_name("make_gif.py")
    subprocess.run(
        [sys.executable, str(maker), str(args.work / "frames-commands"), str(args.out)], check=True
    )


if __name__ == "__main__":
    main()
