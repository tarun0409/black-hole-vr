"""LENS-01/02 reference-based sampling flicker on the film clock (DISK-01/10 metric).

E_t = I_t - R_t and flicker_t = |E_t - E_(t-1)|, in 8-bit display luminance, for 60 consecutive
60 FPS frames at 1920 x 1080 perspective with the production shutter. Motion the reference also
shows cancels; what remains is sampling noise that changes over time.
Each model is measured against its own 6 x 6 supersampled control (36 rays per pixel): production
(finite stars) against F0 6x6, the lens modes against lens-point 6x6. A common diffuse-only
comparison (stars removed) is not possible through the production shader without changing it, so
the star models are kept separate and the report states which reference each metric uses.
Views: 14 r_g (stretched stars), strong field, photon sphere, horizon crossing and interior (late).
Run from the project venv: python tools/lens02_flicker.py [view ...]
"""
from dataclasses import replace
import json
import sys

import numpy as np
from PIL import Image

from lens02_gpu import OUT, ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot, film_time_at_radius, representative_shots  # noqa: E402

SIZE = (1920, 1080)
FRAMES = 60
BASE = PRESETS["D09-S1-R3"]
CONFIGS = {
    "F0": BASE,
    "lens-point": replace(BASE, name="D09-S1-R3-LP", lens_footprint="point"),
    "lens-finite": replace(BASE, name="D09-S1-R3-LF", lens_footprint="finite"),
    "F0-6x6": replace(BASE, name="F0-6x6", spatial_samples=6),
    "lens-6x6": replace(BASE, name="LP-6x6", lens_footprint="point", spatial_samples=6),
}
CONTROL = {"F0": "F0-6x6", "lens-point": "lens-6x6", "lens-finite": "lens-6x6"}


def shots():
    base = representative_shots(RadialInfall(60), InfallTimeline(300))
    return {"cut-14rg": base["cut-14rg"], "strong-field": base["strong-field"], "photon-sphere": base["photon-sphere"],
            "horizon": Shot("horizon", 239.0, 241.0, 48.0, 4.0), "late": base["late"]}


def luminance(rgb):
    return rgb.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def sequence(config, shot, start):
    r = OfflineRenderer(replace(config, projection="perspective", width=SIZE[0], height=SIZE[1]), "RTX 3050")
    out = np.empty((FRAMES, SIZE[1], SIZE[0]), np.float16)
    middle = None
    try:
        for i in range(FRAMES):
            rgb, _ = r.render(start + i / 60.0, shot)
            out[i] = luminance(rgb)
            if i == FRAMES // 2:
                middle = rgb
    finally:
        r.close()
    return out, middle


def stats(values):
    return dict(mean=float(values.mean()), p99=float(np.percentile(values, 99)), p999=float(np.percentile(values, 99.9)),
                share_above_4=float((values > 4).mean()), share_above_16=float((values > 16).mean()))


def run(names):
    dest = OUT / "flicker"
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / "flicker.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    for view, shot in shots().items():
        if names and view not in names:
            continue
        start = shot.start + 0.25
        data, middle = {}, {}
        for key, cfg in CONFIGS.items():
            data[key], middle[key] = sequence(cfg, shot, start)
            print(view, key, "rendered", flush=True)
        entry = dict(start=start, frames=FRAMES)
        for key, control in CONTROL.items():
            reference = data[control].astype(np.float32)
            error = data[key].astype(np.float32) - reference
            flicker = np.abs(np.diff(error, axis=0))
            entry[key] = dict(reference=control, error=stats(np.abs(error)), flicker=stats(flicker),
                              reference_motion=stats(np.abs(np.diff(reference, axis=0))))
            Image.fromarray(np.uint8(np.clip(flicker.mean(0) * 8, 0, 255))).save(dest / f"{view}-{key}-flicker-x8.png")
            Image.fromarray(middle[key]).save(dest / f"{view}-{key}.png")
        Image.fromarray(middle["F0-6x6"]).save(dest / f"{view}-F0-6x6.png")
        Image.fromarray(middle["lens-6x6"]).save(dest / f"{view}-lens-6x6.png")
        results[view] = entry
        path.write_text(json.dumps(results, indent=1))
        print(view, {k: (round(entry[k]["flicker"]["mean"], 3), round(entry[k]["flicker"]["p99"], 2),
                         round(entry[k]["flicker"]["share_above_4"], 5)) for k in CONTROL}, flush=True)
        del data


if __name__ == "__main__":
    run(sys.argv[1:])
