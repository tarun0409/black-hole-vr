"""DISK-01/10 independent-review bundles.

independent-review.zip  Report, physics and benchmark records, metrics (JSON), sheets, native
                        crops, side-by-side comparison clips, stills, the 4K H.264 360° review
                        reels and a README mapping the brief's deliverables to files.
headset-8k.zip          The tagged 8K HEVC 360° reels (D09 point-sampled and D09-S1-R3), stored
                        separately because of their size.

Run from the project venv: python tools/flow10_bundle.py
"""

from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/DISK-01/10"

README = """DISK-01 / iteration 10 - independent review bundle
====================================================

Start with DISK-01-10.md (the completion report). Section 0 has the summary and the
recommendation, section 12 the acceptance checklist, section 13 the recommended settings,
limitations and blockers.

Configurations compared everywhere
  D09        the accepted iteration 09 candidate, point-sampled in space (S0), field
             regenerated for every temporal sample (exact).
  D09-S1-R3  recommended: the same material, display and shutter, plus 2x2 stratified
             supersampling (S1) and adaptive field reuse (R3, one-texel bound).
Both: O-BE-wide 4096^2, mapping E, f = 0.30, T ~ F^(1/4), amber35, T2 wide shoulder, -0.5 EV,
60 FPS, 180 degree shutter, 4 temporal samples (8 then 16 over the 2 s before 5 r_g, 16 inside).
All renders: RTX 3050 (GL_RENDERER checked), film clock, production renderer
(cosmic_engine/offline.py).

Deliverables (brief item -> where)
  1  Production renderer and preset ......... report s.1; docs/DISK-01-10.md; code in the repository
  2  Production temporal integration ........ report s.2; checks/accepted.json (production = review tool)
  3  Spatial sampling S0-S4 ................. report s.3; spatial/convergence.json;
                                              spatial-perspective.jpg, spatial-equirectangular.jpg
  4  Field reuse R0-R3 ...................... report s.4; reuse/field.json, reuse/image.json, reuse.jpg
  5  Combined spatial + temporal ............ report s.5; performance/phases.json; segments memory
  6  Production-path segments ............... report s.6; comparisons/perspective-*.mp4 (1080p,
                                              left D09, right D09-S1-R3); stills/
  7  8K equirectangular outputs ............. comparisons/equirect-*-native.mp4 (native 1920x1080
                                              crops of the 8K masters, forward and seam)
  8  Before/after spatial fix ............... all comparisons; flicker/flicker.json and flicker.jpg
                                              (glitter against a 4x4 reference); segments/stability.json
  9  Headset package ........................ reels/ (4K H.264 360 here, 8K HEVC 360 in
                                              headset-8k.zip); segments/segments.json (FFprobe)
 10  Production performance ................. report s.8; performance/*.json; BENCHMARKS.md
 11  Encoder capability ..................... performance/encoders.json
 12  Five- and ten-minute estimates ......... performance/estimate.json
 13  Reproducibility and resumability ....... report s.9; checks/replay.json
 14  Scientific documentation ............... report s.10; PHYSICS.md (last section)
 15  Regression ............................. report s.11; checks/legacy.json, checks/accepted.json
 16  Acceptance checklist, settings, blockers report s.12-13

Viewing notes
  * The comparison clips are H.264 CRF 14 re-encodes (the 8K crops come from the CRF 16 HEVC
    masters), so very fine differences are partly masked by compression; the PNG stills and
    the spatial/reuse crops are lossless.
  * The 360 reels play in any player that reads spherical metadata (V2 st3d/sv3d and V1 uuid).
    They have NOT been checked in a headset by a person.
  * Each reel is a sequence of 2-second segments with hard cuts: distant, 14 r_g, schedule ramp
    (both sample-count steps), photon sphere, late trajectory, interior-aft.
"""


def add(archive, path, name=None):
    if path.exists():
        archive.write(path, name or path.relative_to(BASE).as_posix())
        return True
    print("missing", path)
    return False


def main():
    review = BASE / "independent-review.zip"
    with zipfile.ZipFile(review, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr("README.txt", README)
        for doc in ("docs/DISK-01-10.md", "docs/PHYSICS.md", "docs/BENCHMARKS.md"):
            add(z, ROOT / doc, Path(doc).name)
        for path in sorted(BASE.glob("*.jpg")):
            add(z, path)
        for pattern in ("spatial/*.json", "spatial/*.png", "reuse/*.json", "reuse/*.png", "flicker/*.json",
                        "flicker/*.png", "checks/*.json",
                        "performance/*.json", "segments/*.json", "segments/comparisons/*.mp4",
                        "segments/reels/reel-*-h264-preview.mp4"):
            for path in sorted(BASE.glob(pattern)):
                if path.suffix == ".mp4":
                    z.write(path, path.relative_to(BASE).as_posix(), compress_type=zipfile.ZIP_STORED)
                else:
                    add(z, path)
        for still in sorted(BASE.glob("segments/*/*/*/frame_*.png")):
            parts = still.relative_to(BASE / "segments").parts
            z.write(still, f"stills/{parts[0]}-{parts[1]}-{parts[2]}-{still.name}")
        for record in sorted(BASE.glob("segments/*/*/*/memory.json")):
            parts = record.relative_to(BASE / "segments").parts
            z.write(record, f"segments/memory/{parts[1]}-{parts[2]}.json")
    print(review, round(review.stat().st_size / 2 ** 20, 1), "MiB")
    headset = BASE / "headset-8k.zip"
    with zipfile.ZipFile(headset, "w", zipfile.ZIP_STORED) as z:
        z.writestr("README.txt", "Tagged monoscopic 360 equirectangular 7680x3840, 60 FPS, HEVC Main yuv420p, BT.709.\n"
                                 "reel-D09-hevc-master.mp4: point-sampled control. reel-D09-S1-R3-hevc-master.mp4: "
                                 "recommended. Not validated in a headset by a person. See DISK-01-10.md s.7.\n")
        for path in sorted(BASE.glob("segments/reels/reel-*-hevc-master.mp4")):
            z.write(path, path.name)
    print(headset, round(headset.stat().st_size / 2 ** 20, 1), "MiB")


if __name__ == "__main__":
    main()
