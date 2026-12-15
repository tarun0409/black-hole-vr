"""JOURNEY-01/02 sections 13-14: sky gain, exposure, white balance and highlight desaturation, one family at a time (RTX 3050 display
pass on stored scene-linear layers: disk + sky g / 2.83). The I6 R1 tone architecture is kept throughout.
Measured per state and sky gain: solid-angle weighted light of disk and sky; the share of the disk's solid angle darker than the
diffuse sky it hides (the sky's own luminance from the sky-only background of the compact-disk control, where available, else the
median of the visible sky within 20 deg of the disk); per display variant: mean and p99 display code, share of codes above 250,
chromaticity difference (u'v') between the hottest and coolest fifth of the disk, and stars visible in the rear hemisphere (local maxima
10 codes above their 5 x 5 surroundings). Output: renders/refinements/JOURNEY-01/02/present/."""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine.cinema import LOOKS, PostProcessor, view  # noqa: E402
from journey02_layers import L, load, solid_angle  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/present"
BASE = LOOKS["I6"]
VIEWS = {"1000rg": 0, "600rg": 0, "400rg": -8, "300rg": -10, "200rg": -15, "150rg": -18, "100rg": -20, "60rg": -20, "30rg": -15, "14rg": -10, "photon-sphere": 0, "horizon": 0, "interior-1rg": 0}
M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])


def duv(a, b):
    f = lambda c: np.array([4 * c[0], 9 * c[1]]) / (c[0] + 15 * c[1] + 3 * c[2])
    return float(np.linalg.norm(f(M @ a) - f(M @ b)))


