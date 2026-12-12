"""TEMPORAL-01/01 sections 14 and 15: observer continuity and motion indicators along the film (CPU only).

For every film frame (t = i / 60): proper time, radius, their first and second film-time derivatives (float64 central
differences), disk time; the shadow's angular radius (the falling observer's critical curve) and its motion in 8K pixels
per frame and per 180-degree exposure; the largest aberration rate of a distant star (flat-space radial boost, speed
sqrt(2 / r) relative to the static frame: the far-field part of the sky's motion); the inner disk edge's material
displacement per exposure in field texels (the R3 criterion) and the strata it gives; the sample schedule.
Outputs renders/refinements/TEMPORAL-01/01/observer/observer.json and SVG charts.
Run from the project venv: python tools/temporal01_observer.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import film_time_at_radius  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/01/observer"
PX_PER_DEG = 7680 / 360.0
EXPOSURE = 0.5 / 60.0
FIELD_TEXEL = 2.08 * 18.0 / 4096
INNER = 6.0


def shadow_deg(r):
    s = (3.0 - r) * np.sqrt((r + 6.0) / r ** 3)
    k2, v = 27.0 / r ** 2, np.sqrt(2.0 / r)
    return 180.0 - np.degrees(np.arccos(np.clip((s - k2 * v) / (1.0 + k2 * v * v), -1, 1)))


def aberration_rate(r, dr_dt, n=721):
    """Largest |d theta' / dt| (degrees per film second) over source angles, for a radial boost of speed beta = sqrt(2/r)
    toward the hole (flat space: the distant sky away from strong lensing)."""
    theta = np.radians(np.linspace(0.0, 180.0, n))
    def image(beta):
        return np.arccos(np.clip((np.cos(theta) + beta) / (1 + beta * np.cos(theta)), -1, 1))
    beta = np.sqrt(np.minimum(2.0 / r, 0.999999))
    dbeta_dt = -0.5 * np.sqrt(2.0) * r ** -1.5 * dr_dt
    h = 1e-6
    d = (image(beta + h) - image(beta - h)) / (2 * h) * dbeta_dt
    return float(np.degrees(np.abs(d)).max())


def samples_at(t, strong):
    if t >= strong:
        return 16
    start = strong - 2.0
    if t < start:
        return 4
    level = min(1, int((t - start) / 2.0 * 2))
    return 4 * 2 ** (level + 1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fall, tl = RadialInfall(60.0), InfallTimeline(300.0)
    strong = film_time_at_radius(5.0, fall, tl)
    t = np.arange(18000) / 60.0
    ptime = np.vectorize(lambda x: tl.proper_time_at(x, fall))
    radius = np.vectorize(lambda x: fall.radius_at_time(tl.proper_time_at(x, fall)))
    h = 1e-3
    mid = np.clip(t, h, 300.0 - h)
    tau, r = ptime(t), radius(t)
    dr = (radius(mid + h) - radius(mid - h)) / (2 * h)
    d2r = (radius(mid + h) - 2 * radius(mid) + radius(mid - h)) / h ** 2
    dtau = (ptime(mid + h) - ptime(mid - h)) / (2 * h)
    d2tau = (ptime(mid + h) - 2 * ptime(mid) + ptime(mid - h)) / h ** 2
    sh = shadow_deg(r)
    sh_px_frame = np.abs(np.diff(sh)) * PX_PER_DEG
    disk_t = tau / 4.0
    advance = (ptime(np.clip(t + EXPOSURE / 2, 0, 300)) - ptime(np.clip(t - EXPOSURE / 2, 0, 300))) / 4.0
    texels = 1.4 * advance * INNER / FIELD_TEXEL
    n = np.array([samples_at(x, strong) for x in t])
    strata = np.minimum(n, np.maximum(1, np.ceil(texels - 1e-9))).astype(int)
    # the flat-space boost needs beta < 1: outside 2.5 r_g only (inside, lensing dominates and the formula does not apply)
    ab = np.array([aberration_rate(r[i], dr[i]) if r[i] > 2.5 else np.nan for i in range(0, 18000, 30)])
    # discontinuities: the largest jumps of the per-frame increments (second differences over frames)
    def jumps(v, name, k=5):
        d2 = np.abs(np.diff(v, 2))
        top = np.argsort(-d2)[:k]
        return [{"frame": int(i + 1), "t": float(t[i + 1]), "second_difference": float(d2[i]), "median": float(np.median(d2))} for i in top]
    res = {
        "strong_time": strong, "horizon_frame": 14400, "end_radius": float(r[-1]),
        "radius_monotonic": bool((np.diff(r) < 0).all()), "proper_time_monotonic": bool((np.diff(tau) > 0).all()),
        "jumps_radius": jumps(r, "r"), "jumps_proper_time": jumps(tau, "tau"),
        "horizon": {k: [float(v[i]) for i in (14398, 14399, 14400, 14401, 14402)] for k, v in
                    (("r", r), ("dr_dt", dr), ("d2r_dt2", d2r), ("dtau_dt", dtau), ("d2tau_dt2", d2tau), ("shadow_deg", sh))},
        "acceleration_step_at_horizon": {"d2r_dt2": [float(d2r[14399]), float(d2r[14401])], "d2tau_dt2": [float(d2tau[14399]), float(d2tau[14401])]},
        "shadow_px_per_frame_max": float(sh_px_frame.max()), "shadow_px_per_frame_at_max_t": float(t[int(np.argmax(sh_px_frame))]),
        "shadow_px_per_exposure_max": float(sh_px_frame.max() * 0.5),
        "material_texels_per_exposure": {"max": float(texels.max()), "at_t": float(t[int(np.argmax(texels))]),
                                         "after_horizon_max": float(texels[14400:].max())},
        "r3_strata_frames": {str(k): int((strata == k).sum()) for k in sorted(set(strata.tolist()))},
        "samples_frames": {str(k): int((n == k).sum()) for k in sorted(set(n.tolist()))},
        "aberration_deg_per_s_max": float(np.nanmax(ab)), "aberration_px_per_frame_max": float(np.nanmax(ab) * PX_PER_DEG / 60.0), "aberration_max_at_t": float(t[::30][int(np.nanargmax(ab))]),
        "series_every_second": {"t": t[::60].tolist(), "r": r[::60].tolist(), "dr_dt": dr[::60].tolist(), "dtau_dt": dtau[::60].tolist(),
                                "disk_time": disk_t[::60].tolist(), "shadow_deg": sh[::60].tolist(),
                                "shadow_px_per_frame": np.concatenate([[0], sh_px_frame])[::60].tolist(),
                                "material_texels_per_exposure": texels[::60].tolist(), "strata": strata[::60].tolist(), "samples": n[::60].tolist(),
                                "aberration_px_per_frame": (ab[::2] * PX_PER_DEG / 60.0).tolist()},
    }
    (OUT / "observer.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "series_every_second"}, indent=1))


if __name__ == "__main__":
    main()
