"""RING-01/02 sections 12 and 16: native 8K frames of the candidates, and exact reference crops.

For each state (film clock, yaw 0, equirectangular 7680 x 3840) and configuration, rendered one process per 8K
render (tools/ring01_frames.py's rule for this 4 GB GPU):
  display   the normal view, production shutter and schedule: the frame (1920 x 960 JPEG), native crops at the
            critical curve's right equator crossing, and the wall-clock time
  disk      the disk light alone (ring_view disk, scene-linear, shutter 0, field at the exact disk time): two
            32 x 32 crops at the curve's equator crossings
The reference (tools/ring02_reference.py on the equirectangular crop, the complete D09 field with frequency
factors) is computed for the same crops and actual state. Configurations: final-exact (point-strip +
line-emission-x-exact), xg (point-strip + line-emission-xg-exact: samples in the third-order band at 32 x 2 graded
sub-samples per S1 sample), xg-fine (line-emission-xg-fine-exact: 64 x 4).
Run from the project venv: python tools/ring02_frames.py [state ...]
"""
from dataclasses import replace
import json
from multiprocessing import Pool
import os
import subprocess
import sys
import time

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np
from PIL import Image

from ring02_patchref import OUT as REFS, end_state, row_records

ROOT = REFS.parents[4]
sys.path.insert(0, str(ROOT))
OUT = REFS.parent / "frames"
W, H, P = 7680, 3840, 32
STATES = ("cut-14rg", "photon-sphere", "horizon", "interior")
# "graded"/"graded-128" outputs from before the parent-footprint sky (every sub-sample re-integrated the sky) are
# kept beside these for their timing; "xg"/"xg-fine" are the current modes.
CONFIGS = {"final-exact": ("point-strip", "line-emission-x-exact"), "xg": ("point-strip", "line-emission-xg-exact"),
           "xg-fine": ("point-strip", "line-emission-xg-fine-exact")}


def crops(r_obs):
    """Crop origins (c0, r0 from the bottom) with the critical curve 8 pixels in from the captured side."""
    import ring02_orbit as orb
    lon_c = np.pi - orb.critical_alpha(r_obs)
    right = int(round((lon_c / (2 * np.pi) + 0.5) * W))
    left = int(round((-lon_c / (2 * np.pi) + 0.5) * W))
    return {"right": (right - 8, H // 2 - P // 2), "left": (left - P + 8, H // 2 - P // 2)}


def film_time(name):
    from lens02_frames import states
    return 300.0 if name == "end" else states()[name]


def render(name, config, mode):
    """Child process: one 8K render, outputs saved under OUT."""
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    sky, disk = CONFIGS[config]
    t = film_time(name)
    cfg = replace(PRESETS["D09-S1-R3"], width=W, height=H, lens_footprint=sky, lens_disk=disk)
    if mode == "disk":
        cfg = replace(cfg, shutter_degrees=0.0, field_reuse="exact", ring_view="disk")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)                                   # warm (shader compile, field)
        began = time.perf_counter()
        rgb, meta = r.render(t, shot)
        wall = time.perf_counter() - began
        state = r.state(t)
        out = {"wall_s": wall, "observer_radius": state["observer_radius"], "disk_time": state["disk_time"],
               "temporal_samples": meta["temporal_samples"], "renderer": meta["renderer"], "timing": meta["timing"]}
        tag = f"{name}-{config}-{mode}"
        boxes = crops(state["observer_radius"])
        if mode == "disk":
            lin = r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure)       # bottom-up rows, exposure removed
            arrays = {k: lin[r0:r0 + P, c0:c0 + P] for k, (c0, r0) in boxes.items()}
            out["finite"] = bool(np.isfinite(lin).all())
            np.savez_compressed(OUT / f"{tag}.npz", **arrays)
        else:
            Image.fromarray(rgb).resize((1920, 960), Image.LANCZOS).save(OUT / f"{tag}-1920.jpg", quality=92)
            c0, r0 = boxes["right"]
            row = H - (r0 + P // 2)
            Image.fromarray(rgb[max(0, row - 270):row + 270, max(0, c0 - 480 + 8):c0 + 480 + 8]).save(OUT / f"{tag}-crop.png")
        (OUT / f"{tag}.json").write_text(json.dumps(out, indent=1))
        print(tag, f"{wall:.1f}s", flush=True)
    finally:
        r.close()


def reference(name, pool):
    """Reference crops for the state (complete D09 field, frequency factors), disk light alone."""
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
        for key, (c0, r0) in crops(r_obs).items():
            img = np.zeros((P, P, 3))
            jobs = [(r_obs, (W, H, c0, r0), None, P, j, "standard") for j in range(P)]
            for j, groups, _ in pool.imap_unordered(row_records, jobs):
                for k, rec in groups.items():
                    if k == 0:
                        continue
                    pix = rec["pixel"].astype(int)
                    e = emission(state, "F", rec["point"].astype(float), rec["radius"].astype(float)) \
                        + emission(state, "G", rec["point"].astype(float), rec["radius"].astype(float))
                    np.add.at(img[j], pix, rec["weight"][:, None] * rr.shifted(e, rec["g"].astype(float)))
            result[key] = img
        np.savez_compressed(OUT / f"{name}-reference.npz", **result, observer_radius=r_obs)
    finally:
        emission.close()
        scene.close()


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names or STATES:
        for config in CONFIGS:
            for mode in ("disk", "display"):
                if (OUT / f"{name}-{config}-{mode}.json").exists():
                    continue
                subprocess.run([sys.executable, __file__, "--render", name, config, mode], check=True)
        if not (OUT / f"{name}-reference.npz").exists():
            with Pool(6) as pool:
                reference(name, pool)
        print(name, "done", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(*sys.argv[2:5])
    else:
        main(sys.argv[1:])
