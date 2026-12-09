"""RING-01/03 sections 9-10: graded integration with RK4 against the same with orbit-table geometry.

Same patches, states, sources and harness as tools/ring02_candidates.py (references: RING-01/02, unchanged).
Methods (rays per pixel; "-t" the table for every crossing of escaping sub-samples, H3; "-t4" crossings 4+ only,
H1; "-t34" H1 and crossing 3 inside the horizon, H2):
  graded-64x4 / -t / -t4 / -t34    the production budget (line-emission-xg-exact, 32 x 2 per S1 sample)
  graded-128x8 / -t                the fine control (xg-fine)
  graded-256x16-t                  a larger budget
  graded-64x16-t, graded-128x32-t  more samples across psi (the 60 r_g tangential question)
Per-crossing images for graded-64x4, -t and graded-128x8-t.
Run from the project venv: python tools/ring03_candidates.py <state> [patch]
"""
import json
import sys
import time

import numpy as np

import ring02_orbit as orb
from lens02_footprint import frame
from lens02_frames import states
from lens03_disk import PITCH, DiskScene
from ring02_patchref import OUT as REFS02, end_state, patch_definition

OUT = REFS02.parents[1] / "03" / "candidates"
SOURCES = "ACDEFG"
EXTRA = "#define LENS_ORBIT_TABLE\n"
ORDER_METHODS = ("graded-64x4", "graded-64x4-t", "graded-128x8-t")


def methods(radius):
    m = {}
    for a, b in ((64, 4), (128, 8), (256, 16), (64, 16), (128, 32)):
        if (a, b) in ((64, 4), (128, 8)):
            m[f"graded-{a}x{b}"] = dict(n=(a, b), table_from=None)
        m[f"graded-{a}x{b}-t"] = dict(n=(a, b), table_from=1)
    m["graded-64x4-t4"] = dict(n=(64, 4), table_from=4)
    m["graded-64x4-t34"] = dict(n=(64, 4), table_from=3 if radius < 2.0 else 4)
    return m


def main(name, label="k3"):
    OUT.mkdir(parents=True, exist_ok=True)
    defn = patch_definition(name, label)
    scene = DiskScene()
    images, times = {}, {}
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        r = float(state["observer_radius"])
        ac = orb.critical_alpha(r)
        d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
        args = (d, ea * PITCH, ep * PITCH)
        for source in SOURCES:
            for freq in ((False, True) if source in "FG" else (False,)):
                tag = f"{source}-{'freq' if freq else 'nofreq'}"
                for method, kw in methods(r).items():
                    extra = EXTRA if kw["table_from"] is not None else ""
                    began = time.perf_counter()
                    common = dict(disk="line-emission-exact", geometry_only=not freq, graded=(ac, 1e-3), extra=extra, **kw)
                    images[f"{method}|{tag}"] = scene.patch(state, source, *args, **common)[0]
                    times[method] = times.get(method, 0.0) + time.perf_counter() - began
                    if method in ORDER_METHODS and (source == "A" or freq):
                        for view in range(11, 16):
                            c2 = dict(common, extra=extra + "#define RING_VIEW\n")
                            images[f"{method}|{tag}|order-{view - 10}"] = scene.patch(state, source, *args, ring_view=view, **c2)[0]
                print(name, label, tag, f"{sum(times.values()):.0f}s", flush=True)
        meta = dict(state=name, patch=label, observer_radius=r, alpha=defn["alpha"], psi=defn["psi"], seconds_by_method=times)
        np.savez_compressed(OUT / f"{name}-{label}.npz", **{k: v.astype(np.float32) for k, v in images.items()}, meta=json.dumps(meta))
    finally:
        scene.close()


if __name__ == "__main__":
    main(*sys.argv[1:3])
