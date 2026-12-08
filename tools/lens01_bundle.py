"""LENS-01/01 independent-review bundle: renders/refinements/LENS-01/01/independent-review.zip.

Run from the project venv after the other lens01 tools: python tools/lens01_bundle.py
"""
import io
from pathlib import Path
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/LENS-01/01"

README = """LENS-01 / iteration 01 - Schwarzschild geodesic accuracy, observer optics and lensing audit
=========================================================================================

Start with LENS-01-01.md (the report). Section 0 has the summary and recommendation.
No production code changed: cosmic_engine/ and its shaders are identical to the accepted
DISK-01/10 checkpoint 9d819d2, and D09-S1-R3 renders exactly as accepted.

Brief deliverable -> report section -> files in this bundle
  1  Implementation audit ............... s.1
  2  Scientific references .............. s.2
  3  Derivations and conventions ........ s.3
  4  Independent reference solver ....... s.4; data/precision.csv
  5  Numerical validation ............... s.5; data/ray-summary.json, data/rays.csv.
                                          Escape error is unwrapped (winding errors count in full);
                                          sky_separation_deg is the wrapped angle.
  6  Near-critical convergence .......... s.6; data/band.json, data/centered-ray-summary.json,
                                          maps/budget-microscope.png
  7  Static observer .................... s.7; data/shadow.csv; maps/sphere-static-*.png
  8  Freely falling observer ............ s.8; data/shadow.csv, data/observer.json; maps/sphere-fall-*.png
  9  Interior visualization ............. s.9; maps/sphere-fall-{2,1,0.75}.png; motion/production-horizon.mp4
 10  Disk intersections ................. s.10; data/disk-hits.csv, data/ring-positions.csv, data/material.json
 11  Ray-classification maps ............ s.11; overview-sphere.jpg; maps/
 12  Optical-effect isolation ........... s.12; optics/*.jpg (sheets), optics/*-native.png, data/optics.json;
                                          maps/*-optics.png (procedural and uniform sky)
 13  Diagnostic and cinematic renders ... s.13; production-controls.jpg; production/; maps/
 14  Motion samples ..................... s.14; motion/
 15  Performance ........................ s.15; data/maps.json, production/*.json
 16  Scientific limitations ............. s.17
 17  Recommended next experiments ....... s.18 (with proposed accuracy requirements)
     Sampling against geodesic error .... s.16; maps/8k-native-patch.png, data/8k-patch.json
     Regression ......................... s.19; checks/

Reading the maps
  Full-sky maps: rows are the polar angle from the observer's outward radial direction (0 at top,
  i.e. looking away from the hole; the shadow sits at the bottom), columns azimuth.
  Perspective maps look straight at the hole with a 90 degree field.
  Fate colours: budget exhausted magenta; escape light blue; capture (past horizon) near-black;
  excluded (Killing energy <= 0, second exterior) mauve; opaque disk amber; invalid red.
  Disk hits: order 1 amber, order >= 2 green. Order = k-th crossing of the disk plane along the
  past-directed ray (not the Gralla-Holz-Wald orbit count).
  Escape-error maps: black 0, full red at 0.046875 deg (one 8K equirectangular pixel), magenta for
  a fate mismatch. Difference images state their gain in the label (x4, x8, x16, x32).

Units: r_g = GM/c^2. Angles in degrees unless a column ends in _rad. Display codes are 8-bit.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28.
Nothing here has been checked in a headset.
"""


def add(z, path, name, convert=False):
    if not path.exists():
        print("missing", path)
        return
    if convert:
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
        for doc in ("docs/LENS-01-01.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for sheet in ("overview-sphere.jpg", "production-controls.jpg"):
            add(z, BASE / sheet, sheet)
        for path in sorted((BASE / "maps").glob("*.png")):
            add(z, path, f"maps/{path.name}")
        for path in sorted((BASE / "optics").glob("*.png")):
            native = path.stem.endswith("-native")
            add(z, path, f"optics/{path.name if native else path.stem + '.jpg'}", convert=not native)
        for path in sorted((BASE / "production").glob("*-native.png")):
            add(z, path, f"production/{path.name}")
        for path in sorted((BASE / "production").glob("*.json")):
            add(z, path, f"production/{path.name}")
        for path in sorted((BASE / "motion").glob("*")):
            add(z, path, f"motion/{path.name}")
        for path in sorted((BASE / "checks").glob("*.*")):
            add(z, path, f"checks/{path.name}")
        data = ["ray-summary.json", "rays.csv", "shadow.csv", "disk-hits.csv", "ring-positions.csv", "precision.csv",
                "band.json", "material.json", "observer.json", "maps/maps.json", "maps/8k-patch.json", "optics/optics.json"]
        for name in data:
            add(z, BASE / name, f"data/{Path(name).name}")
        add(z, BASE / "centered/ray-summary.json", "data/centered-ray-summary.json")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
