"""RING-01/02 section 12: temporal error at the critical curve against exact per-frame references.

The flicker metric of LENS-01/03 and RING-01/01 subtracts a 6 x 6 control, which is not converged for the
third-order image or the edge coverage. Here a strip of each third-order patch (rows 14-17 of the 32 x 32 patch at
the 8K pitch, directions fixed in the observer frame as for a shot of fixed orientation) is followed for 12
consecutive 60 FPS frames on the film clock, and every frame is compared with its own boundary-aware reference
(tools/ring02_reference.py) for the same actual observer state:
  edge     uniform sky 1 through the production lens sky (point footprint), disk emission off: only the
           capture boundary and the disk's coverage move; reference = the exact escaping, transmitted fraction
  disk     disk only (sky 0): source A without frequency factors, and the complete D09 field with them
Methods: production (S1), economical-exact (S1), final-exact (S1 with flagged pixels at 4 x 4 per S1 sample),
and graded sub-sampling (tools/ring02_candidates.py). Per pixel E_t = I_t - R_t, flicker |E_t - E_(t-1)|, beside
the legitimate frame-to-frame change |R_t - R_(t-1)|; scene-linear and display codes (exposure -0.5 EV; for the
edge test a background of 0.25, a mid-grey sky).
Run from the project venv: python tools/ring02_motion.py [state ...]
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
from ring02_patchref import OUT as REFS, QUALITY, end_state, patch_definition

OUT = REFS.parent / "motion"
ROWS = (14, 15, 16, 17)
FRAMES = 12
STATES = ("cut-14rg", "photon-sphere", "horizon", "interior")
EXPOSURE = 2 ** -0.5
SKY_LEVEL = 0.25


def row_nodes(args):
    r_obs, alpha, psi, j, sky_only = args
    ref = rr.Reference(r_obs, rr.Patch(alpha, psi, 32))
    groups = {}
    for i in range(32):
        x, y, w, t = ref.pixel_nodes(i, j, **QUALITY["standard"])
        if sky_only:
            keep = t == 0
            x, y, w, t = x[keep], y[keep], w[keep], t[keep]
        a, p = ref.patch.angles(x, y)
        for k in np.unique(t):
            idx = np.flatnonzero(t == k)
            for c0 in range(0, idx.size, 60000):
                sel = idx[c0:c0 + 60000]
                rec = ref.records(a[sel], p[sel], int(k))
                live = rec["weight"] != 0
                rec = {key: v[live] for key, v in rec.items()}
                rec["weight"] = rec["weight"] * w[sel][live]
                rec["pixel"] = np.full(int(live.sum()), i, np.int16)
                groups.setdefault(int(k), []).append(rec)
    return j, {k: {key: np.concatenate([r[key] for r in v]) for key in v[0]} for k, v in groups.items()}


def reference_strip(pool, emission, state, defn, sky_only):
    """Reference strip (rows, 32, 3): sky weight, disk A without and H with frequency factors."""
    r_obs = float(state["observer_radius"])
    sky = np.zeros((len(ROWS), 32, 3))
    disk = {"A": np.zeros((len(ROWS), 32, 3)), "H": np.zeros((len(ROWS), 32, 3))}
    jobs = [(r_obs, defn["alpha"], defn["psi"], j, sky_only) for j in ROWS]
    for j, groups in pool.imap_unordered(row_nodes, jobs):
        row = ROWS.index(j)
        for k, rec in groups.items():
            pix = rec["pixel"].astype(int)
            if k == 0:
                np.add.at(sky[row], pix, rec["weight"][:, None])
                continue
            e = emission(state, "A", rec["point"], rec["radius"])
            np.add.at(disk["A"][row], pix, rec["weight"][:, None] * e)
            e = emission(state, "F", rec["point"], rec["radius"]) + emission(state, "G", rec["point"], rec["radius"])
            np.add.at(disk["H"][row], pix, rec["weight"][:, None] * rr.shifted(e, rec["g"]))
    return sky, disk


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
                    sky, disk = reference_strip(pool, emission, state, defn, sky_only=False)
                    ac = orb.critical_alpha(float(state["observer_radius"]))
                    frame_data = {"ref edge": sky, "ref A": disk["A"], "ref H": disk["H"]}
                    _, probe = scene.patch(state, "A", *args, disk="line-emission-exact", probe=True, geometry_only=True)
                    flag = (np.maximum(probe[..., 0], probe[..., 1]) > 0.03) | (probe[..., 3] > 0.02)
                    for kind, src, freq, sky_mode, lumi in (("edge", "A", False, "lens:uniform", 0.0), ("A", "A", False, 0.0, None),
                                                           ("H", "FG", True, 0.0, None)):
                        for method, kw in (("production", {}), ("economical-exact", dict(disk="line-emission-exact")),
                                           ("iso-4", dict(disk="line-emission-exact", n=(8, 8))),
                                           ("graded-128x4", dict(disk="line-emission-exact", n=(128, 4), graded=(ac, 1e-4)))):
                            img = 0.0
                            for s in src:
                                img = img + scene.patch(state, s, *args, sky=sky_mode, geometry_only=not freq, luminosity=lumi, **kw)[0]
                            frame_data[f"{kind} {method}"] = img[list(ROWS)]
                        frame_data[f"{kind} final-exact"] = np.where(flag[list(ROWS)][..., None], frame_data[f"{kind} iso-4"],
                                                                     frame_data[f"{kind} economical-exact"])
                    for k, v in frame_data.items():
                        seq.setdefault(k, []).append(v)
                    print(name, "frame", f, f"r={state['observer_radius']:.6f}", f"{time.perf_counter() - began:.0f}s", flush=True)
                seq = {k: np.array(v) for k, v in seq.items()}
                entry = {"observer_radius_first_last": [float(scene.renderer.state(t0)["observer_radius"]),
                                                        float(scene.renderer.state(t0 + (FRAMES - 1) / 60)["observer_radius"])]}
                for kind in ("edge", "A", "H"):
                    ref = lum(seq[f"ref {kind}"])
                    scale = SKY_LEVEL if kind == "edge" else 1.0
                    rc = display(ref * scale * EXPOSURE)
                    motion = np.abs(np.diff(ref, axis=0))
                    entry[kind] = {"legitimate change (linear) p99/max": [float(np.percentile(motion, 99)), float(motion.max())],
                                   "legitimate change (codes) p99/max": [float(np.percentile(np.abs(np.diff(rc, axis=0)), 99)),
                                                                         float(np.abs(np.diff(rc, axis=0)).max())]}
                    for method in ("production", "economical-exact", "final-exact", "graded-128x4"):
                        img = lum(seq[f"{kind} {method}"])
                        err = img - ref
                        fl = np.abs(np.diff(err, axis=0))
                        ec = display(img * scale * EXPOSURE) - rc
                        flc = np.abs(np.diff(ec, axis=0))
                        entry[kind][method] = dict(error_mean=float(np.abs(err).mean()), error_max=float(np.abs(err).max()),
                                                   flicker_p99=float(np.percentile(fl, 99)), flicker_max=float(fl.max()),
                                                   codes_error_max=float(np.abs(ec).max()), codes_flicker_p99=float(np.percentile(flc, 99)),
                                                   codes_flicker_max=float(flc.max()))
                results[name] = entry
                np.savez_compressed(OUT / f"{name}.npz", **{k.replace(' ', '_'): v.astype(np.float32) for k, v in seq.items()})
                path.write_text(json.dumps(results, indent=1))
                print(name, json.dumps({k: {m: (round(v["codes_flicker_max"], 2) if isinstance(v, dict) else v) for m, v in e.items()}
                                        for k, e in entry.items() if isinstance(e, dict)}), flush=True)
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:])
