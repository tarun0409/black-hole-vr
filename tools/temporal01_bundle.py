"""TEMPORAL-01/01 independent-review bundle: renders/refinements/TEMPORAL-01/01/independent-review.zip.
Contents: the report, records, numerical JSON, residual maps and charts, matched clips, the freeze, raw logs without local
paths. Left out: the float32 crop arrays, the 8K masters and full-size encodes (they stay in the repository folder).
Run: python tools/temporal01_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/TEMPORAL-01/01"
README = """TEMPORAL-01 / iteration 01 - temporal convergence, numerical stability and motion-delivery foundations
=====================================================================================================
Start with TEMPORAL-01-01.md (summary table first).

  freeze/        the frozen I6 temporal baseline (section 2 of the report)
  validate/      the crop sampler against the production renderer
  windows/       per-window convergence and error data (window.json); summary.json aggregates them
  figures/       residual and temporal-residual maps, display comparisons, convergence and survey charts
  survey/        the full-journey survey and the 8K cost survey
  spatial/       spatial convergence by component        shutter/   90, 180, 360 degree shutters
  stars/         single-star continuity and explicit-star capacity
  observer/      trajectory continuity and motion indicators
  encode/        native 8K encoding: per-candidate size, time, memory, residuals; workflow A
  resume/        interruption, resume, segment joining
  clips/         matched motion clips (labelled)
  regression/    raw regression logs; gl-teardown study
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("TEMPORAL-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS", "CINEMA-01-03"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        add(z, ROOT / "tools/data/temporal01_freeze/i6_temporal.json", "freeze/i6_temporal.json")
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or p == out or p.suffix in (".npy", ".mkv", ".partial"):
                continue
            if rel.parts[0] == "encode" and p.suffix == ".mp4":
                continue
            if rel.parts[0] == "resume" and p.suffix in (".png", ".mp4") and p.name not in ("joined.mp4",):
                continue
            if p.suffix in (".log", ".txt"):
                text = p.read_text(encoding="utf-8", errors="replace")
                for v in (str(ROOT), ROOT.as_posix(), str(Path.home()), Path.home().as_posix()):
                    text = text.replace(v, "<path>")
                z.writestr(rel.as_posix(), text)
            elif p.suffix == ".json":
                text = p.read_text(encoding="utf-8")
                for v in (str(ROOT).replace("\\", "\\\\"), ROOT.as_posix(), str(Path.home()).replace("\\", "\\\\"), Path.home().as_posix()):
                    text = text.replace(v, "<path>")
                z.writestr(rel.as_posix(), text)
            elif p.suffix in (".svg", ".mp4"):
                add(z, p, rel.as_posix())
            elif p.suffix == ".png":
                add(z, p, rel.as_posix())
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        names = z.namelist()
        leaks = [n for n in names if b"Users" in z.read(n) and (n.endswith(".json") or n.endswith(".log") or n.endswith(".txt") or n.endswith(".md"))]
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries", "integrity", bad or "OK", "path leaks", leaks[:5])


if __name__ == "__main__":
    main()
