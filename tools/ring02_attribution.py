"""RING-01/02 section 12: flicker attribution by component at the critical curve.

Same strips, frames and actual states as tools/ring02_motion.py (rows 14-17 of each third-order patch, 12 frames at
60 FPS on the film clock). Each component is measured on its own, as E_t = I_t - R_t and its frame-to-frame change:
  crossing 3, 4, 5+   the disk light of each crossing (complete D09 field, frequency factors) against the
                      boundary-aware reference's per-crossing light (exact)
  stars, diffuse      the production lens sky (point footprint) with only its point stars or only its diffuse
                      layer, the disk dark but opaque, against the same at 16 x 16 rays per pixel (the sky is
                      I2's accepted model; no float64 reference of it exists)
for final-exact (S1, flagged pixels at 4 x 4 per S1 sample) and graded sub-sampling (128 x 8 per pixel).
Masks are per frame and per component: the pixels where the reference (or control) component is non-zero.
Run from the project venv: python tools/ring02_attribution.py [state ...]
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
from ring02_motion import EXPOSURE, FRAMES, ROWS, row_nodes
from ring02_patchref import OUT as REFS, patch_definition

OUT = REFS.parent / "motion"
STATES = ("cut-14rg", "photon-sphere", "horizon", "interior")
GROUPS = {"crossing 3": [3], "crossing 4": [4], "crossing 5+": list(range(5, rr.KMAX + 1))}


def reference_orders(pool, emission, state, defn):
    r_obs = float(state["observer_radius"])
    per = np.zeros((len(ROWS), 32, rr.KMAX, 3))
    jobs = [(r_obs, defn["alpha"], defn["psi"], j, False) for j in ROWS]
    for j, groups in pool.imap_unordered(row_nodes, jobs):
        row = ROWS.index(j)
        for k, rec in groups.items():
            if k == 0:
                continue
            pix = rec["pixel"].astype(int)
            e = emission(state, "F", rec["point"], rec["radius"]) + emission(state, "G", rec["point"], rec["radius"])
            np.add.at(per[row, :, k - 1], pix, rec["weight"][:, None] * rr.shifted(e, rec["g"]))
    return {name: per[:, :, [k - 1 for k in ks]].sum(2) for name, ks in GROUPS.items()}


def main(names):
    from lens02_footprint import frame
    from lens02_frames import states
    from lens03_disk import PITCH, DiskScene
    from ring01_pixels import display
    from ring02_emission import Emission
    import ring02_orbit as orb
    path = OUT / "attribution.json"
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
                    refs = reference_orders(pool, emission, state, defn)
                    _, probe = scene.patch(state, "A", *args, disk="line-emission-exact", probe=True, geometry_only=True)
                    flag = ((np.maximum(probe[..., 0], probe[..., 1]) > 0.03) | (probe[..., 3] > 0.02))[rows]
                    data = {f"ref {k}": v for k, v in refs.items()}
                    views = {"crossing 3": [13], "crossing 4": [14], "crossing 5+": [15]}
                    for method, kw in (("s1", dict(disk="line-emission-exact")), ("iso-4", dict(disk="line-emission-exact", n=(8, 8))),
                                       ("graded", dict(disk="line-emission-exact", n=(128, 8), graded=(ac, 1e-3)))):
                        for comp, vs in views.items():
                            img = 0.0
                            for s in "FG":
                                for v in vs:
                                    img = img + scene.patch(state, s, *args, extra="#define RING_VIEW\n", ring_view=v, **kw)[0]
                            data[f"{method} {comp}"] = img[rows]
                    for comp in views:
                        data[f"final-exact {comp}"] = np.where(flag[..., None], data[f"iso-4 {comp}"], data[f"s1 {comp}"])
                    for sky in ("stars", "diffuse"):
                        for method, kw in (("s1", {}), ("control", dict(n=(16, 16)))):
                            data[f"{method} {sky}"] = scene.patch(state, "A", *args, sky=f"lens:{sky}", luminosity=0.0, geometry_only=False,
                                                                  disk="line-emission-exact", **kw)[0][rows]
                    for k, v in data.items():
                        seq.setdefault(k, []).append(v)
                    print(name, "frame", f, f"{time.perf_counter() - began:.0f}s", flush=True)
                seq = {k: np.array(v) for k, v in seq.items()}
                entry = {}
                for comp in list(GROUPS) + ["stars", "diffuse"]:
                    ref = lum(seq[f"ref {comp}"] if comp in GROUPS else seq[f"control {comp}"])
                    mask = ref > 1e-6 * max(ref.max(), 1e-30)
                    rc = display(ref * EXPOSURE)
                    e = {"legitimate change (codes) max": float(np.abs(np.diff(rc, axis=0)).max())}
                    for method in (("final-exact", "graded") if comp in GROUPS else ("s1",)):
                        img = lum(seq[f"{method} {comp}"])
                        ec = display(img * EXPOSURE) - rc
                        fl = np.abs(np.diff(ec, axis=0))
                        m2 = mask[1:] | mask[:-1]
                        e[method] = dict(codes_error_max=float(np.abs(ec).max()),
                                         codes_flicker_p99=float(np.percentile(fl[m2], 99)) if m2.any() else 0.0,
                                         codes_flicker_max=float(fl.max()),
                                         flux_bias=float(img.sum() / max(ref.sum(), 1e-30) - 1))
                    entry[comp] = e
                results[name] = entry
                path.write_text(json.dumps(results, indent=1))
                print(name, json.dumps({c: {m: (round(v["codes_flicker_max"], 1) if isinstance(v, dict) else v) for m, v in e.items()} for c, e in entry.items()}), flush=True)
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:])
