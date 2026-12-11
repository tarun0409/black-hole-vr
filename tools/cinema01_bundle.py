"""CINEMA-01/01 independent-review bundle: renders/refinements/CINEMA-01/01/independent-review.zip.
Contents: report, measurements, sheets, native crops, views, motion previews, freeze, logs without local paths. Left out: raw
frames, per-frame PNGs, test encodes and the 8K headset file (its path is in the report). Run: python tools/cinema01_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01/01"
README = """CINEMA-01 / iteration 01 - post-processing, optical glare and spherical presentation
====================================================================================
Start with CINEMA-01-01.md (summary table first).

  bloom/     the defect, corrected impulse responses, sphere, resolution and buffer tests (sections 3-6); scenes: top old, bottom new
  looks/     glare, tone, gamut, palette, exposure, rear hemisphere, larger cooler disk (7-11, 18)
  native/    A legacy, B C0, C C1, D C3: 1024 x 1024 crops of 8K frames; 95-degree views; whole spheres; seam, zenith, nadir
  leak/ crossing.json   the disk-edge residue (13); crossing 5+ (12)
  encode/ quest/        encoding measurements (14); the headset file's order and properties (15; the 62.7 MB video is separate)
  motion/    0.5 s at 60 FPS, legacy above, new below; a drifting star (16);   bench/ (17);   regression/ (19)
  freeze/    the legacy display's constants and all display hashes (1)
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("CINEMA-01-01", "LIGHT-01-03", "PHYSICS", "BENCHMARKS", "DECISIONS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        add(z, ROOT / "tools/data/cinema01_freeze/display.json", "freeze/display.json")
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or rel.parts[0] in ("frames",) or p == out:
                continue
            if p.suffix == ".png" and rel.parts[0] == "motion" or p.suffix == ".mp4" and rel.parts[0] in ("encode", "quest"):
                continue
            if p.suffix == ".log":                       # without local paths
                text = p.read_text(encoding="utf-8", errors="replace")
                for v in (str(ROOT), ROOT.as_posix(), str(Path.home()), Path.home().as_posix()):
                    text = text.replace(v, "<path>")
                z.writestr(rel.as_posix(), text)
            elif p.suffix in (".json", ".mp4"):
                add(z, p, rel.as_posix())
            elif p.suffix == ".png":
                add(z, p, (rel if p.name.endswith("-native.png") else rel.with_suffix(".jpg")).as_posix(), jpeg=not p.name.endswith("-native.png"))
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
