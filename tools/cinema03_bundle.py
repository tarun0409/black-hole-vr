"""CINEMA-01/03 independent-review bundle: renders/refinements/CINEMA-01/03/independent-review.zip.
Contents: report, playback guide, measurements, final views, a 4K copy of the calibration video, the freeze, logs without local
paths. Left out: the 8K test videos and study encodes. Run: python tools/cinema03_bundle.py"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01/03"
README = """CINEMA-01 / iteration 03 - final cinematic consolidation and playback validation
==============================================================================
Start with CINEMA-01-03.md (summary table first). Headset and YouTube instructions: PLAYBACK-TEST.md.

  freeze/          68 hashes of CINEMA-01/02, all parameters, source hashes (section 1)
  tone.json        curve verification (2)            paths.json     delivery transforms, BT.1886, near-black (3)
  playback/        4K copy and previews of the calibration video, order, predicted matches, decoded checks (4)
  temporal.json    8 and 10 bits over time (5)       invalid.json   light removed before the glare (6)
  headroom.json    glare storage before conversion (7)   gaussian.json  planar against spherical Gaussian (8)
  visuals/         I6-REF: views, rear, native 8K crops, spheres; artistic warm disk; codes simulated on three displays (11)
  bench/ (12)      regression/ (13)
The full-size test videos stay in the repository folder renders/refinements/CINEMA-01/03/playback/.
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked). Nothing was viewed in a headset or uploaded.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for d in ("CINEMA-01-03", "PLAYBACK-TEST", "CINEMA-01-02", "PHYSICS", "BENCHMARKS", "DECISIONS"):
            add(z, ROOT / f"docs/{d}.md", f"{d}.md")
        add(z, ROOT / "tools/data/cinema02_freeze/cinema02.json", "freeze/cinema02.json")
        for p in sorted(BASE.rglob("*")):
            rel = p.relative_to(BASE)
            if p.is_dir() or rel.parts[0] in ("temporal",) or p == out:
                continue
            if p.suffix == ".mp4" and "compact" not in p.name:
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
