"""RING-01/01 section 7: shadow geometry over the full celestial sphere, and what widens its edge.

Disk-free, uniform-radiance sky (value 1), frequency factors removed (geometry only), the accepted point sky
mode on the GPU (tools/lens02_gpu.py trace). Observers: the film's falling observer at nine radii (60 r_g to
0.75 r_g, through the photon sphere and the horizon) and static observers at 60, 14, 5 and 3.1 r_g.
  classification  each ray of a 2048 x 1024 full-sphere grid: GPU fate (escape or capture) against the
                  analytic critical angle alpha_c (Perlick and Tsupko; LENS-01/01 critical_cosine).
                  Misclassified rays and their distance |alpha - alpha_c| from the curve.
  coverage        4000 8K pixels (pitch pi/3840, observer-aligned, 2 x 2 S1 sub-samples of half-pixel
                  footprints) placed across the curve at random offsets and orientations: rendered value
                  against the exact escaping fraction of the pixel (a straight edge across it).
  exposure        the critical curve's angular motion during one 180-degree, 60 FPS shutter (from alpha_c
                  along the film's timeline), in 8K pixels.
Run from the project venv: python tools/ring01_shadow.py
"""
import json
from math import pi
import sys

import numpy as np

from lens02_footprint import frame
from lens02_gpu import ROOT, Context
import lens01_reference as ref

sys.path.insert(0, str(ROOT))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import film_time_at_radius  # noqa: E402

OUT = ROOT / "renders/refinements/RING-01/01/shadow"
FALLING = (60.0, 30.0, 14.0, 5.0, 3.1, 2.0, 1.75, 1.0, 0.75)
STATIC = (60.0, 14.0, 5.0, 3.1)
PITCH = pi / 3840


def trapezoid_cdf(x, a, b):
    hi, lo = max(a, b), min(a, b)
    if lo < 1e-9 * hi:
        return float(np.clip(x / hi + 0.5, 0.0, 1.0))
    h1, h2 = (hi - lo) / 2, (hi + lo) / 2
    if x <= -h2:
        return 0.0
    if x >= h2:
        return 1.0
    if x < -h1:
        return (x + h2) ** 2 / (2 * hi * lo)
    if x > h1:
        return 1 - (h2 - x) ** 2 / (2 * hi * lo)
    return lo / (2 * hi) + (x + h1) / hi


def critical_angle(r, falling):
    c = ref.critical_cosine(r, falling)
    return float(np.arctan2(np.sqrt(max(1 - c * c, 0.0)), c))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gpu = Context()
    fall, timeline = RadialInfall(60), InfallTimeline(300)
    result = {"renderer": gpu.renderer, "pitch_rad": PITCH, "states": {}}
    rng = np.random.default_rng(4)
    h, w = 1024, 2048
    lat = (0.5 - (np.arange(h) + 0.5) / h) * pi
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * pi
    d_all = np.stack(np.broadcast_arrays(np.cos(lat)[:, None] * np.sin(lon)[None, :], np.sin(lat)[:, None] + 0 * lon[None, :],
                                         np.cos(lat)[:, None] * np.cos(lon)[None, :]), -1)
    alpha_all = np.arccos(np.clip(d_all[..., 2], -1, 1))
    try:
        for falling, radii in ((True, FALLING), (False, STATIC)):
            for r in radii:
                key = f"{'falling' if falling else 'static'} r {r:g}"
                ac = critical_angle(r, falling)
                entry = {"alpha_c": ac, "shadow_angular_radius_deg": float(np.degrees(pi - ac))}
                # Classification over the sphere (tiles of 512 rows).
                fates = np.zeros((h, w))
                for y in range(0, h, 256):
                    d = d_all[y:y + 256]
                    _, path, _, _ = gpu.trace(r, falling, d, 0 * d + 1e-7, 0 * d + 1e-7, mode="point", geometry_only=True,
                                              no_disk=True, sky="uniform")
                    fates[y:y + 256] = path[..., 0]
                escape = fates == 1.0
                capture = fates == 2.0
                excluded = fates == 3.0
                analytic_escape = alpha_all < ac
                valid = escape | capture
                wrong = valid & (escape != analytic_escape)
                entry["classification"] = dict(rays=int(valid.sum()), excluded=int(excluded.sum()),
                                               budget=int((fates == 0).sum()), misclassified=int(wrong.sum()),
                                               max_offset_of_misclassified_rad=float(np.abs(alpha_all[wrong] - ac).max()) if wrong.any() else 0.0,
                                               nearest_correct_offset_rad=float(np.abs(alpha_all[valid & ~wrong] - ac).min()))
                # Pixel coverage across the curve.
                n = 4000
                psi = rng.uniform(0, 2 * pi, n)
                offset = rng.uniform(-1.0, 1.0, n) * PITCH          # pixel centre's alpha - alpha_c
                spin = rng.uniform(0, pi / 2, n)                    # pixel orientation in the (e_alpha, n) frame
                if ac + 2 * PITCH < pi and ac - 2 * PITCH > 0:
                    a0 = ac + offset
                    sub = np.array([(-0.25, -0.25), (0.25, -0.25), (-0.25, 0.25), (0.25, 0.25)])
                    values = np.zeros(n)
                    for sx, sy in sub:
                        da = (sx * np.cos(spin) - sy * np.sin(spin)) * PITCH
                        dn = (sx * np.sin(spin) + sy * np.cos(spin)) * PITCH
                        a = a0 + da
                        ps = psi + dn / np.sin(a)
                        d, ea, ep = frame(a[:, None], ps[:, None])
                        ex = (np.cos(spin)[:, None, None] * ea + np.sin(spin)[:, None, None] * ep) * PITCH / 2
                        ey = (-np.sin(spin)[:, None, None] * ea + np.cos(spin)[:, None, None] * ep) * PITCH / 2
                        light, *_ = gpu.trace(r, falling, d, ex, ey, mode="point", geometry_only=True, no_disk=True, sky="uniform")
                        values += light[:, 0, 1] / 4
                    # Exact escaping fraction of a square pixel of side PITCH rotated by spin, across the straight
                    # edge alpha = alpha_c: its projection on the edge normal is the sum of two uniform variables of
                    # widths |cos spin| and |sin spin| (pixels), whose CDF is a trapezoid's.
                    exact = np.array([trapezoid_cdf(-o / PITCH, abs(np.cos(s)), abs(np.sin(s))) for o, s in zip(offset, spin)])
                    err = np.abs(values - exact)
                    entry["coverage"] = dict(pixels=n, abs_error_p50_p99_max=[float(x) for x in np.percentile(err, (50, 99, 100))],
                                             note="value 1 = escaping; exact fraction of the rotated square")
                # Exposure smear.
                if falling:
                    t = film_time_at_radius(r, fall, timeline) if r < 60 else 0.5
                    dt = 0.5 / 60
                    r1 = fall.radius_at_time(timeline.proper_time_at(max(t - dt / 2, 0.0), fall))
                    r2 = fall.radius_at_time(timeline.proper_time_at(t + dt / 2, fall))
                    entry["exposure_smear_px"] = float(abs(critical_angle(r2, True) - critical_angle(r1, True)) / PITCH)
                result["states"][key] = entry
                print(key, json.dumps({k: v for k, v in entry.items() if k != "alpha_c"})[:300], flush=True)
                (OUT / "shadow.json").write_text(json.dumps(result, indent=1))
    finally:
        gpu.close()


if __name__ == "__main__":
    main()
