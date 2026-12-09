"""RING-01/03: why does graded-64x4-t at 1 r_g raise the display p99 (1.7 -> 5.6 codes) while larger budgets improve?

Complete D09 with frequency factors at one state; for graded-64x4 (RK4) and graded-64x4-t (table), the display-code
error against the reference and, per crossing (1-5+), the luminance error at the worst pixels. Variants of the table:
the production delta range and a wider one (delta_max 0.5 rad), to test clamping of sub-samples far from the curve.
Run from the project venv: python tools/ring03_diagnose.py [state]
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
from cosmic_engine import orbit_table


def main(name="interior"):
    ref, _ = load_reference(f"{name}-k3")
    r_img, r_per = reference_image(ref, "H", True)
    rl = display(r_img @ LUMA * EXPOSURE)
    defn = patch_definition(name, "k3")
    scene = DiskScene()
    out = {}
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        ac = orb.critical_alpha(float(state["observer_radius"]))
        d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
        args = (d, ea * PITCH, ep * PITCH)
        variants = [("rk4", None, 0.05), ("table", 1, 0.05), ("table-dmax0.5", 1, 0.5)]
        for n in ((64, 4), (64, 16)):
            for label, tf, dmax in variants:
                orbit_table.TABLE["delta_max"] = dmax
                extra = "#define LENS_ORBIT_TABLE\n" if tf else ""
                common = dict(disk="line-emission-exact", geometry_only=False, graded=(ac, 1e-3), n=n, table_from=tf)
                img = sum(scene.patch(state, s, *args, extra=extra, **common)[0] for s in "FG")
                codes = np.abs(display(img @ LUMA * EXPOSURE) - rl)
                worst = np.argsort(codes.ravel())[-20:]
                per = {}
                for view in range(11, 16):
                    v = sum(scene.patch(state, s, *args, extra=extra + "#define RING_VIEW\n", ring_view=view, **common)[0] for s in "FG")
                    k = view - 11
                    rk = (r_per[:, :, k] if k < 4 else r_per[:, :, 4:].sum(2)) @ LUMA
                    vl = v @ LUMA
                    per[f"crossing {k + 1}{'+' if k == 4 else ''}"] = dict(
                        flux_bias=float(vl.sum() / rk.sum() - 1) if rk.sum() > 0 else None,
                        worst_pixels_abs_err_share=float(np.abs(vl.ravel()[worst] - rk.ravel()[worst]).sum()
                                                         / max(1e-30, np.abs(img @ LUMA - r_img @ LUMA).ravel()[worst].sum())))
                e = dict(codes_max=float(codes.max()), codes_p99=float(np.percentile(codes, 99)),
                         worst_rows_cols=[list(map(int, np.unravel_index(i, codes.shape))) for i in worst[-5:]], per_crossing=per)
                out[f"{n[0]}x{n[1]} {label}"] = e
                print(name, n, label, json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in e.items() if k != "per_crossing"}),
                      json.dumps({k: {a: (round(b, 3) if b is not None else None) for a, b in v.items()} for k, v in per.items()}), flush=True)
        orbit_table.TABLE["delta_max"] = 0.05
        (CANDS.parent / "compare").mkdir(exist_ok=True)
        (CANDS.parent / "compare" / f"diagnose-{name}.json").write_text(json.dumps(out, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    main(*sys.argv[1:2])
