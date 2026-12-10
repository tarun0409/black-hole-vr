"""RING-01/03 section 16: the 1 r_g crossing-4 temporal outlier (about 8 codes at every table budget).

tools/ring03_motion.py's strips at one state (rows 14-17 of the third-order patch, 12 frames at 60 FPS, every frame's
own reference split by crossing), graded-128x32-t only. For the frame and pixel with the largest crossing-4 error:
the render and reference of crossings 3, 4 and 5+ and their sum. If the crossing-4 error is cancelled by the
neighbouring crossings, the light is attributed to a different crossing number in the two representations (a
classification question, not a radiance error); if not, it is a radiance error at that pixel.
Run from the project venv: python tools/ring03_attrib.py [state]
"""
import json
from multiprocessing import Pool
import os
import sys

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np

import ring02_reference as rr
from ring02_attribution import reference_orders
from ring02_motion import EXPOSURE, FRAMES, ROWS
from ring02_patchref import patch_definition
from ring03_candidates import OUT as CANDS

OUT = CANDS.parent / "motion"


def main(name="interior"):
    from lens02_footprint import frame
    from lens02_frames import states
    from lens03_disk import PITCH, DiskScene
    from ring01_pixels import display
    from ring02_emission import Emission
    import ring02_orbit as orb
    scene = DiskScene()
    emission = Emission(scene)
    rows = list(ROWS)
    lum = lambda v: v @ rr.LUMA
    found = []
    try:
        with Pool(4) as pool:
            defn = patch_definition(name, "k3")
            t0 = states()[name]
            d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
            args = (d, ea * PITCH, ep * PITCH)
            for f in range(FRAMES):
                state = scene.renderer.state(t0 + f / 60.0)
                ac = orb.critical_alpha(float(state["observer_radius"]))
                ref = reference_orders(pool, emission, state, defn)
                img = {}
                for view, comp in ((13, "crossing 3"), (14, "crossing 4"), (15, "crossing 5+")):
                    v = 0.0
                    for s in "FG":
                        v = v + scene.patch(state, s, *args, disk="line-emission-exact", geometry_only=False, graded=(ac, 1e-3),
                                            n=(128, 32), table_from=1, extra="#define LENS_ORBIT_TABLE\n#define RING_VIEW\n",
                                            ring_view=view)[0]
                    img[comp] = lum(v[rows])
                rl = {k: lum(ref[k]) for k in img}
                codes = np.abs(display(img["crossing 4"] * EXPOSURE) - display(rl["crossing 4"] * EXPOSURE))
                i, j = np.unravel_index(codes.argmax(), codes.shape)
                entry = dict(frame=f, row=int(rows[i]), column=int(j), crossing4_codes=float(codes[i, j]))
                for k in img:
                    entry[k] = dict(render=float(img[k][i, j]), reference=float(rl[k][i, j]))
                total_i = sum(img[k][i, j] for k in img)
                total_r = sum(rl[k][i, j] for k in img)
                entry["sum 3-5+"] = dict(render=float(total_i), reference=float(total_r),
                                         codes=float(abs(display(np.array(total_i) * EXPOSURE) - display(np.array(total_r) * EXPOSURE))))
                found.append(entry)
                print(json.dumps(entry), flush=True)
        worst = max(found, key=lambda e: e["crossing4_codes"])
        (OUT / f"attrib-{name}.json").write_text(json.dumps(dict(worst=worst, frames=found), indent=1))
        print("worst", json.dumps(worst), flush=True)
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(*sys.argv[1:2])
