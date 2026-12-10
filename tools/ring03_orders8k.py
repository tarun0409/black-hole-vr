"""RING-01/03 section 16: per-crossing accuracy at native 8K.

The two 32 x 32 critical-curve crops of tools/ring03_frames.py (equator crossings, disk light alone, shutter 0, field
at the exact disk time), rendered per image order with the production ring views order-3, order-4 and order-5+
(one process per render), against reference crops split by crossing (the same float64 reference integral as
tools/ring02_frames.reference, crossings kept apart). Per crossing: crop flux bias, relative pixel error p95/p99
over pixels above 1% of the crossing's reference maximum, and missing-image pixels (reference above 1% of its
maximum, render below 1% of the reference value).
--fine <state>: the same reference at the "fine" quadrature (twice the nodes per decade and across the pixel), to
check that the standard references resolve crossings 5+; every configuration is re-scored against it.
Run from the project venv: python tools/ring03_orders8k.py [state ...] | --fine <state>
"""
from dataclasses import replace
import json
from multiprocessing import Pool
import os
import subprocess
import sys

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np

import ring02_frames as F
from ring02_patchref import end_state, row_records
from ring03_frames import CONFIGS as ALL, OUT as FRAMES, STATES

OUT = FRAMES.parent / "orders8k"
CONFIGS = ("final-exact", "xg", "xgt", "xgt-qq")
VIEWS = ("order-3", "order-4", "order-5+")


def render(name, config, view):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = F.film_time(name)
    cfg = replace(PRESETS["D09-S1-R3"], width=F.W, height=F.H, lens_footprint="point-strip", lens_disk=ALL[config],
                  shutter_degrees=0.0, field_reuse="exact", ring_view=view)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)
        lin = r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure)
        boxes = F.crops(r.state(t)["observer_radius"])
        np.savez_compressed(OUT / f"{name}-{config}-{view}.npz",
                            **{k: lin[r0:r0 + F.P, c0:c0 + F.P] for k, (c0, r0) in boxes.items()})
        print(name, config, view, flush=True)
    finally:
        r.close()


def reference(name, pool, quality="standard", suffix=""):
    """Reference crops per crossing (keys left-k, right-k)."""
    import ring02_reference as rr
    from lens03_disk import DiskScene
    from ring02_emission import Emission
    from lens02_frames import states
    scene = DiskScene()
    emission = Emission(scene)
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        r_obs = float(state["observer_radius"])
        result = {}
        for key, (c0, r0) in F.crops(r_obs).items():
            img = np.zeros((rr.KMAX, F.P, F.P, 3))
            jobs = [(r_obs, (F.W, F.H, c0, r0), None, F.P, j, quality) for j in range(F.P)]
            for j, groups, _ in pool.imap_unordered(row_records, jobs):
                for k, rec in groups.items():
                    if k == 0:
                        continue
                    pix = rec["pixel"].astype(int)
                    e = emission(state, "F", rec["point"].astype(float), rec["radius"].astype(float)) \
                        + emission(state, "G", rec["point"].astype(float), rec["radius"].astype(float))
                    np.add.at(img[k - 1, j], pix, rec["weight"][:, None] * rr.shifted(e, rec["g"].astype(float)))
            for k in range(rr.KMAX):
                result[f"{key}-{k + 1}"] = img[k]
        np.savez_compressed(OUT / f"{name}-reference-orders{suffix}.npz", **result, observer_radius=r_obs)
    finally:
        emission.close()
        scene.close()


def score(name, suffix=""):
    from ring02_compare import LUMA
    ref = np.load(OUT / f"{name}-reference-orders{suffix}.npz")
    kmax = max(int(k.split("-")[1]) for k in ref.files if k.startswith("left-"))
    out = {}
    for config in CONFIGS:
        for view, ks in zip(VIEWS, ((3,), (4,), tuple(range(5, kmax + 1)))):
            img = np.load(OUT / f"{name}-{config}-{view}.npz")
            errs, fi, fr, missing, present = [], 0.0, 0.0, 0, 0
            for side in ("left", "right"):
                rl = sum(ref[f"{side}-{k}"] for k in ks) @ LUMA
                il = img[side] @ LUMA
                fi += il.sum()
                fr += rl.sum()
                if rl.max() <= 0:
                    continue
                mask = rl > 0.01 * rl.max()
                present += int(mask.sum())
                missing += int((mask & (il < 0.01 * rl)).sum())
                errs.append(np.abs(il[mask] - rl[mask]) / rl[mask])
            e = np.concatenate(errs) if errs else np.zeros(1)
            out[f"{config} {view}"] = dict(flux_bias=float(fi / fr - 1) if fr > 0 else None, pixel_p95=float(np.percentile(e, 95)),
                                           pixel_p99=float(np.percentile(e, 99)), missing_pixels=missing, image_pixels=present)
    return out


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "orders8k.json"
    result = json.loads(path.read_text()) if path.exists() else {}
    for name in names or STATES:
        for config in CONFIGS:
            for view in VIEWS:
                if not (OUT / f"{name}-{config}-{view}.npz").exists():
                    subprocess.run([sys.executable, __file__, "--render", name, config, view], check=True)
        if not (OUT / f"{name}-reference-orders.npz").exists():
            with Pool(6) as pool:
                reference(name, pool)
        result[name] = score(name)
        path.write_text(json.dumps(result, indent=1))
        for k, v in result[name].items():
            print(name, k, json.dumps({a: (round(b, 4) if isinstance(b, float) else b) for a, b in v.items()}), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(*sys.argv[2:5])
    elif len(sys.argv) > 2 and sys.argv[1] == "--fine":
        state = sys.argv[2]
        if not (OUT / f"{state}-reference-orders-fine.npz").exists():
            with Pool(6) as pool:
                reference(state, pool, "fine", "-fine")
        fine = score(state, "-fine")
        path = OUT / "orders8k-fine.json"
        out = json.loads(path.read_text()) if path.exists() else {}
        out[state] = fine
        path.write_text(json.dumps(out, indent=1))
        a, b = np.load(OUT / f"{state}-reference-orders.npz"), np.load(OUT / f"{state}-reference-orders-fine.npz")
        from ring02_compare import LUMA
        for ks, label in (((3,), "crossing 3"), ((4,), "crossing 4"), (tuple(range(5, 11)), "crossing 5+")):
            sa = sum(sum(a[f"{side}-{k}"] for k in ks) @ LUMA for side in ("left", "right"))
            sb = sum(sum(b[f"{side}-{k}"] for k in ks) @ LUMA for side in ("left", "right"))
            m = sb > 0.01 * sb.max()
            print(state, label, "standard vs fine: flux", f"{sa.sum() / sb.sum() - 1:+.4f}",
                  "pixel p95", f"{np.percentile(np.abs(sa[m] - sb[m]) / sb[m], 95):.4f}", flush=True)
        for k, v in fine.items():
            print(state, "vs fine", k, json.dumps({a2: (round(b2, 4) if isinstance(b2, float) else b2) for a2, b2 in v.items()}), flush=True)
    else:
        main(sys.argv[1:])
