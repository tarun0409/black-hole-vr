"""SKY-01/02 section 21: matched normal-presentation deliverables at headset-like fields of view.

Production display path (D09-S1-R3 with the economical lensing: point-strip + line-emission-exact; D09 exposure, bloom,
tone curve, production shutter), perspective 100 degrees at 1920 px (19.2 px/degree, close to the 8K equirectangular
pitch of 21.3 and to a Quest 3's central sampling). Skies, identical viewpoints:
  s0      the production sky
  sky01   the accepted SKY-01/01 sky
  sky02   the candidate (accounting v2, structured galaxy at its adopted placement, hybrid bright stars, parent PSF)
  sky02g  the same with the developmental sky-to-disk ratio x2.83
Views: the neighbour galaxy at 60 r_g, 14 r_g and the photon-sphere vicinity (centred on its brightest image from
sky02_galaxy_path), forward at 14 r_g, forward at the photon-sphere vicinity and at the horizon, and rear at the photon
sphere. Native crops: the galaxy at the 8K pitch (400 x 400 px of a 60-degree 1280 px view) for each sky; a distance
comparison of the galaxy (400 kpc adopted, 250 kpc alternative) in sky02g.
Run from the project venv: python tools/sky02_deliver.py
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
OUT = ROOT / "renders/refinements/SKY-01/02/deliver"
PATH = ROOT / "renders/refinements/SKY-01/02/galaxy_path-gal_side-1-gal_offset_deg35/galaxy_path.json"
SKIES = ("s0", "sky01", "sky02", "sky02g")


def direction(state):
    v = json.loads(PATH.read_text())[state]["images"][0]["direction"]
    return float(np.degrees(np.arctan2(v[0], -v[2]))), float(np.degrees(np.arcsin(v[1])))


def views():
    from lens02_frames import states
    out = {}
    for state in ("60", "14", "photon-sphere"):
        out[f"galaxy-{state}"] = (state, *direction(state))
    out["forward-14"] = ("14", 0.0, 0.0)
    out["forward-photon-sphere"] = ("photon-sphere", 0.0, 0.0)
    out["forward-horizon"] = ("horizon", 0.0, 0.0)
    out["rear-photon-sphere"] = ("photon-sphere", 180.0, 0.0)
    return out


def render(state, sky, yaw, pitch, size, fov, out, distance=None):
    import sky02_galaxy_path as GP
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import sky_catalogue as SC
    t = GP.film_time(state)
    cfg = replace(PRESETS["D09-S1-R3"], width=size, height=size, projection="perspective", fov=fov, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model=sky)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        if distance is not None:
            st = replace(SC.preset(sky), gal_distance_kpc=distance)
            m = SC.model_catalogue(st)
            r.view.sky.sources = tuple(SC.galaxy_sources_v2(st, SC.galactic_frame(st.centre_angle_deg), r.view.sky.scale, m["dust_column_av"]))
        rgb, _ = r.render(t, Shot(state, t - 1.0, t + 1.0, yaw, pitch))
        Image.fromarray(rgb).save(out)
    finally:
        r.close()


def run(*a):
    subprocess.run([sys.executable, __file__, "--render", *map(str, a)], check=True)


def label(im, text):
    ImageDraw.Draw(im).rectangle((0, 0, 8 + 7 * len(text), 16), fill=(0, 0, 0))
    ImageDraw.Draw(im).text((4, 2), text, fill=(235, 235, 235))
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for name, (state, yaw, pitch) in views().items():
        tiles = []
        for sky in SKIES:
            p = OUT / f"{name}--{sky}.png"
            if not p.exists():
                run(state, sky, yaw, pitch, 1920, 100.0, p)
            tiles.append(label(Image.open(p).convert("RGB").resize((480, 480), Image.LANCZOS), f"{name} | {sky} | 100 deg"))
        rows.append(tiles)
    sheet = Image.new("RGB", (4 * 484, len(rows) * 484), (16, 16, 16))
    for i, row in enumerate(rows):
        for j, t in enumerate(row):
            sheet.paste(t, (j * 484, i * 484))
    sheet.save(OUT / "views-100deg.jpg", quality=90)
    # Native crops of the galaxy (8K pitch: 60 degrees at 1280 px), and the distance alternative.
    crops = []
    yaw, pitch = direction("60")
    for sky, dist in [(s, None) for s in SKIES] + [("sky02g", 250.0)]:
        tag = f"galaxy-native--{sky}" + (f"-{dist:g}kpc" if dist else "")
        p = OUT / f"{tag}.png"
        if not p.exists():
            run("60", sky, yaw, pitch, 1280, 60.0, p, *( [dist] if dist else []))
        im = Image.open(p).convert("RGB").crop((440, 440, 840, 840))
        crops.append(label(im, f"{sky}{' ' + format(dist, 'g') + ' kpc' if dist else ''} | native 8K pitch | 60 r_g"))
    s = Image.new("RGB", (len(crops) * 404, 400), (16, 16, 16))
    for k, c in enumerate(crops):
        s.paste(c, (k * 404, 0))
    s.save(OUT / "galaxy-native-crops.png")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], a[1], float(a[2]), float(a[3]), int(a[4]), float(a[5]), a[6], *(float(x) for x in a[7:8]))
    else:
        main()
