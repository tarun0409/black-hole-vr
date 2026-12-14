"""TEMPORAL-01/03 independent-review bundle: renders/refinements/TEMPORAL-01/03/independent-review.zip.
Contents: the report and records, every numerical JSON and raw log (local paths scrubbed), the GL crash reproducers' results,
the boundary-band visuals, the keyframe crop strips (PNG; the MP4 loops stay in the folder), the production trial's records (plans, provenance, manifests,
frame logs, batch records), the TEMPORAL-01/02 freeze record and the regression logs. Left out: float arrays (.npy, .u16 caches),
FFV1 masters, the 8K encodes and assembled films (they stay in the repository folder), partial files.
Run: python tools/temporal03_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/TEMPORAL-01/03"
README = """TEMPORAL-01 / iteration 03 - temporal consolidation, production validation and native resource safety
=====================================================================================================
Start with TEMPORAL-01-03.md. Deliverables of the brief (section 27) and where they are:

   1 native GL crash investigation and reproducer   report section 1; gl-crash/ (repro*.json/log, glgc.json, pyglet-*.json/log,
                                                    gl-*.log: plain, probed, GC-mode and fixed full runs)
   2 resource and context findings                  section 2; context/ (noshadow.json, shadow.json)
   3 actual regression logs                         section 14; regression/ (CPU, conventional GL, isolated GL, freezes)
   4 boundary-width comparison                      section 3; band/band.json, band/visuals/*.png, band timing
   5 selected boundary configuration                section 3 (k = 2, 32 samples: I7-DEV unchanged)
   6 encoder memory investigation                   section 4; encode/<source>/encode.json, aborted-*.json, queue.log
   7 keyframe-pulse mitigation experiments          section 5; encode/<source>/analyse.json, summary.json, crops/
   8 native 8K production-trial results             section 6; trial/trial.json, trial/<passage>/ records
   9 matched rendering and encoded comparisons      sections 3, 5, 11
  10 recovery and integrity results                 sections 6-7; trial/trial.json (render_distant, manifests, deliver_*,
                                                    corrupt, bounded, seek)
  11 retention and storage safeguards               sections 7, 9
  12 updated performance estimates                  sections 8-9
  13 preferred I7 development preset and digest     section 0 (I7-DEV b07f80e5d2531d55; as I6-REF 9b36b2ea94a628da)
  14 explicit unresolved production risks           section 15
  15 I8 handover and mandatory I10 requirements     section 13

  freeze/temporal02.json   the TEMPORAL-01/02 freeze (2,475 artifact hashes, preset digests, schedule, environment)
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
"""


def scrub(text):
    for v in (str(ROOT).replace("\\", "\\\\"), str(ROOT), ROOT.as_posix(), str(Path.home()).replace("\\", "\\\\"), str(Path.home()),
              Path.home().as_posix(), "/c/Users/" + Path.home().name):
        text = text.replace(v, "<path>")
    return text


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("TEMPORAL-01-03", "TEMPORAL-01-02", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("freeze/temporal02.json", scrub((ROOT / "tools/data/temporal03_freeze/temporal02.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or "cache" in rel.parts or ".partial" in p.name:
                continue
            if p.suffix in (".npy", ".npz", ".mkv", ".u16", ".raw"):
                continue
            if p.suffix == ".mp4":        # 8K encodes, films and the crop loops stay in the folder (the PNG strips hold the same frames)
                continue
            if p.suffix in (".log", ".txt", ".jsonl"):
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif p.suffix == ".json":
                z.writestr(rel.as_posix(), scrub(p.read_text(encoding="utf-8")))
            elif p.suffix in (".png", ".svg", ".mp4"):
                add(z, p, rel.as_posix())
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        names = z.namelist()
        leaks = [n for n in names if n.endswith((".json", ".log", ".txt", ".md", ".jsonl")) and Path.home().name.encode() in z.read(n)]
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries", "integrity", bad or "OK", "path leaks", leaks[:5])


if __name__ == "__main__":
    main()
