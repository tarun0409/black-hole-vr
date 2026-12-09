"""RING-01/01 sections 10, 14, 15 and 20: per-pixel contribution of each image order at native 8K, and the
visual sheets (one state per process).

8K equirectangular (7680 x 3840), yaw 0 (the hole at the frame centre), shutter closed, the economical or
final I2 configuration with the image-order hooks. Per pixel within 0.5 degrees of the critical curve:
each order's share of the pixel's scene-linear luminance (p50 / p99 / max), and the 8-bit display change
when an order is removed, estimated with the production display transform applied to the scene-linear
luminance with and without that order (exposure, bloom off; tools/ring01_pixels.py display()).
Sheets (renders/refinements/RING-01/01/sheets/<state>-<config>.png): a native 512 x 256 window on the
critical curve where it crosses the equator (right of the hole) and a 4x-reduced 2048 x 1024 context window,
for: display with bloom, display without bloom, scene-linear total, disk, sky, orders 1-4 (orders 3 and 4
also x10), the order map and the critical-curve overlay. Linear panels share one scale, x / (1 + x) after
normalising by the total's 99.5th percentile in the window.
Run from the project venv: python tools/ring01_pixels.py <state> [config]
"""
from dataclasses import replace
import json
import sys

import numpy as np
from PIL import Image, ImageDraw

from lens02_gpu import ROOT
from ring01_orders import CONFIGS, LUMA, OUT as ORDERS, directions, state_time
import lens01_reference as ref

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

OUT = ROOT / "renders/refinements/RING-01/01"
VIEWS = ("normal", "order-1", "order-2", "order-3", "order-4", "order-5+", "sky", "disk", "order-map", "critical")
W, H = 7680, 3840


def display(lum):
    """Approximate production display of scene-linear luminance (wide-shoulder curve, sRGB), in codes."""
    knee, width, join = 0.12, 0.23, 4.0
    x = np.maximum(lum, 0.0)
    shoulder = knee + width * np.log1p(np.maximum(0.0, np.minimum(x, join) - knee) / width)
    slope = width / (width + join - knee)
    tail = (x - join) * slope
    mapped = np.where(x <= join, np.minimum(x, shoulder), shoulder + tail / (1.0 + tail / (1.0 - shoulder)))
    srgb = np.where(mapped <= 0.0031308, 12.92 * mapped, 1.055 * np.power(np.clip(mapped, 0, 1), 1 / 2.4) - 0.055)
    return np.clip(srgb, 0, 1) * 255


def main(name, config="economical"):
    (OUT / "sheets").mkdir(parents=True, exist_ok=True)
    t = state_time(name)
    shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
    cfg = replace(PRESETS["D09-S1-R3"], width=W, height=H, shutter_degrees=0.0, ring_view="normal", **CONFIGS[config])
    r = OfflineRenderer(cfg, "RTX 3050")
    radius = r.state(t)["observer_radius"]
    c = ref.critical_cosine(radius, True)
    theta_c = 180.0 - float(np.degrees(np.arctan2(np.sqrt(max(1 - c * c, 0)), c)))
    cx, cy = int((0.5 + theta_c / 360.0) * W), H // 2
    native = (slice(cy - 128, cy + 128), slice(cx - 256, cx + 256))
    context = (slice(cy - 512, cy + 512), slice(cx - 1024, cx + 1024))
    theta = directions(W, H, "equirectangular")[0].astype(np.float32)
    near = np.abs(theta - theta_c) < 0.5
    panels, lin = {}, {}
    try:
        for view in VIEWS:
            r.config = replace(cfg, ring_view=view)
            rgb, meta = r.render(t, shot)
            linear = r.scene_linear(t, shot)
            # Only the two windows are kept per view (full 8K frames would not fit in memory together).
            crop = lambda image: {"native": np.array(image[native]), "context": np.array(image[context])}
            if view in ("order-map", "critical"):
                panels[view] = crop((np.clip(linear / max(linear.max(), 1e-12), 0, 1) * 255).astype(np.uint8))
            else:
                if view != "disk":
                    lin[view] = (linear @ LUMA).astype(np.float32)
                panels[view] = crop(linear)
                if view == "normal":
                    window_scale = {k: max(float(np.percentile(v @ LUMA, 99.5)), 1e-9) for k, v in panels[view].items()}
            del linear
            if view == "normal":
                panels["display bloom"] = crop(rgb)
                r.view.display.present["bloom_strength"].value = 0.0
                panels["display no bloom"] = crop(r.render(t, shot)[0])
                r.view.display.present["bloom_strength"].value = cfg.bloom
    finally:
        r.close()
    total = lin["normal"]
    entry = dict(state=name, config=config, radius=radius, theta_critical_deg=theta_c, renderer=meta["renderer"],
                 finite=bool(all(np.isfinite(v).all() for v in lin.values())), pixels_near_curve=int(near.sum()), orders={})
    base = display(total[near])
    for view in ("order-2", "order-3", "order-4", "order-5+", "sky"):
        share = lin[view][near] / np.maximum(total[near], 1e-12)
        change = base - display(np.maximum(total[near] - lin[view][near], 0.0))
        entry["orders"][view] = dict(share_p50_p99_max=[float(x) for x in np.percentile(share, (50, 99, 100))],
                                     display_change_codes_p99_max=[float(np.percentile(change, 99)), float(change.max())],
                                     pixels_over_1_code=int((change > 1).sum()), pixels_over_4_codes=int((change > 4).sum()))
    (OUT / "pixels").mkdir(parents=True, exist_ok=True)
    (OUT / "pixels" / f"{name}-{config}.json").write_text(json.dumps(entry, indent=1))
    print(name, config, json.dumps(entry["orders"])[:900], flush=True)
    # Sheet.
    order = ("display bloom", "display no bloom", "normal", "disk", "sky", "order-1", "order-2", "order-3", "order-3 x10",
             "order-4 x10", "order-map", "critical")
    rows = []
    for window in ("native", "context"):
        scale = window_scale[window]
        tiles = []
        for p in order:
            if p.endswith("x10"):
                img = panels[p.split()[0]][window] * 10
            else:
                img = panels[p][window]
            if p in ("display bloom", "display no bloom", "order-map", "critical"):
                tile = np.asarray(img, np.uint8)
            else:
                v = np.asarray(img, np.float32) / scale
                tile = (np.clip(v / (1 + v), 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
            tile = Image.fromarray(tile)
            if window == "context":
                tile = tile.resize((512, 256), Image.Resampling.LANCZOS)
            tiles.append((p, tile))
        rows.append(tiles)
    sheet = Image.new("RGB", (4 * 512, 2 * 3 * (256 + 16)), (18, 20, 23))
    pen = ImageDraw.Draw(sheet)
    for ri, tiles in enumerate(rows):
        for i, (p, tile) in enumerate(tiles):
            x, y = (i % 4) * 512, (ri * 3 + i // 4) * (256 + 16)
            sheet.paste(tile, (x, y + 16))
            pen.text((x + 4, y + 2), f"{name} {config} | {'native 8K 512x256' if ri == 0 else 'context 2048x1024 (/4)'} | {p}", fill="white")
    sheet.save(OUT / "sheets" / f"{name}-{config}.png")


if __name__ == "__main__":
    main(*sys.argv[1:])
