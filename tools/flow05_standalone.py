"""DISK-01/05 standalone motion review of the iteration 04 F family.

Uses the unchanged iteration 04 Field and shaders. Every frame is one 30 Hz
simulation tick, so MP4 playback is real simulation time. Writes MP4 grids,
per-lifetime MP4s and frame-sequence sheets of renewal events."""

import argparse
import json
from pathlib import Path

import moderngl
from PIL import Image, ImageDraw, ImageFont

from flow03 import HZ, ROOT, check_device, pixels
from flow04 import EXTENT, Field
from video import Mp4Writer

OUT = ROOT / "renders/refinements/DISK-01/05/standalone"
# Label, base case and lifetime override in local periods (None keeps the case).
FIELDS = {
    "B": ("B", None), "F-short 0.32": ("F-short", None), "F-0.40": ("F", 0.40), "F-0.48": ("F", 0.48),
    "F 0.64": ("F", None), "F-long 1.28": ("F-long", None),
}


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def make_field(ctx, label, n, seed):
    case, lifetime = FIELDS[label]
    field = Field(ctx, case, n, seed)
    if lifetime is not None:
        field.program["lifetime_orbits"].value = lifetime
        field.reset()
    return field


def grid_video(ctx, labels, start, seconds, panel, channel, path, seed):
    fields = [make_field(ctx, label, 2048, seed) for label in labels]
    target = ctx.simple_framebuffer((panel, panel), components=4)
    columns = 2 if len(labels) == 4 else 3
    rows = (len(labels)+columns-1)//columns
    size = (columns*panel, rows*panel)
    title = font(max(14, panel//22))
    with Mp4Writer(path, size, HZ) as writer:
        for tick in range(start*HZ, (start+seconds)*HZ):
            canvas = Image.new("RGB", size)
            draw = ImageDraw.Draw(canvas)
            for index, (label, field) in enumerate(zip(labels, fields, strict=True)):
                field.seek(tick)
                field.display(target, channel)
                x, y = (index % columns)*panel, (index//columns)*panel
                canvas.paste(pixels(target), (x, y))
                draw.text((x+10, y+8), f"{label}   t = {tick/HZ:6.2f} s", fill="white", font=title)
            writer.write(canvas)
        info = writer.close()
    target.release()
    return info


def renewal_sheet(ctx, label, start, frames, stride, path, seed, n=2048, tile=256):
    """Native-resolution crops at fixed ticks: the 512-pixel iteration 03/04 crop."""
    field = make_field(ctx, label, n, seed)
    full = ctx.simple_framebuffer((n, n), components=4)
    cx, cy = int(n*(0.5+9.6/EXTENT)), int(n*(0.5-7.2/EXTENT))
    columns = 6
    rows = (frames+columns-1)//columns
    sheet = Image.new("RGB", (columns*(tile+4), rows*(tile+22)), (17, 18, 23))
    draw = ImageDraw.Draw(sheet)
    small = font(13)
    for k in range(frames):
        tick = start*HZ + k*stride
        field.seek(tick)
        field.display(full, 0)
        crop = pixels(full).crop((cx-256, cy-256, cx+256, cy+256)).resize((tile, tile), Image.Resampling.LANCZOS)
        x, y = (k % columns)*(tile+4), (k//columns)*(tile+22)
        sheet.paste(crop, (x, y))
        draw.text((x+4, y+tile+3), f"{label} | t = {tick/HZ:.2f} s", fill="white", font=small)
    sheet.save(path)
    full.release()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    ctx = moderngl.create_standalone_context(require=330)
    check_device(ctx)
    args.out.mkdir(parents=True, exist_ok=True)
    record = {"renderer": ctx.info["GL_RENDERER"], "seed": args.seed, "field_side": 2048, "videos": {}}
    main4 = ["B", "F-short 0.32", "F 0.64", "F-long 1.28"]
    record["videos"]["grid-density-290s"] = grid_video(ctx, main4, 290, 10, 540, 0,
                                                       args.out/"grid-density-290-300s.mp4", args.seed)
    record["videos"]["grid-gold-290s"] = grid_video(ctx, main4, 290, 10, 540, 2,
                                                    args.out/"grid-gold-290-300s.mp4", args.seed)
    lifetimes = ["F-short 0.32", "F-0.40", "F-0.48", "F 0.64", "F-long 1.28", "B"]
    record["videos"]["lifetimes-density-120s"] = grid_video(ctx, lifetimes, 120, 10, 432, 0,
                                                            args.out/"lifetimes-density-120-130s.mp4", args.seed)
    for label in ("F-short 0.32", "F 0.64", "F-long 1.28", "F-0.48"):
        name = label.split()[0]
        renewal_sheet(ctx, label, 120, 36, 3, args.out/f"renewal-{name}-120s-0.1s.png", args.seed)
    (args.out/"standalone.json").write_text(json.dumps(record, indent=2)+"\n", encoding="utf-8")
    print(f"Standalone motion: {args.out}")


if __name__ == "__main__":
    main()
