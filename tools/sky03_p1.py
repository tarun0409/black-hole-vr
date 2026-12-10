"""SKY-01/03 section 8 (P1): the radiative significance criterion, against the exact hybrid.

sky02p (shaders SKY_SIGNIFICANCE): where the hybrid falls back, the walk over the explicit set runs only with weight
w = smoothstep(eps/2, 2 eps, peak / local), peak = (upper bound on any explicit star's flux within the walk's reach) /
(2 pi sigma_x sigma_y), local = the faint + explicit-set mean radiance there; the remaining 1 - w comes from the
explicit set's own mean map (binned exactly like the faint mean map). Each star is in exactly one of the faint mean,
the explicit walk and the explicit-set mean.
  consistency  eps -> 0 (1e-6) must reproduce the exact hybrid; eps -> infinity (1e9) must reproduce the all-star mean
               fallback (capacity 0)
  accuracy     eps = 0.03, 0.1, 0.3 at capacity 4096 and 16384, against the exact hybrid at the same capacity: display
               difference (max, pixels above 1 and 4 codes) and flux, on the capacity study's strong-field views
               (60-degree, 1280 px, sky02g display; tools/sky03_capacity.py renders the exact hybrid)
  cost         warm frame time, 1920 x 960 equirectangular, photon-sphere vicinity and 14 r_g, economical, sky02g gain
  temporal     8 consecutive frames at 30 FPS of the photon-sphere inner field (60-degree, 640 px), eps 0.1 against
               exact: frame-to-frame flux change difference and per-pixel flicker
Run from the project venv: python tools/sky03_p1.py
"""
from dataclasses import replace
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import sky03_capacity as C  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/03/p1"
LUMA = np.array([0.2126, 0.7152, 0.0722])
VIEWS = ("forward-14", "ps-forward", "ps-inner")


def render(state, yaw, pitch, cap, eps, size, fov, projection, out, t_offset=0.0):
    import sky02_galaxy_path as GP
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import sky_catalogue as SC
    t = GP.film_time(state) + float(t_offset)
    exact = float(eps) < 0
    sky = "sky02g" if exact else "sky02p"
    cfg = replace(PRESETS["D09-S1-R3"], width=int(size), height=int(size) if projection == "perspective" else int(size) // 2,
                  projection=projection, fov=float(fov), lens_footprint="point-strip", lens_disk="line-emission-exact", sky_model=sky,
                  shutter_degrees=0.0, field_reuse="exact")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        st = replace(SC.preset(sky), bright_n=int(cap)) if exact else replace(SC.preset(sky), bright_n=int(cap), significance=float(eps))
        a = SC.build(st)
        r.view.sky.release()
        r.view.sky = a.upload(r.ctx)
        shot = Shot(state, t - 1.0, t + 1.0, float(yaw), float(pitch))
        rgb, _ = r.render(t, shot)
        began = time.perf_counter(); rgb, _ = r.render(t, shot); warm = time.perf_counter() - began
        np.savez_compressed(out, rgb=rgb, lin=r.scene_linear(t, shot).astype(np.float32), warm_s=warm)
    finally:
        r.close()


def get(name, state, yaw, pitch, cap, eps, size, fov, projection, t_offset=0.0):
    p = OUT / f"{name}.npz"
    if not p.exists():
        subprocess.run([sys.executable, __file__, "--render", *map(str, (state, yaw, pitch, cap, eps, size, fov, projection, p, t_offset))],
                       check=True)
    return np.load(p)


def view_args(view):
    state, yaw, pitch = C.VIEWS[view]
    if yaw is None:
        yaw, pitch = C.inner_direction()
    return state, yaw, pitch


def compare(a, b):
    dd = np.abs(a["rgb"].astype(int) - b["rgb"].astype(int)).max(-1)
    return dict(display_max=int(dd.max()), over_1=int((dd > 1).sum()), over_4=int((dd > 4).sum()),
                flux_ratio=float((a["lin"] @ LUMA).sum() / (b["lin"] @ LUMA).sum()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    # Consistency and accuracy on the capacity views (exact hybrid renders from the capacity study).
    for view in VIEWS:
        state, yaw, pitch = view_args(view)
        entry = {}
        for cap in (4096, 16384):
            exact = C.get(view, cap, 7)
            for eps in ((1e-6, 1e9, 0.03, 0.1, 0.3) if cap == 4096 else (0.03, 0.1, 0.3)):
                p = get(f"{view}-{cap}-eps{eps:g}", state, yaw, pitch, cap, eps, 1280, 60.0, "perspective")
                e = compare(p, exact)
                if eps == 1e9:
                    e["against_capacity_0"] = compare(p, C.get(view, 0, 7))
                entry[f"cap {cap} eps {eps:g}"] = e
        result[view] = entry
        print(view, json.dumps(entry), flush=True)
    # Cost.
    cost = {}
    for state in ("photon-sphere", "14"):
        for label, cap, eps in (("exact 4096", 4096, -1), ("p1 4096 eps 0.1", 4096, 0.1), ("p1 4096 eps 0.3", 4096, 0.3),
                                ("exact 16384", 16384, -1), ("p1 16384 eps 0.1", 16384, 0.1), ("mean only", 0, -1)):
            z = get(f"cost-{state}-{label.replace(' ', '_')}", state, 0.0, 0.0, cap, eps, 1920, 90.0, "equirectangular")
            cost[f"{state} {label}"] = float(z["warm_s"])
        print("cost", state, json.dumps({k: round(v, 3) for k, v in cost.items() if k.startswith(state)}), flush=True)
    result["cost_warm_s_1920x960"] = cost
    # Temporal.
    state, yaw, pitch = view_args("ps-inner")
    series = {}
    for label, eps in (("exact", -1), ("p1", 0.1)):
        frames = [get(f"temporal-{label}-{k}", state, yaw, pitch, 4096, eps, 640, 60.0, "perspective", k / 30.0) for k in range(8)]
        series[label] = np.array([f["lin"] @ LUMA for f in frames])
    fe, fp = series["exact"].sum((1, 2)), series["p1"].sum((1, 2))
    de, dp = np.diff(fe) / fe[:-1], np.diff(fp) / fp[:-1]
    flick = np.sqrt((((series["p1"][1:] - series["p1"][:-1]) - (series["exact"][1:] - series["exact"][:-1])) ** 2).mean((1, 2))) / series["exact"].mean()
    result["temporal_ps_inner"] = dict(flux_ratio_per_frame=(fp / fe).tolist(), frame_change_difference_max=float(np.abs(dp - de).max()),
                                       exact_frame_change_max=float(np.abs(de).max()), pixel_flicker_difference_mean=float(flick.mean()))
    print("temporal", json.dumps(result["temporal_ps_inner"]), flush=True)
    (OUT / "p1.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(*sys.argv[2:12])
    else:
        main()
