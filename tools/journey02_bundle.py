"""JOURNEY-01/02 independent-review bundle: renders/refinements/JOURNEY-01/02/independent-review.zip.
Contents: the report and records, every numerical JSON and raw log (local paths scrubbed), the JOURNEY-01/01 freeze record, the
bead probes, the comparison montages, the native 8K crops (PNG), the storyboard frames and the motion clips. Left out: float
arrays (.npy) and the scene-linear layers (.npz), which stay in the folder.
Run: python tools/journey02_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from journey01_bundle import jpeg  # noqa: E402
from lens03_bundle import add  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE = ROOT / "renders/refinements/JOURNEY-01/02"
README = """JOURNEY-01 / iteration 02 - extended material refinement, spectral completeness and journey composition
======================================================================================================
Start with JOURNEY-01-02.md (Summary first). Deliverables of the brief (section 26) and where they are:

   1 beading root cause                            report section 2; beads/
   2 corrected material candidate                  sections 2-3; crops/join-candidates.png
   3 native material resolution comparisons        section 3; crops/, material/resolution.json
   4 outer feature-scale experiments               section 4; material/, crops/ (A, B, B-4096, C)
   5 radial flux-bound experiments                 section 5; material/A-X*.json, crops/A-Xthick-*
   6 domain transition validation                  section 6; material/
   7 cooler spectral basis validation              section 7; spectral/
   8 observed-temperature distributions            section 7; tobs/
   9 corrected visible-band photometry             section 8; photometry/
  10 extended disk comparisons                     section 9; present/combined-A*.jpg
  11 optical and occultation checks                section 10; optics/
  12 sky gain                                      section 11; present/
  13 exposure and colour comparisons               section 12; present/
  14 physical clocks                               section 13; pacing/
  15 retarded-time feasibility                     section 14; retarded/
  16 establishing distances                        section 15; pacing/
  17 journey and pacing alternatives               section 15; film/storyboard.jpg, film/story-*.jpg
  18 native 8K performance and memory              section 17; film/perf-*.json
  19 motion comparisons and temporal checks        section 16; film/*.mp4, film/sampling*.json
  20 regression logs                               section 19; regression/
  21 development configuration (not selected)      Summary and section 20
  22 unresolved limitations                        section 20

  freeze/journey01.json   the JOURNEY-01/01 freeze record
Candidates: r18 = the frozen control (I7-DEV); r200-01 = the JOURNEY-01/01 200 r_g disk; A200/A400 = scale r/10 with the fixes;
B = scale follows the disk thickness; C200 = hybrid scale, the working candidate. Clips: "legacy"/"keplerian" = material clock.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("JOURNEY-01-02", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("freeze/journey01.json", scrub((ROOT / "tools/data/journey02_freeze/journey01.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or p.suffix in (".npy", ".npz"):
                continue
            if p.suffix in (".log", ".json"):
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.suffix in (".mp4", ".jpg") or (p.suffix == ".png" and rel.parts[0] in ("beads", "crops")):
                add(z, p, rel.as_posix())
            elif p.suffix == ".png":
                jpeg(z, p, rel.with_suffix(".jpg").as_posix())
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        names = z.namelist()
        leaks = [n for n in names if n.endswith((".json", ".log", ".txt", ".md")) and Path.home().name.encode() in z.read(n)]
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries", "integrity", bad or "OK",
          "path leaks", leaks[:5])


if __name__ == "__main__":
    main()
