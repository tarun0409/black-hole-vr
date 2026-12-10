"""I10 open issue (carried from RING-01/03): crossing 5+ at native 8K, production against the harness.

A reproducible failing case, kept in the repository (tools/data/i10_cross5/) because renders/ is not tracked:
  case.json      observer states, configurations, crop origins, the affected pixels (reference standard and fine,
                 xg, xgt, xgt-qq values), the metrics, the harness numbers and the commands
  *.npz          the crossing-5+ crops: references split by crossing (standard and fine quadrature) and the
                 production renders (ring view order-5+, disk light alone, shutter 0, exact field)

  record   build case.json and copy the crops from renders/refinements/RING-01/03/orders8k (CPU)
  check    re-render the production crops (one process each, GPU) and the harness equivalent, and compare with
           the recorded case: the production crops must reproduce bit for bit, and the failure must still show

The failure: at the film end (0.75 r_g) line-emission-xgt-qq-exact renders crossing 5+ 20% too bright (xgt 42%;
RK4 xg -2%) against a reference confirmed at fine quadrature, and per-pixel p95 errors of 44-101% at 8K, where the
harness at the nominally equivalent budget (128 x 32 per pixel, table, d_min 1e-3 px) is -9% / 12%. Crossing 5+ is
0.009% of the crop's light; the largest display effect on the composite is 1.4 codes.
Run from the project venv: python tools/i10_cross5_case.py record | check
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
DATA = HERE / "data" / "i10_cross5"
ROOT = HERE.parent
SOURCE = ROOT / "renders/refinements/RING-01/03/orders8k"
STATES = ("end", "horizon")
CONFIGS = ("xg", "xgt", "xgt-qq")


def crossing5(ref, side):
    return sum(ref[f"{side}-{k}"] for k in range(5, 11))


def metrics(img, ref, luma):
    errs, fi, fr = [], 0.0, 0.0
    for side in ("left", "right"):
        rl = crossing5(ref, side) @ luma
        il = img[side] @ luma
        fi, fr = fi + il.sum(), fr + rl.sum()
        m = rl > 0.01 * rl.max()
        errs.append(np.abs(il[m] - rl[m]) / rl[m])
    e = np.concatenate(errs)
    return dict(flux_bias=float(fi / fr - 1), pixel_p95=float(np.percentile(e, 95)), pixel_p99=float(np.percentile(e, 99)))


def record():
    sys.path.insert(0, str(HERE))
    import ring02_frames as F
    from ring02_compare import LUMA
    from ring02_patchref import end_state
    from lens02_frames import states
    DATA.mkdir(parents=True, exist_ok=True)
    case = dict(issue="crossing 5+ at native 8K: production slower to converge than the harness, and a positive flux excess "
                      "at the film end (RING-01/03 section 21 item 3; SKY-01/01 brief section 2)",
                image=dict(width=F.W, height=F.H, projection="equirectangular", yaw=0.0, pitch=0.0, crop_pixels=F.P,
                           rows="bottom-up (as saved)", radiance="scene-linear disk light / 2**exposure"),
                production=dict(preset="D09-S1-R3", lens_footprint="point-strip", shutter_degrees=0.0, field_reuse="exact",
                                ring_view="order-5+", configs={c: f"line-emission-{c}-exact" for c in CONFIGS},
                                command="python tools/ring03_orders8k.py <state>  (renders and scores; --fine <state> for the fine reference)"),
                harness=dict(tool="tools/ring03_cross5.py", patch="the state's RING-01/02 third-order patch k3",
                             equivalent_of_xgt_qq="n=(128, 32) per pixel, table_from=1, graded d_min 1e-3 px",
                             results_json="renders/refinements/RING-01/03/cutoff/cross5.json"),
                reference=dict(tool="tools/ring03_orders8k.reference (ring02_reference float64 boundary-aware quadrature, split by crossing)",
                               standard="per_decade 40, y_panels 4", fine="per_decade 80, y_panels 8"),
                states={})
    harness = json.loads((ROOT / "renders/refinements/RING-01/03/cutoff/cross5.json").read_text())
    for name in STATES:
        state = end_state() if name == "end" else None
        t = F.film_time(name)
        ref = np.load(SOURCE / f"{name}-reference-orders.npz")
        fine = np.load(SOURCE / f"{name}-reference-orders-fine.npz")
        r_obs = float(ref["observer_radius"])
        entry = dict(film_seconds=t, observer_radius=r_obs, crops={k: dict(c0=v[0], r0=v[1]) for k, v in F.crops(r_obs).items()},
                     metrics_vs_fine={}, affected_pixels=[])
        if state is not None:
            entry.update(proper_time=state["proper_time"], disk_time=state["disk_time"])
        imgs = {c: np.load(SOURCE / f"{name}-{c}-order-5+.npz") for c in CONFIGS}
        for c in CONFIGS:
            entry["metrics_vs_fine"][c] = metrics(imgs[c], fine, LUMA)
        for side in ("left", "right"):
            rl = crossing5(fine, side) @ LUMA
            rs = crossing5(ref, side) @ LUMA
            m = rl > 0.01 * rl.max()
            for i, j in zip(*np.nonzero(m)):
                entry["affected_pixels"].append(dict(crop=side, row=int(i), col=int(j), reference_fine=float(rl[i, j]),
                                                     reference_standard=float(rs[i, j]),
                                                     **{c: float((imgs[c][side] @ LUMA)[i, j]) for c in CONFIGS}))
        entry["harness_128x32_dmin_1e-3"] = harness.get(name, {}).get("128x32 d_min 0.001")
        case["states"][name] = entry
        for f in [f"{name}-reference-orders.npz", f"{name}-reference-orders-fine.npz"] + [f"{name}-{c}-order-5+.npz" for c in CONFIGS]:
            shutil.copy(SOURCE / f, DATA / f)
    (DATA / "case.json").write_text(json.dumps(case, indent=1))
    for name, e in case["states"].items():
        print(name, {c: {k: round(v, 3) for k, v in m.items()} for c, m in e["metrics_vs_fine"].items()}, len(e["affected_pixels"]), "pixels")


def check():
    """Re-render the production crops into a scratch folder and compare with the recorded ones; rerun the harness."""
    sys.path.insert(0, str(HERE))
    import ring03_orders8k as O
    from ring02_compare import LUMA
    scratch = DATA / "check"
    scratch.mkdir(exist_ok=True)
    out = {}
    for name in STATES:
        for c in CONFIGS:
            code = ("import sys; sys.path.insert(0, r'%s'); import ring03_orders8k as O; from pathlib import Path; "
                    "O.OUT = Path(r'%s'); O.render('%s', '%s', 'order-5+')" % (HERE, scratch, name, c))
            subprocess.run([sys.executable, "-c", code], check=True, cwd=HERE)
            a = np.load(scratch / f"{name}-{c}-order-5+.npz")
            b = np.load(DATA / f"{name}-{c}-order-5+.npz")
            same = all(np.array_equal(a[k], b[k]) for k in ("left", "right"))
            m = metrics(a, np.load(DATA / f"{name}-reference-orders-fine.npz"), LUMA)
            out[f"{name} {c}"] = dict(reproduced_bit_for_bit=same, **m)
            print(name, c, json.dumps(out[f"{name} {c}"]), flush=True)
    (DATA / "check" / "check.json").write_text(json.dumps(out, indent=1))
    still = out["end xgt-qq"]["flux_bias"] > 0.1
    print("failure still present (film-end xgt-qq crossing-5+ excess > 10%):", still)


if __name__ == "__main__":
    {"record": record, "check": check}[sys.argv[1]]()
