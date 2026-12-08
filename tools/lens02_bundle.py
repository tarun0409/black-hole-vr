"""LENS-01/02 independent-review bundle: renders/refinements/LENS-01/02/independent-review.zip.

Run from the project venv after the other lens02 tools: python tools/lens02_bundle.py
"""
import io
from pathlib import Path
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/LENS-01/02"

README = """LENS-01 / iteration 02 - lens-aware pixel footprints and finite-beam sampling
==============================================================================

Start with LENS-01-02.md (the report); section 0 has the summary and recommendation.
The new mode is experimental and off by default. With it off, the shader, configuration digests and
images are unchanged (regression in checks/). The candidate is
    RenderConfig(lens_footprint="point")   (offline: --set lens_footprint=point)
on top of D09-S1-R3. "finite" is the alternative with stretched (resolved) stars; "linear", "stars"
and "diffuse" are ablations.

Brief deliverable -> report section -> files
  1  Research summary ................... s.1
  2  Footprint derivation ............... s.2
  3  Existing filtering audit ........... s.3
  4  Converged references ............... s.4; data/patches.json (reference_uncertainty)
  5  Footprint validation ............... s.5; data/footprint.json
  6  Differential and Jacobian .......... s.5-6
  7  Extended-source radiance ........... s.7; patches/*.png, data/patches.json, data/uniform.json
  8  Stellar flux ....................... s.8; data/stars.json
  9  Nonlinear / discontinuous .......... s.9; data/uniform.json, patches/*-critical.png, *-caustic.png
 10  Native 8K crops .................... s.10; frames/*-crops.jpg, frames/*-1920.jpg, data/frames.json
 11  Reference-based flicker ............ s.11; flicker/*.jpg, data/flicker.json, data/outliers.json
 12  Motion samples ..................... s.12; motion/*.mp4 (left production, right lens point stars;
                                          each half: the full view above a native 960 x 540 crop)
 13  Performance ........................ s.13; data/frames.json (timing), BENCHMARKS.md
 14  Scientific limitations ............. s.14
 15  Recommendation ..................... s.15 and s.0; disk footprint measurement in data/footprint.json

Reading the images
  Patch sheets: observer-aligned 32 x 32 patches at the 8K interval (rows = angle from the outward
  radial direction, the critical curve along rows). Columns: converged reference, production S1,
  F0 16 x 16, lens S1; the lower row is |error| / patch mean, white = 50%.
  8K crops: native 512 x 256 windows of 7680 x 3840 equirectangular frames; columns production S1,
  lens point S1, lens finite S1, production 8 x 8, lens point 8 x 8 (the 8 x 8 controls of the lens
  modes show a white band in the frame's outermost 7 rows/columns: a capture artefact, see s.10).
  Flicker maps: mean frame-to-frame change of the error against each model's own 6 x 6 control, x8.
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
        for doc in ("docs/LENS-01-02.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for path in sorted((BASE / "patches").glob("*.png")):
            add(z, path, f"patches/{path.name}")
        for path in sorted((BASE / "frames").glob("*-crops.png")):
            add(z, path, f"frames/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "frames").glob("*-1920.jpg")):
            add(z, path, f"frames/{path.name}")
        for path in sorted((BASE / "flicker").glob("*.png")):
            add(z, path, f"flicker/{path.stem}.jpg", jpeg=True)
        for path in sorted((BASE / "motion").glob("*.mp4")):
            add(z, path, f"motion/{path.name}")
        for path in sorted((BASE / "checks").glob("*.json")):
            add(z, path, f"checks/{path.name}")
        add(z, BASE / "cost-1080.log", "data/cost-1080.log")
        for name in ("patches/patches.json", "footprint.json", "uniform.json", "stars/stars.json",
                     "frames/frames.json", "frames/pole-seam-margin8.json", "flicker/flicker.json", "flicker/outliers.json",
                     "source-controls.json", "cost-equirectangular-7680x3840.json", "cost-960x540.json"):
            add(z, BASE / name, f"data/{Path(name).name}")
        add(z, ROOT / "cosmic_engine/data/lens_footprint.json", "data/lens_footprint.json")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
