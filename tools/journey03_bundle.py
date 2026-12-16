"""JOURNEY-01/03 independent-review bundle: renders/refinements/JOURNEY-01/03/independent-review.zip.
Contents: the report and records, every numerical JSON and raw log (local paths scrubbed), the JOURNEY-01/02 freeze record, the comparison
montages, storyboards, native 8K crops (PNG), previews and motion clips. Left out, and kept in the folder: float arrays, scene-linear
layers, the 1,350 grid frames and the source snapshot ZIP. Run: python tools/journey03_bundle.py"""
from pathlib import Path
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from journey01_bundle import jpeg  # noqa: E402
from lens03_bundle import add  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE = ROOT / "renders/refinements/JOURNEY-01/03"
README = """JOURNEY-01 / iteration 03 - immersive journey composition, full-sphere presentation and interior experience
=========================================================================================================
Start with JOURNEY-01-03.md (Summary first). Deliverables of the brief (section 33) and where they are:

   1 final extended-opacity comparison             report section 2; outer/
   2 material consolidation                        section 3 and 4; join/, beads/, thermal/
   3 full-sphere sky gain and exposure             section 5; present/
   4 rear and peripheral visibility                section 5; present/compare.json
   5 updated presentation candidates               section 5; present/sphere-*.jpg (A to E)
   6 establishing distances                        section 7; start/
   7 pacing frameworks                             section 8; pacing/
   8 chronological storyboards                     section 8; film/storyboard-*.jpg
   9 strong-field feature survey                   section 9; survey/
  10 full-sphere interior survey                   section 10; survey/, present/sphere-interior-*.jpg
  11 alternative endings                           section 11; endings/
  12 continuous-motion previews                    section 12; film/preview-*-x8.mp4, film/clip-*.mp4
  13 native-resolution diagnostics                 film/native/, beads/
  14 temporal revalidation                         section 13; film/sampling-*.json, film/boundary.json
  15 production cost                               section 15; cost/, film/master-size.json
  16 resource measurements                         section 14; film/perf-*.json
  17 source-snapshot rerender                      section 16; rerender/, rerender.log
  18 regression logs                               section 18; regression/
  19 preferred I8 development configuration        Summary (not selected)
  20 outstanding limitations                       section 19
  21 I8 closure recommendation                     section 20

  freeze/journey02.json   the JOURNEY-01/02 freeze record
Disks: C200 = working (200 r_g); C400, O563, S563 = larger opaque disks; C200-D3 / -D23 = finer outer textures.
Schedules: A = the previous 7.5 minutes; B = the revised 7.5 minutes (working choice); C = 6 minutes; D = 9 minutes.
Presentation candidates are also lettered A to E; they are independent of the schedules.
Previews are 8x faster point samples at 2048 x 1024: fine shimmer in them is not in the production frames.
They are recompressed here (CRF 25) to keep the bundle small. Clips are real time.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("JOURNEY-01-03", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("freeze/journey02.json", scrub((ROOT / "tools/data/journey03_freeze/journey02.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or p.suffix in (".npy", ".npz", ".zip") or "grid" in rel.parts:
                continue
            if rel.parts[0] == "rerender" and p.suffix not in (".json", ".log"):
                continue
            if p.suffix in (".log", ".json"):
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.name.startswith("preview-"):             # a smaller copy: long, noisy point samples
                with tempfile.TemporaryDirectory() as tmp:
                    q = Path(tmp) / p.name
                    subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-c:v", "libx264", "-crf", "25", "-preset", "slow", "-pix_fmt", "yuv420p", str(q)], check=True)
                    add(z, q, rel.as_posix())
            elif p.suffix in (".mp4", ".jpg") or (p.suffix == ".png" and rel.parts[0] == "beads") or "native" in rel.parts:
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
