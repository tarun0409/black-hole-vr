"""DISK-01/05 summary: stage tables, pipeline strips and matched comparison sheets.

Reads the probe and still outputs of tools/flow05_render.py (and the iteration 01
captures, when present). Images keep their rendered values: sheets downscale or
crop, but never renormalize per image."""

import argparse
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from flow05_render import CROPS, OUT, PRESETS, font  # noqa: E402

STAGE_ORDER = ("2a-exact-tracer-at-hit", "2b-texture-tracer-at-hit", "3-local-emissivity",
               "4-accumulated-rest-radiance", "5-observed-radiance", "6-linear-hdr",
               "7a-display-no-bloom", "7b-final-display")
STRIP = (("2a-exact-tracer.png", "2a exact tracer at hit"), ("2b-texture-tracer.png", "2b texture tracer"),
         ("3-emissivity-log2.png", "3 emissivity (log2, -4..4)"), ("5-observed-log2.png", "5 observed (log2, -4..4)"),
         ("6-hdr-log2.png", "6 linear HDR (log2, -8..4)"), ("7a-no-bloom.png", "7a display, no bloom"),
         ("7b-final.png", "7b final display"))


def fmt(value, digits=3):
    return "—" if value is None else f"{value:.{digits}g}"


def stage_tables(stages_dir: Path) -> list[str]:
    lines = ["# DISK-01 / 05 · stage survival tables", "",
             "720p, matched presets. Detail is the RMS of difference-of-Gaussian band-passes over analysed disk "
             "pixels: band 0-1 px is the finest. Tracer stages are in tracer units, radiance stages in log2 units "
             "(stops) and display stages in sRGB code values (0-255 luma). Correlation compares each band with "
             "the same band of the area-averaged exact tracer (its log for radiance and display stages).", ""]
    for size_dir in sorted(stages_dir.iterdir()):
        if not size_dir.is_dir():
            continue
        for variant_dir in sorted(size_dir.iterdir()):
            probe = variant_dir / "probe.json"
            if not probe.exists():
                continue
            data = json.loads(probe.read_text())
            lines += [f"## {variant_dir.name} · {size_dir.name}", "",
                      "| Preset | Texture vs area-average corr | Shoulder fraction | Median log-contrast transfer | "
                      "Final p05-p95 contrast at -2 / 0 / +2 EV | Fine detail code values at -2 / 0 / +2 EV |",
                      "| --- | ---: | ---: | ---: | --- | --- |"]
            for preset, entry in data["captures"].items():
                s = entry["stages"]
                sweep = s["display"]["exposure_sweep_final_contrast"]
                fine = s["display"]["exposure_sweep_fine_detail_code_values"]
                lines.append(
                    f"| {preset} | {s['sampling']['texture_lod']['correlation_vs_area_average']:.4f} | "
                    f"{s['display']['fraction_in_tone_shoulder']:.2f} | {s['display']['median_log_contrast_transfer']:.2f} | "
                    f"{sweep['-2']['relative_p05_p95']:.2f} / {sweep['0']['relative_p05_p95']:.2f} / "
                    f"{sweep['2']['relative_p05_p95']:.2f} | {fmt(fine['-2'], 2)} / {fmt(fine['0'], 2)} / {fmt(fine['2'], 2)} |")
            lines += ["", "| Preset | Stage | Detail RMS, bands 0-1 / 1-2 / 2-4 / 4-8 px | Correlation with tracer, same bands |",
                      "| --- | --- | --- | --- |"]
            for preset, entry in data["captures"].items():
                for stage in STAGE_ORDER:
                    rows = entry["stages"]["stages"][stage]["detail"][:4]
                    lines.append(f"| {preset} | {stage} | " + " / ".join(fmt(r["rms"]) for r in rows) + " | "
                                 + " / ".join(fmt(r.get("correlation"), 2) for r in rows) + " |")
            lines.append("")
    return lines


