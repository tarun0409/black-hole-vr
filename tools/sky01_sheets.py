"""SKY-01/01 sections 7 and 20: comparison sheets of the background alone (no black hole).

  variants.png    equirectangular previews of S0 (GPU), S1, S3, S3d, S4 (CPU model previews) and SKY-01 (GPU, S4 with
                  the extended sources), one exposure (8x the parity exposure, so faint structure shows)
  views-*.png     40-degree perspective views at about the 8K pitch (1024 px), S0 against SKY-01 at the parity
                  exposure and at 8x: galactic centre, anticentre, north and south galactic poles, a dust-lane field,
                  the neighbour galaxy, and the six lattice-axis directions of S0 (its bullseye artefact)
  random-*.png    the same for six arbitrary directions (seeded), the full-sphere check
Run from the project venv: python tools/sky01_sheets.py
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import sky_catalogue as SC  # noqa: E402
import sky01_audit as A  # noqa: E402
import sky01_gpu as G  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/01/sheets"
MODEL = ROOT / "renders/refinements/SKY-01/01/model"


def label(img, text):
    im = Image.fromarray(img) if isinstance(img, np.ndarray) else img
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 8 + 7 * len(text), 16], fill=(0, 0, 0))
    d.text((4, 2), text, fill=(235, 235, 235))
    return im


def grid(images, cols, gap=6):
    w, h = images[0].size
    rows = -(-len(images) // cols)
    out = Image.new("RGB", (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), (40, 40, 40))
    for k, im in enumerate(images):
        out.paste(im, ((k % cols) * (w + gap), (k // cols) * (h + gap)))
    return out


def basis(d):
    d = np.asarray(d, float); d /= np.linalg.norm(d)
    r = np.cross(d, [0.0, 1.0, 0.0])
    if np.linalg.norm(r) < 1e-6:
        r = np.cross(d, [1.0, 0.0, 0.0])
    return d, r / np.linalg.norm(r)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    # 1. Variants.
    tiles = []
    s0 = A.SkyRenderer(2048, 1024)
    tiles.append(label(A.tonemap(s0.render(0), 8.0), "S0 production"))
    s0.close()
    for v, name in (("S1", "S1 isotropic, calibrated brightness and colour"), ("S3", "S3 galaxy, no dust"),
                    ("S3d", "S3d smooth dust"), ("S4", "S4 clumpy dust (model preview)")):
        tiles.append(label(Image.open(MODEL / f"{v}-e3.png").convert("RGB"), name))
    assets = SC.build()
    sky = G.CatalogueSky(assets, (2048, 1024))
    img, _ = sky.render(0)
    tiles.append(label(G.tonemap(img, 8.0), "SKY-01 GPU (S4 + extended sources)"))
    grid(tiles, 2).save(OUT / "variants.png")
    # 2. Fixed and arbitrary perspective views.
    frame = SC.galactic_frame()
    centre, north = frame[:, 0], frame[:, 2]
    dust_field = np.cos(np.radians(25)) * centre + np.sin(np.radians(25)) * frame[:, 1]
    directions = {"galactic-centre": centre, "anticentre": -centre, "north-galactic-pole": north,
                  "south-galactic-pole": -north, "dust-lanes-25deg": dust_field,
                  "neighbour-galaxy": assets.sources[0]["centre"], "S0-axis-minus-z": np.array([0, 0, -1.0]),
                  "S0-axis-plus-y": np.array([0, 1.0, 0])}
    rng = np.random.default_rng(2026)
    for k in range(6):
        v = rng.standard_normal(3)
        directions[f"random-{k}"] = v / np.linalg.norm(v)
    # One GL context at a time (two standalone contexts must not be interleaved).
    sky.close()
    views = {}
    s0 = A.SkyRenderer(1024, 1024)
    s0.prog["equirectangular"].value = False
    s0.prog["tan_half_fov"].value = float(np.tan(np.radians(20)))
    for name, d in directions.items():
        f, r = basis(d)
        if "camera_up" in s0.prog:
            s0.prog["camera_up"].value = tuple(np.cross(r, f))
        views[name] = [s0.render(0, forward=tuple(f), right=tuple(r))]
    s0.close()
    sky = G.CatalogueSky(SC.build(), (1024, 1024), equirect=False, fov_deg=40.0)
    for name, d in directions.items():
        f, r = basis(d)
        views[name].append(sky.render(0, forward=tuple(f), right=tuple(r))[0])
    sky.close()
    for name, (a, b) in views.items():
        row = [label(A.tonemap(a, 1.0), "S0 parity"), label(G.tonemap(b, 1.0), "SKY-01 parity"),
               label(A.tonemap(a, 8.0), "S0 x8"), label(G.tonemap(b, 8.0), "SKY-01 x8")]
        grid([im.resize((512, 512), Image.LANCZOS) for im in row], 4).save(OUT / f"{'random' if name.startswith('random') else 'views'}-{name}.png")
        print(name, flush=True)


if __name__ == "__main__":
    main()
