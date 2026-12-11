"""LIGHT-01/02 independent-review bundle: renders/refinements/LIGHT-01/02/independent-review.zip.
Contents: report (and 01's, with errata), records, every JSON measurement, sheets, native crops of the principal views, motion
previews, logs. Left out: raw arrays, per-frame PNGs, the downloaded model grids. Run: python tools/light02_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/LIGHT-01/02"
NATIVE = [f"{n}__{v}.png" for n in ("D0-legacy", "D1-29k", "D2-29k", "D5-29k", "D5-16k", "D5-70k") for v in ("cut-14rg_y0_p0__crop", "close-disk_y0_p-38__crop", "photon-sphere_y48_p4__crop")]
README = """LIGHT-01 / iteration 02 - physical source spectra, accretion scenario and thermal material
=========================================================================================
Start with LIGHT-01-02.md (summary table first). LIGHT-01-01.md carries an errata table added by this iteration.

  scenario/      scenarios re-derived from constants; scale and time (report sections 1, 2)
  outer/         outer disk extent (3)
  atmospheres/   model against measured spectra, population effect, photometry (4, 5);  population/ sky, infrared extinction, galaxy
  angular/ maps/ diffuse convergence, filtering, built maps against direct sums (6);    tables/ lookup accuracy (7)
  analysis/      material, sky and inclination sheets with measurements (9, 12, 14)
  display/       white balance, gamut, artistic grade, physical disk-to-sky exposures (10, 11)
  footprint/     frequency across pixels with the D09 field; per-part g; light conservation of the material filter (13)
  hdr/           8K stress, negative components, crossing 5+ (13, 15)
  native/        1024 x 1024 crops at the 8K pixel pitch
  motion/        0.5 s clips at 60 FPS, left LIGHT-01/01 (D2), right the refined candidate; per-pixel metrics (16)
  bench/ regression/  (17, 18);  freeze/ the frozen LIGHT-01/01 record
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("LIGHT-01-02", "LIGHT-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        add(z, ROOT / "tools/data/light01_freeze/freeze.json", "freeze/light01.json")
        add(z, ROOT / "tools/data/atmospheres/README.md", "atmospheres/SOURCES.md")
        for n in NATIVE:
            add(z, BASE / "views" / n, f"native/{n}")
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or rel.parts[0] in ("data", "logs", "views", "superseded-field-filter") or p == out:
                continue
            if p.suffix == ".png" and (rel.parts[0] == "motion" or rel.parts[0] == "display" and not p.name.startswith(("sheet-", "calibration-"))):
                continue
            if p.suffix == ".log":                       # without local paths
                text = p.read_text(encoding="utf-8", errors="replace")
                for v in (str(ROOT), ROOT.as_posix(), str(Path.home()), Path.home().as_posix()):
                    text = text.replace(v, "<path>")
                z.writestr(rel.as_posix(), text)
            elif p.suffix in (".json", ".mp4"):
                add(z, p, rel.as_posix())
            elif p.suffix == ".png":
                add(z, p, rel.with_suffix(".jpg").as_posix(), jpeg=True)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
