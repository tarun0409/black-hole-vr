"""LIGHT-01/01 independent-review bundle: renders/refinements/LIGHT-01/01/independent-review.zip (compact).

Contents: the report and records, every JSON measurement, the comparison sheets (large PNGs as JPEG q90; native crops
and maps kept as PNG), frequency-shift maps, the motion previews (side-by-side H.264), regression logs and the CIE table's
provenance note. Left out: raw arrays (.npy, .npz), per-render frames, the downloaded Pickles spectra (third-party
data; their file names and source are listed in the report) and the individual compare/ renders (the sheets contain them).
Run from the project venv after the other light01 tools: python tools/light01_bundle.py
"""
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from lens03_bundle import add  # noqa: E402

BASE = ROOT / "renders/refinements/LIGHT-01/01"
KEEP_PNG = ("__crop.png", "-g.png")

README = """LIGHT-01 / iteration 01 - relativistic spectral transport and radiometric foundations
=====================================================================================

Start with LIGHT-01-01.md (the report): the summary table first, section 12 the proposed physical scenario, section 22
the recommended next iteration. Production is unchanged; everything new is an experimental option (sky02s / sky02gs,
disk_spectral D1-D3, scene_f32, spectral_g_cap, legacy_g_cap, disk_g_mode).

Folders
  frequency/    independent g validation (validation.json) and the film's g distributions with maps    (brief 6, 7)
  hdr/          8K headroom, clipping flags, float32 / scaled half-float, memory                       (8)
  spectra/      colour science, stellar atmospheres, extinction, diffuse representations, galaxy        (10-14)
  disk/         accretion scenarios                                                                     (15)
  footprint/    frequency across 8K pixel footprints                                                    (18)
  pointsource/  point-source flux under spectral transport, in the renderer                             (19)
  compare/      asymmetry.json, field_contrast.json (the renders themselves are in sheets/)             (16, 17, 21)
  sheets/       matched comparison sheets: overview (2048x1024 equirect) and native 8K-pitch crops;
                bloom on / off; scene-linear luminance, chromaticity and ratio maps (diagnostics); metrics.json  (23)
  motion/       1 s clips at 60 FPS, side by side (left accepted look, right spectral candidate); motion.json  (24)
  bench/        8K frame times and memory                                                               (25)
  regression/   CPU and GL logs, frozen-reference verification                                          (28)
All GPU work: NVIDIA GeForce RTX 3050 4GB Laptop GPU (GL_RENDERER checked), driver 576.28. The CIE 1931 table is the
official CIE dataset (CC BY-SA 4.0); the Pickles (1998) spectra were used for one study and are not redistributed.
Nothing here has been checked in a headset.
"""


def main():
    out = BASE / "independent-review.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/LIGHT-01-01.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md", "docs/DECISIONS.md"):
            add(z, ROOT / doc, Path(doc).name)
        add(z, ROOT / "tools/data/cie/README.md", "cie/README.md")
        for path in sorted(BASE.rglob("*")):
            rel = path.relative_to(BASE)
            if path.is_dir() or path.name == out.name or rel.parts[0] in ("data", "logs"):
                continue
            name = str(rel).replace("\\", "/")
            if rel.parts[0] == "compare" and path.suffix != ".json":
                continue                                          # the sheets hold the renders
            if rel.parts[0] == "compare" and path.suffix == ".json" and "__" in path.name:
                continue                                          # per-render metadata: summarised in sheets/metrics.json
            if rel.parts[0] == "motion" and len(rel.parts) > 2:
                continue                                          # frames; the MP4s and stats are kept
            if path.suffix in (".json", ".log", ".txt"):
                add(z, path, name)
            elif path.suffix == ".mp4":
                add(z, path, name)
            elif path.suffix == ".png":
                keep = any(k in path.name for k in KEEP_PNG) or path.stat().st_size < 400_000
                add(z, path, str(rel.with_suffix(".png" if keep else ".jpg")).replace("\\", "/"), jpeg=not keep)
        for clip in ("photon-sphere", "horizon", "interior-rear", "end"):
            for cfg in ("accepted", "spectral"):
                p = BASE / "motion" / clip / cfg / "stats.json"
                if p.exists():
                    add(z, p, f"motion/{clip}/{cfg}/stats.json")
    print(out, round(out.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