def linear(code):
    c = code / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def measure(img, disk):
    w = solid_angle(img.shape[0])
    hit = disk @ L > 0
    y = (img.astype(np.float32) @ L)
    lin = linear(img.astype(np.float32))
    res = {"mean_code": float((y * w).mean()), "p99_code": float(np.percentile(y[::2, ::2], 99)), "above_250": float((img.max(-1) > 250).mean())}
    if hit.sum() > 2000:
        # hot and cool fifths by the scene's own blue/red ratio: physical colour, independent of the display
        d = disk[hit]
        ratio = d[:, 2] / np.maximum(d[:, 0], 1e-9)
        lo, hi = np.percentile(ratio, [20, 80])
        bright = y[hit] > 4
        cool, hot = (ratio < lo) & bright, (ratio > hi) & bright
        if cool.sum() > 500 and hot.sum() > 500:
            res["disk_duv_scene"] = duv(d[cool].mean(0).astype(float), d[hot].mean(0).astype(float))
            res["disk_duv_display"] = duv(lin[hit][cool].mean(0).astype(float), lin[hit][hot].mean(0).astype(float))
    rear = y[:, : y.shape[1] // 4]
    pad = np.pad(rear, 2, mode="edge")
    blocks = np.lib.stride_tricks.sliding_window_view(pad, (5, 5))
    res["rear_stars"] = int(((rear >= blocks.max((-1, -2))) & (rear > np.median(blocks[..., ::2, ::2], axis=(-1, -2)) + 10)).sum())
    return res


def grid(pp, name, states, variants, out, fov=100.0):
    """variants: {label: (gain factor, look)}; one row per state."""
    rows, rec = [], {}
    for s in states:
        disk, sky = load(name if not isinstance(name, dict) else name[s], s)
        tiles = []
        for label, (g, look) in variants.items():
            pp.load(disk + g * sky)
            pp.set(look(s) if callable(look) else look)
            img = pp.show()
            rec.setdefault(s, {})[label] = measure(img, disk)
            v = Image.fromarray(view(img, 0, VIEWS[s], fov=fov / 1.6 if fov > 90 else fov, size=360, aspect=1.6))
            ImageDraw.Draw(v).text((6, 4), f"{s} | {label}", fill=(255, 255, 0))
            tiles.append(np.asarray(v))
        rows.append(np.concatenate(tiles, 1))
    Image.fromarray(np.concatenate(rows, 0)).save(OUT / f"{out}.png")
    return rec


def hierarchy():
    res = {}
    for name in ("A200", "A400"):
        for s in ("1000rg", "600rg", "400rg", "300rg", "200rg", "60rg", "30rg", "14rg", "photon-sphere", "horizon", "interior-1rg"):
            disk, sky = load(name, s)
            w = np.broadcast_to(solid_angle(disk.shape[0]), disk.shape[:2])
            yd, ys = disk @ L, sky @ L
            hit = yd > 0
            # diffuse sky: median in 64 x 64 blocks (stars removed) over blocks free of the disk, nearest block to each disk block
            b = 64
            H, W = yd.shape[0] // b, yd.shape[1] // b
            blk = lambda a: a[:H * b, :W * b].reshape(H, b, W, b).transpose(0, 2, 1, 3).reshape(H, W, -1)
            free = ~blk(hit).any(-1)
            med = np.median(blk(ys), -1)
            bright = np.percentile(med[free], 95)          # the Milky Way
            typical = np.median(med[free])
            row = {"disk_light": float((yd * w).mean()), "sky_light_at_accepted_gain": float((ys * w).mean()), "diffuse_sky_median": float(typical), "diffuse_sky_p95": float(bright),
                   "disk_p5_p50": np.percentile(yd[hit], [5, 50]).tolist()}
            for g in (1, 0.5, 0.25, 0.1, 0.03):
                row[f"g{g}"] = {"sky_over_disk_light": float((ys * w).mean() * g / (yd * w).mean()), "disk_darker_than_median_sky": float(w[hit & (yd < g * typical)].sum() / w[hit].sum()),
                                "disk_darker_than_milky_way": float(w[hit & (yd < g * bright)].sum() / w[hit].sum())}
            res[f"{name}-{s}"] = row
            print(name, s, "sky/disk light", {g: round(row[f"g{g}"]["sky_over_disk_light"], 3) for g in (1, 0.25, 0.1)}, "disk darker than Milky Way",
                  {g: round(row[f"g{g}"]["disk_darker_than_milky_way"], 3) for g in (1, 0.5, 0.25, 0.1)}, flush=True)
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"hierarchy": hierarchy()}
    pp = PostProcessor(BASE, buffer="f4")
    try:
        S = ("300rg", "150rg", "60rg", "14rg", "horizon")
        out["sky_A200"] = grid(pp, "A200", S, {f"sky gain x{g}": (g, BASE) for g in (1.0, 0.5, 0.25, 0.1)}, "sky-gain-A200")
        out["sky_A400"] = grid(pp, "A400", ("600rg", "400rg", "300rg", "horizon"), {f"sky gain x{g}": (g, BASE) for g in (1.0, 0.5, 0.25, 0.1)}, "sky-gain-A400")
        out["exposure"] = grid(pp, "A200", S, {f"exposure {e:+.1f} EV": (1.0, replace(BASE, exposure_ev=e)) for e in (-0.9, -0.2, -1.6, -2.3)}, "exposure")
        out["white"] = grid(pp, "A200", S, {f"white balance {v:.0%}": (1.0, replace(BASE, white_strength=v)) for v in (0.4, 0.2, 0.0)}, "white-balance")
        out["whiten"] = grid(pp, "A200", S, {f"highlight whitening {v:.2f}": (1.0, replace(BASE, whiten=v)) for v in (0.35, 0.15, 0.0)}, "highlight-desaturation")
    finally:
        pp.close()
    (OUT / "present.json").write_bytes(json.dumps(out, indent=1).encode())
    for fam in ("sky_A200", "sky_A400", "exposure", "white", "whiten"):
        for s, v in out[fam].items():
            print(fam, s, {k: (round(x["mean_code"]), round(x["p99_code"]), f"{x['above_250']*100:.2f}%", round(x.get("disk_duv_display", 0), 4), round(x.get("disk_duv_scene", 0), 4), x["rear_stars"]) for k, x in v.items()})


if __name__ == "__main__":
    main()
