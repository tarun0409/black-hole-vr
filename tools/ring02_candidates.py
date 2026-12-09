"""RING-01/02 experiment R4 and candidate selection: GPU integration methods on the reference patches.

Every image is a 32 x 32 patch at the 8K pitch rendered by tools/lens03_disk.DiskScene (the production shader,
disk only: uniform sky 0), for the sources of tools/ring02_patchref.py with frequency factors off, and the D09
channels F and G also with them on (H = F + G). Methods (rays per pixel n_x x n_y; x is the patch's alpha axis):
  production            production disk path, S1 (2 x 2)
  economical[-exact]    line-emission[-exact], S1
  iso-K                 line-emission-exact at 2K x 2K (K x K per S1 sample), K = 2, 4, 8, 16, 32
  aniso-AxB             line-emission-exact at A x B (anisotropic sub-footprints along alpha)
  point-2048x8          thin rays (production disk, footprints far below a texel), the RING-01/01 reference type
  graded-AxB            line-emission-exact at A x B, the A sub-samples along x graded geometrically in distance
                        from the critical point (R3 on the GPU: cells from 1e-3 px outwards, seven eighths of them
                        on the escaping side where the higher-order images are, each sub-sample's
                        footprint its own cell, results weighted by cell width)
and the S1 probe of line-emission-exact (kappa_alpha, kappa_psi, order, edge straddle). Emulated from these:
  final[-exact]         the two-pass configuration: S1, flagged pixels (kappa > 0.03 or straddle > 0.02)
                        replaced by 4 x 4 per S1 sample (8 x 8 per pixel), as RING-01/01
and the adaptive rules of tools/ring02_compare.py. Per-crossing images (ring_view) for selected methods.
Run from the project venv: python tools/ring02_candidates.py <state> <patch>
"""
import json
import sys
import time

import numpy as np

from lens02_footprint import frame
from lens02_frames import states
from lens03_disk import PITCH, DiskScene
from ring02_patchref import OUT as REFS, end_state, patch_definition
import ring02_orbit as orb

OUT = REFS.parent / "candidates"
SOURCES = "ACDEBFG"
ISO = (2, 3, 4, 6, 8, 16, 32)
ANISO = ((16, 2), (32, 2), (64, 2), (128, 4), (256, 4), (512, 8))
GRADED = ((32, 2), (64, 4), (128, 4), (128, 8), (256, 8), (256, 16))
ORDER_METHODS = ("production", "economical-exact", "iso-4", "iso-16", "aniso-128x4", "graded-128x4")


def method_args():
    m = {"production": dict(), "economical": dict(disk="line-emission"),
         "economical-exact": dict(disk="line-emission-exact"),
         "economical-8x8": dict(disk="line-emission", n=(8, 8))}
    for k in ISO:
        m[f"iso-{k}"] = dict(disk="line-emission-exact", n=(2 * k, 2 * k))
    for a, b in ANISO:
        m[f"aniso-{a}x{b}"] = dict(disk="line-emission-exact", n=(a, b))
    m["point-2048x8"] = dict(n=(2048, 8), jitter=11.0)
    for a, b in GRADED:
        m[f"graded-{a}x{b}"] = dict(disk="line-emission-exact", n=(a, b), graded=True)
    return m


def main(name, label):
    OUT.mkdir(parents=True, exist_ok=True)
    defn = patch_definition(name, label)
    scene = DiskScene()
    images, times = {}, {}
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        d, ea, ep = frame(np.array(defn["alpha"]), np.array(defn["psi"]))
        args = (d, ea * PITCH, ep * PITCH)
        alpha_c = orb.critical_alpha(float(state["observer_radius"]))
        _, probe = scene.patch(state, "A", *args, disk="line-emission-exact", probe=True, geometry_only=True)
        images["probe"] = probe
        for source in SOURCES:
            for freq in ((False, True) if source in "FG" else (False,)):
                tag = f"{source}-{'freq' if freq else 'nofreq'}"
                for method, kw in method_args().items():
                    began = time.perf_counter()
                    if kw.get("graded"):
                        kw = dict(kw, graded=(alpha_c, 1e-3))
                    images[f"{method}|{tag}"] = scene.patch(state, source, *args, geometry_only=not freq, **kw)[0]
                    times[method] = times.get(method, 0.0) + time.perf_counter() - began
                    if method in ORDER_METHODS and (source == "A" or freq):
                        for view in range(11, 16):
                            images[f"{method}|{tag}|order-{view - 10}"] = scene.patch(
                                state, source, *args, geometry_only=not freq, extra="#define RING_VIEW\n",
                                ring_view=view, **kw)[0]
                print(name, label, tag, f"{sum(times.values()):.0f}s", flush=True)
        meta = dict(state=name, patch=label, observer_radius=float(state["observer_radius"]), alpha=defn["alpha"],
                    psi=defn["psi"], seconds_by_method=times)
        np.savez_compressed(OUT / f"{name}-{label}.npz", **{k: v.astype(np.float32) for k, v in images.items()},
                            meta=json.dumps(meta))
    finally:
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
