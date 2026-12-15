"""JOURNEY-01/01 independent-review bundle: renders/refinements/JOURNEY-01/01/independent-review.zip.
Contents: the report and records, every numerical JSON and raw log (local paths scrubbed), the I7 freeze record, the montages,
the native 8K crops and zooms (PNG), the side-by-side motion clips, and the candidate views as JPEG (panoramas at 2048 x 1024;
perspective, image-order and inclination views at their own size). Left out: float arrays (.npy), the full-resolution 4096 PNG
panoramas and the single-clock motion clips (they stay in the folder).
Run: python tools/journey01_bundle.py"""
from pathlib import Path
import io
import sys
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE = ROOT / "renders/refinements/JOURNEY-01/01"
README = """JOURNEY-01 / iteration 01 - extended physical accretion disk, astronomical scale and journey foundations
======================================================================================================
Start with JOURNEY-01-01.md (Summary first). Deliverables of the brief (section 28) and where they are:

   1 existing physical scenario audit              report section 1
   2 literature and physical-model references      section 2
   3 outer-disk radius investigation               section 3; disk/disk.json
   4 radial luminosity and temperature profiles    section 3; disk/disk.json, disk/edge.json
   5 spectral-domain validation                    section 4; spectral/spectral.json
   6 re-derived geodesic reach and occultation     section 5; reach/reach.json, reach.log
   7 independent optical comparisons               section 5; reach/gpu.json (production shader against float64)
   8 outer material architecture experiments       section 6; disk/material.json
   9 inner-material preservation tests             section 7; inner/inner.json, inner/by_radius.json
  10 outer-edge diagnostics                        section 19; disk/edge.json, views (r200 against r200-sharp)
  11 physical scale table                          section 8; clocks/clocks.json
  12 observer trajectory and clock audit           section 9; clocks/clocks.json
  13 material pattern-speed findings               section 10; clocks/clocks.json
  14 retarded emission-time significance           section 11; clocks/clocks.json
  15 matched native visual comparisons             section 12; views/ (montage-*.jpg, pano/, persp/, orders/, incl/, crops/)
  16 selected motion comparisons                   section 15; motion/*-current-vs-keplerian.mp4 (left current, right Keplerian)
  17 preliminary presentation findings             section 13
  18 initial-distance and composition exploration  section 14; views/angular.json, views/pano (1000, 600, 300 r_g states)
  19 native RTX 3050 performance and memory        section 17; views/*/<candidate>.json, views/crops/*.json
  20 raw regression logs                           section 20; regression/
  21 preferred physical disk candidate             section 21 (proposed, not selected)
  22 remaining limitations and next iteration      sections 21-22

  freeze/i7.json   the I7 freeze record (presets, trajectory, schedule, matched render hashes)
Candidates: r18 = the frozen control (I7-DEV); r60 / r200 / r400 = disk_extent 60 / 200 / 400 r_g; r200-sharp = sharp edge.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
"""


def jpeg(z, path, name, width=None):
    im = Image.open(path).convert("RGB")
    if width and im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=90)
    z.writestr(name, buf.getvalue(), compress_type=zipfile.ZIP_STORED)


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("JOURNEY-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("freeze/i7.json", scrub((ROOT / "tools/data/journey01_freeze/i7.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or p.suffix in (".npy", ".npz"):
                continue
            if p.suffix in (".log", ".txt", ".jsonl", ".sh"):
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.suffix == ".json":
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8")))
            elif p.suffix == ".mp4":
                if "-vs-" in p.name:
                    add(z, p, rel.as_posix())
            elif p.suffix == ".png":
                top = rel.parts[1] if len(rel.parts) > 2 else ""
                if top == "crops":
                    add(z, p, rel.as_posix())
                elif top == "pano":
                    jpeg(z, p, rel.with_suffix(".jpg").as_posix(), 2048)
                else:
                    jpeg(z, p, rel.with_suffix(".jpg").as_posix())
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        names = z.namelist()
        leaks = [n for n in names if n.endswith((".json", ".log", ".txt", ".md", ".jsonl")) and Path.home().name.encode() in z.read(n)]
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries", "integrity", bad or "OK",
          "path leaks", leaks[:5])


if __name__ == "__main__":
    main()
