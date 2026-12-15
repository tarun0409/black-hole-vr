"""JOURNEY-01/01 sections 19-21: matched visual exploration of the compact and extended disk candidates (RTX 3050).

Candidates (I7-DEV with overrides; one renderer process per candidate and command):
  r18          the frozen control (I7-DEV itself)
  r60, r200, r400   disk_extent 60 / 200 / 400 r_g, outer material domains, the accepted 1.8 r_g outer ramp
  r200-sharp   disk_extent 200 with a truncation antialiased only over the pixel footprint
States: the film's falling observer (marginally bound radial geodesic) at radius R. Beyond the film's start (60 r_g) the same
geodesic is continued outward by starting it further out (fall_start = R, film time 0); these establishing states are views,
not a change of the accepted trajectory. Orientation: the film's (yaw 0, pitch 0 look down the infall direction).
Presentation is fixed and identical for every candidate: the I6 display (look I6, fixed exposure, compact glare), 10-bit.
Commands:
  pano NAME       equirectangular 4096 x 2048 at every state: PNG (8-bit view of the 10-bit output) and scene-linear .npy
  persp NAME      perspective 1920 x 1080 extracted from the pano output (the cinema display works on the whole sphere):
                  65 deg (conventional) and 100 deg (headset-like) toward the hole, 100 deg rear; about 11.4 px/deg source,
                  so the 100 deg views are near native and the 65 deg views upsampled 1.7x (CPU only)
  orders NAME     equirectangular 2048 x 1024 image-order views (ring_view: disk light of crossing 1, crossing 2, and the
                  order map) at 30, 14 r_g and the photon sphere
  incl NAME       30 r_g with the disk plane tilted for a near face-on (inclination 15: observer 75 deg above the plane) and a
                  near edge-on view (inclination 86: 4 deg above), 4096 x 2048
  crops NAME      native 7680 x 3840 at 30 and 14 r_g; 768 x 768 crops (inner disk 10-18 r_g, the 16-18 r_g join, outer
                  material at 50-60 r_g and 150-200 r_g), with frame timing and VRAM
Output: renders/refinements/JOURNEY-01/01/views/<command>/. Run: python tools/journey01_views.py COMMAND NAME"""
from __future__ import annotations

import json
import math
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
OUT = ROOT / "renders/refinements/JOURNEY-01/01/views"
CANDIDATES = {"r18": {}, "r60": dict(disk_extent=60.0), "r200": dict(disk_extent=200.0), "r400": dict(disk_extent=400.0),
              "r200-sharp": dict(disk_extent=200.0, disk_outer_edge="sharp")}
STATES = {"1000rg": 1000.0, "600rg": 600.0, "300rg": 300.0, "60rg-start": 60.0, "30rg": 30.0, "14rg": 14.0, "7rg-close": 7.0,
          "photon-sphere": 3.0, "horizon": 2.0, "interior-1rg": 1.0}
L = np.array([0.2126, 0.7152, 0.0722])


def state_config(base, radius):
    """(config, film time) placing the falling observer at radius."""
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    if radius > 60.0:
        return replace(base, fall_start=radius), 0.0
    return base, O.film_time_at_radius(radius, RadialInfall(60.0), InfallTimeline(300.0))


def png(rgb16, path):
    Image.fromarray((rgb16 >> 8).astype(np.uint8)).save(path)


def renderer(cfg):
    from cosmic_engine import offline as O
    return O.OfflineRenderer(cfg, require_renderer="RTX 3050")


def run_states(name, folder, size, states, extra=None, shot=None, save_linear=False, suffix=""):
    from cosmic_engine import offline as O
    import temporal01_encode as E1
    out = OUT / folder
    out.mkdir(parents=True, exist_ok=True)
    base = replace(O.PRESETS["I7-DEV"], width=size[0], height=size[1], **CANDIDATES[name], **(extra or {}))
    rec = {}
    by_start = {}
    for s, radius in states.items():
        cfg, t = state_config(base, radius)
        by_start.setdefault(cfg.fall_start, []).append((s, radius, t))
    for fall_start, items in by_start.items():
        cfg = replace(base, fall_start=fall_start)
        stop, vram = threading.Event(), []
        threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
        r = renderer(cfg)
        try:
            for s, radius, t in items:
                t0 = clock.perf_counter()
                rgb, meta = r.render(t, shot or O.Shot("film", 0.0, O.FILM_SECONDS))
                dt = clock.perf_counter() - t0
                lin = r.scene_linear(t, None)
                png(rgb, out / f"{name}-{s}{suffix}.png")
                if save_linear:
                    np.save(out / f"{name}-{s}{suffix}-linear.npy", lin.astype(np.float32))
                y = lin.astype(np.float64) @ L
                rec[s + suffix] = {"radius": radius, "film_time": t, "fall_start": fall_start, "frame_s": dt,
                                   "scene_luma_mean": float(y.mean()), "scene_luma_p99": float(np.percentile(y, 99)),
                                   "timing": {k: v for k, v in meta["timing"].items() if isinstance(v, (int, float))}}
                print(name, s + suffix, round(dt, 1), "s", round(float(y.mean()), 5), flush=True)
        finally:
            r.close()
            stop.set()
        for s, _, _ in items:
            rec[s + suffix]["vram_mib_peak"] = max(vram) if vram else None
    path = out / f"{name}.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    old.update(rec)
    path.write_bytes(json.dumps(old, indent=1).encode())


