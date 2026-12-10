"""RING-01/03 independent-review bundle: renders/refinements/RING-01/03/independent-review.zip.

Run from the project venv after the other ring03 tools: python tools/ring03_bundle.py
"""
from pathlib import Path
import zipfile

from lens03_bundle import add

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/RING-01/03"

README = """RING-01 / iteration 03 - high-precision orbit tables and higher-order integration
==================================================================================

Start with RING-01-03.md (the report): section 1 is the summary, section 21 the remaining limitations and section 22
the recommendations. New and non-default: lens_disk line-emission-xgt-exact (graded sub-samples with float64
orbit-table geometry, 32 x 2 per S1 sample), -xgt-q-exact (32 x 8), -xgt-qq-exact (64 x 16, recommended final
quality), -xgt-fine-exact (64 x 4), and the rejected hybrids -xgt4-exact (H1) and -xgt34-exact (H2).
The RING-01/02 modes (xg, xg-fine, final-exact, economical) are unchanged and bit-identical with the table off.

Folders
  sheets/   native 8K critical-curve crops (disk light, shutter 0) per state: reference, xg, xgt, xgt-qq and signed
            display-code errors (+-10 codes); yellow ticks mark the graded band (within 4 px of the curve)
  frames/   native 8K crops (normal view) and 1920 x 960 frames of final-exact, xg, xgt, xgt-q, xgt-qq
  checks/   regression, replay/resume, seam, poles, finite values; the test-suite log
  data/     every measurement (JSON): table validation, reach check, reuse and build cost, harness candidates and
            comparisons, the 1 r_g diagnosis, cutoff and crossing-5+ studies, 8K scores and per-crossing 8K,
            temporal strips and the attribution check, benchmarks; 8K crops and references (npz) are in renders/
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28.
frames/superseded-unit-clash in renders/ keeps the table-mode outputs made before the texture-unit fix (not bundled).
Nothing here has been checked in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/RING-01-03.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for path in sorted((BASE / "sheets").glob("*.png")):
            add(z, path, f"sheets/{path.name}")
        for path in sorted((BASE / "frames").glob("*-crop.png")):
            add(z, path, f"frames/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-1920.jpg")):
            add(z, path, f"frames/{path.name}")
        for path in sorted((BASE / "checks").glob("*")):
            if path.suffix in (".json", ".txt", ".log"):
                add(z, path, f"checks/{path.name}")
        for sub in ("tables", "reach", "compare", "cutoff", "frames", "orders8k", "motion", "bench"):
            for path in sorted((BASE / sub).glob("*.json")):
                add(z, path, f"data/{sub}/{path.name}")
        add(z, ROOT / "cosmic_engine/data/ring_graded.json", "data/ring_graded.json")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
