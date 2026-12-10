"""SKY-01/02 sections 7-8: extended-source morphology, inclination and angular extent (unlensed, harness).

The control sky's stars and unresolved light (sky01 assets) with the extended sources replaced:
  control        SKY-01/01's smooth exponential disk + bulge
  structured     galaxy_sources_v2 (arms with varying pitch, irregular widths, dust lanes, knots, grain, bulge, companion)
                 at inclinations 20, 45, 70 (control's) and 85 degrees; and at 70 degrees with disk scale lengths 2.2,
                 3.2 (control's 0.46 deg) and 4.5 kpc at 400 kpc
10-degree perspective views centred on the galaxy (1024 px, about the 8K pitch x 0.2), parity exposure and 4x, the
harness display (x / (1 + x), gamma 2.2). The galaxy's integrated V magnitude and absolute magnitude are reported.
Run from the project venv: python tools/sky02_galaxy.py
"""
from dataclasses import replace
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import sky_catalogue as SC  # noqa: E402
import sky01_gpu as G  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/02/galaxy"


def label(arr, text):
    im = Image.fromarray(arr)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(text), 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(235, 235, 235))
    return im


def integrated(src, scale):
    """Integrated V magnitude of the structured galaxy's smooth parts (disk and bulge, analytic) and M_V at its distance."""
    rd = np.radians(src["scale_length_deg"])
    q = src["axis_ratio"]
    disk = float(src["disk_rgb"] @ SC.LUMA) * 2 * np.pi * rd * rd * q
    re = np.radians(src["bulge_re_deg"])
    bulge = float(src["bulge_rgb"] @ SC.LUMA) * 7.215 * np.pi * re * re * src["bulge_axis_ratio"]   # de Vaucouleurs: 7.215 pi I_e R_e^2
    flux = (disk + bulge) / scale
    v = -2.5 * np.log10(flux)
    return float(v), float(v - 5 * np.log10(src["distance_kpc"] * 1000 / 10) - src["foreground_av"])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    base = SC.preset("sky01")
    assets = SC.build(base)
    m = SC.model_catalogue(base)
    frame = SC.galactic_frame()
    variants = [("control (SKY-01/01)", None)]
    for inc in (20.0, 45.0, 70.0, 85.0):
        variants.append((f"structured i={inc:g}", replace(base, galaxy_model=2, gal_inclination_deg=inc)))
    for rd in (2.2, 4.5):
        variants.append((f"structured i=70 r_d={rd:g} kpc", replace(base, galaxy_model=2, gal_scale_kpc=rd)))
    centre = assets.sources[0]["centre"]
    f = np.asarray(centre, float); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r)
    tiles, info = [], {}
    for name, settings in variants:
        if settings is None:
            assets.sources = tuple(SC.default_sources(frame, None)) if False else assets.sources
            sky = G.CatalogueSky(assets, (1024, 1024), equirect=False, fov_deg=10.0)
        else:
            assets.sources = tuple(SC.galaxy_sources_v2(settings, frame, assets.scale, m["dust_column_av"]))
            sky = G.CatalogueSky(assets, (1024, 1024), equirect=False, fov_deg=10.0, defines=G.SKY02_DEFINES)
            v, mv = integrated(assets.sources[0], assets.scale)
            info[name] = dict(integrated_v=v, absolute_mv=mv, scale_length_deg=assets.sources[0]["scale_length_deg"],
                              foreground_av=assets.sources[0]["foreground_av"], axis_ratio=assets.sources[0]["axis_ratio"])
        try:
            img, _ = sky.render(0, forward=tuple(f), right=tuple(r))
        finally:
            sky.close()
        assets.textures = {}
        np.save(OUT / f"{name.replace(' ', '_').replace('=', '').replace('(', '').replace(')', '').replace('/', '-')}.npy", img.astype(np.float32))
        tiles.append([label(G.tonemap(img, 1.0), f"{name}  parity"), label(G.tonemap(img, 4.0), f"{name}  x4")])
        print(name, info.get(name), flush=True)
    w = 512
    sheet = Image.new("RGB", (2 * w + 6, len(tiles) * (w + 6)), (40, 40, 40))
    for k, (a, b) in enumerate(tiles):
        sheet.paste(a.resize((w, w), Image.LANCZOS), (0, k * (w + 6)))
        sheet.paste(b.resize((w, w), Image.LANCZOS), (w + 6, k * (w + 6)))
    sheet.save(OUT / "morphology.png")
    (OUT / "galaxy.json").write_text(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
