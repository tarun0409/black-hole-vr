"""SKY-01/01 section 24: regression of the production sky and the new sky option (tools/ring03_checks.py's stages).

baseline       production (both lens modes off, sky s0) against the DISK-01/10 archive frame 10888: pixel-identical
previous       the previous reference (point sky, disk off) against the LENS-01/02 archive frame 10888
regression     the nine legacy presets and the accepted D09 stills (I2 included)
replay-sky01   point-strip + line-emission-xgt-exact + sky_model sky01 through the CLI: two runs, a single frame and a
               resumed segment (determinism and resumability with the catalogue textures)
seam-sky01     yaw 0 against 180 degrees, rolled; seam columns and pole rows
finite-sky01   scene-linear frames at five states (film end included), development configuration
Run from the project venv: python tools/sky01_checks.py [stage ...]
"""
from dataclasses import replace
import sys

import numpy as np

import lens03_checks as checks
import ring03_checks as r3
from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

checks.CHECKS = ROOT / "renders/refinements/SKY-01/01/checks"
r3.MODES["sky01"] = ("lens_footprint=point-strip", "lens_disk=line-emission-xgt-exact", "sky_model=sky01")


def finite():
    import ring02_frames as F
    out = {}
    cfg = replace(PRESETS["D09-S1-R3"], width=2048, height=1024, lens_footprint="point-strip", lens_disk="line-emission-xgt-exact",
                  sky_model="sky01")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        for state in ("cut-14rg", "photon-sphere", "horizon", "interior", "end"):
            t = F.film_time(state)
            shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
            r.render(t, shot)
            lin = r.scene_linear(t, shot)
            out[state] = dict(finite=bool(np.isfinite(lin).all()), max=float(np.nanmax(lin)), below_clamp=bool((lin < 60000.0).all()))
    finally:
        r.close()
    checks.record("finite-sky01", out)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("baseline", "previous", "regression", "replay-sky01", "seam-sky01", "finite-sky01"):
        if name == "finite-sky01":
            finite()
        else:
            r3.run(name)
