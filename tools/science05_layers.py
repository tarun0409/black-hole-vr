"""SCIENCE-01/05 section 4: steady GPU layers of the thin disk for the like-for-like comparison (RTX 3050, 2048 x 1024).

STEADY is I8-DEV (C200, cropped D3, scenario B, film clock, schedule B-7.5min, 2 x 2 offsets, 4/8/16 main and 32 geometric boundary times,
exposure B, sky gain 0.5, display I6 with srgb-bt709) with one change: disk_flux_power = 0, so the local flux q / <q>(r) is 1 everywhere and each
ring emits its Page-Thorne flux without texture (a steady, axisymmetric source: invariant to the emission time, so no delay question).
I8-DEV itself (C200c) is rendered at the states /04 did not cover, for the textured comparison.
Per state, as tools/science04_extent.py: `disk` (sky gain 0) and `sky` = full - disk as half floats, the final 16-bit frame, the full linear frame
as float32, and the hashes.
Run: python tools/science05_layers.py CONTROL [state,...]  -> renders/refinements/SCIENCE-01/05/layers/"""
import hashlib
import json
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "renders/refinements/SCIENCE-01/05/layers"
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
CONTROLS = {"STEADY": dict(disk_flux_power=0.0), "C200c": {}}
LAST = 0.750363429512
RADII = {"opening-300rg": 300.0, "200rg": 200.0, "150rg": 150.0, "100rg": 100.0, "60rg": 60.0, "30rg": 30.0, "20rg": 20.0, "14rg": 14.0, "10rg": 10.0,
         "8rg": 8.0, "6rg": 6.0, "5rg": 5.0, "4rg": 4.0, "3rg": 3.0, "2.5rg": 2.5, "1.6rg": 1.6, "1.25rg": 1.25, "1rg": 1.0}
FRAMES = {"horizon": 24975, "last": 26999, "f19812": 19812, "f19813": 19813, "f19872": 19872, "f19873": 19873}


def config(name, width=2048):
    from cosmic_engine import offline as O
    return replace(O.PRESETS["I8-DEV"], width=width, height=width // 2, **CONTROLS[name])


def states():
    from science03_state import clocks
    from cosmic_engine.offline import film_time_at_radius
    c, fall, tl = clocks()
    out = {n: int(round(film_time_at_radius(R, fall, tl) * c.fps)) for n, R in RADII.items()}
    out["opening-300rg"] = 0
    return {**out, **FRAMES}


def solid_angle(h):
    w = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)
    return (w / w.mean()).astype(np.float32)[:, None]


def main(name, only=None, width=2048):
    from cosmic_engine import offline as O
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = config(name, width)
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    tag = name if width == 2048 else f"{name}-{width}"
    path = OUT / f"{tag}.json"
    rec = json.loads(path.read_text()) if path.exists() else {}
    rec.update({"control": name, "digest": cfg.digest(), "changes_to_I8-DEV": CONTROLS[name], "config": asdict(cfg), "renderer": r.renderer})
    rec.setdefault("states", {})
    try:
        sky, shot = r.view.sky, O.Shot("journey", 0.0, 450.0)
        base = sky.gain
        w = solid_angle(cfg.height)
        for s, k in states().items():
            if (only and s not in only) or s in rec["states"]:
                continue
            lin, final, dt = {}, {}, {}
            for t, g in (("full", base), ("disk", 0.0)):
                sky.gain = g
                t0 = time.perf_counter()
                final[t], meta = r.render(k / cfg.fps, shot)
                dt[t] = time.perf_counter() - t0
                lin[t] = r.scene_linear(k / cfg.fps, None)
            sky.gain = base
            disk, skyl = lin["disk"], lin["full"] - lin["disk"]
            st = {"frame": k, "t": k / cfg.fps, "observer_radius": r.state(k / cfg.fps)["observer_radius"], "temporal_samples": meta["temporal_samples"], "frame_s": dt,
                  "sha256": {t: hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest() for t, v in (("linear_full", lin["full"]), ("linear_disk", disk), ("final_full", final["full"]))},
                  "disk_light": float(((disk @ L) * w).mean()), "sky_light": float(((skyl @ L) * w).mean())}
            np.savez(OUT / f"{tag}-{s}.npz", disk=np.clip(disk, -6e4, 6e4).astype(np.float16), sky=np.clip(skyl, -6e4, 6e4).astype(np.float16), final=final["full"],
                     full=lin["full"].astype(np.float32))
            rec["states"][s] = st
            path.write_text(json.dumps(rec, indent=1))
            print(name, s, k, round(st["observer_radius"], 4), st["temporal_samples"], f"disk {st['disk_light']:.5g} sky {st['sky_light']:.5g}",
                  {t: round(v, 1) for t, v in dt.items()}, flush=True)
    finally:
        r.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else None, int(sys.argv[3]) if len(sys.argv) > 3 else 2048)
