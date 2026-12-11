"""CINEMA-01/02 independent-review bundle: renders/refinements/CINEMA-01/02/independent-review.zip.
Contents: report, measurements, sheets, native crops, views, motion previews, a 4K copy of the headset comparison, the freeze,
logs without local paths. Left out: raw frames, test encodes, full-size headset files. Run: python tools/cinema02_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01/02"
README = """CINEMA-01 / iteration 02 - cinematic refinement, spherical validation and display delivery
==========================================================================================
Start with CINEMA-01-02.md (summary table first).

  looks/     combined (step by step), tone, contrast, whiten, balance, green, glare, exposure, warm (ARTISTIC), others (sections 2-6, 9)
  native/    A I6-DEV, B I6-R1, C ARTISTIC warm disk, D R1 with a 2.2 code: 8K crops, 100-degree views, rear, spheres, seam, poles
  sphere/    rotation, panorama, signed light, headroom (7, 8)
  delivery/  calibration chart, player decoding, dither, rear attribution, chroma, moving frames (10-13);  leak/ (14)
  motion/    0.5 s at 60 FPS, I6-DEV above, I6-R1 below (16)
  quest/     a 4K copy of the headset comparison and its order (17); the 8K and 7200 x 3600 files stay in the repository folder
  bench/ (18)  regression/ (19)  freeze/ the 81 CINEMA-01/01 hashes (1)
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("CINEMA-01-02", "CINEMA-01-01", "PHYSICS", "BENCHMARKS", "DECISIONS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        add(z, ROOT / "tools/data/cinema01_freeze/cinema01.json", "freeze/cinema01.json")
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or rel.parts[0] in ("frames",) or p == out:
                continue
            if p.suffix == ".png" and rel.parts[0] == "motion" or p.suffix == ".mp4" and (rel.parts[0] == "delivery" or rel.parts[0] == "quest" and not p.name.startswith("compact")):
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
