"""RING-01/03 section 11: the graded integrator's minimum critical distance.

The graded cells start at d_min from the critical point (1e-3 px in the harness, 2e-3 footprint units = 1e-3 px in
production); everything closer is one cell. With table geometry (no float32 geodesic limit) the cut-off is moved to
1e-5 and 1e-7 px at the 128 x 32 budget, and the per-crossing flux (crossings 4 and 5+) and display codes are
compared with the reference. Also reported: the reference's own crossing-5+ light per patch (an upper bound on what a
cut-off can lose).
Run from the project venv: python tools/ring03_cutoff.py [state ...]
"""
import json
import sys

import numpy as np

import ring02_orbit as orb
from lens02_footprint import frame
from lens02_frames import states
from lens03_disk import PITCH, DiskScene
from ring01_pixels import display
from ring02_compare import EXPOSURE, LUMA, load_reference, reference_image
from ring02_patchref import end_state, patch_definition
from ring03_candidates import OUT as CANDS

OUT = CANDS.parent / "cutoff"
STATES = ("distant", "cut-14rg", "horizon", "interior", "end")


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "cutoff.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    scene = DiskScene()
    try:
        for name in names or STATES:
            ref, _ = load_reference(f"{name}-k3")
            r_img, r_per = reference_image(ref, "H", True)
            rl = r_img @ LUMA
            defn = patch_definition(name, "k3")
            state = end_state() if name == "end" else scene.renderer.state(states()[name])
            ac = orb.critical_alpha(float(state["observer_radius"]))
            d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
            args = (d, ea * PITCH, ep * PITCH)
            entry = {"reference_crossing_5plus_share": float((r_per[:, :, 4:].sum(2) @ LUMA).sum() / rl.sum())}
            for dmin in (1e-3, 1e-5, 1e-7):
                imgs = {}
                for view in (None, 14, 15):
                    img = 0.0
                    for s in "FG":
                        kw = dict(disk="line-emission-exact", geometry_only=False, graded=(ac, dmin), n=(128, 32), table_from=1,
                                  extra="#define LENS_ORBIT_TABLE\n" + ("#define RING_VIEW\n" if view else ""))
                        if view:
                            kw["ring_view"] = view
                        img = img + scene.patch(state, s, *args, **kw)[0]
                    imgs[view] = img @ LUMA
                codes = np.abs(display(imgs[None] * EXPOSURE) - display(rl * EXPOSURE))
                e = dict(codes_max=float(codes.max()), codes_p99=float(np.percentile(codes, 99)))
                for view, k in ((14, 3), (15, slice(4, None))):
                    rk = (r_per[:, :, k] if isinstance(k, int) else r_per[:, :, k].sum(2)) @ LUMA
                    e[f"crossing {'4' if view == 14 else '5+'} flux bias"] = float(imgs[view].sum() / rk.sum() - 1) if rk.sum() > 0 else None
                entry[f"d_min {dmin:g} px"] = e
                print(name, dmin, json.dumps(e), flush=True)
            result[name] = entry
            path.write_text(json.dumps(result, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:])
