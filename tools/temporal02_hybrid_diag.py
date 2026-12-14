"""TEMPORAL-01/02: why the in-engine hybrid flag changed a quarter of a full 8K panorama (bright pixels ~0.1% darker) while
flagging 0.03%. Frame 10885 at a reduced width, I6-REF, exact field, 4 samples: exact4 against hybrid (and the range flag
with nothing flagged). Saves the scene-linear accumulation and the display output of each, then compares them outside the flag:
a scene difference locates the fault in the per-sample accumulation, a display-only difference in GL state left for the display.
Run from the project venv: python tools/temporal02_hybrid_diag.py [width] (one renderer per process)"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/hybrid-diag"
FRAMES = (10885, 10886)
CASES = {"exact4": {},
         "hybrid": dict(boundary_refine=8, boundary_flag="hybrid", boundary_k=2.0, boundary_tau=0.05, boundary_bright=10.0),
         "range-none": dict(boundary_refine=8, boundary_flag="range", boundary_tau=1.0e30),
         "hybrid-xf": dict(boundary_refine=8, boundary_flag="hybrid", boundary_k=2.0, boundary_tau=0.05, boundary_bright=10.0,
                           boundary_field="exact")}


def render(tag, width):
    from cosmic_engine import offline as O
    cfg = replace(O.PRESETS["I6-REF"], width=width, height=width // 2, temporal_samples=4, strong_samples=4, field_reuse="exact", **CASES[tag])
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    try:
        for f in FRAMES:
            rgb, meta = r.render(f / 60.0, O.Shot("film", 0.0, O.FILM_SECONDS))
            np.save(OUT / f"{tag}-{f}-display.npy", rgb)
            np.save(OUT / f"{tag}-{f}-scene.npy", r.scene_linear(0, None).astype(np.float32))
            flag = (np.frombuffer(r.flag_tex.read(), np.uint8).reshape(cfg.height, cfg.width) > 127)[::-1] if cfg.boundary_refine else \
                np.zeros((cfg.height, cfg.width), bool)
            np.save(OUT / f"{tag}-{f}-flag.npy", flag)
    finally:
        r.close()


def main(width):
    OUT.mkdir(parents=True, exist_ok=True)
    for tag in CASES:
        subprocess.run([sys.executable, __file__, "--render", tag, str(width)], check=True)
    L = np.array([0.2126, 0.7152, 0.0722])
    res = {}
    for f in FRAMES:
        s0 = np.load(OUT / f"exact4-{f}-scene.npy").astype(np.float64) @ L
        d0 = np.load(OUT / f"exact4-{f}-display.npy").astype(np.float64)
        for tag in list(CASES)[1:]:
            flag = np.load(OUT / f"{tag}-{f}-flag.npy")
            un = ~flag
            s = np.load(OUT / f"{tag}-{f}-scene.npy").astype(np.float64) @ L
            d = np.load(OUT / f"{tag}-{f}-display.npy").astype(np.float64)
            dd = np.abs(d - d0).max(-1)[un] * 1023.0 / 65535.0
            res[f"{tag}-{f}"] = {"flagged": float(flag.mean()),
                                 "scene_unflagged_max_rel": float((np.abs(s - s0)[un] / np.maximum(s0[un], 0.0028)).max()),
                                 "scene_unflagged_mean_rel": float(((s - s0)[un] / np.maximum(s0[un], 0.0028)).mean()),
                                 "display_unflagged_changed": float((dd > 0).mean()),
                                 "display_unflagged_max_codes": float(dd.max())}
            print(f, tag, json.dumps(res[f"{tag}-{f}"]), flush=True)
    (OUT / f"diag-{width}.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(sys.argv[2], int(sys.argv[3]))
    else:
        main(int(sys.argv[1]) if len(sys.argv) > 1 else 2048)
