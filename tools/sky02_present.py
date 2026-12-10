"""SKY-01/02 sections 5-6: preliminary presentation (exposure, sky-to-disk ratio, PSF) on matched VR-like views.

The production display path (D09-S1-R3 economical: point-strip + line-emission-exact, tone curve, exposure, bloom;
production shutter and schedule), 60-degree perspective views at 21.3 px/degree (the 8K equirectangular pitch, close to
a Quest 3's sampling). Variants (all physically labelled):
  control          SKY-01/01 (sky01), D09 exposure (-0.5 EV), bloom 0.16
  sky02            the candidate sky, same presentation
  sky02 +1/+2/+3EV observer exposure raised (scales the disk too)
  sky02 gain 2.8   artistic sky-to-disk radiance ratio x2.83 (+1.5 EV on the sky only; the disk unchanged)
  sky02 psf 3'     flux-preserving observer-plane PSF sigma 3 arcmin (1.07 px)
  sky02 gain+psf   both
Views: at 60 r_g (weak lensing): galactic centre, anticentre, north and south galactic poles, a dust-lane field, the
neighbour galaxy, lateral (yaw 90), rear (yaw 180); through the hole: forward at 14 r_g, photon-sphere vicinity, horizon,
1 r_g, and rear at the photon-sphere vicinity.
Metrics per view and variant (display codes, luminance): mean, p99.9, stars (local maxima above 40 and above 100 codes),
fraction of pixels at 255, codes 0-2 fraction. A reduced-sampling copy (half resolution, Lanczos) gives the same
metrics as a lower-resolution viewport.
Run from the project venv: python tools/sky02_present.py [variant ...]
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/02/present"
N = 1280
VARIANTS = {"control": dict(sky="sky01"), "sky02": dict(sky="sky02"), "sky02 +1EV": dict(sky="sky02", ev=1.0),
            "sky02 +2EV": dict(sky="sky02", ev=2.0), "sky02 +3EV": dict(sky="sky02", ev=3.0),
            "sky02 gain 2.8": dict(sky="sky02", gain=2.83), "sky02 psf 3'": dict(sky="sky02", psf=3.0),
            "sky02 gain+psf": dict(sky="sky02", gain=2.83, psf=3.0)}


def views():
    from cosmic_engine import sky_catalogue as SC
    frame = SC.galactic_frame()
    a = SC.build(SC.preset("sky02"))
    c, y, n = frame[:, 0], frame[:, 1], frame[:, 2]
    dust = np.cos(np.radians(25)) * c + np.sin(np.radians(25)) * y
    def yp(d):
        d = np.asarray(d, float) / np.linalg.norm(d)
        return float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(d[1])))
    return {"galactic-centre": ("distant", *yp(c)), "anticentre": ("distant", *yp(-c)), "north-pole": ("distant", *yp(n)),
            "south-pole": ("distant", *yp(-n)), "dust-lanes": ("distant", *yp(dust)), "neighbour-galaxy": ("distant", *yp(a.sources[0]["centre"])),
            "lateral-60rg": ("distant", 90.0, 0.0), "rear-60rg": ("distant", 180.0, 0.0),
            "forward-14rg": ("cut-14rg", 0.0, 0.0), "forward-photon-sphere": ("photon-sphere", 0.0, 0.0),
            "forward-horizon": ("horizon", 0.0, 0.0), "forward-1rg": ("interior", 0.0, 0.0), "rear-photon-sphere": ("photon-sphere", 180.0, 0.0)}


def render_variant(name):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    v = VARIANTS[name]
    base = PRESETS["D09-S1-R3"]
    cfg = replace(base, width=N, height=N, projection="perspective", fov=60.0, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model=v["sky"], exposure=base.exposure + v.get("ev", 0.0))
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        if "gain" in v:
            r.view.sky.gain = v["gain"]
        if "psf" in v:
            r.view.sky.psf = float(np.radians(v["psf"] / 60.0))
        for view, (state, yaw, pitch) in json.loads((OUT / "views.json").read_text()).items():
            p = OUT / f"{view}--{name.replace(' ', '_').replace(chr(39), 'am')}.png"
            if p.exists():
                continue
            t = states()[state]
            rgb, _ = r.render(t, Shot(view, t - 1.0, t + 1.0, yaw, pitch))
            Image.fromarray(rgb).save(p)
    finally:
        r.close()


def metrics(img):
    lum = img.astype(float) @ np.array([0.2126, 0.7152, 0.0722])
    c = lum[1:-1, 1:-1]
    peak = np.ones_like(c, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                peak &= c >= lum[1 + dy:lum.shape[0] - 1 + dy, 1 + dx:lum.shape[1] - 1 + dx]
    return dict(mean=float(lum.mean()), p999=float(np.percentile(lum, 99.9)), stars_over_40=int((peak & (c > 40)).sum()),
                stars_over_100=int((peak & (c > 100)).sum()), clipped=float((img.max(-1) >= 255).mean()), dark_0_2=float((lum <= 2).mean()))


def label(im, text):
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(text), 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(235, 235, 235))
    return im


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    if not (OUT / "views.json").exists():
        (OUT / "views.json").write_text(json.dumps(views(), indent=1))
    for name in names or VARIANTS:
        subprocess.run([sys.executable, __file__, "--variant", name], check=True)
    result = {}
    for view in json.loads((OUT / "views.json").read_text()):
        tiles = []
        for name in VARIANTS:
            p = OUT / f"{view}--{name.replace(' ', '_').replace(chr(39), 'am')}.png"
            if not p.exists():
                continue
            img = np.asarray(Image.open(p).convert("RGB"))
            half = np.asarray(Image.fromarray(img).resize((N // 2, N // 2), Image.LANCZOS))
            result[f"{view} | {name}"] = dict(native=metrics(img), reduced=metrics(half))
            tiles.append(label(Image.fromarray(img).resize((480, 480), Image.LANCZOS), name))
        sheet = Image.new("RGB", (4 * 486, 2 * 486), (40, 40, 40))
        for k, t in enumerate(tiles):
            sheet.paste(t, ((k % 4) * 486, (k // 4) * 486))
        sheet.save(OUT / f"sheet-{view}.jpg", quality=90)
    (OUT / "present.json").write_text(json.dumps(result, indent=1))
    print("views", len(result))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--variant":
        render_variant(" ".join(sys.argv[2:]))
    else:
        main(sys.argv[1:])
