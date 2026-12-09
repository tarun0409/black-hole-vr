"""RING-01/01: what the renderer shows around the shadow, order by order (sections 8, 10, 14, 15, 16).

One state per process (VRAM). A renderer compiled with the image-order hooks (ring_view, non-default) on
the economical I2 configuration (D09-S1-R3, point-strip sky, line-emission disk) or another named one,
shutter closed (one sample time), renders each view at the state's film time:
  order-1 .. order-5+   disk light of the k-th geometric crossing of the disk plane (k >= 5 together)
  sky, stars, diffuse   lensed sky light after the disk's transmission
  normal                scene-linear total, and the display output with bloom on and with bloom off
Measurements, with theta the angle from the direction of the hole (the frame centre; pi - alpha):
  flux       luminance integrated over solid angle per view, and its share of the total
  profiles   mean luminance in 0.005-degree theta bins (scene-linear per view; display codes for the
             normal view with bloom on and off), from which each order's peak, width and extent follow
  coverage   pixels where each order is the largest contribution, and where it exceeds 1% of the pixel
Projection "equirectangular" (default 3840 x 1920) or "perspective" (fov 65 degrees).
Run from the project venv: python tools/ring01_orders.py <state> [width height projection config]
"""
from dataclasses import replace
import json
from math import pi
import sys

import numpy as np

from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot, film_time_at_radius  # noqa: E402

OUT = ROOT / "renders/refinements/RING-01/01/orders"
LUMA = np.array([0.2126, 0.7152, 0.0722])
RADII = {"distant": 60.0, "intermediate": 30.0, "cut-14rg": 14.0, "strong-field": 5.0, "photon-sphere": 3.1,
         "horizon": 2.0, "inside-1.75": 1.75, "interior": 1.0, "minimum-0.75": 0.75}
CONFIGS = {"economical": dict(lens_footprint="point-strip", lens_disk="line-emission"),
           "final": dict(lens_footprint="point-strip", lens_disk="line-emission-x"),
           "previous": dict(lens_footprint="point", lens_disk="off"),
           "production": dict(lens_footprint="off", lens_disk="off")}
VIEWS = ("order-1", "order-2", "order-3", "order-4", "order-5+", "sky", "stars", "diffuse", "normal")
BIN = 0.005   # degrees


def state_time(name):
    if name == "distant":
        return 0.5
    if name == "horizon":
        return 239.5
    return film_time_at_radius(RADII[name], RadialInfall(60), InfallTimeline(300)) + 0.5


def directions(width, height, projection, fov=65.0):
    """theta (angle from the camera forward = the hole) and the solid angle of each pixel, top-down."""
    if projection == "equirectangular":
        lon = ((np.arange(width) + 0.5) / width - 0.5) * 2 * pi
        lat = (0.5 - (np.arange(height) + 0.5) / height) * pi
        cos_theta = np.cos(lat)[:, None] * np.cos(lon)[None, :]
        omega = (2 * pi / width) * (pi / height) * np.cos(lat)[:, None] * np.ones((1, width))
    else:
        t = np.tan(np.radians(fov) / 2)
        x = (2 * (np.arange(width) + 0.5) - width) / height * t
        y = (height - 2 * (np.arange(height) + 0.5)) / height * t
        rr = x[None, :] ** 2 + y[:, None] ** 2
        cos_theta = 1 / np.sqrt(1 + rr)
        omega = (2 * t / height) ** 2 * cos_theta ** 3
    return np.degrees(np.arccos(np.clip(cos_theta, -1, 1))), omega


def profile(values, theta, lo, hi):
    edges = np.arange(lo, hi + BIN, BIN)
    index = np.digitize(theta.ravel(), edges) - 1
    ok = (index >= 0) & (index < len(edges) - 1)
    sums = np.bincount(index[ok], weights=values.ravel()[ok], minlength=len(edges) - 1)
    counts = np.bincount(index[ok], minlength=len(edges) - 1)
    return edges[:-1] + BIN / 2, np.where(counts > 0, sums / np.maximum(counts, 1), np.nan)


