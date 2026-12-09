"""RING-01/02: boundary-aware reference integrals (tools/ring02_reference.py) for whole patches and all sources.

Geometry is source-independent, so CPU worker processes build each pixel row's quadrature nodes and their
source-independent data once (no GPU in the workers); this process then evaluates the rest-frame emission of
every source at those nodes on the GPU (tools/ring02_emission.py) and accumulates, per pixel, the disk radiance
of each crossing with frequency factors off and on, and the sky's weight (radiance for a uniform sky of 1).

Sources (tools/lens03_disk.py letters; the RING-01/02 brief's letters in brackets): A uniform opaque disk [A],
C smooth radial gradient [B], D radial and azimuthal analytic structure [C], E narrow filaments [D], B sharp
annuli (extra narrow structure), F D09 broad [E], G D09 intermittent [F]; the complete D09 field H [G] is F + G
exactly (the mapping is linear in the two channels at a fixed temperature factor), so it is formed as the sum.

Patches: LENS-01/03's (renders/refinements/LENS-01/03/references/references.json) for the six film states, and
for the film's last frame (r = 0.75 r_g, the minimum supported interior radius) a k3 patch centred, at the
interior patch's psi, on the third-order image of R = 10 r_g.

Run from the project venv: python tools/ring02_patchref.py <state> <patch> [quality] [workers]
  quality: standard (16 lines per pixel, 1-texel panels, 40 grid points per decade) or fine (32 lines,
  half-texel panels, 80 per decade), for the uncertainty study.
"""
import json
from math import pi
from multiprocessing import Pool
import os

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):   # one core per worker
    os.environ.setdefault(_var, "1")
from pathlib import Path
import sys
import time

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/RING-01/02/references"
OLD = ROOT / "renders/refinements/LENS-01/03/references/references.json"
SOURCES = "ACDEBFG"
QUALITY = {"standard": dict(y_panels=4, per_decade=40, dr_scale=2.0, sky_panels=8),
           "fine": dict(y_panels=8, per_decade=80, dr_scale=1.0, sky_panels=16)}


def end_state():
    sys.path.insert(0, str(ROOT))
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    fall, tl = RadialInfall(60), InfallTimeline(300)
    tau = tl.proper_time_at(300.0, fall)
    return {"film_seconds": 300.0, "proper_time": tau, "observer_radius": fall.radius_at_time(tau), "disk_time": tau / 4.0}


def image_alpha(r_obs, psi, order, radius):
    """Launch angle of the order-k image of a ring of the given radius (escaping side), float64."""
    import ring02_reference as rr
    patch = rr.Patch(0.0, 0.0)
    ref = rr.Reference(r_obs, patch)
    ac = ref.alpha_c
    deltas = -np.geomspace(1e-12, 0.5, 4000)
    r = ref.geometry(ac + deltas, np.full_like(deltas, psi), order)[2][:, order - 1]
    f = r - radius
    i = np.flatnonzero(np.sign(f[:-1]) * np.sign(f[1:]) < 0)[0]
    lo, hi = deltas[i], deltas[i + 1]
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        fm = ref.geometry(np.array([ac + mid]), np.array([psi]), order)[2][0, order - 1] - radius
        if np.sign(fm) == np.sign(f[i]):
            lo = mid
        else:
            hi = mid
    return float(ac + 0.5 * (lo + hi))


def patch_definition(name, label):
    if name == "end":
        old = json.loads(OLD.read_text())["states"]["interior"]["patches"]["k3"]
        r = end_state()["observer_radius"]
        return dict(alpha=image_alpha(r, old["psi"], 3, 10.0), psi=old["psi"])
    p = json.loads(OLD.read_text())["states"][name]["patches"][label]
    return dict(alpha=p["alpha"], psi=p["psi"])


def row_records(args):
    """Worker: the nodes of pixel row j and their source-independent data, grouped by term. The patch is a
    LENS-01/03 patch (alpha, psi) or, when alpha is a tuple, an equirectangular crop (width, height, c0, r0)."""
    r_obs, alpha, psi, pixels, j, quality = args
    import ring02_reference as rr
    patch = rr.EquiPatch(*alpha, pixels=pixels) if isinstance(alpha, tuple) else rr.Patch(alpha, psi, pixels)
    ref = rr.Reference(r_obs, patch)
    groups = {}
    nodes = 0
    for i in range(pixels):
        x, y, w, t = ref.pixel_nodes(i, j, **QUALITY[quality])
        nodes += x.size
        a, p = ref.patch.angles(x, y)
        for k in np.unique(t):
            idx = np.flatnonzero(t == k)
            for c0 in range(0, idx.size, 60000):          # bounded temporaries per worker
                sel = idx[c0:c0 + 60000]
                rec = ref.records(a[sel], p[sel], int(k))
                live = rec["weight"] != 0
                rec = {key: v[live] for key, v in rec.items()}
                rec["weight"] = rec["weight"] * w[sel][live]
                rec["pixel"] = np.full(int(live.sum()), i, np.int16)
                if k > 0:
                    rec["point"] = rec["point"].astype(np.float32)
                    rec["radius"] = rec["radius"].astype(np.float32)
                    rec["g"] = rec["g"].astype(np.float32)
                groups.setdefault(int(k), []).append(rec)
        del x, y, w, t, a, p
    out = {}
    for k, recs in groups.items():
        out[k] = {key: np.concatenate([r[key] for r in recs]) for key in recs[0]}
    return j, out, nodes


