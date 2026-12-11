"""LIGHT-01/03 independent-review bundle: renders/refinements/LIGHT-01/03/independent-review.zip.
Contents: report, handovers, every JSON measurement, sheets, native crops, motion previews, freeze records, logs without local
paths. Left out: raw arrays, per-frame PNGs. Run: python tools/light03_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/LIGHT-01/03"
NATIVE = [f"{n}__{v}.png" for n in ("D0-legacy", "D5-29k", "I5-B", "I5-C") for v in ("cut-14rg_y0_p0__crop", "close-disk_y0_p-38__crop", "photon-sphere_y48_p4__crop", "end_y0_p0__overview")]
README = """LIGHT-01 / iteration 03 - spectral consolidation and the final I5 reference
==========================================================================
Start with LIGHT-01-03.md (summary table first; I6, I8, I7 and I10 handovers in its sections 14-16).

  d5/          D5's temperatures, energy, patches, flux conservation over radius, time and seeds (sections 2, 3)
  filter/      thermal mixtures against direct integration; light and colour in the renderer (4, 5)
  stars/       stellar parameter audit (6);   warm/  warm-sky attribution, variant sheets (7)
  sheet-*.jpg  matched comparisons (8);   native/  1024 x 1024 crops at the 8K pitch, film-end overviews
  spectral.json, hdr/   targeted table checks, 8K stress (9)
  motion/      0.5 s clips at 60 FPS, left LIGHT-01/02's D5, right I5-B (10);   bench/ (11);   regression/ (12)
  freeze/      configurations, digests, frame and asset hashes: LIGHT-01/02 and the final I5 (1, 13)
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("LIGHT-01-03", "LIGHT-01-02", "PHYSICS", "BENCHMARKS", "DECISIONS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        for n in ("light02", "i5"):
            add(z, ROOT / f"tools/data/light02_freeze/{n}.json", f"freeze/{n}.json")
        for n in NATIVE:
            add(z, BASE / "views" / n, f"native/{n}")
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or rel.parts[0] in ("views",) or p == out:
                continue
            if p.suffix == ".png" and (rel.parts[0] == "motion" or rel.parts[0] == "warm" and not p.name.startswith("variants-")):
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
