"""RING-01/01 independent-review bundle: renders/refinements/RING-01/01/independent-review.zip.

Run from the project venv after the other ring01 tools: python tools/ring01_bundle.py
"""
from pathlib import Path
import zipfile

from lens03_bundle import add

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/RING-01/01"

README = """RING-01 / iteration 01 - shadow geometry, higher-order images and photon-ring convergence
=========================================================================================

Start with RING-01-01.md (the report); section 0 is the summary, section 18 the recommendations.
New and non-default: the image-order diagnostic views (RenderConfig ring_view), the exact inner-edge
coverage (lens_disk line-emission-exact / line-emission-x-exact). Maintained I2 configurations on D09-S1-R3:
previous (point, disk off), economical (point-strip + line-emission), final (point-strip + line-emission-x).

Folders
  sheets/     per state and configuration: native 8K window on the critical curve and a context window,
              display with and without bloom, linear total, disk, sky, orders 1-4 (3 and 4 also x10), the
              order map (orange 1, green 2, cyan 3, magenta 4, white >= 5, grey sky) and the curve overlay
  frames/     native 8K crops: previous, previous 8x8, economical, final, final 8x8 (see frames.json)
  flicker/    mean frame-to-frame error change x8 per model and view, and the masks used
  motion/     previous (left) and final (right), film clock, 60 FPS, full view above a native crop
  checks/     regression results and both test-suite logs
  data/       all measurements (JSON), one folder per study; the LENS-01/03 patch sheets are in its own bundle
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28.
Nothing here has been checked in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/RING-01-01.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for path in sorted((BASE / "sheets").glob("*.png")):
            add(z, path, f"sheets/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-crops*.png")):
            add(z, path, f"frames/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-1920.jpg")):
            add(z, path, f"frames/{path.name}")
        for path in sorted((BASE / "flicker").glob("*-flicker-x8.png")):
            add(z, path, f"flicker/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "flicker").glob("*-mask-*.png")):
            add(z, path, f"flicker/{path.name}")
        for path in sorted((BASE / "motion").glob("*.mp4")):
            add(z, path, f"motion/{path.name}")
        for path in sorted((BASE / "checks").glob("*")):
            if path.suffix in (".json", ".txt"):
                add(z, path, f"checks/{path.name}")
        for sub in ("geometry", "shadow", "orders", "pixels", "references", "edges", "flicker", "frames"):
            for path in sorted((BASE / sub).glob("*.json")):
                add(z, path, f"data/{sub}/{path.name}")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
