"""RING-01/03 section 17: temporal error against exact per-frame references, with table geometry.

tools/ring02_motion.py's strips, frames and references (rows 14-17 of each third-order patch, 12 frames at 60 FPS on
the film clock, every frame's own float64 reference at its actual state, a fresh orbit table per frame), for:
  graded-64x4      RK4 graded (the xg budget)
  graded-64x4-t    the same with the orbit table (xgt)
  graded-64x16-t   32 x 8 per S1 sample with the table (xgt-q)
  graded-128x32-t  64 x 16 per S1 sample with the table (xgt-qq)
Scenes: edge (uniform sky through the lens sky, disk dark), uniform disk, complete D09 with frequency factors; and
per crossing (3, 4, 5+) for the complete field. Frame-to-frame change of E = I - R, display codes.
Run from the project venv: python tools/ring03_motion.py [state ...]
"""
import json
from multiprocessing import Pool
import os
import sys
import time

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np

import ring02_reference as rr
from ring02_attribution import reference_orders
from ring02_motion import EXPOSURE, FRAMES, ROWS, SKY_LEVEL, reference_strip
from ring02_patchref import patch_definition
from ring03_candidates import OUT as CANDS

OUT = CANDS.parent / "motion"
STATES = ("cut-14rg", "photon-sphere", "horizon", "interior")
METHODS = {"graded-64x4": dict(n=(64, 4), table_from=None), "graded-64x4-t": dict(n=(64, 4), table_from=1),
           "graded-64x16-t": dict(n=(64, 16), table_from=1), "graded-128x32-t": dict(n=(128, 32), table_from=1)}


def main(names):
    from lens02_footprint import frame
    from lens02_frames import states
    from lens03_disk import PITCH, DiskScene
    from ring01_pixels import display
    from ring02_emission import Emission
    import ring02_orbit as orb
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "motion.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    scene = DiskScene()
    emission = Emission(scene)
    lum = lambda v: v @ rr.LUMA
    rows = list(ROWS)
    try:
        with Pool(4) as pool:
            for name in names or STATES:
                began = time.perf_counter()
                defn = patch_definition(name, "k3")
                t0 = states()[name]
                d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
                args = (d, ea * PITCH, ep * PITCH)
                seq = {}
                for f in range(FRAMES):
                    state = scene.renderer.state(t0 + f / 60.0)
                    ac = orb.critical_alpha(float(state["observer_radius"]))
                    sky, disk = reference_strip(pool, emission, state, defn, sky_only=False)
                    orders = reference_orders(pool, emission, state, defn)
                    data = {"ref edge": sky, "ref A": disk["A"], "ref H": disk["H"], **{f"ref {k}": v for k, v in orders.items()}}
                    for method, kw in METHODS.items():
                        extra = "#define LENS_ORBIT_TABLE\n" if kw["table_from"] else ""
                        common = dict(disk="line-emission-exact", graded=(ac, 1e-3), **kw)
                        data[f"edge {method}"] = scene.patch(state, "A", *args, sky="lens:uniform", luminosity=0.0, geometry_only=True,
                                                             extra=extra, **common)[0][rows]
                        data[f"A {method}"] = scene.patch(state, "A", *args, geometry_only=True, extra=extra, **common)[0][rows]
                        h = 0.0
                        for s in "FG":
                            h = h + scene.patch(state, s, *args, geometry_only=False, extra=extra, **common)[0]
                        data[f"H {method}"] = h[rows]
                        for view, comp in ((13, "crossing 3"), (14, "crossing 4"), (15, "crossing 5+")):
                            img = 0.0
                            for s in "FG":
                                img = img + scene.patch(state, s, *args, geometry_only=False, extra=extra + "#define RING_VIEW\n",
                                                        ring_view=view, **common)[0]
                            data[f"{comp} {method}"] = img[rows]
                    for k, v in data.items():
                        seq.setdefault(k, []).append(v)
                    print(name, "frame", f, f"{time.perf_counter() - began:.0f}s", flush=True)
                seq = {k: np.array(v) for k, v in seq.items()}
                entry = {}
                for kind in ("edge", "A", "H", "crossing 3", "crossing 4", "crossing 5+"):
                    ref = lum(seq[f"ref {kind}"])
                    scale = SKY_LEVEL if kind == "edge" else 1.0
                    rc = display(ref * scale * EXPOSURE)
                    e = {"legitimate change (codes) max": float(np.abs(np.diff(rc, axis=0)).max())}
                    for method in METHODS:
                        img = lum(seq[f"{kind} {method}"])
                        ec = display(img * scale * EXPOSURE) - rc
                        fl = np.abs(np.diff(ec, axis=0))
                        e[method] = dict(codes_error_max=float(np.abs(ec).max()), codes_flicker_p99=float(np.percentile(fl, 99)),
                                         codes_flicker_max=float(fl.max()))
                    entry[kind] = e
                results[name] = entry
                path.write_text(json.dumps(results, indent=1))
                print(name, json.dumps({k: {m: round(v[m]["codes_flicker_max"], 2) for m in METHODS} for k, v in entry.items()}), flush=True)
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:])
