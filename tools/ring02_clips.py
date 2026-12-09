"""RING-01/02 motion samples: final-exact (point-strip + line-emission-x-exact; left) and the graded second pass
(point-strip + line-emission-xg-exact; right). Film clock, 60 FPS, one second per view from the flicker start,
1920 x 1080 perspective per side as the full view above a native 960 x 540 crop at iteration 01's largest
time-averaged residual of its final configuration (renders/refinements/RING-01/01/flicker). Bloom on (production
display); the disk, sky and palette are unchanged.
Run from the project venv: python tools/ring02_clips.py [view ...]
"""
from dataclasses import replace
import sys

import lens03_motion
from lens02_flicker import BASE
from lens02_gpu import ROOT

lens03_motion.OUT = ROOT / "renders/refinements/RING-01/02/motion"
lens03_motion.FLICKER = ROOT / "renders/refinements/RING-01/01/flicker"
lens03_motion.SIDES = (("final-exact: point-strip + line-emission-x-exact", replace(BASE, lens_footprint="point-strip", lens_disk="line-emission-x-exact")),
                       ("graded: point-strip + line-emission-xg-exact", replace(BASE, lens_footprint="point-strip", lens_disk="line-emission-xg-exact")))
VIEWS = ("photon-sphere",)   # horizon motion is reported from the strip measurements (tools/ring02_motion.py)


def clip(view):
    source = lens03_motion.FLICKER / f"{view}-final-flicker-x8.png"
    target = lens03_motion.FLICKER / f"{view}-lens-point-flicker-x8.png"
    made = False
    if source.exists() and not target.exists():
        target.write_bytes(source.read_bytes())
        made = True
    try:
        lens03_motion.clip(view)
    finally:
        if made:
            target.unlink()
    produced = lens03_motion.OUT / f"{view}-lens-point-vs-candidate.mp4"
    if produced.exists():
        produced.replace(lens03_motion.OUT / f"{view}-final-exact-vs-graded.mp4")


if __name__ == "__main__":
    for name in sys.argv[1:] or VIEWS:
        clip(name)
