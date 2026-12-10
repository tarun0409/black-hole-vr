"""SKY-01/02 independent-review bundle: renders/refinements/SKY-01/02/independent-review.zip.

Contents: the report and records, every JSON measurement, the sheets and normal-presentation views (large PNGs as JPEG
q90; native-resolution crops kept as PNG), the encoded 360-degree samples and the regression logs. Raw arrays (.npy),
the 8K PNG frames and the superseded runs (*-overflow, bench/before-dedup JSON is kept) are left out.
Run from the project venv after the other sky02 tools: python tools/sky02_bundle.py
"""
from pathlib import Path
import zipfile

from lens03_bundle import add

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SKY-01/02"
SKIP_DIRS = {"frames", "occult-overflow", "temporal-overflow", "logs"}
KEEP_PNG = ("crop", "centre", "zoom", "native", "sheet", "strips")

README = """SKY-01 / iteration 02 - astronomical visual identity, extended landmarks and stellar integration
=================================================================================================

Start with SKY-01-02.md (the report): section 1 is the summary, section 16 the limitations. New and non-default:
--sky-model sky02 (accounting v2, structured galaxy at its adopted placement, bright-star hybrid, parent PSF) and sky02g
(the same with the developmental sky-to-disk ratio x2.83). The default sky (S0) and the SKY-01/01 control (sky01) are
unchanged; tools/sky02_control.py reproduces the control bit-exactly.

Folders (one per study; each has its JSON next to its images)
  control/  the frozen SKY-01/01 control          isolated/  one-star flux tests (13)
  seam/     orientation invariance (14)             bright/    bright stars near the critical curve (15, 16)
  accounting/ resolved/unresolved accounting (10, 11)   validate/  independent population validation (12)
  galaxy/   galaxy morphology, inclination, extent, distance (7, 8)
  galaxy_path-*/ the galaxy along the trajectory: gal_side1 = SKY-01/01 placement (south 18 deg), gal_side-1 = north
            18 deg, gal_side-1-gal_offset_deg35 = adopted (north 35 deg) (9)
  present/  exposure / gain / PSF matrix on 60-degree VR-like views (5, 6)
  deliver/  100-degree headset-like views of S0, sky01, sky02, sky02g and native galaxy crops (21)
  occult/   bright-source occultation against 8x references (17)      temporal/  temporal tests (19)
  encode/   encoded 360-degree samples (hevc-master is directly playable on Quest 3) and pre/post metrics (6, 19)
  spectral/ spectral readiness (18)          bloom/  the bloom sampling finding           bench/  performance (20)
  regression/ CPU and GL test logs
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28. No astronomical dataset or
third-party image is used or included. Nothing here has been checked in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/SKY-01-02.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md", "tools/data/sky01_control/control.json"):
            add(z, ROOT / doc, Path(doc).name)
        for path in sorted(BASE.rglob("*")):
            rel = path.relative_to(BASE)
            if path.is_dir() or any(part in SKIP_DIRS for part in rel.parts) or path.name == out.name:
                continue
            if path.suffix in (".json", ".jpg", ".mp4", ".log"):
                if path.name.endswith(".npy.json"):
                    continue
                add(z, path, str(rel).replace("\\", "/"))
            elif path.suffix == ".png":
                keep = any(k in path.name for k in KEEP_PNG) or path.stat().st_size < 400_000
                add(z, path, str(rel.with_suffix(".png" if keep else ".jpg")).replace("\\", "/"), jpeg=not keep)
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
