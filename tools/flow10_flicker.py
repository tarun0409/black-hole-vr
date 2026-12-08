"""DISK-01/10 temporal stability of spatial sampling: glitter measured against a reference.

A frame-to-frame difference mixes legitimate motion of sharp detail with sampling flicker.
Here each configuration's frames are compared with a reference sequence of the same frames
(4x4 stratified, 16 rays per pixel, exact field), and the flicker is the frame-to-frame change
of that error: f_t = |(I_t - R_t) - (I_{t-1} - R_{t-1})|. Motion that the reference also shows
cancels; what remains is sampling noise that changes over time, which is what reads as glitter.

Configurations: D09 (S0, exact field), D09-S1 (S1, exact field: spatial effect alone) and
D09-S1-R3 (production). 60 consecutive film frames (1 s) from the start of each shot, 1920x1080
perspective, lossless (no video compression). Errors in display codes (sRGB luminance, 0-255),
whole frame and the native crop used in the spatial study.

Run from the project venv: python tools/flow10_flicker.py
"""

from dataclasses import replace
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow05_metrics import luminance  # noqa: E402
from flow05_render import CROPS  # noqa: E402
from flow06_display import record  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, frame_range, representative_shots  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/10/flicker"
VIEWS = ("distant", "intermediate", "cut-14rg", "photon-sphere")
CONFIGS = {"D09": PRESETS["D09"], "D09-S1": PRESETS["D09-S1"], "D09-S1-R3": PRESETS["D09-S1-R3"],
           "reference-4x4": replace(PRESETS["D09"], name="reference-4x4", spatial_samples=4)}
SIZE = (1920, 1080)
FRAMES = 60


def sequence(config, shot, frames):
    r = OfflineRenderer(replace(config, projection="perspective", width=SIZE[0], height=SIZE[1]), "RTX 3050")
    out = np.empty((len(frames), SIZE[1], SIZE[0]), np.float16)
    first = None
    for i, index in enumerate(frames):
        rgb, _ = r.render(index / config.fps, shot)
        out[i] = luminance(rgb.astype(np.float32))
        if i == len(frames) // 2:
            first = rgb
    r.close()
    return out, first


def stats(values):
    return {"mean": float(values.mean()), "p99": float(np.percentile(values, 99)), "p999": float(np.percentile(values, 99.9)),
            "share_above_4": float((values > 4).mean()), "share_above_16": float((values > 16).mean())}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(RadialInfall(60), InfallTimeline(300))
    results = {}
    for view in VIEWS:
        shot = shots[view]
        every = frame_range(shot, 60.0)
        frames = range(every.start, every.start + FRAMES)
        data, middle = {}, {}
        for name, config in CONFIGS.items():
            data[name], middle[name] = sequence(config, shot, frames)
            print(view, name, "rendered", flush=True)
        reference = data["reference-4x4"].astype(np.float32)
        cx, cy = CROPS.get(view, CROPS["close-disk"])
        x, y = round(SIZE[0] * cx), round(SIZE[1] * cy)
        box = (slice(max(0, y - 180), y + 180), slice(max(0, x - 256), x + 256))
        entry = {"frames": [frames.start, frames.stop],
                 "reference_motion": stats(np.abs(np.diff(reference, axis=0)))}
        for name in ("D09", "D09-S1", "D09-S1-R3"):
            error = data[name].astype(np.float32) - reference
            flicker = np.abs(np.diff(error, axis=0))
            entry[name] = {"error": stats(np.abs(error)), "flicker": stats(flicker),
                           "crop_error": stats(np.abs(error[:, box[0], box[1]])),
                           "crop_flicker": stats(flicker[:, box[0], box[1]])}
            # A map of where flicker happens: its mean over the sequence, x8.
            image = np.uint8(np.clip(flicker.mean(axis=0) * 8, 0, 255))
            Image.fromarray(image[box]).save(OUT / f"{view}-{name}-flicker-x8.png")
            Image.fromarray(middle[name][box]).save(OUT / f"{view}-{name}.png")
            del error, flicker
        Image.fromarray(middle["reference-4x4"][box]).save(OUT / f"{view}-reference-4x4.png")
        results[view] = entry
        print(view, {n: (round(entry[n]["flicker"]["mean"], 3), round(entry[n]["flicker"]["p99"], 2),
                         round(entry[n]["crop_flicker"]["p99"], 2)) for n in ("D09", "D09-S1", "D09-S1-R3")},
              "reference motion p99", round(entry["reference_motion"]["p99"], 2), flush=True)
        del data, reference
        record(OUT / "flicker.json", results)
    sheet_entries = []
    from flow06_display import sheet
    for view in VIEWS:
        for name in ("D09", "D09-S1-R3", "reference-4x4"):
            sheet_entries.append((f"{view} | {name}", Image.open(OUT / f"{view}-{name}.png")))
        for name in ("D09", "D09-S1-R3"):
            sheet_entries.append((f"{view} | {name} flicker x8", Image.open(OUT / f"{view}-{name}-flicker-x8.png")))
    sheet(OUT.parent / "flicker.jpg", sheet_entries, columns=5, width=320)


if __name__ == "__main__":
    main()
