"""SCIENCE-01/04 section 2: compatible controls for the disk's radial extent, rendered along the I8 journey (RTX 3050).

Every control is the I8-DEV preset (C200, scenario B, the film's clock, schedule B-7.5min, presentation B) with only the disk's outer
settings changed, rendered through the same separate path, the same single-pass lens and the same sampling (4/8/16 main times, 32
boundary times, 2 x 2 offsets) at the same stored frames. The delay is off on every control (the I8-DEV preset has none), so extent is the
only difference; WORKING (the opt-in later + fused + shared) is the bridge from that C200 to the working one.
  C200c   I8-DEV itself: 200 r_g, D3's 4096-cell texture cropped to its central 2048 cells
  C200u   the same with D3 whole (crop off): only the texture's storage differs
  C400    material and cover to 400 r_g, 1.8 r_g ramp, D3 whole
  O563    D3's material fades to each ring's mean over 400-486 r_g; cover ends with a 100 r_g ramp at 563 (JOURNEY-01/03), D3 whole
  S563    the same cover with the material fading over 200-260 r_g (new outer emission at the ring mean only)
  WORKING I8-DEV with disk_delay = later, fused, shared: the working combination (C200c's disk)
Per state two scene-linear layers, as JOURNEY-01/02: `disk` with the sky's gain set to 0 and `sky` = full - disk; stored as half float.
Run: python tools/science04_extent.py CONTROL [state,...]   -> renders/refinements/SCIENCE-01/04/extent/"""
import hashlib
import json
import sys
import time
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SCIENCE-01/04/extent"
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
WIDE = dict(disk_domain_crop="")
CONTROLS = {"C200c": {}, "C200u": WIDE, "C400": dict(WIDE, disk_extent=400.0),
            "O563": dict(WIDE, disk_extent=563.0, disk_outer_smooth="400,486", disk_outer_ramp=100.0),
            "S563": dict(WIDE, disk_extent=563.0, disk_outer_smooth="200,260", disk_outer_ramp=100.0),
            "WORKING": dict(disk_delay="later", boundary_schedule="fused", boundary_buffers="shared")}
RADII = {"opening-300rg": 300.0, "outer-200rg": 200.0, "150rg": 150.0, "60rg": 60.0, "30rg": 30.0, "14rg": 14.0, "8rg": 8.0, "5rg": 5.0,
         "3rg": 3.0, "interior-1.25rg": 1.25}
FRAMES = {"horizon": 24975, "last": 26999}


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


def main(name, only=None):
    from cosmic_engine import offline as O
    from cosmic_engine.lens import disk_two_pass
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = config(name)
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    path = OUT / f"{name}.json"
    rec = {"control": name, "digest": cfg.digest(), "changes_to_I8-DEV": CONTROLS[name], "config": asdict(cfg), "renderer": r.renderer,
           "lens_disk": cfg.lens_disk, "two_pass_lens": disk_two_pass(cfg.lens_disk), "scene_flag_pass_used": r.flags is not None, "states": {}}
    try:
        sky, shot = r.view.sky, O.Shot("journey", 0.0, 450.0)
        base = sky.gain
        w = solid_angle(cfg.height)
        for s, k in states().items():
            if only and s not in only:
                continue
            lin, final, dt = {}, {}, {}
            for tag, g in (("full", base), ("disk", 0.0)):
                sky.gain = g
                t0 = time.perf_counter()
                final[tag], meta = r.render(k / cfg.fps, shot)
                dt[tag] = time.perf_counter() - t0
                lin[tag] = r.scene_linear(k / cfg.fps, None)
            sky.gain = base
            disk, skyl = lin["disk"], lin["full"] - lin["disk"]
            st = {"frame": k, "t": k / cfg.fps, "observer_radius": r.state(k / cfg.fps)["observer_radius"], "temporal_samples": meta["temporal_samples"],
                  "frame_s": dt, "flagged_fraction": meta["timing"].get("refine_flagged_fraction"),
                  "sha256": {t: hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest() for t, v in (("linear_full", lin["full"]), ("linear_disk", disk), ("final_full", final["full"]))},
                  "disk_light": float(((disk @ L) * w).mean()), "sky_light": float(((skyl @ L) * w).mean()),
                  "cover_disk_light_positive": float(((disk @ L > 0) * w).mean()), "negative_sky_pixels": int((skyl @ L < -1e-7).sum())}
            np.savez(OUT / f"{name}-{s}.npz", disk=np.clip(disk, -6e4, 6e4).astype(np.float16), sky=np.clip(skyl, -6e4, 6e4).astype(np.float16), final=final["full"])
            rec["states"][s] = st
            path.write_bytes(json.dumps(rec, indent=1).encode())
            print(name, s, k, round(st["observer_radius"], 3), st["temporal_samples"], f"cover {100 * st['cover_disk_light_positive']:.2f}%",
                  f"disk {st['disk_light']:.4g} sky {st['sky_light']:.4g}", {t: round(v, 1) for t, v in dt.items()}, flush=True)
    finally:
        r.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None)
