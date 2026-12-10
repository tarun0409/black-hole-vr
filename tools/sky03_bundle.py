"""SKY-01/03 independent-review bundle: renders/refinements/SKY-01/03/independent-review.zip (compact).

Contents: the report and records, every JSON measurement, sheets and crops (large PNGs as JPEG q90; 8K stills as their
JPEG q95 copies), the headset tour (all six segments in one HEVC master), regression logs, the frozen-configuration
records, and the preserved SKY-01/02 bloom and spectral-mixture data (I6 / I5 handovers). Raw arrays (.npy, .npz),
frame folders and per-segment MP4s (contained in the tour) are left out.
Run from the project venv after the other sky03 tools: python tools/sky03_bundle.py
"""
from pathlib import Path
import zipfile

from lens03_bundle import add

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SKY-01/03"
OLD = ROOT / "renders/refinements/SKY-01/02"
SKIP_PARTS = ("-frames",)
KEEP_PNG = ("crop", "diff", "zoom", "native")

README = """SKY-01 / iteration 03 - final background validation and significant stellar image integration
==============================================================================================

Start with SKY-01-03.md (the report): section 1 is the summary, section 16 the recommended final I4 configurations,
section 17 the remaining limitations. Accepted configurations are frozen (freeze/*.json; tools/sky02_control.py verify
sky01 | sky02 | sky02g reproduces each bit-exactly). sky02p is a non-default experiment (P1), not adopted.

Folders
  cutoff/       candidate-cutoff sensitivity (analytic, sub-pixel, Monte Carlo)          (brief 4)
  orientation/  the original whole-frame orientation regression, every sky                (5)
  capacity/     explicit-set capacity: JSON per seed / view set, difference maps and crops (6)
  meanmap/      faint mean-map residuals: mip bias, seams, density, two seeds             (7)
  p1/           significance criterion: accuracy, consistency, temporal                   (8)
  forward/      forward-mapping feasibility: validation and workload                      (9)
  bench/        performance of every candidate                                            (10)
  hdr/          HDR headroom before the half-float scene target                           (11)
  headset/      tour.mp4 (7680x3840, 60 FPS, HEVC CRF 16, spherical tags; six segments) and the 8K stills (JPEG)  (12, 14)
  i5/           the film's frequency-shift range for the sky                              (16)
  sky02/        preserved SKY-01/02 data: bloom (I6 correction) and spectral mixtures (I5)  (15, 16)
  regression/   CPU and GL logs, freeze verification
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28. No astronomical dataset or
third-party image is used or included. Nothing here has been checked in a headset; no headset feedback was supplied.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/SKY-01-03.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md", "docs/DECISIONS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for name in ("sky02", "sky02g"):
            add(z, ROOT / f"tools/data/sky02_freeze/{name}.json", f"freeze/{name}.json")
        add(z, ROOT / "tools/data/sky01_control/control.json", "freeze/sky01-control.json")
        add(z, OLD / "bloom/bloom.json", "sky02/bloom.json")
        add(z, OLD / "spectral/spectral.json", "sky02/spectral.json")
        for path in sorted(BASE.rglob("*")):
            rel = path.relative_to(BASE)
            if path.is_dir() or any(s in part for part in rel.parts for s in SKIP_PARTS) or path.name == out.name:
                continue
            if rel.parts[0] == "logs":
                continue
            name = str(rel).replace("\\", "/")
            if path.suffix in (".json", ".log", ".jpg") and not path.name.endswith(".npy.json"):
                add(z, path, name)
            elif path.suffix == ".mp4" and path.name == "tour.mp4":
                add(z, path, name)
            elif path.suffix == ".png":
                if path.with_suffix(".jpg").exists():
                    continue                                     # 8K stills: the JPEG copy is included
                keep = any(k in path.name for k in KEEP_PNG) or path.stat().st_size < 400_000
                add(z, path, str(rel.with_suffix(".png" if keep else ".jpg")).replace("\\", "/"), jpeg=not keep)
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
