"""JOURNEY-01/03: scene-linear disk and sky layers (as tools/journey02_layers.py) for the outer-opacity candidates and more states.

Every candidate is C200 (the working material) with another outer disk:
  C200   detailed material and opacity end at 200 r_g (a stated truncation, not a physical edge)
  C400   the same domains to 400 r_g, 1.8 r_g ramp
  O563   the last domain's material fades to its own mean response over 400-486 r_g (no texture beyond); opaque cover ends with a
         ramp from 463 r_g (Toomre Q = 1.6) to 563 r_g (Q = 1, where the disk fragments and stops being a smooth opaque sheet)
  S563   the same cover, with the structure fading at once beyond 200-260 r_g (the economical outer emission)
Output: renders/refinements/JOURNEY-01/03/layers/. Run: python tools/journey03_layers.py CANDIDATE [states,comma separated]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[0]))
import journey02_layers as J2  # noqa: E402

C200 = J2.CANDIDATES["C200"]
CANDIDATES = {"C200": C200, "C400": dict(C200, disk_extent=400.0),
              "O563": dict(C200, disk_extent=563.0, disk_outer_smooth="400,486", disk_outer_ramp=100.0),
              "S563": dict(C200, disk_extent=563.0, disk_outer_smooth="200,260", disk_outer_ramp=100.0),
              # finer outer textures against the rows of texels seen in D2 and D3 (tools/journey03_beads.py)
              "C200-D3": dict(C200, disk_domain_sizes="4096,2048,4096"), "C200-D23": dict(C200, disk_domain_sizes="4096,4096,4096")}
# The complete working composition as one configuration on I7-DEV (a development candidate: not a preset, not selected).
WORKING = dict(C200, material_clock_scale=1 / (1.4 * 6 ** 1.5 / 4), journey="B-7.5min", video_minutes=7.5, fall_start=300.0, sky_gain_scale=0.5, exposure_curve="B")
STATES = {**J2.STATES, "before-2.2rg": 2.2, "interior-1.75rg": 1.75, "interior-1.5rg": 1.5, "interior-1.25rg": 1.25, "end-0.75rg": 0.75}
J2.CANDIDATES.update(CANDIDATES)
J2.STATES.update(STATES)
J2.OUT = J2.ROOT / "renders/refinements/JOURNEY-01/03/layers"

if __name__ == "__main__":
    J2.main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None)
