"""RING-01/03 sections 15-16: native 8K frames with table geometry, against exact reference crops.

tools/ring02_frames.py's machinery (one process per 8K render; disk light alone at shutter 0 in two 32 x 32 crops at
the critical curve's equator crossings; the normal view at production shutter and schedule, timed), with:
  final-exact   point-strip + line-emission-x-exact
  xg            point-strip + line-emission-xg-exact (RK4 graded, the RING-01/02 candidate)
  xgt           the same with the orbit table for escaping graded sub-samples (H3)
  xgt-q         32 x 8 graded sub-samples per S1 sample, table
  xgt-qq        64 x 16, table
States: 14 r_g, photon-sphere vicinity, horizon, 1 r_g, film end. Reference crops: RING-01/02's, and the film end's
computed here. Table statistics (tables built, CPU and upload seconds) are recorded with every render.
Run from the project venv: python tools/ring03_frames.py [state ...]
"""
from dataclasses import replace
import json
from multiprocessing import Pool
import os
import shutil
import subprocess
import sys
import time

for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "1")

import numpy as np
from PIL import Image

import ring02_frames as F

OUT = F.OUT.parents[1] / "03" / "frames"
STATES = ("cut-14rg", "photon-sphere", "horizon", "interior", "end")
CONFIGS = {"final-exact": "line-emission-x-exact", "xg": "line-emission-xg-exact", "xgt": "line-emission-xgt-exact",
           "xgt-q": "line-emission-xgt-q-exact", "xgt-qq": "line-emission-xgt-qq-exact"}


def render(name, config, mode):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = F.film_time(name)
    cfg = replace(PRESETS["D09-S1-R3"], width=F.W, height=F.H, lens_footprint="point-strip", lens_disk=CONFIGS[config])
    if mode == "disk":
        cfg = replace(cfg, shutter_degrees=0.0, field_reuse="exact", ring_view="disk")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        began = time.perf_counter()
        r.render(t, shot)                                    # cold: shader compile, field, tables
        cold = time.perf_counter() - began
        stats_cold = dict(getattr(r, "orbit_table_stats", {}))
        began = time.perf_counter()
        rgb, meta = r.render(t, shot)
        wall = time.perf_counter() - began
        state = r.state(t)
        out = {"wall_s": wall, "cold_wall_s": cold, "table_stats_cold": stats_cold, "observer_radius": state["observer_radius"],
               "temporal_samples": meta["temporal_samples"], "renderer": meta["renderer"], "timing": meta["timing"]}
        tag = f"{name}-{config}-{mode}"
        boxes = F.crops(state["observer_radius"])
        if mode == "disk":
            lin = r.scene_linear(t, shot)[::-1] / (2.0 ** cfg.exposure)
            out["finite"] = bool(np.isfinite(lin).all())
            np.savez_compressed(OUT / f"{tag}.npz", **{k: lin[r0:r0 + F.P, c0:c0 + F.P] for k, (c0, r0) in boxes.items()})
        else:
            Image.fromarray(rgb).resize((1920, 960), Image.LANCZOS).save(OUT / f"{tag}-1920.jpg", quality=92)
            c0, r0 = boxes["right"]
            row = F.H - (r0 + F.P // 2)
            Image.fromarray(rgb[max(0, row - 270):row + 270, max(0, c0 - 472):c0 + 488]).save(OUT / f"{tag}-crop.png")
        (OUT / f"{tag}.json").write_text(json.dumps(out, indent=1))
        print(tag, f"{wall:.1f}s (cold {cold:.1f}s)", flush=True)
    finally:
        r.close()


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names or STATES:
        for config in CONFIGS:
            for mode in ("disk", "display"):
                if not (OUT / f"{name}-{config}-{mode}.json").exists():
                    subprocess.run([sys.executable, __file__, "--render", name, config, mode], check=True)
        src = F.OUT / f"{name}-reference.npz"
        if src.exists() and not (OUT / src.name).exists():
            shutil.copy(src, OUT / src.name)
        if not (OUT / f"{name}-reference.npz").exists():
            F.OUT = OUT
            with Pool(6) as pool:
                F.reference(name, pool)
        print(name, "done", flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(*sys.argv[2:5])
    else:
        main(sys.argv[1:])
