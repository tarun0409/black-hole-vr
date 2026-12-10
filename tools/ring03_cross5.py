"""RING-01/03 section 11: what limits crossing 5+ (per pixel and in flux) with table geometry?

Two hypotheses for the crossing-5+ errors (per-pixel 45-100% at 8K, flux bias of either sign):
  radial resolution   too few geometric cells across crossing 5's image (about 0.4 in ln delta wide);
  cutoff              the innermost cell (0 .. d_min) is one evaluation, and crossing 6+ lie inside it.
Harness, table geometry (H3), complete D09 with frequency factors, ring views crossing 5+ and crossing 4, at:
  (128, 32) d_min 1e-3   production-equivalent of xgt-qq
  (256, 32) d_min 1e-3   twice the radial density
  (213, 32) d_min 1e-5   the same outer cells as (128, 32), extended two decades inward
  (426, 32) d_min 1e-5   both
Per crossing: patch flux bias and relative pixel error p95 over pixels above 1% of the crossing's reference maximum.
Run from the project venv: python tools/ring03_cross5.py [state ...]
"""
import json
import sys

import numpy as np

import ring02_orbit as orb
from lens02_footprint import frame
from lens02_frames import states
from lens03_disk import PITCH, DiskScene
from ring02_compare import LUMA, load_reference, reference_image
from ring02_patchref import end_state, patch_definition
from ring03_candidates import OUT as CANDS

OUT = CANDS.parent / "cutoff"
STATES = ("horizon", "interior", "end")
RUNS = (((128, 32), 1e-3), ((256, 32), 1e-3), ((213, 32), 1e-5), ((426, 32), 1e-5))


def main(names):
    path = OUT / "cross5.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    scene = DiskScene()
    try:
        for name in names or STATES:
            ref, _ = load_reference(f"{name}-k3")
            _, r_per = reference_image(ref, "H", True)
            defn = patch_definition(name, "k3")
            state = end_state() if name == "end" else scene.renderer.state(states()[name])
            ac = orb.critical_alpha(float(state["observer_radius"]))
            d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
            args = (d, ea * PITCH, ep * PITCH)
            entry = {}
            for n, dmin in RUNS:
                e = {}
                for view, label, k in ((14, "crossing 4", slice(3, 4)), (15, "crossing 5+", slice(4, None))):
                    img = 0.0
                    for s in "FG":
                        img = img + scene.patch(state, s, *args, disk="line-emission-exact", geometry_only=False, graded=(ac, dmin),
                                                n=n, table_from=1, extra="#define LENS_ORBIT_TABLE\n#define RING_VIEW\n",
                                                ring_view=view)[0]
                    il = img @ LUMA
                    rl = r_per[:, :, k].sum(2) @ LUMA
                    mask = rl > 0.01 * rl.max()
                    err = np.abs(il[mask] - rl[mask]) / rl[mask]
                    e[label] = dict(flux_bias=float(il.sum() / rl.sum() - 1), pixel_p95=float(np.percentile(err, 95)), pixels=int(mask.sum()))
                key = f"{n[0]}x{n[1]} d_min {dmin:g}"
                entry[key] = e
                print(name, key, json.dumps({a: {b: round(c, 4) if isinstance(c, float) else c for b, c in v.items()} for a, v in e.items()}), flush=True)
            result[name] = entry
            path.write_text(json.dumps(result, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:])
