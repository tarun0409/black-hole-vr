"""JOURNEY-01/02 sections 7-8, 21: native 8K material crops of material candidates at the JOURNEY-01/01 crop locations (RTX 3050).

Each candidate is I7-DEV + disk_extent 200 + overrides, rendered at 7680 x 3840 (equirectangular, the I6 display, fixed
exposure) at the 30 r_g and 14 r_g film states of JOURNEY-01/01; the 768 x 768 crops are cut at the same pixel origins as
renders/refinements/JOURNEY-01/01/views/crops/crops.json (inner 10-14, join 15-19, outer 50-60 and 150-200 r_g by first-crossing
radius), so every candidate is compared on identical pixels. Frame timing (renderer metadata), peak dedicated VRAM
(nvidia-smi sampler) and process memory are recorded.
Output: renders/refinements/JOURNEY-01/02/crops/<tag>-<state>-<band>.png, <tag>.json.
Run: python tools/journey02_crops.py TAG [key=value ...]   (one renderer process per call)"""
from __future__ import annotations

import json
import sys
import threading
import time as clock
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/JOURNEY-01/02/crops"
REF = ROOT / "renders/refinements/JOURNEY-01/01/views/crops/crops.json"
STATES = {"30rg": 30.0, "14rg": 14.0}


def parse(v):
    for f in (int, float):
        try:
            return f(v)
        except ValueError:
            pass
    return v


def main(tag, overrides, states=None):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    import temporal01_encode as E1
    OUT.mkdir(parents=True, exist_ok=True)
    ref = json.loads(REF.read_text())
    cfg = replace(O.PRESETS["I7-DEV"], **{"disk_extent": 200.0, **overrides})
    stop, vram = threading.Event(), []
    threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
    t_init = clock.perf_counter()
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    rec = {"tag": tag, "overrides": overrides, "digest": cfg.digest(), "size": [cfg.width, cfg.height], "init_s": None, "states": {}}
    try:
        for s, radius in (states or STATES).items():
            t = O.film_time_at_radius(radius, RadialInfall(60.0), InfallTimeline(300.0))
            t0 = clock.perf_counter()
            rgb, meta = r.render(t, O.Shot("film", 0.0, O.FILM_SECONDS))
            dt = clock.perf_counter() - t0
            if rec["init_s"] is None:
                rec["init_s"] = t0 - t_init
            st = {"film_time": t, "material_time": r.flow.time, "frame_s": dt,
                  "timing": {k: v for k, v in meta["timing"].items() if isinstance(v, (int, float))}, "crops": {}}
            for key, c in ref.items():
                if not key.startswith(s + "-"):
                    continue
                band = key[len(s) + 1:]
                x0, y0 = c["origin_px"]
                crop = rgb[y0:y0 + 768, x0:x0 + 768]
                Image.fromarray((crop >> 8).astype(np.uint8)).save(OUT / f"{tag}-{s}-{band}.png")
                np.save(OUT / f"{tag}-{s}-{band}.npy", crop)
                st["crops"][band] = {"origin_px": [x0, y0]}
            rec["states"][s] = st
            print(tag, s, round(dt, 2), "s", flush=True)
    finally:
        r.close()
        stop.set()
    rec["vram_mib_peak"] = max(vram) if vram else None
    rec["process"] = E1.own_memory()
    (OUT / f"{tag}.json").write_bytes(json.dumps(rec, indent=1).encode())
    print(tag, "VRAM peak", rec["vram_mib_peak"], "init", round(rec["init_s"], 1), flush=True)


if __name__ == "__main__":
    tag = sys.argv[1]
    ov = {k: parse(v) for k, v in (a.split("=", 1) for a in sys.argv[2:])}
    main(tag, ov)