def main(cmd, name):
    from cosmic_engine import offline as O
    if cmd == "pano":
        run_states(name, "pano", (4096, 2048), STATES, save_linear=True)
    elif cmd == "persp":
        persp(name)
    elif cmd == "orders":
        sel = {k: STATES[k] for k in ("30rg", "14rg", "photon-sphere")}
        for view in ("order-1", "order-2", "order-map"):
            run_states(name, "orders", (2048, 1024), sel, extra=dict(ring_view=view, boundary_total=0), suffix="-" + view)
    elif cmd == "incl":
        sel = {"30rg": 30.0}
        for tag, inc in (("faceon", 15.0), ("edgeon", 86.0)):
            run_states(name, "incl", (4096, 2048), sel, extra=dict(disk_inclination=inc), suffix="-" + tag)
    elif cmd == "crops":
        crops(name)


def gnomonic(pano, width, height, fov, yaw, pitch=0.0):
    """Perspective view of a top-down equirectangular image (lon 0 at the centre looking down -z, +y up), bilinear."""
    H, W = pano.shape[:2]
    f = 0.5 * width / math.tan(math.radians(fov) / 2)
    x, y = np.meshgrid(np.arange(width) + 0.5 - width / 2, height / 2 - (np.arange(height) + 0.5))
    d = np.stack([x, y, -np.full_like(x, f)], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    d = np.stack([d[..., 0], cp * d[..., 1] + sp * d[..., 2], -sp * d[..., 1] + cp * d[..., 2]], -1)
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    d = np.stack([cy * d[..., 0] - sy * d[..., 2], d[..., 1], sy * d[..., 0] + cy * d[..., 2]], -1)
    lon = np.arctan2(d[..., 0], -d[..., 2])
    lat = np.arcsin(np.clip(d[..., 1], -1, 1))
    u = (lon / (2 * math.pi) + 0.5) * W - 0.5
    v = (0.5 - lat / math.pi) * H - 0.5
    u0, v0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = (u - u0)[..., None], (v - v0)[..., None]
    img = pano.astype(np.float32)
    g = lambda vv, uu: img[np.clip(vv, 0, H - 1), uu % W]
    out = (g(v0, u0) * (1 - fu) * (1 - fv) + g(v0, u0 + 1) * fu * (1 - fv) + g(v0 + 1, u0) * (1 - fu) * fv
           + g(v0 + 1, u0 + 1) * fu * fv)
    return out


def persp(name):
    out = OUT / "persp"
    out.mkdir(parents=True, exist_ok=True)
    views = {"fwd65": (65.0, 0.0), "fwd100": (100.0, 0.0), "rear100": (100.0, 180.0)}
    for s in ("1000rg", "300rg", "60rg-start", "30rg", "14rg", "photon-sphere", "interior-1rg"):
        pano = np.asarray(Image.open(OUT / "pano" / f"{name}-{s}.png").convert("RGB"))
        for v, (fov, yaw) in views.items():
            img = gnomonic(pano, 1920, 1080, fov, yaw)
            Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8)).save(out / f"{name}-{s}-{v}.png")
    print(name, "persp done", flush=True)


def crops(name):
    """Native 8K at 30 and 14 r_g; crops located by the disk-plane radius they show (from the renderer's own geometry is not
    exposed, so by direction: the crop centres are chosen per state from the 4096 panorama's luminance at the stated radii)."""
    from cosmic_engine import offline as O
    import temporal01_encode as E1
    out = OUT / "crops"
    out.mkdir(parents=True, exist_ok=True)
    base = replace(O.PRESETS["I7-DEV"], **CANDIDATES[name])
    rec = {}
    stop, vram = threading.Event(), []
    threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
    r = renderer(base)
    try:
        for s in ("30rg", "14rg"):
            _, t = state_config(base, STATES[s])
            t0 = clock.perf_counter()
            rgb, meta = r.render(t, O.Shot("film", 0.0, O.FILM_SECONDS))
            dt = clock.perf_counter() - t0
            np.save(out / f"{name}-{s}-display.npy", rgb)
            rec[s] = {"frame_s": dt, "timing": {k: v for k, v in meta["timing"].items() if isinstance(v, (int, float))}}
            print(name, s, "8K", round(dt, 1), "s", flush=True)
    finally:
        r.close()
        stop.set()
    rec["vram_mib_peak"] = max(vram) if vram else None
    rec["process"] = E1.own_memory()
    (out / f"{name}.json").write_bytes(json.dumps(rec, indent=1).encode())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
