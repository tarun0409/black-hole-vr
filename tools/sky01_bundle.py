"""SKY-01/01 independent-review bundle: renders/refinements/SKY-01/01/independent-review.zip (compact).

Run from the project venv after the other sky01 tools: python tools/sky01_bundle.py
"""
from pathlib import Path
import zipfile

from lens03_bundle import add

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SKY-01/01"

README = """SKY-01 / iteration 01 - astronomical background universe, stellar populations and extended sources
=====================================================================================================

Start with SKY-01-01.md (the report): section 1 is the summary, section 19 the limitations, section 20 the
recommendations. New and non-default: --set sky_model=sky01 (population-model sky of a fictional disk galaxy seen from
inside its disk); sky01-geo is the same with frequency factors off (diagnostic). The default sky (S0) is unchanged.

Folders
  audit/    S0: all components, the lattice-axis bullseye artefact, dust along the film (images and JSON)
  model/    population-model variants S1 (isotropic), S3 (no dust), S3d (smooth dust), S4 (clumpy dust): equirectangular
            previews at 8x the parity exposure, statistics (counts, slopes, type mix, latitude, colour)
  sheets/   S0 against SKY-01: variants, 40-degree views (galactic centre and anticentre, poles, dust lanes, the
            neighbour galaxy, S0's lattice axes, six arbitrary directions), parity and 8x exposure
  gpu/      the catalogue sky on the GPU (equirectangular, components, the neighbour galaxy), flux and identity data
  lensed/   along the film (60, 30, 14, 4.9 r_g, photon sphere, horizon, 1 r_g, film end): S0 and SKY-01 frames, the
            geometry-only sky, forward/lateral/rear views, one star's images (solo), native 8K crops and comparisons
  motion/   side-by-side clips S0 (left) / SKY-01 (right), 60 FPS film clock, production shutter
  data/     JSON: audit, model, GPU flux, lensed flux and magnification, sky/disk compositing, benchmarks, checks,
            the I10 crossing-5+ case
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28.
No astronomical dataset or third-party image is used or included. Nothing here has been checked in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/SKY-01-01.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for name in ("s0-all", "s0-axis-artifact", "s0-band", "s0-stars1", "s0-galaxies", "s0-dust", "s0-dust-r30", "s0-dust-r0.75"):
            add(z, BASE / "audit" / f"{name}.png", f"audit/{name}.jpg", jpeg=True)
        for v in ("S1", "S3", "S3d", "S4"):
            add(z, BASE / "model" / f"{v}-e3.png", f"model/{v}-e3.jpg", jpeg=True)
        for path in sorted((BASE / "sheets").glob("*.png")):
            add(z, path, f"sheets/{path.stem}.jpg", jpeg=True)
        for name in ("sky01-e0", "sky01-e3", "sky01-diffuse", "sky01-mean", "neighbour-spiral-10deg-x8", "lensed-ps-2048"):
            add(z, BASE / "gpu" / f"{name}.png", f"gpu/{name}.jpg", jpeg=True)
        for path in sorted((BASE / "lensed").glob("*")):
            if path.suffix == ".jpg":
                add(z, path, f"lensed/{path.name}")
            elif path.suffix == ".png":
                add(z, path, f"lensed/{path.stem}.jpg" if "crop" not in path.name else f"lensed/{path.name}", jpeg="crop" not in path.name)
        for path in sorted((BASE / "motion").glob("*.mp4")):
            add(z, path, f"motion/{path.name}")
        for sub in ("audit", "model", "gpu", "flux", "occult", "bench", "checks", "lensed", "motion"):
            for path in sorted((BASE / sub).glob("*.json")):
                add(z, path, f"data/{sub}/{path.name}")
        add(z, ROOT / "tools/data/i10_cross5/case.json", "data/i10_cross5/case.json")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
