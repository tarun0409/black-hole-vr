"""JOURNEY-01/02 sections 9, 13-14, 17, 20: scene-linear layers of the development candidates at journey states (RTX 3050).

4096 x 2048 equirectangular, I7-DEV integration (exact field, boundary refinement), falling observer (beyond 60 r_g the same marginally
bound geodesic started at that radius: film time 0, material time 0). Per state two float32 layers are stored, half float on disk:
  disk   the scene with the sky's presentation gain set to 0 (disk light only, all image orders)
  sky    (full scene) - disk, at the accepted gain 2.83: everything between them is linear, so any gain g is disk + sky g / 2.83
A third render at half gain checks that linearity. Solid-angle weighted means are recorded beside plain pixel means.
Run: python tools/journey02_layers.py CANDIDATE [states,comma separated]"""
import json
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/JOURNEY-01/02/layers"
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
DEV = dict(disk_extent=200.0, disk_domain_sizes="4096,2048,2048", disk_domain_prefilter=0.7, disk_domain_basis="cool", disk_domain_blend=0.25)
CANDIDATES = {
    "r18": {}, "r200-01": dict(disk_extent=200.0), "r400-01": dict(disk_extent=400.0),
    "A200": DEV, "A400": dict(DEV, disk_extent=400.0),
    "B200": dict(DEV, disk_domain_scales="0.88,0.47,0.32"), "C200": dict(DEV, disk_domain_scales="0.94,0.69,0.57"),
    "B200-4096": dict(DEV, disk_domain_scales="0.88,0.47,0.32", disk_domain_sizes="4096,4096,4096"),
    "Xhalf200": dict(DEV, disk_domain_limits="10.5,14.5,18.7"),
}
STATES = {"1000rg": 1000.0, "600rg": 600.0, "400rg": 400.0, "300rg": 300.0, "200rg": 200.0, "150rg": 150.0, "100rg": 100.0, "60rg": 60.0, "30rg": 30.0,
          "14rg": 14.0, "photon-sphere": 3.0, "horizon": 2.0, "interior-1rg": 1.0}


def solid_angle(h):
    w = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)
    return (w / w.mean()).astype(np.float32)[:, None]


def load(name, state):
    d = np.load(OUT / f"{name}-{state}.npz")
    return d["disk"].astype(np.float32), d["sky"].astype(np.float32)


def main(name, states=None):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = replace(O.PRESETS["I7-DEV"], width=4096, height=2048, **CANDIDATES[name])
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    path = OUT / f"{name}.json"
    rec = json.loads(path.read_text()) if path.exists() else {"digest": cfg.digest(), "overrides": CANDIDATES[name], "states": {}}
    try:
        sky = r.view.sky                  # bound again for every frame
        base = sky.gain
        shot = O.Shot("film", 0.0, O.FILM_SECONDS)
        keep = r.fall
        for s in (states or STATES):
            R = STATES[s]
            r.fall = RadialInfall(R) if R > 60 else keep
            t = 0.0 if R > 60 else O.film_time_at_radius(R, keep, InfallTimeline(300.0))
            lin = {}
            for tag, g in (("full", base), ("disk", 0.0)) + ((("half", 0.5 * base),) if s == "30rg" else ()):
                sky.gain = g
                t0 = time.perf_counter()
                r.render(t, shot)
                dt = time.perf_counter() - t0
                lin[tag] = r.scene_linear(t, None)
            sky.gain = base
            st = {"radius": R, "film_time": t, "observer_radius": r.state(t)["observer_radius"], "material_time": r.flow.time, "frame_s": dt}
            if "half" in lin:
                st["linearity_max_rel"] = float(np.abs(lin["half"] - 0.5 * (lin["full"] + lin["disk"])).max() / lin["full"].max())
                st["linearity_rms"] = float(np.sqrt(((lin["half"] - 0.5 * (lin["full"] + lin["disk"])) ** 2).mean()))
            w = solid_angle(cfg.height)
            for tag in ("full", "disk"):
                y = lin[tag] @ L
                st[f"{tag}_pixel_mean"], st[f"{tag}_solid_angle_mean"] = float(y.mean()), float((y * w).mean())
            hit = lin["disk"] @ L > 0
            st["disk_pixel_fraction"], st["disk_solid_angle_fraction"] = float(hit.mean()), float((hit * w).mean())
            np.savez(OUT / f"{name}-{s}.npz", disk=np.clip(lin["disk"], -6e4, 6e4).astype(np.float16), sky=np.clip(lin["full"] - lin["disk"], -6e4, 6e4).astype(np.float16))
            rec["states"][s] = st
            path.write_bytes(json.dumps(rec, indent=1).encode())
            print(name, s, {k: round(v, 5) for k, v in st.items() if isinstance(v, float)}, flush=True)
    finally:
        r.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].split(",") if len(sys.argv) > 2 else None)