def main(name, label, quality="standard", workers=4):
    import ring02_reference as rr
    from lens02_frames import states
    from lens03_disk import DiskScene
    from ring02_emission import Emission
    OUT.mkdir(parents=True, exist_ok=True)
    defn = patch_definition(name, label)
    scene = DiskScene()
    emission = Emission(scene)
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        r_obs = float(state["observer_radius"])
        pixels = 32
        K = rr.KMAX
        disk = {(s, f): np.zeros((pixels, pixels, K, 3)) for s in SOURCES for f in (0, 1)}
        sky = {f: np.zeros((pixels, pixels, 3)) for f in (0, 1)}
        counts = np.zeros((pixels, pixels), np.int64)
        began = time.perf_counter()
        jobs = [(r_obs, defn["alpha"], defn["psi"], pixels, j, quality) for j in range(pixels)]
        total_nodes = 0
        buffered = []

        def flush():
            """Evaluate every source once for all buffered rows (one disk-field switch per source)."""
            if not buffered:
                return
            disk_recs = [(j, k, rec) for j, groups in buffered for k, rec in groups.items() if k > 0]
            sky_recs = [(j, rec) for j, groups in buffered for k, rec in groups.items() if k == 0]
            for j, rec in sky_recs:
                pix = rec["pixel"].astype(int)
                for f in (0, 1):
                    light = rr.shifted(np.ones((pix.size, 3)), rec["g"]) if f else np.ones((pix.size, 3))
                    np.add.at(sky[f], (np.full(pix.size, j), pix), rec["weight"][:, None] * light)
            if disk_recs:
                jj = np.concatenate([np.full(r["pixel"].size, j) for j, _, r in disk_recs])
                kk = np.concatenate([np.full(r["pixel"].size, k - 1) for _, k, r in disk_recs])
                pix = np.concatenate([r["pixel"].astype(int) for _, _, r in disk_recs])
                weight = np.concatenate([r["weight"] for _, _, r in disk_recs])
                point = np.concatenate([r["point"] for _, _, r in disk_recs]).astype(np.float64)
                radius = np.concatenate([r["radius"] for _, _, r in disk_recs]).astype(np.float64)
                g = np.concatenate([r["g"] for _, _, r in disk_recs]).astype(np.float64)
                for s in SOURCES:
                    e = emission(state, s, point, radius)
                    for f in (0, 1):
                        light = rr.shifted(e, g) if f else e
                        np.add.at(disk[(s, f)], (jj, pix, kk), weight[:, None] * light)
                    np.add.at(counts, (jj, pix), 1) if s == SOURCES[0] else None
            buffered.clear()

        with Pool(workers) as pool:
            pending = 0
            for j, groups, nodes in pool.imap_unordered(row_records, jobs):
                total_nodes += nodes
                buffered.append((j, groups))
                pending += nodes
                if pending > 3_000_000:
                    flush()
                    pending = 0
                print(f"  row {j} nodes {nodes} {time.perf_counter() - began:.0f}s", flush=True)
            flush()
        arrays = {f"disk_{s}_{'freq' if f else 'nofreq'}": v.astype(np.float32) for (s, f), v in disk.items()}
        arrays.update({f"sky_{'freq' if f else 'nofreq'}": v.astype(np.float32) for f, v in sky.items()})
        meta = dict(state=name, patch=label, quality=quality, settings=QUALITY[quality], observer_radius=r_obs,
                    disk_time=float(state["disk_time"]), film_seconds=float(state["film_seconds"]), alpha=defn["alpha"],
                    psi=defn["psi"], alpha_c=rr.Reference(r_obs, rr.Patch(0, 0)).alpha_c, nodes=int(total_nodes),
                    seconds=time.perf_counter() - began, sources=SOURCES, kmax=K)
        np.savez_compressed(OUT / f"{name}-{label}-{quality}.npz", **arrays, counts=counts, meta=json.dumps(meta))
        print(name, label, quality, f"{meta['seconds']:.0f}s nodes {total_nodes}", flush=True)
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], *(sys.argv[3:4] or ["standard"]), *([int(sys.argv[4])] if len(sys.argv) > 4 else []))
