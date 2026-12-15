"""JOURNEY-01/01 sections 15-18: observer trajectory, physical scale, clocks, material pattern speed and retarded emission time
for scenario B (M = 1e9 Msun, geometric units G = c = M = 1; 1 M of time = GM/c^3, of length r_g = GM/c^2).

Trajectory (cosmic_engine/infall.py): tau(r) = (r0^1.5 - r^1.5) / (1.5 sqrt 2), i.e. dr/dtau = -sqrt(2/r): the marginally bound
radial geodesic, E = -u_t = 1 (free fall from rest at infinity), u^t = 1/(1 - 2/r), u^r = -sqrt(2/r); the film shows it from
r0 = 60, where the observer already moves inward at sqrt(2/60) = 0.183 c relative to a static observer. The renderer's frame is
the Painleve-Gullstrand ("raindrop") observer (tools/lens01_reference.momentum: observer (1, -v, 0) in PG (T, r, phi)), whose
proper time is PG time T. The alternative "from rest at 60 r_g" (E = sqrt(1 - 2/60)) is listed for comparison only.
Clocks: A coordinate (Schwarzschild) time t; B observer proper time tau; C orbiting material's proper time
d tau_m = sqrt(1 - 3/r) dt; D procedural material time (disk_time = tau / 4 in M, with pattern angular speed
1.4 (6/r)^1.5 per unit of it, structure lifetimes in local pattern periods); E playback (300 s).
Retarded time: along exact null geodesics (lens01_reference paths) the Schwarzschild coordinate time from a disk-plane crossing
to the observer, dt = r^2 / (b (1 - 2/r)) d phi, for direct (n = 0) and first higher-order (n = 1) images of disk points at
several radii, for observers at 60, 30 and 14 r_g; spreads compared with orbital periods and pattern lifetimes.
Output: renders/refinements/JOURNEY-01/01/clocks/clocks.json. Run from the project venv: python tools/journey01_clocks.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
import journey01_reach as RCH  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/01/clocks"
G, C, MSUN, AU = 6.67430e-11, 299792458.0, 1.98841e30, 1.495978707e11
M = 1e9 * MSUN
RG, TG = G * M / C ** 2, G * M / C ** 3
DAY, YR = 86400.0, 365.25 * 86400.0
RADII = (6.0, 9.55, 18.0, 30.0, 60.0, 100.0, 200.0, 400.0, 563.0)


def pattern_rate(r):
    """Procedural pattern angular speed per M of disk_time (flow_field.glsl flow_omega)."""
    return 1.4 * (6.0 / max(r, 6.0)) ** 1.5


def scale_table():
    rows = {}
    for r in RADII:
        omega = r ** -1.5                                   # rad per M of coordinate time (Keplerian, Schwarzschild)
        rows[str(r)] = {"km": r * RG / 1e3, "AU": r * RG / AU, "period_coord_days": 2 * math.pi / omega * TG / DAY,
                        "period_material_proper_days": 2 * math.pi / omega * math.sqrt(1 - 3 / r) * TG / DAY if r > 3 else None,
                        "orbital_speed_c": 1 / math.sqrt(r - 2),
                        "pattern_over_keplerian_per_observer_proper_time": pattern_rate(r) / 4 / omega}
    return {"r_g_km": RG / 1e3, "r_g_AU": RG / AU, "t_g_s": TG, "horizon_radius_AU": 2 * RG / AU, "horizon_diameter_AU": 4 * RG / AU,
            "isco_AU": 6 * RG / AU, "photon_sphere_AU": 3 * RG / AU, "radii": rows}


def trajectory():
    fall, tl = RadialInfall(60.0), InfallTimeline(300.0)
    tau = tl.proper_time_at(300.0, fall) - tl.proper_time_at(0.0, fall)
    r0 = 60.0
    out = {"implemented": "tau(r) = (r0^1.5 - r^1.5) / (1.5 sqrt 2): dr/dtau = -sqrt(2/r), marginally bound (E = 1)",
           "r0": r0, "E": 1.0, "u_t_at_r0": 1 / (1 - 2 / r0), "u_r_at_r0": -math.sqrt(2 / r0),
           "local_speed_vs_static_at_r0_c": math.sqrt(2 / r0),
           "proper_time_film_M": tau, "proper_time_film_days": tau * TG / DAY, "material_time_film_M": tau / 4,
           "playback_s": 300.0, "mean_compression": tau * TG / 300.0,
           "alternative_rest_at_60": {"E": math.sqrt(1 - 2 / r0), "note": "not used; would start at zero inward speed"}}
    # Proper time from 60 to the horizon and to 0.75, and coordinate time to the horizon diverges (t -> inf at r = 2).
    out["tau_60_to_horizon_M"] = (r0 ** 1.5 - 2 ** 1.5) / (1.5 * math.sqrt(2))
    return out


def clock_comparison(tau_film):
    """Orbits completed during the film at each radius under candidate material clocks."""
    rows = {}
    for r in (6.0, 18.0, 60.0, 200.0):
        kep = r ** -1.5
        rows[str(r)] = {
            "current_pattern_orbits": pattern_rate(r) * tau_film / 4 / (2 * math.pi),
            "keplerian_per_observer_proper_time_orbits": kep * tau_film / (2 * math.pi),
            "keplerian_material_proper_time_orbits": kep / math.sqrt(1 - 3 / r) * tau_film / (2 * math.pi),
        }
    return rows


def travel_time(r_obs, alpha, phi_target):
    """Schwarzschild coordinate time from the crossing at orbit angle phi_target back to the observer (past-directed ray),
    integrated in phi with u(phi) from the reference path."""
    path = ref.trace(r_obs, math.cos(alpha), math.sin(alpha), True)
    if path.kind not in ("escape", "capture") or path.inverse_b2 <= 0:
        return None
    b = 1 / math.sqrt(path.inverse_b2)
    phis = np.linspace(0.0, phi_target, 400)
    us = np.array([1 / path.radius_at(p) if p > 0 else 1 / r_obs for p in phis])
    integrand = 1 / (b * us ** 2 * (1 - 2 * us))
    return float(np.trapezoid(integrand, phis)), float(1 / us[-1])


def retarded(r_obs):
    """Direct (k = 1) and first higher-order (k = 2) crossings of sample rays in a few planes: crossing radius and coordinate
    travel time; the spread of travel time among rays landing at similar radii is the emission-time spread."""
    out = []
    for beta in np.linspace(0, 2 * math.pi, 8, endpoint=False):
        phi1 = RCH.first_crossing(beta)
        for alpha in np.linspace(0.05, math.pi - 0.05, 60):
            path = ref.trace(r_obs, math.cos(alpha), math.sin(alpha), True)
            if path.kind not in ("escape", "capture") or not path.segments:
                continue
            total = path.angle()
            for k in (0, 1):
                phi = phi1 + k * math.pi
                if phi >= total:
                    continue
                res = travel_time(r_obs, alpha, phi)
                if res and 6.0 <= res[1] <= 400.0:
                    out.append({"beta": float(beta), "alpha": float(alpha), "order": k, "rho": res[1], "t_travel_M": res[0]})
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    traj = trajectory()
    rec = {"scale": scale_table(), "trajectory": traj, "clocks": clock_comparison(traj["proper_time_film_M"]), "retarded": {}}
    for r_obs in (60.0, 30.0, 14.0):
        rays = retarded(r_obs)
        summary = {}
        for lo, hi in ((6, 18), (18, 60), (60, 200), (200, 400)):
            for k in (0, 1):
                ts = [x["t_travel_M"] for x in rays if x["order"] == k and lo <= x["rho"] < hi]
                if ts:
                    summary[f"{lo}-{hi}_n{k}"] = {"rays": len(ts), "t_min_M": min(ts), "t_max_M": max(ts), "spread_M": max(ts) - min(ts),
                                                  "spread_days": (max(ts) - min(ts)) * TG / DAY}
        rec["retarded"][str(r_obs)] = {"summary": summary, "rays": rays}
        print("observer", r_obs, {k: round(v["spread_M"], 1) for k, v in summary.items()}, flush=True)
    (OUT / "clocks.json").write_bytes(json.dumps(rec, indent=1).encode())
    s = rec["scale"]
    print(f"r_g {s['r_g_km']:.4e} km = {s['r_g_AU']:.3f} AU; t_g {s['t_g_s']:.1f} s; horizon diameter {s['horizon_diameter_AU']:.1f} AU")
    for r, v in s["radii"].items():
        print(f"r {r:>6}: {v['AU']:8.1f} AU  P {v['period_coord_days']:9.1f} d  v {v['orbital_speed_c']:.3f} c  pattern/Kepler {v['pattern_over_keplerian_per_observer_proper_time']:.2f}")
    print("trajectory", {k: (round(v, 4) if isinstance(v, float) else v) for k, v in traj.items() if not isinstance(v, (dict, str))})
    for r, v in rec["clocks"].items():
        print("orbits during film at", r, {k: round(x, 2) for k, x in v.items()})


if __name__ == "__main__":
    main()