def strip(directory: Path, label: str, destination: Path, tile=(320, 180)) -> None:
    sheet = Image.new("RGB", (len(STRIP) * (tile[0] + 4), tile[1] + 40), (13, 16, 23))
    draw = ImageDraw.Draw(sheet)
    draw.text((6, 4), label, fill="white", font=font(15))
    for i, (name, caption) in enumerate(STRIP):
        with Image.open(directory / name) as im:
            sheet.paste(im.convert("RGB").resize(tile, Image.Resampling.LANCZOS), (i * (tile[0] + 4), 22))
        draw.text((i * (tile[0] + 4) + 4, tile[1] + 23), caption, fill="white", font=font(12))
    sheet.save(destination)


def grid(entries: list[tuple[str, Path]], destination: Path, *, tile=(426, 240), columns=3, crop=None, zoom=1):
    rows = (len(entries) + columns - 1) // columns
    sheet = Image.new("RGB", (columns * (tile[0] + 4), rows * (tile[1] + 24)), (13, 16, 23))
    draw = ImageDraw.Draw(sheet)
    for k, (label, path) in enumerate(entries):
        x, y = (k % columns) * (tile[0] + 4), (k // columns) * (tile[1] + 24)
        if path.exists():
            with Image.open(path) as im:
                im = im.convert("RGB")
                if crop:
                    cx, cy = round(crop[0] * im.width), round(crop[1] * im.height)
                    w, h = tile[0] // zoom, tile[1] // zoom
                    im = im.crop((cx - w // 2, cy - h // 2, cx - w // 2 + w, cy - h // 2 + h))
                    im = im.resize(tile, Image.Resampling.NEAREST)
                else:
                    im = im.resize(tile, Image.Resampling.LANCZOS)
                sheet.paste(im, (x, y))
        draw.text((x + 5, y + tile[1] + 4), label, fill="white", font=font(13))
    sheet.save(destination)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--variants", nargs="+", default=None, help="still variants for sheets, in order")
    args = parser.parse_args()
    stages = args.out / "stages"
    if stages.exists():
        (args.out / "stage-tables.md").write_text("\n".join(stage_tables(stages)) + "\n", encoding="utf-8")
        strips = args.out / "sheets" / "pipeline"
        strips.mkdir(parents=True, exist_ok=True)
        for variant_dir in sorted((stages / "720p").iterdir()):
            for preset in PRESETS:
                directory = variant_dir / f"{preset}-stages"
                if directory.exists():
                    strip(directory, f"{variant_dir.name} · {preset} · 720p · stage images, fixed scales",
                          strips / f"{variant_dir.name}-{preset}.png")
    stills = args.out / "stills"
    if stills.exists():
        variants = args.variants or sorted(p.name for p in (stills / "720p").iterdir() if p.is_dir())
        sheets = args.out / "sheets"
        sheets.mkdir(parents=True, exist_ok=True)
        i01 = args.out / "iteration-01"
        for preset in PRESETS:
            entries = [(f"{v} · 720p", stills / "720p" / v / f"{preset}.png") for v in variants]
            if (i01 / "720p" / f"{preset}.png").exists():
                entries.insert(1, ("I01 cinematic (rejected) · 720p", i01 / "720p" / f"{preset}.png"))
            grid(entries, sheets / f"{preset}-720p-full.png")
            entries4 = [(f"{v} · 4K native crop", stills / "4k" / v / f"{preset}.png") for v in variants]
            if (i01 / "4k" / f"{preset}.png").exists():
                entries4.insert(1, ("I01 cinematic · 4K native crop", i01 / "4k" / f"{preset}.png"))
            grid(entries4, sheets / f"{preset}-4k-native-crops.png", tile=(512, 360), crop=CROPS[preset])
            grid([(label.replace("native crop", "4x magnified"), path) for label, path in entries4],
                 sheets / f"{preset}-4k-magnified.png", tile=(512, 360), crop=CROPS[preset], zoom=4)


if __name__ == "__main__":
    main()
