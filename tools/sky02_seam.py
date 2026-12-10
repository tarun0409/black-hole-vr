"""SKY-01/02 section 14: the 31-code yaw-roll difference (SKY-01/01 seam-sky01).

Reproduces the check (1024 x 512 equirectangular, D09-S1-R3, point-strip + line-emission-xgt-exact, sky01, film time
228 s, yaw 0 against yaw 180 rolled by half the width), then for the worst pixels: their angular distance from the
critical curve, the components that differ (ring views sky / stars / diffuse / disk), the direction difference between
the two renders at those pixels (the view direction each yaw computes for the same pixel centre, in float64 from the
shader's formula and in float32), and the lens map's radial slope there (|dPhi/dalpha| from the closed-form orbit),
which converts a direction difference into a source-plane displacement.
Run from the project venv: python tools/sky02_seam.py
"""
from dataclasses import replace
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/02/seam"


def render(view, yaw, sky="sky01"):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=512, lens_footprint="point-strip", lens_disk="line-emission-xgt-exact",
                  sky_model=sky, ring_view=view)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot("seam", 227.0, 229.0, yaw, 0.0)
        rgb, _ = r.render(228.0, shot)
        lin = r.scene_linear(228.0, shot)
        return rgb.astype(int), lin, float(r.state(228.0)["observer_radius"])
    finally:
        r.close()


def main():
    import ring02_orbit as orb
    OUT.mkdir(parents=True, exist_ok=True)
    a, la, radius = render("off", 0.0)
    b, lb, _ = render("off", 180.0)
    diff = np.abs(a - np.roll(b, 512, axis=1)).max(-1)
    order = np.argsort(diff.ravel())[::-1][:12]
    ys, xs = np.unravel_index(order, diff.shape)
    lon = ((xs + 0.5) / 1024 - 0.5) * 2 * np.pi
    lat = (0.5 - (ys + 0.5) / 512) * np.pi
    alpha = np.arccos(np.clip(-np.cos(lon) * np.cos(lat), -1, 1))       # from the outward radial (+z)
    ac = orb.critical_alpha(radius)
    comps = {}
    for view in ("stars", "diffuse", "disk"):
        _, va, _ = render(view, 0.0)
        _, vb, _ = render(view, 180.0)
        d = np.abs(va - np.roll(vb, 512, axis=1)).max(-1)
        comps[view] = [float(d[y, x]) for y, x in zip(ys, xs)]
    # Direction each yaw computes for the same pixel centre (float32, the shader's formula and camera basis).
    def direction(x, y, yaw_deg, dtype):
        yaw = np.radians(yaw_deg)
        right = np.array([np.cos(yaw), 0.0, np.sin(yaw)], dtype)
        forward = np.array([np.sin(yaw), 0.0, -np.cos(yaw)], dtype)
        up = np.array([0.0, 1.0, 0.0], dtype)
        ax = dtype(((x + 0.5) / 1024 - 0.5) * 2 * np.pi)
        ay = dtype(((511 - y + 0.5) / 512 - 0.5) * np.pi)
        e = np.cos(ay, dtype=dtype)
        v = np.sin(ax, dtype=dtype) * e * right + np.sin(ay, dtype=dtype) * up + np.cos(ax, dtype=dtype) * e * forward
        return v / np.linalg.norm(v)
    rows = []
    for k, (y, x) in enumerate(zip(ys, xs)):
        d0 = direction(int(x), int(y), 0.0, np.float32)
        d1 = direction(int((x + 512) % 1024), int(y), 180.0, np.float32)
        ddir = float(np.arccos(np.clip(np.dot(d0.astype(np.float64), d1.astype(np.float64)), -1, 1)))
        delta = ac - alpha[k]
        o = orb.Orbits(radius, np.array([alpha[k] - 1e-7, alpha[k] + 1e-7]), ac)
        slope = float(abs(np.diff(o.phi_end)[0]) / 2e-7) if (o.kind == 0).all() else None
        rows.append(dict(pixel=[int(y), int(x)], display_codes=int(diff[y, x]), deg_from_critical_curve=float(np.degrees(delta)),
                         stars_linear_diff=comps["stars"][k], diffuse_linear_diff=comps["diffuse"][k], disk_linear_diff=comps["disk"][k],
                         linear_value=float(la[y, x].max()), direction_difference_rad=ddir, dphi_dalpha=slope,
                         source_displacement_rad=(ddir * slope) if slope else None))
    out = dict(observer_radius=radius, whole_frame_max=int(diff.max()), p99=float(np.percentile(diff, 99)),
               pixels_over_4=int((diff > 4).sum()), pixels_over_1=int((diff > 1).sum()), worst=rows)
    (OUT / "seam.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "worst"}))
    for r in rows[:8]:
        print(json.dumps(r))


if __name__ == "__main__":
    main()
