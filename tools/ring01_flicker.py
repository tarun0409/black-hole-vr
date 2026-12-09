"""RING-01/01 section 17: reference-based flicker with image-order masks, film clock.

The LENS-01/03 metric (E_t = I_t - R_t, flicker_t = |E_t - E_(t-1)|, 8-bit display luminance), 30 frames at
60 FPS, 1920 x 1080 perspective, production shutter and schedule, S1, against each model's 6 x 6 control:
  previous     point sky, production disk               control: the same at 6 x 6
  economical   point-strip sky, line-emission disk      control: economical at 6 x 6
  final        point-strip sky, line-emission-x disk    control: economical at 6 x 6 (at 1/6-pixel footprints
               the second pass flags almost nothing)
Masks from the middle frame (economical, ring_view order-map, scene-linear): direct disk (crossing index 1
dominant), higher-order disk (index >= 2 dominant), sky (sky dominant), and the critical-curve vicinity
(within 0.25 degrees of the curve, from the analytic critical angle). Statistics per mask: mean, p99, p99.9
and max (every statistic is measured; none is left out).
Run from the project venv: python tools/ring01_flicker.py [view ...]
"""
from dataclasses import replace
import json
from math import pi
import sys

import numpy as np
from PIL import Image

import lens02_flicker
from lens02_flicker import BASE, sequence, shots
from lens02_gpu import ROOT
import lens01_reference as ref

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import OfflineRenderer  # noqa: E402

OUT = ROOT / "renders/refinements/RING-01/01/flicker"
FRAMES = 30
lens02_flicker.FRAMES = FRAMES
ECONOMICAL = replace(BASE, lens_footprint="point-strip", lens_disk="line-emission")
CONFIGS = {
    "previous": replace(BASE, lens_footprint="point"),
    "economical": ECONOMICAL,
    "final": replace(BASE, lens_footprint="point-strip", lens_disk="line-emission-x"),
    "previous-6x6": replace(BASE, lens_footprint="point", spatial_samples=6),
    "economical-6x6": replace(ECONOMICAL, spatial_samples=6),
}
CONTROL = {"previous": "previous-6x6", "economical": "economical-6x6", "final": "economical-6x6"}


def stats(values):
    if values.size == 0:
        return None
    return dict(mean=float(values.mean()), p99=float(np.percentile(values, 99)), p999=float(np.percentile(values, 99.9)),
                max=float(values.max()), pixels=int(values.shape[-1]) if values.ndim > 1 else int(values.size))


def masks(shot, t):
    cfg = replace(ECONOMICAL, projection="perspective", width=1920, height=1080, ring_view="order-map")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        r.render(t, shot)
        lin = r.scene_linear(t, shot)
        radius = r.state(t)["observer_radius"]
    finally:
        r.close()
    peak = lin.max(-1)
    norm = lin / np.maximum(peak, 1e-12)[..., None]
    colours = {"order-1": (1, 0.5, 0), "order-2": (0, 1, 0), "order-3": (0, 0.8, 1), "order-4": (1, 0, 1)}
    cls = {}
    for k, c in colours.items():
        cls[k] = (np.abs(norm - np.array(c)).max(-1) < 0.05) & (peak > 0)
    # Order >= 5 is white at full level and the sky grey (white at 0.25), both scaled by the exposure.
    white = (np.abs(norm - 1).max(-1) < 0.05) & (peak > 0)
    exposure = 2.0 ** ECONOMICAL.exposure
    cls["order-5+"] = white & (np.abs(peak - exposure) < 0.1 * exposure)
    cls["sky"] = white & (np.abs(peak - 0.25 * exposure) < 0.1 * exposure)
    # The critical curve from the analytic angle and the shot's camera (yaw and pitch of the shot).
    from cosmic_engine.camera import Camera
    from math import radians
    camera = Camera(shot.position, radians(shot.yaw), radians(shot.pitch))
    right, up, forward = (np.array(v) for v in camera.basis())
    t_half = np.tan(np.radians(65.0) / 2)
    x = (2 * (np.arange(1920) + 0.5) - 1920) / 1080 * t_half
    y = (1080 - 2 * (np.arange(1080) + 0.5)) / 1080 * t_half
    d = forward[None, None] + x[None, :, None] * right[None, None] + y[:, None, None] * up[None, None]
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    alpha = np.degrees(np.arccos(np.clip(d[..., 2], -1, 1)))
    c = ref.critical_cosine(radius, True)
    alpha_c = np.degrees(np.arctan2(np.sqrt(max(1 - c * c, 0)), c))
    return dict(direct=cls["order-1"], higher=cls["order-2"] | cls["order-3"] | cls["order-4"] | cls["order-5+"],
                sky=cls["sky"], critical=np.abs(alpha - alpha_c) < 0.25)


def run(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "flicker.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    for view, shot in shots().items():
        if names and view not in names:
            continue
        start = shot.start + 0.25
        mask = masks(shot, start + FRAMES // 2 / 60.0)
        data, middle = {}, {}
        for key, cfg in CONFIGS.items():
            data[key], middle[key] = sequence(cfg, shot, start)
            print(view, key, "rendered", flush=True)
        entry = dict(start=start, frames=FRAMES, mask_share={k: float(v.mean()) for k, v in mask.items()})
        for key, control in CONTROL.items():
            reference = data[control].astype(np.float32)
            error = data[key].astype(np.float32) - reference
            flicker = np.abs(np.diff(error, axis=0))
            entry[key] = dict(reference=control, error=stats(np.abs(error).ravel()), flicker=stats(flicker.ravel()))
            for m, sel in mask.items():
                entry[key][f"flicker {m}"] = stats(flicker[:, sel].ravel()) if sel.any() else None
            Image.fromarray(np.uint8(np.clip(flicker.mean(0) * 8, 0, 255))).save(OUT / f"{view}-{key}-flicker-x8.png")
            Image.fromarray(middle[key]).save(OUT / f"{view}-{key}.png")
        for m, sel in mask.items():
            Image.fromarray(np.uint8(sel) * 255).save(OUT / f"{view}-mask-{m}.png")
        results[view] = entry
        path.write_text(json.dumps(results, indent=1))
        print(view, {k: (round(entry[k]["flicker"]["p999"], 2), {m: (round(entry[k][f"flicker {m}"]["p999"], 1) if entry[k][f"flicker {m}"] else None)
                                                                  for m in mask}) for k in CONTROL}, flush=True)
        del data


if __name__ == "__main__":
    run(sys.argv[1:])
