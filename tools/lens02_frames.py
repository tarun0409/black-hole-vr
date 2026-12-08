"""LENS-01/02 native 8K equirectangular comparisons on the production path (film clock, D09-S1-R3).

Each state renders one 7680 x 3840 frame (yaw 0, pitch 0: the black hole at the centre, the whole
sky in the frame) with production F0, the lens point-star mode, the lens finite-star mode, and
each model's own 8 x 8 supersampled control (64 rays per pixel). Production temporal sampling is kept.
Native 512 x 256 crops: the critical curve where it crosses the equator, the sky just outside it
(stretched stars), the Einstein-ring caustic of the point behind the hole, ordinary sky 100 degrees
away, and the two windows where production differs most from its own control. Errors are 8-bit
display codes against the same model's control (spatial-integration error at production sampling).
Run from the project venv: python tools/lens02_frames.py [state ...]
"""
from dataclasses import replace
import json
from math import degrees, pi
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from lens02_gpu import OUT, ROOT
from lens02_reference import critical_angle, lens_map

sys.path.insert(0, str(ROOT))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot, film_time_at_radius  # noqa: E402

W, H = 7680, 3840
CROP = (512, 256)
LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


def states():
    fall, timeline = RadialInfall(60), InfallTimeline(300)
    at = lambda r: film_time_at_radius(r, fall, timeline)
    return {"distant": 0.5, "intermediate": at(30.0) + 0.5, "cut-14rg": at(14.0) + 0.5, "strong-field": at(5.0) + 0.5,
            "photon-sphere": at(3.1) + 0.5, "horizon": 239.5, "interior": at(1.0) + 0.5}


CONFIGS = {
    "F0": PRESETS["D09-S1-R3"],
    "lens-point": replace(PRESETS["D09-S1-R3"], name="D09-S1-R3-LP", lens_footprint="point"),
    "lens-finite": replace(PRESETS["D09-S1-R3"], name="D09-S1-R3-LF", lens_footprint="finite"),
    "F0-8x8": replace(PRESETS["D09-S1-R3"], name="F0-8x8", spatial_samples=8),
    "lens-point-8x8": replace(PRESETS["D09-S1-R3"], name="LP-8x8", lens_footprint="point", spatial_samples=8),
}
CONTROL = {"F0": "F0-8x8", "lens-point": "lens-point-8x8", "lens-finite": "lens-point-8x8"}


def pixel(lon, lat):
    return int(round((lon / (2 * pi) + 0.5) * W)), int(round((0.5 - lat / pi) * H))


def crop(img, centre):
    x, y = centre
    x0 = int(np.clip(x - CROP[0] // 2, 0, W - CROP[0])); y0 = int(np.clip(y - CROP[1] // 2, 0, H - CROP[1]))
    return img[y0:y0 + CROP[1], x0:x0 + CROP[0]], (x0, y0)


def windows(radius):
    shadow = pi - critical_angle(radius, True)
    out = {"critical": pixel(shadow, 0.0), "stretched": pixel(shadow + 40 * 2 * pi / W, 0.0),
           "ordinary": pixel(shadow + np.radians(100), 0.0)}
    m = lens_map(radius, True)
    if m.phi[0] > pi:
        out["einstein"] = pixel(pi - float(m.inverse(pi)), 0.0)
    return out


def worst(error, count=2):
    lum = error @ LUMA if error.ndim == 3 else error
    k = 64
    blocks = lum[:H // k * k, :W // k * k].reshape(H // k, k, W // k, k).mean((1, 3))
    picks = []
    for _ in range(count):
        i, j = np.unravel_index(np.argmax(blocks), blocks.shape)
        picks.append((int(j) * k + k // 2, int(i) * k + k // 2))
        blocks[max(0, i - 4):i + 5, max(0, j - 8):j + 9] = -1
    return picks


def run(names):
    dest = OUT / "frames"
    dest.mkdir(parents=True, exist_ok=True)
    results_path = dest / "frames.json"
    results = json.loads(results_path.read_text()) if results_path.exists() else {}
    all_states = states()
    for name in names or all_states:
        t = all_states[name]
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        images, meta = {}, {}
        for key, cfg in CONFIGS.items():
            r = OfflineRenderer(replace(cfg, width=W, height=H, projection="equirectangular"), "RTX 3050", profile=True)
            try:
                r.render(t - 1 / 60, shot)
                started = time.perf_counter()
                rgb, info = r.render(t, shot)
                meta[key] = dict(frame_s=time.perf_counter() - started, scene_s=info["timing"]["scene_s"],
                                 temporal_samples=info["temporal_samples"], renderer=info["renderer"],
                                 radius=info["sample_states"][0]["observer_radius"])
                images[key] = rgb
            finally:
                r.close()
            print(name, key, "%.1f s" % meta[key]["frame_s"], flush=True)
        radius = meta["F0"]["radius"]
        crops = windows(radius)
        f0_err = np.abs(images["F0"].astype(np.float32) - images["F0-8x8"])
        for i, centre in enumerate(worst(f0_err)):
            crops[f"worst-{i + 1}"] = centre
        del f0_err
        entry = dict(t=t, radius=radius, shadow_radius_deg=degrees(pi - critical_angle(radius, True)), timing=meta,
                     crops={k: list(v) for k, v in crops.items()}, errors={})
        for method, control in CONTROL.items():
            err = np.abs(images[method].astype(np.float32) - images[control]) @ LUMA
            entry["errors"][method] = dict(frame=np.percentile(err, [50, 99, 99.9, 100]).tolist())
            for label, centre in crops.items():
                e, _ = crop(err, centre)
                entry["errors"][method][label] = np.percentile(e, [50, 95, 99, 100]).tolist()
        sheet = Image.new("RGB", (5 * CROP[0], len(crops) * (CROP[1] + 20)), (18, 20, 23))
        draw = ImageDraw.Draw(sheet)
        for i, (label, centre) in enumerate(crops.items()):
            y = i * (CROP[1] + 20)
            for j, key in enumerate(("F0", "F0-8x8", "lens-point", "lens-point-8x8", "lens-finite")):
                c, (x0, y0) = crop(images[key], centre)
                sheet.paste(Image.fromarray(c), (j * CROP[0], y + 20))
                draw.text((j * CROP[0] + 6, y + 4), f"{name} {label} ({x0},{y0}) | {key}", fill="white")
        sheet.save(dest / f"{name}-crops.png")
        for key in ("F0", "lens-point"):
            Image.fromarray(images[key]).resize((1920, 960), Image.Resampling.LANCZOS).save(dest / f"{name}-{key}-1920.jpg", quality=92)
        results[name] = entry
        temp = results_path.with_suffix(".tmp")
        temp.write_text(json.dumps(results, indent=1, allow_nan=False))
        temp.replace(results_path)


if __name__ == "__main__":
    run(sys.argv[1:])
