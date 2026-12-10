"""SKY-01/02 section 13: genuinely isolated single stars through the production catalogue path.

Each case is a catalogue of exactly one star (cosmic_engine.sky_catalogue.assets_from_stars: the same cube cells,
records and mean map as the real sky; no diffuse light, no extended sources, no other stars), rendered stars-only
by the production shader (sky_universe / sky_stars) in three regimes:
  perspective   20-degree view, 1024 px, centred on the star; 4 x 4 sub-pixel offsets; flux = sum of radiance x the
                exact perspective pixel solid angle (pitch^2 / (1 + x^2 + y^2)^1.5)
  equirect      4096 x 2048 full sphere; 4 x 4 sub-pixel offsets; flux with exact equirectangular solid angles
  coarse        512 x 256 full sphere, where the kernel exceeds the probe window and the mean map is used (half-float
                cube map, texel binning, mipmaps): the fallback's flux
Cases: locations at a cube-face centre, a face edge, a cube corner, near a pole and two arbitrary directions;
fluxes 1e-8, 1e-6, 1e-4 (scene units, spanning the catalogue); white, blue (25,000 K) and red (3,000 K) colours.
Reported per case: rendered / catalogue flux (absolute accuracy) and its relative spread over sub-pixel offsets.
Every case for both mean-map encodings: sky01 (the control: radiance, GPU mipmaps) and sky02 (texel flux, conserving).
Run from the project venv: python tools/sky02_isolated.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import sky_catalogue as SC  # noqa: E402
from cosmic_engine.flow import blackbody_rgb  # noqa: E402
import sky01_gpu as G  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/02/isolated"
LOCATIONS = {"face-centre": (0.0, 0.0, -1.0), "face-edge": (1.0, 0.0, -1.0), "cube-corner": (1.0, 1.0, -1.0),
             "near-pole": (0.03, 1.0, 0.02), "arbitrary-1": (0.37, -0.52, 0.77), "arbitrary-2": (-0.81, 0.29, -0.51)}
FLUXES = (1e-8, 1e-6, 1e-4)
COLOURS = {"white": None, "blue": 25000.0, "red": 3000.0}


def colour(name, flux):
    if COLOURS[name] is None:
        return np.array([flux, flux, flux])
    c = blackbody_rgb(np.array([COLOURS[name]]))[0]
    return c / (c @ SC.LUMA) * flux


def basis(d):
    f = np.asarray(d, float) / np.linalg.norm(d)
    r = np.cross(f, [0.0, 1.0, 0.0])
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(f, [1.0, 0.0, 0.0])
    r /= np.linalg.norm(r)
    return f, r


def perspective_solid_angle(n, fov_deg):
    th = np.tan(np.radians(fov_deg / 2))
    pitch = 2 * th / n
    c = (np.arange(n) + 0.5) * pitch - th
    x, y = np.meshgrid(c, c)
    return pitch * pitch / (1 + x * x + y * y) ** 1.5


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    results = {}
    sa_p = perspective_solid_angle(1024, 20.0)
    for preset in ("sky01", "sky02"):
      for loc, d in LOCATIONS.items():
        for flux in FLUXES:
            for col in COLOURS:
                if col != "white" and flux != 1e-6:
                    continue                                   # colours at one brightness
                rgb = colour(col, flux)
                assets = SC.assets_from_stars([d], [rgb], settings=SC.preset(preset))
                lum = float(rgb @ SC.LUMA)
                sky = G.CatalogueSky(assets, (1024, 1024), equirect=False, fov_deg=20.0)
                entry = {}
                try:
                    f, r = basis(d)
                    vals = []
                    for ox in (0.0, 0.25, 0.5, 0.75):
                        for oy in (0.0, 0.25, 0.5, 0.75):
                            img, _ = sky.render(1, forward=tuple(f), right=tuple(r), offset=(ox, oy))
                            vals.append(float(((img @ SC.LUMA) * sa_p).sum()) / lum)
                    entry["perspective"] = dict(mean=float(np.mean(vals)), spread=float(np.std(vals) / np.mean(vals)), min=min(vals), max=max(vals))
                    sky.resize((4096, 2048))
                    sa_e = G.equirect_solid_angle(4096, 2048)
                    vals = []
                    for ox in (0.0, 0.25, 0.5, 0.75):
                        for oy in (0.0, 0.25, 0.5, 0.75):
                            img, _ = sky.render(1, offset=(ox, oy))
                            vals.append(float(((img @ SC.LUMA) * sa_e).sum()) / lum)
                    entry["equirect_4096"] = dict(mean=float(np.mean(vals)), spread=float(np.std(vals) / np.mean(vals)), min=min(vals), max=max(vals))
                    sky.resize((512, 256))
                    img, _ = sky.render(1)
                    entry["coarse_512_mean_map"] = float(((img @ SC.LUMA) * G.equirect_solid_angle(512, 256)).sum()) / lum
                finally:
                    sky.close()
                key = f"{preset} {loc} {flux:g} {col}"
                results[key] = entry
                print(key, json.dumps({k: (round(v, 5) if isinstance(v, float) else {a: round(b, 5) for a, b in v.items()}) for k, v in entry.items()}), flush=True)
    (OUT / "isolated.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    main()
