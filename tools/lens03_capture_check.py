"""LENS-01/03: the regional (tiled) dense-control capture against full-frame rendering.

The LENS-01/02 dense controls (tools/lens02_capture.py) showed a white band in the outermost 7 rows and
columns of the frame in the lens modes. Each control here is rendered three ways on the production path
(7680 x 3840 equirectangular, film clock, a fresh renderer per render as in the capture tool):
  old    the LENS-01/02 tiling: tiles around each window, halo clipped at the frame edge, target not cleared
  fixed  the corrected tiling: target cleared, halo wrapped across the seam and mirrored across the poles
  full   every pixel rendered (the ordinary scene pass)
and the windows of the tiled renders are compared with the full frame, in 8-bit display codes.
Run from the project venv: python tools/lens03_capture_check.py [state ...]   (default: distant)
"""
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

import moderngl
import numpy as np
from PIL import Image, ImageDraw

from lens02_capture import tiles
from lens02_frames import CONFIGS, CROP, H, W, crop, states, windows
from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import OfflineRenderer, Shot  # noqa: E402

OUT = ROOT / "renders/refinements/LENS-01/03/capture"
KEYS = ("F0-8x8", "lens-point-8x8")
WAYS = ("old", "fixed", "full")


def render(name, key, way, boxes):
    t = states()[name]
    shot = Shot(name, t - 1, t + 1, 0.0, 0.0)
    cfg = replace(CONFIGS[key], width=W, height=H, projection="equirectangular")
    renderer = OfflineRenderer(cfg, "RTX 3050")
    try:
        if way != "full":
            rects = tiles(boxes, wrap=(way == "fixed"))

            def draw_region():
                if way == "fixed":
                    renderer.scene.scissor = None
                    renderer.scene.clear()
                for rect in rects:
                    renderer.scene.scissor = rect
                    renderer.view.triangle.render(mode=moderngl.TRIANGLES, vertices=3)
                renderer.scene.scissor = None
            renderer._scene_pass = draw_region
        began = time.perf_counter()
        image, _ = renderer.render(t, shot)
        return image, time.perf_counter() - began, renderer.renderer
    finally:
        renderer.close()


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "check.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    for name in names:
        t = states()[name]
        probe = OfflineRenderer(replace(CONFIGS["F0"], width=64, height=32), "RTX 3050")
        radius = probe.state(t)["observer_radius"]
        probe.close()
        boxes = windows(radius)
        boxes["pole"] = (W // 2, CROP[1] // 2)
        boxes["seam"] = (CROP[0] // 2, H // 2)
        boxes["south-pole-seam"] = (CROP[0] // 2, H - CROP[1] // 2)
        entry = {"t": t, "radius": radius, "windows": boxes}
        sheet = Image.new("RGB", (len(KEYS) * 4 * CROP[0], len(boxes) * (CROP[1] + 20)))
        pen = ImageDraw.Draw(sheet)
        for k, key in enumerate(KEYS):
            images = {}
            for way in WAYS:
                images[way], seconds, gl = render(name, key, way, boxes)
                entry.setdefault(key, {})[f"{way}_s"] = round(seconds, 2)
                print(name, key, way, f"{seconds:.1f} s", gl, flush=True)
            entry["renderer"] = gl
            for row, (label, centre) in enumerate(boxes.items()):
                full = crop(images["full"], centre)[0].astype(np.int16)
                stats = {}
                for way in ("old", "fixed"):
                    part = crop(images[way], centre)[0].astype(np.int16)
                    error = np.abs(part - full).max(-1)
                    bad = np.nonzero(error > 0)
                    stats[way] = {"max": int(error.max()), "pixels_differing": int(error.astype(bool).sum()),
                                  "pixels_over_100": int((error > 100).sum()),
                                  "rows": [int(bad[0].min()), int(bad[0].max())] if len(bad[0]) else None,
                                  "cols": [int(bad[1].min()), int(bad[1].max())] if len(bad[1]) else None}
                entry[key][label] = stats
                y = row * (CROP[1] + 20)
                for col, (title, part) in enumerate((("old tiled", crop(images["old"], centre)[0]),
                                                     ("fixed tiled", crop(images["fixed"], centre)[0]),
                                                     ("full frame", full.astype(np.uint8)),
                                                     ("|old - full| x4", np.clip(4 * np.abs(crop(images["old"], centre)[0].astype(np.int16) - full), 0, 255).astype(np.uint8)))):
                    x = (4 * k + col) * CROP[0]
                    sheet.paste(Image.fromarray(np.ascontiguousarray(part)), (x, y + 20))
                    pen.text((x + 4, y + 3), f"{name} | {label} | {key} | {title}", fill="white")
                print(f"  {label:16s} old max {stats['old']['max']:3d} ({stats['old']['pixels_differing']} px)"
                      f"  fixed max {stats['fixed']['max']:3d} ({stats['fixed']['pixels_differing']} px)", flush=True)
        sheet.save(OUT / f"{name}-capture-check.png")
        results[name] = entry
        path.write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:] or ["distant"])
