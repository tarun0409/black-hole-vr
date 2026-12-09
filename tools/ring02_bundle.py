"""RING-01/02 independent-review bundle: renders/refinements/RING-01/02/independent-review.zip.

Run from the project venv after the other ring02 tools: python tools/ring02_bundle.py
"""
from pathlib import Path
import zipfile

from lens03_bundle import add

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/RING-01/02"

README = """RING-01 / iteration 02 - higher-order radiance integration and convergence
===========================================================================

Start with RING-01-02.md (the report); section 1 is the summary, section 15 the recommended architecture and
section 18 the answers to the brief. New and non-default: lens_disk line-emission-xg-exact (32 x 2 graded sub-samples
per S1 sample in the third-order band) and line-emission-xg-fine-exact (64 x 4). Maintained configurations on D09-S1-R3: previous
(point, disk off), economical (point-strip + line-emission[-exact]), final (point-strip + line-emission-x[-exact]).

Folders
  sheets/   per third-order patch (32 x 32 native 8K pixels, x 8): reference, final-exact, graded (geometric flag,
            128 x 8 per pixel, the xg-fine analogue), signed code errors, crossing 3 and crossings >= 4 of the reference, geometric overlay
  pixels/   worst-pixel diagnostics: thin-ray radiance of each crossing against log distance from the critical
            point with every candidate's sub-sample positions; error against rays per pixel
  frames/   native 8K crops and 1920 x 960 frames of final-exact and the graded modes; reference crops (data)
  motion/   film-clock clips, final-exact (left) against graded (right), 60 FPS, full view above a native crop
  checks/   regression, determinism, seam, poles, finite values, exact-edge appearance; both test-suite logs
  data/     every measurement (JSON): comparisons, orders, geodesic floor, reach, motion and attribution,
            adaptive cross-check; reference patches are in renders/ (npz, not bundled: 1-3 MB each)
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28.
Nothing here has been checked in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/RING-01-02.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for sub in ("sheets", "pixels"):
            for path in sorted((BASE / sub).glob("*.png")):
                add(z, path, f"{sub}/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-crop.png")):
            add(z, path, f"frames/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-1920.jpg")):
            add(z, path, f"frames/{path.name}")
        for path in sorted((BASE / "motion").glob("*.mp4")):
            add(z, path, f"motion/{path.name}")
        for path in sorted((BASE / "checks").glob("*")):
            if path.suffix in (".json", ".txt"):
                add(z, path, f"checks/{path.name}")
        for sub in ("compare", "orders", "geodesic", "motion", "adaptive", "frames", "pixels"):
            for path in sorted((BASE / sub).glob("*.json")):
                add(z, path, f"data/{sub}/{path.name}")
        add(z, ROOT / "cosmic_engine/data/ring_graded.json", "data/ring_graded.json")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
