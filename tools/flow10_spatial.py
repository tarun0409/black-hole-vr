"""DISK-01/10 spatial sampling: S0 point, S1 2x2, S3 anisotropic footprint, 4x4, against an
8x8 stratified reference (S2), through the production renderer.

Time is held fixed (shutter off, one temporal sample) so only spatial sampling differs; the
field is generated once per configuration at the same disk time. Views are film-clock
frames of the representative shots. Perspective frames are 3840x2160 with a 512x360 native
crop; equirectangular frames are 7680x3840 with a 1024x512 crop around the camera's forward
direction and one across the longitude seam. Errors are in display code values (sRGB,
luminance) and radiance is compared in scene-linear terms.

Run from the project venv: python tools/flow10_spatial.py convergence|sheet
"""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow05_metrics import luminance  # noqa: E402
from flow05_render import CROPS  # noqa: E402
from flow06_display import record, sheet  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, representative_shots  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/10/spatial"
VIEWS = ("distant", "intermediate", "close-disk", "cut-14rg", "strong-field", "photon-sphere")
METHODS = (("S0", 1, False), ("S1", 2, False), ("S4x4", 4, False), ("S3", 1, True), ("S3+S1", 2, True))
REFERENCE = 8


def crop_boxes(projection, size, view):
    if projection == "perspective":
        cx, cy = CROPS.get(view, CROPS["close-disk"])
        x, y = round(size[0] * cx), round(size[1] * cy)
        return {"native": (x - 256, y - 180, x + 256, y + 180)}
    w, h = size
    return {"forward": (w // 2 - 512, h // 2 - 256, w // 2 + 512, h // 2 + 256),
            "seam": (w - 512, h // 2 - 256, w, h // 2 + 256)}


def codes_luma(rgb):
    return luminance(rgb.astype(np.float32))


def compare(image, ref, linear, ref_linear):
    d = np.abs(codes_luma(image) - codes_luma(ref))
    return {"mean": float(d.mean()), "p99": float(np.percentile(d, 99)), "max": float(d.max()),
            "share_above_8_codes": float((d > 8).mean()),
            "radiance_ratio": float(luminance(linear).mean() / max(luminance(ref_linear).mean(), 1e-12))}


def convergence(projections=("perspective", "equirectangular")):
    OUT.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(RadialInfall(60), InfallTimeline(300))
    results = {}
    path = OUT / "convergence.json"
    if path.exists():
        results = json.loads(path.read_text(encoding="utf-8"))
    for projection in projections:
        size = (3840, 2160) if projection == "perspective" else (7680, 3840)
        base = replace(PRESETS["D09"], projection=projection, width=size[0], height=size[1],
                       shutter_degrees=0.0, temporal_samples=1, strong_samples=1)
        renderers = {False: OfflineRenderer(base, "RTX 3050"), True: OfflineRenderer(replace(base, anisotropic=True), "RTX 3050")}
        for view in VIEWS:
            key = f"{projection}/{view}"
            if key in results:
                continue
            shot = shots[view]
            t = shot.start + 0.5
            images, linears, seconds = {}, {}, {}
            for name, samples, aniso in METHODS + (("S2-ref", REFERENCE, False),):
                r = renderers[aniso]
                r.config = replace(r.config, spatial_samples=samples)
                began = time.perf_counter()
                rgb, _ = r.render(t, shot)
                r.ctx.finish()
                seconds[name] = time.perf_counter() - began
                images[name], linears[name] = rgb, r.scene_linear(t, shot)
            entry = {"film_seconds": t, "size": size, "seconds": seconds, "whole": {}, "crops": {}}
            for name, *_ in METHODS:
                entry["whole"][name] = compare(images[name], images["S2-ref"], linears[name], linears["S2-ref"])
            for label, box in crop_boxes(projection, size, view).items():
                x0, y0, x1, y1 = box
                entry["crops"][label] = {}
                for name in images:
                    Image.fromarray(images[name][y0:y1, x0:x1]).save(OUT / f"{projection}-{view}-{label}-{name}.png")
                for name, *_ in METHODS:
                    entry["crops"][label][name] = compare(images[name][y0:y1, x0:x1], images["S2-ref"][y0:y1, x0:x1],
                                                          linears[name][y0:y1, x0:x1], linears["S2-ref"][y0:y1, x0:x1])
                    diff = np.abs(codes_luma(images[name][y0:y1, x0:x1]) - codes_luma(images["S2-ref"][y0:y1, x0:x1]))
                    Image.fromarray(np.uint8(np.clip(diff * 8, 0, 255))).save(OUT / f"{projection}-{view}-{label}-{name}-diff.png")
            results[key] = entry
            record(path, results)
            print(key, {n: (round(v["mean"], 2), round(v["p99"], 1)) for n, v in entry["whole"].items()}, flush=True)
        for r in renderers.values():
            r.close()
    make_sheets(results)


def make_sheet(projection, view, label):
    entries = []
    for name in ("S0", "S1", "S3", "S4x4", "S2-ref"):
        entries.append((f"{view} | {label} | {name}", Image.open(OUT / f"{projection}-{view}-{label}-{name}.png")))
    for name in ("S0", "S1", "S3"):
        entries.append((f"|{name} - 8x8| x8", Image.open(OUT / f"{projection}-{view}-{label}-{name}-diff.png")))
    return entries


def make_sheets(results=None):
    for projection in ("perspective", "equirectangular"):
        entries = []
        labels = ("native",) if projection == "perspective" else ("forward", "seam")
        for view in VIEWS:
            for label in labels:
                if (OUT / f"{projection}-{view}-{label}-S0.png").exists():
                    entries += make_sheet(projection, view, label)
        if entries:
            sheet(OUT.parent / f"spatial-{projection}.jpg", entries, columns=8, width=320)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("convergence", "sheet"))
    args = parser.parse_args()
    convergence() if args.stage == "convergence" else make_sheets()
