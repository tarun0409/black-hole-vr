"""SKY-01/02 section 15: individually significant stars near the critical curve.

A catalogue of exactly one star (assets_from_stars; the control's packing) is rendered through the lensed economical
path (point-strip + line-emission-exact, geometry only, ring view "stars", shutter 0) at the photon-sphere vicinity
and the horizon, at 4096 and 7680 wide:
  production   the control's integration: cube-cell kernels, and the mean map where the kernel exceeds the probes
  reference    the same star evaluated directly (sky_solo: exact kernel at any size, no fallback); its total
               magnification matched the float64 closed form within 0.15% (SKY-01/01)
Images are segmented in the reference (connected pixels above 1% of the image's peak); for each image: reference and
production flux (within the image dilated by 3 px), peak ratio, centroid shift (px) and width (second moment, px).
Stars: the brightest catalogue star within 25 degrees of the hole's direction and one near 60 degrees. Pass a sky name
to run the same scenes with another integration (the hybrid candidate).
Run from the project venv: python tools/sky02_bright.py [sky]
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/02/bright"
STATES = ("photon-sphere", "horizon")
WIDTHS = (4096, 7680)
LUMA = np.array([0.2126, 0.7152, 0.0722])


def stars():
    from cosmic_engine import sky_catalogue as SC
    a = SC.build(SC.preset("sky01"))
    rec = a.pos.reshape(-1, 4)
    hole = np.array([0.0, 0.0, -1.0])
    out = {}
    for name, (lo, hi) in (("near-25deg", (0.0, 25.0)), ("near-60deg", (50.0, 70.0))):
        ang = np.degrees(np.arccos(np.clip(rec[:, :3] @ hole, -1, 1)))
        idx = np.nonzero((ang >= lo) & (ang < hi) & (rec[:, 3] > 0))[0]
        i = int(idx[np.argmax(rec[idx, 3])])
        out[name] = dict(direction=rec[i, :3].astype(float).tolist(), rgb=a.rgb.reshape(-1, 4)[i, :3].astype(float).tolist())
    return out


def render(name, width, star_json, solo, out, sky):
    from cosmic_engine import sky_catalogue as SC
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    star = json.loads(star_json)
    t = states()[name]
    cfg = replace(PRESETS["D09-S1-R3"], width=width, height=width // 2, lens_footprint="point-strip", lens_disk="line-emission-exact",
                  sky_model=f"{sky}-geo", shutter_degrees=0.0, field_reuse="exact", ring_view="stars")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        r.view.sky.release()
        one = SC.assets_from_stars([star["direction"]], [star["rgb"]], settings=SC.preset(sky))
        one.solo = int(solo)
        r.view.sky = one.upload(r.ctx)
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)
        np.save(out, (r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure)) @ LUMA)
    finally:
        r.close()


def components(mask):
    """Connected components (4-neighbour) of a boolean image; labels array, count."""
    lab = np.zeros(mask.shape, np.int32)
    n = 0
    ys, xs = np.nonzero(mask)
    for y0, x0 in zip(ys, xs):
        if lab[y0, x0]:
            continue
        n += 1
        stack = [(y0, x0)]
        lab[y0, x0] = n
        while stack:
            y, x = stack.pop()
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                yy, xx = y + dy, (x + dx) % mask.shape[1]
                if 0 <= yy < mask.shape[0] and mask[yy, xx] and not lab[yy, xx]:
                    lab[yy, xx] = n
                    stack.append((yy, xx))
    return lab, n


def main(sky):
    OUT.mkdir(parents=True, exist_ok=True)
    picks = stars()
    result = {}
    for name in STATES:
        for width in WIDTHS:
            h = width // 2
            lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
            sa = (np.cos(lat) * (2 * np.pi / width) * (np.pi / h))[:, None]
            for sname, star in picks.items():
                files = {}
                for tag, solo in (("ref", 0), (sky, -1)):
                    p = OUT / f"{name}-{width}-{sname}-{tag}.npy"
                    if not p.exists():
                        subprocess.run([sys.executable, __file__, "--render", name, str(width), json.dumps(star), str(solo), str(p), sky], check=True)
                    files[tag] = np.load(p)
                ref, prod = files["ref"], files[sky]
                lab, n = components(ref > 0.01 * ref.max())
                images = []
                for k in range(1, n + 1):
                    m = lab == k
                    grown = m.copy()
                    for _ in range(3):
                        grown = grown | np.roll(grown, 1, 0) | np.roll(grown, -1, 0) | np.roll(grown, 1, 1) | np.roll(grown, -1, 1)
                    fr, fp = float((ref * sa)[grown].sum()), float((prod * sa)[grown].sum())
                    yy, xx = np.nonzero(grown)
                    def moments(img):
                        w = img[yy, xx]
                        s = w.sum()
                        if s <= 0:
                            return None, None
                        cy, cx = (w * yy).sum() / s, (w * xx).sum() / s
                        return (cy, cx), float(np.sqrt((w * ((yy - cy) ** 2 + (xx - cx) ** 2)).sum() / s))
                    cref, wref = moments(ref)
                    cprod, wprod = moments(prod)
                    images.append(dict(pixels=int(m.sum()), reference_flux=fr, production_over_reference=fp / fr if fr > 0 else None,
                                       peak_ratio=float(prod[grown].max() / ref[grown].max()) if ref[grown].max() > 0 else None,
                                       centroid_shift_px=float(np.hypot(cprod[0] - cref[0], cprod[1] - cref[1])) if cprod else None,
                                       width_ref_px=wref, width_prod_px=wprod))
                images.sort(key=lambda e: -e["reference_flux"])
                total = float((prod * sa).sum() / (ref * sa).sum())
                key = f"{name} {width} {sname}"
                result[key] = dict(total_flux_ratio=total, images=images[:4])
                print(key, "total %.4f" % total, json.dumps([{k: (round(v, 3) if isinstance(v, float) else v) for k, v in im.items()} for im in images[:3]]), flush=True)
    (OUT / f"bright-{sky}.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], int(a[1]), a[2], int(a[3]), a[4], a[5])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "sky01")
