"""JOURNEY-01/02 section 6: observed-temperature distributions of the extended disk candidates (float64, CPU).

For each observer state (the film's falling observer at radius r; beyond 60 r_g the same marginally bound geodesic) and each
sky direction (launch angle alpha from the outward radial with cos alpha uniform, azimuth beta uniform: equal solid angle),
the float64 Schwarzschild reference (tools/lens01_reference.py) gives every disk-plane crossing rho_k = 1/u(phi_1 + (k-1) pi).
The visible image is the first crossing with 6 <= rho <= R_out (opaque thin disk; image order n = k - 1).
Frequency ratio at the crossing, exactly as the shader's SPECTRAL_DISK branch (black_hole.frag):
  g = 1 / (gamma (E / sqrt(1 - 2/rho) + v L / rho (t . v_disk))),  v = 1/sqrt(rho - 2), gamma = 1/sqrt(1 - v^2),
  E = 1 + V cos(alpha) (falling observer, V = sqrt(2/r); 1 for a static observer), L = r sin(alpha),
  t = d(outward)/d(phi) the ray's direction of increasing orbit angle, v_disk = N x outward (the disk's rotation sense).
Observed temperature of the ring-mean material: T_obs = g T_eff(rho) (Page-Thorne, scenario B). The material's local
temperature scatter is represented by the JOURNEY-01/01 mixture width (0.15 dex, 1 sigma); "cool tail" = T_obs x 10^-0.3.
Reported per state and R_out (solid-angle fractions of the disk-covered sky, and fractions of the received radiance,
bolometric (T_obs^4) and photopic (Y of a blackbody at T_obs)): below 3,500 K (outside the validated nodes), below 2,500 K
(outside the 3.8% domain), below 1,200 K (outside the slope table); g range by image order; approaching / receding split
(g > 1 / g < 1 relative to the gravitational-only shift).
Output: renders/refinements/JOURNEY-01/02/tobs/tobs.json. Run: python tools/journey02_tobs.py"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
import light02_scenario as LS  # noqa: E402
from cosmic_engine import spectral as S  # noqa: E402
from journey01_disk import scenario  # noqa: E402
from journey01_reach import NORMAL, first_crossing  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/tobs"
OBSERVERS = {"1000rg": 1000.0, "300rg": 300.0, "60rg": 60.0, "30rg": 30.0, "14rg": 14.0, "photon-sphere": 3.0, "horizon": 2.0,
             "interior-1rg": 1.0}
R_OUTS = (18.0, 200.0, 400.0, 563.0)
N_ALPHA, N_BETA, K_MAX = 240, 96, 4
LIMITS = (3500.0, 2500.0, 1200.0)
COOL = 10 ** -0.3


def t_eff_of(rho):
    sc = scenario()
    f = LS.pt_closed(np.maximum(rho, 6.0 + 1e-9))
    return (f * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2 / LS.SB) ** 0.25


def photopic(t):
    lam = S.grid(2.0)
    return S.xyz(lam, S.planck_lam(lam, np.atleast_1d(t)[:, None]))[:, 1]


def state(r):
    V = math.sqrt(2 / r)
    cos_a = 1 - 2 * (np.arange(N_ALPHA) + 0.5) / N_ALPHA
    betas = 2 * math.pi * (np.arange(N_BETA) + 0.5) / N_BETA
    z = np.array([0.0, 0.0, 1.0])
    rho = np.full((N_ALPHA, N_BETA, K_MAX), np.inf)
    g = np.full_like(rho, np.nan)
    for i, c in enumerate(cos_a):
        s = math.sqrt(max(0.0, 1 - c * c))
        path = ref.trace(r, float(c), float(s), True)
        if path.kind in ("excluded", "critical") or not path.segments:
            continue
        E, L = 1 + V * c, r * s
        total = path.angle()
        for j, b in enumerate(betas):
            t = np.array([math.cos(b), math.sin(b), 0.0])
            phi1 = first_crossing(b)
            for k in range(K_MAX):
                phi = phi1 + k * math.pi
                if phi >= total:
                    break
                rr = path.radius_at(phi)
                if rr is None:
                    continue
                rho[i, j, k] = rr
                if rr < 6.0:      # inside the inner edge: no disk (and no circular orbit inside 3 r_g)
                    continue
                outward = math.cos(phi) * z + math.sin(phi) * t
                ray_t = math.cos(phi) * t - math.sin(phi) * z
                vel = np.cross(NORMAL, outward)
                vel /= np.linalg.norm(vel)
                v = 1 / math.sqrt(rr - 2)
                gam = 1 / math.sqrt(1 - v * v)
                g[i, j, k] = 1 / max(gam * (E / math.sqrt(1 - 2 / rr) + v * L / rr * float(ray_t @ vel)), 1e-6)
    return rho, g


def summarise(rho, g, R):
    on = (rho >= 6.0) & (rho <= R)
    first = np.where(on.any(-1), on.argmax(-1), -1)
    hit = first >= 0
    if not hit.any():
        return {"coverage": 0.0}
    ii, jj = np.nonzero(hit)
    kk = first[hit]
    rr, gg = rho[ii, jj, kk], g[ii, jj, kk]
    teff = t_eff_of(rr)
    tobs = gg * teff
    bol = tobs ** 4
    lum = photopic(tobs)
    out = {"coverage": float(hit.mean()), "pixels": int(hit.sum()),
           "T_obs_K_percentiles_1_5_50_95": np.percentile(tobs, [1, 5, 50, 95]).tolist(),
           "g_percentiles_1_50_99": np.percentile(gg, [1, 50, 99]).tolist(),
           "by_order": {}}
    for lim in LIMITS:
        for tag, tt in (("mean", tobs), ("cool_tail", tobs * COOL)):
            m = tt < lim
            out[f"below_{int(lim)}_{tag}"] = {"solid_angle_fraction_of_disk": float(m.mean()),
                                               "bolometric_radiance_fraction": float(bol[m].sum() / bol.sum()),
                                               "photopic_radiance_fraction": float(lum[m].sum() / lum.sum())}
    for n in range(K_MAX):
        m = kk == n
        if m.any():
            out["by_order"][f"n{n}"] = {"solid_angle_fraction": float(m.sum() / hit.size),
                                        "T_obs_min_median": [float(tobs[m].min()), float(np.median(tobs[m]))],
                                        "g_min_max": [float(gg[m].min()), float(gg[m].max())]}
    ggrav = np.sqrt(1 - 2 / rr)
    out["approaching_fraction"] = float((gg > ggrav).mean())
    out["receding_T_obs_min_K"] = float(tobs[gg <= ggrav].min()) if (gg <= ggrav).any() else None
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"grid": [N_ALPHA, N_BETA, K_MAX], "limits": LIMITS, "cool_tail_factor": COOL, "states": {}}
    for name, r in OBSERVERS.items():
        t0 = time.perf_counter()
        rho, g = state(r)
        res["states"][name] = {"observer_r": r, "by_R_out": {str(int(R)): summarise(rho, g, R) for R in R_OUTS}}
        row = res["states"][name]["by_R_out"]
        print(f"{name:14s} ({time.perf_counter() - t0:4.0f}s) " + " | ".join(
            f"R{R}: cov {row[R]['coverage']:.3f} Tobs p1 {row[R].get('T_obs_K_percentiles_1_5_50_95', [0])[0]:6.0f} "
            f"<3500 {row[R].get('below_3500_mean', {}).get('solid_angle_fraction_of_disk', 0):.3f}/"
            f"{row[R].get('below_3500_mean', {}).get('photopic_radiance_fraction', 0):.4f} "
            f"<2500 {row[R].get('below_2500_mean', {}).get('solid_angle_fraction_of_disk', 0):.3f}/"
            f"{row[R].get('below_2500_mean', {}).get('photopic_radiance_fraction', 0):.5f}"
            for R in ("200", "400", "563")), flush=True)
        (OUT / "tobs.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
