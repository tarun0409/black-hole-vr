"""TEMPORAL-01/02 deliverable 7: native visual and residual comparisons from the full-sphere frames (actual I6-REF display).

For each full-sphere frame, the 384 x 384 native crop around the production frame's largest display residual beside a
near-black pixel (the soft inner edge of the shadow), and the crop around its largest residual anywhere (in all three
panoramas the thin photon-ring line on the shadow edge), for: reference
(64 samples, exact field), production (frozen control), exact4, refine (exact4 + geometric refinement x8), sched-exact,
sched-total32 and sched-total64 (32 and 64 boundary samples per frame) and sched-refine (x8 at every n). Each row: the native crop, then |candidate - reference| as 10-bit codes x16 (clipped at 16 codes, grey ramp).
Writes PNGs to renders/refinements/TEMPORAL-01/02/visuals/ and visuals.json (crop positions, per-crop p99 and max codes).
Run from the project venv after the full-sphere renders: python tools/temporal02_visuals.py"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
FS = ROOT / "renders/refinements/TEMPORAL-01/02/fullsphere"
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/visuals"
FRAMES = (10885, 13682, 14400)
CONFIGS = ("reference", "production", "exact4", "refine", "sched-exact", "sched-total32", "sched-total64", "sched-refine")
C = 384
SCALE = 1023.0 / 65535.0


def crop(a, y, x):
    y0, x0 = int(np.clip(y - C // 2, 0, a.shape[0] - C)), int(np.clip(x - C // 2, 0, a.shape[1] - C))
    return a[y0:y0 + C, x0:x0 + C], (y0, x0)


def tile(img16):
    return Image.fromarray(np.round(img16.astype(np.float32) / 257.0).clip(0, 255).astype(np.uint8))


def residual(d_codes):
    v = np.round(np.clip(d_codes * 16.0, 0, 255)).astype(np.uint8)
    return Image.fromarray(np.stack([v, v, v], -1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rec = {}
    for f in FRAMES:
        ref = np.load(FS / f"reference-{f}.npy")
        prod = np.load(FS / f"production-{f}.npy")
        d = np.abs(prod.astype(np.float32) - ref).max(-1) * SCALE
        del prod
        lum = ref.astype(np.float32) @ np.array([0.2126, 0.7152, 0.0722], np.float32) * SCALE
        dark = lum < 4.0
        edge = np.zeros_like(dark)                         # pixels next to a near-black (shadow) pixel
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            edge |= np.roll(np.roll(dark, dy, 0), dx, 1)
        edge &= ~dark
        del lum, dark
        spots = {"boundary": np.unravel_index(np.argmax(np.where(edge, d, 0)), d.shape), "anywhere": np.unravel_index(np.argmax(d), d.shape)}
        del d, edge
        for spot, (y, x) in spots.items():
            ref_c, at = crop(ref, y, x)
            sheet = Image.new("RGB", (C * len(CONFIGS) + 8 * (len(CONFIGS) - 1), 2 * C + 8 + 20), (32, 32, 32))
            draw = ImageDraw.Draw(sheet)
            stats = {}
            for k, name in enumerate(CONFIGS):
                img = ref_c if name == "reference" else crop(np.load(FS / f"{name}-{f}.npy"), y, x)[0]
                diff = np.abs(img.astype(np.float32) - ref_c).max(-1) * SCALE
                stats[name] = {"p99_codes": float(np.percentile(diff, 99)), "max_codes": float(diff.max())}
                ox = k * (C + 8)
                draw.text((ox + 4, 4), f"{name}  max {diff.max():.1f}", fill=(230, 230, 230))
                sheet.paste(tile(img), (ox, 20))
                sheet.paste(residual(diff), (ox, 20 + C + 8))
            name = f"{f}-{spot}.png"
            sheet.save(OUT / name)
            rec[name] = {"frame": f, "spot": spot, "crop_y0_x0": list(at), "residual_scale": "x16, clipped at 16 codes", "stats": stats}
            print(name, {k: round(v["max_codes"], 1) for k, v in stats.items()}, flush=True)
        del ref
    (OUT / "visuals.json").write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()
