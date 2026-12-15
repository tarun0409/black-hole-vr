"""JOURNEY-01/02 sections 15, 17-19: physical clocks, establishing distances and provisional pacing (CPU).

Establishing distances: exact shadow diameter from the critical curve of the falling observer; the disk's outer edge as seen in float64
(lensing and aberration included: the extreme directions whose first crossing lies on 6 <= r <= R), not a flat-space estimate.
Pacings: cosmic_engine/journey.PacedTimeline at 5, 7.5 and 10 minutes from 300, 400 and 600 r_g, and the accepted timeline from
60 r_g. Reported: seconds per beat, clock rate d(tau)/ds and its largest relative change per second, on-screen orbital periods and
material lifetimes (0.35 pattern periods, the meso level) for the Keplerian and the legacy clock, pattern rotation per frame and
the ground's angular speed below the observer. Output: renders/refinements/JOURNEY-01/02/pacing/. Run: python tools/journey02_pacing.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.journey import BEATS, PacedTimeline  # noqa: E402
from journey02_retarded import LEGACY, trace  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/pacing"
TG = 4925.5                                     # s per M, scenario B
REGIONS = (("establishing > 200", 200, 1e9), ("approach 200-60", 60, 200), ("landscape 60-18", 18, 60), ("close 18-6", 6, 18), ("strong field 6-2", 2, 6), ("interior < 2", 0, 2))


def extent(r0, R):
    """Angular width (horizontal) and height (vertical) of the disk image, degrees."""
    a = np.radians(np.linspace(0.05, 179.5, 900))
    b = np.linspace(0, 2 * np.pi, 180, endpoint=False)
    A, B = np.meshgrid(a, b, indexing="ij")
    d = np.stack([np.sin(A) * np.cos(B), np.sin(A) * np.sin(B), -np.cos(A)], -1).reshape(-1, 3)      # A from the hole's direction
    rho, *_ = trace(r0, d, r_out=R, kmax=2, step=0.04)
    hit = np.isfinite(rho).any(1)
    az, el = np.degrees(np.arctan2(d[hit, 0], -d[hit, 2])), np.degrees(np.arcsin(d[hit, 1]))
    w = np.sin(A).reshape(-1)
    return float(np.ptp(az)), float(np.ptp(el)), float(w[hit].sum() / w.sum())


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"establishing": {}, "pacing": {}, "legacy_over_keplerian": LEGACY}
    for r0 in (1000, 600, 400, 300, 200, 60):
        sh = 2 * (180 - math.degrees(math.acos(ref.critical_cosine(float(r0), True))))
        row = {"shadow_diameter_deg": sh, **{f"disk{int(R)}": dict(zip(("width_deg", "height_deg", "solid_angle_fraction"), extent(float(r0), R))) for R in (18.0, 200.0, 400.0)}}
        out["establishing"][str(r0)] = row
        print(f"{r0:5} r_g shadow {sh:5.2f} deg | " + " | ".join(f"R{k[4:]} {v['width_deg']:.0f} x {v['height_deg']:.0f} deg, {v['solid_angle_fraction']*100:.1f}% of the sky" for k, v in row.items() if k != "shadow_diameter_deg"), flush=True)
    cases = [("accepted-60-5min", RadialInfall(60.0), InfallTimeline(300.0))]
    cases += [(f"{int(r0)}-{m:g}min", RadialInfall(r0), PacedTimeline(m * 60.0, BEATS[r0])) for r0 in (300.0, 400.0, 600.0) for m in (5, 7.5, 10)]
    for name, fall, tl in cases:
        s = np.linspace(0, tl.duration, int(tl.duration * 20) + 1)
        tau = np.array([tl.proper_time_at(v, fall) for v in s])
        r = np.array([fall.radius_at_time(v) for v in tau])
        rate = np.gradient(tau, s)
        dln = np.abs(np.gradient(np.log(np.maximum(rate, 1e-9)), s))
        row = {"start": fall.start_radius, "minutes": tl.duration / 60, "proper_time_M": float(tau[-1]), "days": float(tau[-1] * TG / 86400),
               "seconds": {n: float(((r >= lo) & (r < hi)).sum() / 20) for n, lo, hi in REGIONS}, "max_rate_change_per_s": float(dln[20:-20].max()),
               "horizon_s": float(np.interp(-2.0, -r, s)), "orbits": {str(R): float(tau[-1] / (2 * math.pi * R ** 1.5)) for R in (6, 18, 60, 100, 200)}, "at": {}}
        for R0 in (300, 100, 60, 30, 14, 6, 3, 2, 1):
            if R0 >= fall.start_radius:
                continue
            k = int(np.argmin(np.abs(r - R0)))
            kep = rate[k]
            row["at"][str(R0)] = {"playback_s": float(s[k]), "M_per_s": float(kep), "compression": float(kep * TG),
                                  "screen_period_s_at_6_18_60": [float(2 * math.pi * R ** 1.5 / kep) for R in (6, 18, 60)],
                                  "meso_lifetime_s_at_6_18_60": [float(0.35 * 2 * math.pi * R ** 1.5 / kep) for R in (6, 18, 60)],
                                  "legacy_period_s_at_6": float(2 * math.pi * 6 ** 1.5 / kep / LEGACY), "pattern_rad_per_frame_at_6": float(6 ** -1.5 * kep / 60),
                                  "ground_deg_per_s": float(math.degrees(math.sqrt(2 / R0) * kep * math.cos(math.radians(22)) / (R0 * math.sin(math.radians(22)))))}
        out["pacing"][name] = row
        print(f"\n{name}: {row['days']:.1f} d, horizon at {row['horizon_s']:.0f} s, rate change <= {row['max_rate_change_per_s']*100:.0f}%/s; s: " + ", ".join(f"{k} {v:.0f}" for k, v in row["seconds"].items()) + f"; orbits 6: {row['orbits']['6']:.1f} 18: {row['orbits']['18']:.2f} 60: {row['orbits']['60']:.2f} 200: {row['orbits']['200']:.2f}")
        for R0, v in row["at"].items():
            print(f"   r {R0:>3} t {v['playback_s']:4.0f}s {v['M_per_s']:8.3f} M/s  orbit on screen at 6/18/60: {'/'.join(f'{x:.1f}' for x in v['screen_period_s_at_6_18_60'])} s (legacy 6: {v['legacy_period_s_at_6']:.1f})  life at 6: {v['meso_lifetime_s_at_6_18_60'][0]:.1f} s  ground {v['ground_deg_per_s']:.1f} deg/s")
    (OUT / "pacing.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
