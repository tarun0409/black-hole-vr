"""RING-01/01 motion samples: the previous reference (point sky, production disk; left) and the final-quality
I2 reference (point-strip sky, line-emission-x disk; right), film clock, 60 FPS, one second per view from the
flicker start, the full 1080p view above a native 960 x 540 crop at the largest time-averaged residual of
the previous reference (tools/ring01_flicker.py). Views: 14 r_g approach, strong field, photon sphere,
horizon crossing, interior.
Run from the project venv: python tools/ring01_motion.py [view ...]
"""
from dataclasses import replace
import sys

import lens03_motion
from lens02_flicker import BASE, shots
from lens02_gpu import ROOT

lens03_motion.OUT = ROOT / "renders/refinements/RING-01/01/motion"
lens03_motion.FLICKER = ROOT / "renders/refinements/RING-01/01/flicker"
lens03_motion.SIDES = (("previous reference: point, disk off", replace(BASE, lens_footprint="point")),
                       ("final I2: point-strip + line-emission-x", replace(BASE, lens_footprint="point-strip", lens_disk="line-emission-x")))


def clip(view):
    # lens03_motion picks its crop from "<view>-lens-point-flicker-x8.png"; here the previous reference's map.
    source = lens03_motion.FLICKER / f"{view}-previous-flicker-x8.png"
    target = lens03_motion.FLICKER / f"{view}-lens-point-flicker-x8.png"
    if source.exists() and not target.exists():
        target.write_bytes(source.read_bytes())
    lens03_motion.clip(view)
    produced = lens03_motion.OUT / f"{view}-lens-point-vs-candidate.mp4"
    if produced.exists():
        produced.replace(lens03_motion.OUT / f"{view}-previous-vs-final.mp4")
    if target.exists() and source.exists():
        target.unlink()


if __name__ == "__main__":
    for name in sys.argv[1:] or list(shots()):
        clip(name)
