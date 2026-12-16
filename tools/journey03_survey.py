"""JOURNEY-01/03 sections 18-20: strong-field and interior survey of the whole sphere (CPU, float64, 200 r_g disk).

Equal-solid-angle rays of the falling observer (tools/journey02_retarded.trace, regular at the horizon). Per radius:
  dark half-angle      the captured cone about the infall direction (exact critical curve; crossings in front of it counted as light)
  solid angles         disk by order of the first crossing met, disk images of crossing 1, 2, 3 at all, open sky, dark
  frequency ratio g    1-99% over the disk and over the sky (sky: g = 1 / E)
  polar bands          share of light-carrying directions in 10 degree bands from the infall direction
  sky aberration       the angle from the outward direction that contains half of the visible celestial sphere's directions
The 'features' are the radii where a quantity passes a stated value. Output: renders/refinements/JOURNEY-01/03/survey/survey.json.
Run: python tools/journey03_survey.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
from journey01_reach import NORMAL  # noqa: E402
from journey02_retarded import sphere, trace  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/survey"
RADII = (300, 200, 150, 100, 80, 60, 45, 30, 22, 18, 14, 10, 8, 6, 5, 4, 3.5, 3, 2.5, 2.2, 2.05, 2, 1.95, 1.75, 1.5, 1.25, 1, 0.75)


def survey(r0, d, r_out=200.0):
    rho, _, _, _ = trace(float(r0), d, r_out=r_out, kmax=3)
    c = d[:, 2]
    V = math.sqrt(2 / r0)
    E = 1 + V * c
    crit = ref.critical_cosine(float(r0), True)
    escape = c > crit
    hit = np.isfinite(rho)
    any_hit = hit.any(1)
    first = np.where(any_hit, hit.argmax(1), -1)
    i = np.nonzero(any_hit)[0]
    r = rho[i, first[i]]
    # covariant angular momentum about the disk axis: g = sqrt(1 - 3/rho) / (E + s Lz rho^-1.5), the form checked in journey02_optics
    s = np.maximum(np.hypot(d[i, 0], d[i, 1]), 1e-12)
    t = np.stack([d[i, 0] / s, d[i, 1] / s, 0 * s], -1)
    Lz = r0 * s * (np.cross(np.array([0, 0, 1.0]), t) @ NORMAL)
    g = np.sqrt(1 - 3 / r) / (E[i] + Lz * r ** -1.5)
    sky = escape & ~any_hit
    light = escape | any_hit
    forward = np.degrees(np.arccos(np.clip(-c, -1, 1)))          # angle from the infall direction
    bands = np.histogram(forward[light], np.arange(0, 181, 10))[0] / len(d)
    total = np.histogram(forward, np.arange(0, 181, 10))[0] / len(d)
    out = {"dark_half_angle_deg": 180 - math.degrees(math.acos(max(-1.0, min(1.0, crit)))), "dark_fraction": float(1 - light.mean()),
           "disk_fraction": float(any_hit.mean()), "sky_fraction": float(sky.mean()),
           "disk_first_seen_at_crossing": [float((first == k).mean()) for k in range(3)], "images_by_crossing": [float(hit[:, k].mean()) for k in range(3)],
           "g_disk_1_50_99": np.percentile(g, [1, 50, 99]).tolist(), "disk_blueshifted": float((g > 1).mean()),
           "g_sky_1_50_99": np.percentile(1 / E[sky], [1, 50, 99]).tolist() if sky.any() else None,
           "light_by_10deg_from_infall": bands.tolist(), "filled_by_10deg_from_infall": (bands / total).tolist(),
           "light_centroid_from_infall_deg": float(forward[light].mean())}
    # aberration: half of the celestial sphere (uniform at infinity, weak-field limit ignored) is not derivable here without the
    # deflection, so the local (special-relativistic) compression is reported: directions 90 deg from the infall for a static observer
    if r0 > 2:
        out["static_90deg_appears_at_deg_from_infall"] = math.degrees(math.acos(V))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d = sphere(360, 540)
    res = {}
    for r0 in RADII:
        res[str(r0)] = v = survey(r0, d)
        print(f"r {r0:>5}: dark {v['dark_half_angle_deg']:5.1f} deg, {100*v['dark_fraction']:4.1f}% | disk {100*v['disk_fraction']:4.1f}% sky {100*v['sky_fraction']:4.1f}% | seen first at crossing 1/2/3 "
              + "/".join(f"{100*x:.2f}" for x in v["disk_first_seen_at_crossing"]) + " | all images " + "/".join(f"{100*x:.2f}" for x in v["images_by_crossing"])
              + f" | g disk {v['g_disk_1_50_99'][0]:.2f}-{v['g_disk_1_50_99'][2]:.2f} med {v['g_disk_1_50_99'][1]:.2f}, blue {100*v['disk_blueshifted']:.0f}% sky {v['g_sky_1_50_99'] and [round(x,2) for x in v['g_sky_1_50_99']]}", flush=True)
    (OUT / "survey.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
