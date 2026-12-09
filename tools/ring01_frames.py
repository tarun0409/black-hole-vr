"""RING-01/01 section 1: native 8K validation of the combined point-strip configurations before promotion.

tools/lens03_frames.py (one process per render, fixed tiling, own dense controls) with the three maintained
I2 configurations on D09-S1-R3:
  previous     point sky, production disk                     control: previous 8 x 8
  economical   point-strip sky, line-emission disk            control: economical 8 x 8
  final        point-strip sky, line-emission-x disk          control: economical 8 x 8 (one pass at 1/8 px)
plus the LENS-01/03 candidate (point sky, line-emission-x) for the point-strip difference.
Run from the project venv: python tools/ring01_frames.py <state>
"""
from dataclasses import replace
import sys

import lens03_frames as frames
from lens02_gpu import ROOT

BASE = frames.BASE
frames.OUT = ROOT / "renders/refinements/RING-01/01/frames"
frames.CONFIGS = {
    "F0": BASE,
    "lens-point": replace(BASE, lens_footprint="point"),
    "disk": replace(BASE, lens_footprint="point-strip", lens_disk="line-emission"),
    "candidate": replace(BASE, lens_footprint="point-strip", lens_disk="line-emission-x"),
    "candidate-strip": replace(BASE, lens_footprint="point", lens_disk="line-emission-x"),
}
# In this run: "disk" = economical, "candidate" = final, "candidate-strip" = the LENS-01/03 candidate (point).
frames.CONTROLS = {"F0": "F0-8x8", "lens-point": "lens-point-8x8", "candidate": "candidate-8x8", "disk": "candidate-8x8",
                   "candidate-strip": "candidate-8x8"}


def config(key, dense=False):
    cfg = frames.CONFIGS[key]
    if dense:
        cfg = replace(cfg, spatial_samples=8)
        if key == "candidate":
            cfg = replace(cfg, lens_disk="line-emission")
    return cfg


frames.config = config
frames.SCRIPT = __file__

if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        frames.render_here(sys.argv[2], sys.argv[3])
    else:
        frames.run(sys.argv[1:])
