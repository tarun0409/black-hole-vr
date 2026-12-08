"""LENS-01/03 independent-review bundle: renders/refinements/LENS-01/03/independent-review.zip.

Run from the project venv after the other lens03 tools: python tools/lens03_bundle.py
"""
import io
from pathlib import Path
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/LENS-01/03"

README = """LENS-01 / iteration 03 - lensed disk footprints, boundary integration and production efficiency
===============================================================================================

Start with LENS-01-03.md (the report); section 0 has the summary and the recommendation.
Everything new is experimental and off by default. With lens_disk off, the renderer is pixel-identical
to the accepted LENS-01/02 lens-point configuration and to production (checks/).
Candidate:   RenderConfig(lens_footprint="point", lens_disk="line-emission-x") on D09-S1-R3
Alternatives: lens_disk="line-emission" (one pass); lens_footprint="point-strip" (star remainder fix).

Brief deliverable -> report section -> files
  1  Disk-footprint derivation ........... s.1
  2  Converged disk references ........... s.2; data/references.json, references/*-H-patches.jpg
  3  Neighbouring-ray / integrated ....... s.3; data/jacobian.json
  4  Hardware anisotropic filtering ...... s.4; data/references.json
  5  Nonlinear emission filtering ........ s.5; data/references.json
  6  Disk edges and discontinuities ...... s.6; data/two-pass-subdivision.json
  7  Disk-sky compositing ................ s.7; data/compositing.json
  8  Native 8K comparisons ............... s.8; frames/*-crops.jpg, frames/*-crops-4k.jpg, frames/*-1920.jpg, data/frames.json
  9  Temporal and flicker ................ s.9; flicker/*.jpg, data/flicker.json; motion/*.mp4
 10  Capture tool correction ............. s.10; capture/distant-capture-check.jpg, data/check.json
 11  Unresolved stars .................... s.11; data/stars.json
 12  Performance ......................... s.12; data/cost-*.json
 13  Regression and stability ............ s.13; checks/*.json, checks/pytest-*.txt
 14-16 Limitations, recommendation, blockers ... s.14-16

Reading the images
  Patch sheets (references/): per patch, the converged reference then production, grad, line, line-emission,
  prefiltered-line and production 8 x 8 (32 x 32 pixels at the 8K pitch, x4); the lower row is
  |error| / patch mean x 5 (white = 20%).
  8K crops (frames/): native 512 x 256 windows of 7680 x 3840 frames; columns F0, F0 8 x 8, lens-point,
  lens-point 8 x 8, disk (corrected disk, production sky), candidate, candidate 8 x 8.
  Motion (motion/): left the accepted lens-point configuration, right the candidate; each half shows the
  full 1080p view above a native 960 x 540 crop.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28.
Nothing here has been checked in a headset.
"""


def add(z, path, name, jpeg=False):
    if not path.exists():
        print("missing", path)
        return
    if jpeg:
        buffer = io.BytesIO()
        Image.open(path).convert("RGB").save(buffer, "JPEG", quality=90)
        z.writestr(name, buffer.getvalue(), compress_type=zipfile.ZIP_STORED)
    elif path.suffix in (".png", ".jpg", ".mp4"):
        z.write(path, name, compress_type=zipfile.ZIP_STORED)
    else:
        z.write(path, name)


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/LENS-01-03.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for path in sorted((BASE / "references").glob("*.png")):
            add(z, path, f"references/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-crops*.png")):
            add(z, path, f"frames/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-1920.jpg")):
            add(z, path, f"frames/{path.name}")
        for path in sorted((BASE / "flicker").glob("*-flicker-x8.png")):
            add(z, path, f"flicker/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "motion").glob("*.mp4")):
            add(z, path, f"motion/{path.name}")
        add(z, BASE / "capture/distant-capture-check.png", "capture/distant-capture-check.jpg", jpeg=True)
        for path in sorted((BASE / "checks").glob("*.json")):
            add(z, path, f"checks/{path.name}")
        for path in sorted((BASE / "checks").glob("pytest-*.txt")):
            add(z, path, f"checks/{path.name}")
        for name in ("references/references.json", "references/two-pass-subdivision.json", "jacobian/jacobian.json",
                     "compositing/compositing.json", "stars/stars.json", "frames/frames.json", "flicker/flicker.json",
                     "capture/check.json"):
            add(z, BASE / name, f"data/{Path(name).name}")
        for path in sorted((BASE / "cost").glob("*.json")):
            add(z, path, f"data/{path.name}")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
