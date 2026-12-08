from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageChops

USAGE = "Assemble a looping GIF from a folder of PNG frames and durations.json."


def merge(frames: list[Image.Image], durations: list[int]) -> tuple[list[Image.Image], list[int]]:
    kept: list[Image.Image] = []
    spans: list[int] = []
    for image, span in zip(frames, durations, strict=True):
        if kept and ImageChops.difference(kept[-1], image).getbbox() is None:
            spans[-1] += span
        else:
            kept.append(image)
            spans.append(span)
    return kept, spans


def thin(
    frames: list[Image.Image], durations: list[int], floor: int
) -> tuple[list[Image.Image], list[int]]:
    kept: list[Image.Image] = []
    spans: list[int] = []
    carry = 0
    for image, span in zip(frames, durations, strict=True):
        carry += span
        if carry >= floor:
            kept.append(image)
            spans.append(carry)
            carry = 0
    if carry and spans:
        spans[-1] += carry
    return kept, spans


def build(folder: Path, out: Path, width: int, colors: int) -> None:
    durations = json.loads((folder / "durations.json").read_text())
    paths = sorted(folder.glob("*.png"))
    frames = []
    for path in paths:
        image = Image.open(path).convert("RGB")
        if width and image.width != width:
            image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
        frames.append(image)
    frames, durations = merge(frames, durations)
    frames, durations = thin(frames, durations, 80)
    durations[-1] += 1500
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * min(len(frames), 12)))
    step = max(1, len(frames) // 12)
    for slot, index in enumerate(range(0, len(frames), step)):
        if slot >= 12:
            break
        sheet.paste(frames[index], (0, slot * frames[0].height))
    palette = sheet.quantize(
        colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    quantized = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
    out.parent.mkdir(parents=True, exist_ok=True)
    quantized[0].save(
        out,
        save_all=True,
        append_images=quantized[1:],
        duration=durations,
        loop=0,
        optimize=True,
        disposal=1,
    )
    seconds = sum(durations) / 1000
    print(f"{out} {out.stat().st_size / 1e6:.2f} MB, {seconds:.1f} s, {len(quantized)} frames")


def main() -> None:
    parser = argparse.ArgumentParser(description=USAGE)
    parser.add_argument("frames", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=0)
    parser.add_argument("--colors", type=int, default=128)
    args = parser.parse_args()
    build(args.frames, args.out, args.width, args.colors)


if __name__ == "__main__":
    main()
