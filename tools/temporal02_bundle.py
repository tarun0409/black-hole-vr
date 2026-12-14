"""TEMPORAL-01/02 independent-review bundle: renders/refinements/TEMPORAL-01/02/independent-review.zip.
Contents: the report and records, every numerical JSON, the visual comparisons (PNG), the recovery test's small delivery films,
the chroma test clips, the freeze record, raw logs without local paths. Left out: float arrays (.npy/.npz), FFV1 masters,
the 8K encodes (they stay in the repository folder), partial files.
Run: python tools/temporal02_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/TEMPORAL-01/02"
README = """TEMPORAL-01 / iteration 02 - targeted temporal integration, efficient scheduling and recoverable production
============================================================================================================
Start with TEMPORAL-01-02.md (summary table first; deliverables 1-21 are mapped to report sections there).

  freeze/          the TEMPORAL-01/01 freeze record (schedule, windows, maps, masters, encoder candidates)
  shadow/          localized shadow-boundary reference, attribution and candidates (shadow.json, per state)
  geoflag.json     the geometric critical-curve flag: band width, recall, refinement factor
  windows/         the 16 validation windows (window.json); windows-summary.json aggregates them
  hybrid-flagged.json  offline hybrid candidates (flagged fractions)
  refine-check/    the GPU refinement against 4 and 32 samples at 2048 (JSON)
  fullsphere/      complete 8K panoramas through the I6-REF display: fullsphere.json, per-config timing and memory;
                   range-flag-attempt/ (the watchdog reset), before-setup-fix/ (the hybrid first-frame defect)
  hybrid-diag/     the hybrid first-frame diagnosis (scene against display, old and fixed code)
  visuals/         native crops and amplified residuals from the 8K panoramas (PNG)
  metrics/         rendering and delivery residuals on the same frames, regions and statistics
  encode/          standard 10-bit x265 on 180-frame native 8K motion: encode.json, analyse.json, summary.json
  chroma/          chroma siting test (current and proposed)
  context/         OpenGL context with and without the pyglet shadow window
  production/      recovery tests A-H of the production workflow (production.json, logs, small delivery films)
  regression/      raw regression logs (CPU, GL, isolated reruns, baseline commit runs, freeze verifications)
  logs/            raw logs of every run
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
        for d in ("TEMPORAL-01-02", "TEMPORAL-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        z.writestr("freeze/temporal01.json", scrub((ROOT / "tools/data/temporal02_freeze/temporal01.json").read_text(encoding="utf-8")))
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or p.suffix in (".npy", ".npz", ".mkv", ".partial") or ".partial" in p.name:
                continue
            if p.suffix == ".mp4" and rel.parts[0] not in ("production", "chroma"):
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