def peak_and_width(centres, curve):
    if not np.isfinite(curve).any() or np.nanmax(curve) <= 0:
        return None
    i = int(np.nanargmax(curve))
    half = curve[i] / 2
    left = i
    while left > 0 and np.isfinite(curve[left - 1]) and curve[left - 1] >= half:
        left -= 1
    right = i
    while right < len(curve) - 1 and np.isfinite(curve[right + 1]) and curve[right + 1] >= half:
        right += 1
    return dict(peak_theta=float(centres[i]), peak=float(curve[i]), fwhm_deg=float((right - left + 1) * BIN))


def main(name, width=3840, height=1920, projection="equirectangular", config="economical"):
    OUT.mkdir(parents=True, exist_ok=True)
    t = state_time(name)
    shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
    cfg = replace(PRESETS["D09-S1-R3"], width=width, height=height, projection=projection, shutter_degrees=0.0,
                  ring_view="normal", **CONFIGS[config])
    r = OfflineRenderer(cfg, "RTX 3050")
    theta, omega = directions(width, height, projection)
    radius = r.state(t)["observer_radius"]
    import lens01_reference as ref
    c = ref.critical_cosine(radius, True)
    theta_c = 180.0 - float(np.degrees(np.arctan2(np.sqrt(max(1 - c * c, 0)), c)))
    lo, hi = max(0.0, theta_c - 25.0), min(180.0, theta_c + 25.0)
    linear, display = {}, {}
    try:
        for view in VIEWS:
            r.config = replace(cfg, ring_view=view)
            rgb, meta = r.render(t, shot)
            linear[view] = (r.scene_linear(t, shot) @ LUMA).astype(np.float32)
            if view == "normal":
                display["bloom"] = (rgb.astype(np.float32) @ LUMA)
                r.view.display.present["bloom_strength"].value = 0.0
                rgb, _ = r.render(t, shot)
                display["no-bloom"] = rgb.astype(np.float32) @ LUMA
                r.view.display.present["bloom_strength"].value = cfg.bloom
    finally:
        r.close()
    finite = all(np.isfinite(v).all() for v in linear.values())
    total = float((linear["normal"] * omega).sum())
    entry = dict(state=name, radius=radius, film_seconds=t, config=config, resolution=[width, height], projection=projection,
                 theta_critical_deg=theta_c, finite=finite, renderer=meta["renderer"], flux={}, share={}, profiles={}, rings={})
    for view in VIEWS:
        flux = float((linear[view] * omega).sum())
        entry["flux"][view] = flux
        entry["share"][view] = flux / total if total > 0 else None
    orders = np.stack([linear[v] for v in VIEWS[:5]] + [linear["sky"]], 0)
    dominant = orders.argmax(0)
    present = orders > 0.01 * np.maximum(linear["normal"], 1e-12)[None]
    entry["dominant_share"] = {VIEWS[k] if k < 5 else "sky": float(omega[dominant == k].sum() / omega.sum()) for k in range(6)}
    entry["present_share"] = {VIEWS[k] if k < 5 else "sky": float(omega[present[k]].sum() / omega.sum()) for k in range(6)}
    for view in VIEWS:
        centres, curve = profile(linear[view], theta, lo, hi)
        entry["profiles"][view] = np.nan_to_num(curve, nan=-1.0).tolist()
        entry["rings"][view] = peak_and_width(centres, curve)
    for stage, image in display.items():
        centres, curve = profile(image, theta, lo, hi)
        entry["profiles"][f"display {stage}"] = np.nan_to_num(curve, nan=-1.0).tolist()
        entry["rings"][f"display {stage}"] = peak_and_width(centres, curve)
    entry["profile_theta_deg"] = centres.tolist()
    tag = f"{name}-{config}-{projection}-{width}x{height}"
    (OUT / f"{tag}.json").write_text(json.dumps(entry))
    print(tag, "finite", finite, "share", {k: (round(v, 6) if v is not None else None) for k, v in entry["share"].items()}, flush=True)


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0], *(int(a) for a in args[1:3]), *args[3:5]) if len(args) > 1 else main(args[0])
