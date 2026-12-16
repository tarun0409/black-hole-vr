"""JOURNEY-01/03 sections 12, 16-17: the schedules of cosmic_engine/journey.SCHEDULES and the exposure along them (CPU).

Only playback time is mapped; path, observer frame and material state at each radius are those of the marginally bound fall.
Reported per schedule: seconds per region, horizon time, smoothness of the clock (largest relative change of d tau/ds per second, and its
value within 2 s of the horizon), time while a 100 and an 88 degree forward view is entirely dark, exposure value / rate / second
difference. With tools/journey03_film.py frames present (the rendered radius grid), also the composition change per second.
Output: renders/refinements/JOURNEY-01/03/pacing/pacing.json. Run: python tools/journey03_pacing.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
from cosmic_engine.infall import RadialInfall  # noqa: E402
from cosmic_engine.journey import SCHEDULES, PacedTimeline, authored_exposure, exposure_path  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/pacing"
REGIONS = ((">200", 200, 1e9), ("200-60", 60, 200), ("60-18", 18, 60), ("18-6", 6, 18), ("6-2", 2, 6), ("<2", 0, 2))
FPS = 60


def dark_half(r):
    return 180 - math.degrees(math.acos(ref.critical_cosine(float(r), True)))


def novelty():
    """Cumulative composition change S(ln r) from the rendered grid, or None: mean absolute change of the display luminance on 64 x 32
    blocks (stars and small structure average out), summed between neighbouring radii after removing half of each step's jitter."""
    path = ROOT / "renders/refinements/JOURNEY-01/03/film/grid-blocks.npz"
    if not path.exists():
        return None
    d = np.load(path)
    r, b = d["radius"], d["blocks"]
    step = 6                                  # differences over several steps, so the material's own flicker counts once
    w = np.cos((0.5 - (np.arange(32) + 0.5) / 32) * np.pi)[:, None]
    change = np.array([(np.abs(b[min(k + step, len(b) - 1)] - b[k]) * w).sum() / w.sum() / 64 for k in range(len(b))]) / step
    return -np.log(r), np.concatenate([[0], np.cumsum(change[:-1])])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fall, out, nov = RadialInfall(300.0), {}, novelty()
    for name, (dur, beats) in SCHEDULES.items():
        tl = PacedTimeline(dur, beats)
        s = np.arange(0, dur + 1e-9, 1 / FPS)
        r = np.array([tl.radius_at(t) for t in s])
        tau = np.array([fall.time_at_radius(v) for v in r])
        rate = np.gradient(tau, s)
        dln = np.abs(np.gradient(np.log(np.maximum(rate, 1e-12)), s))
        th = float(np.interp(-2.0, -r, s))
        half = np.interp(s, s[::30], [dark_half(v) for v in r[::30]])
        row = {"duration": dur, "seconds": {n: float(((r >= lo) & (r < hi)).sum() / FPS) for n, lo, hi in REGIONS}, "horizon_s": th,
               "max_clock_change_per_s": float(dln[FPS:-FPS].max()), "clock_change_per_s_at_horizon": float(dln[np.abs(s - th) < 2].max()),
               "max_dlnr_per_s": float(np.abs(np.gradient(np.log(r), s)).max()), "min_dlnr_per_s": float(np.abs(np.gradient(np.log(r), s)).min()),
               "dark_forward_100deg_s": float((half >= 50).sum() / FPS), "dark_forward_88deg_s": float((half >= 44).sum() / FPS),
               "longest_frame_proper_time_M": float(np.diff(tau).max()), "inner_orbit_screen_s": {str(R): float(2 * math.pi * 6 ** 1.5 / np.interp(-R, -r, rate)) for R in (200, 60, 14, 6)}}
        for tag, f in (("B", exposure_path), ("C", authored_exposure)):
            ev = np.array([f(v) for v in r])
            d1, d2 = np.gradient(ev, s), np.gradient(np.gradient(ev, s), s)
            row[f"exposure_{tag}"] = {"range": [float(ev.max()), float(ev.min())], "max_ev_per_s": float(np.abs(d1).max()), "max_ev_per_s2": float(np.abs(d2).max()),
                                      "max_step_per_frame": float(np.abs(np.diff(ev)).max()), "monotonic": bool((np.diff(ev) <= 1e-12).all()), "rate_at_horizon": float(np.interp(th, s, d1))}
        if nov:
            S = np.interp(-np.log(r), *nov)
            v = np.array([S[min(k + 10 * FPS, len(S) - 1)] - S[k] for k in range(0, len(S) - 10 * FPS, FPS)]) / 10
            row["composition_change"] = {"total": float(S[-1]), "codes_per_s_10s_windows": {"min": float(v.min()), "median": float(np.median(v)), "max": float(v.max())},
                                         "per_region_codes_per_s": {n: float(np.ptp(S[(r >= lo) & (r < hi)]) / max(((r >= lo) & (r < hi)).sum() / FPS, 1e-9)) for n, lo, hi in REGIONS},
                                         "every_10_s": [round(float(x), 3) for x in v[::10]]}
        out[name] = row
        print(f"{name}: " + ", ".join(f"{k} {v:.0f}" for k, v in row["seconds"].items()) + f" s | horizon {th:.0f} s | clock change {100*row['max_clock_change_per_s']:.1f}%/s, at horizon {100*row['clock_change_per_s_at_horizon']:.1f}%/s"
              f" | dark 100/88 deg {row['dark_forward_100deg_s']:.0f}/{row['dark_forward_88deg_s']:.0f} s | EV/s B {row['exposure_B']['max_ev_per_s']:.4f} C {row['exposure_C']['max_ev_per_s']:.4f} | orbit at 6 on screen {({k: round(v,1) for k, v in row['inner_orbit_screen_s'].items()})}"
              + (f"\n     composition codes/s: " + ", ".join(f"{k} {v:.2f}" for k, v in row["composition_change"]["per_region_codes_per_s"].items()) + f" | 10 s windows {row['composition_change']['codes_per_s_10s_windows']}" if nov else ""))
    (OUT / "pacing.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
