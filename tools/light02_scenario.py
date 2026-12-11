"""LIGHT-01/02 sections 5-7: the accretion scenarios recomputed from physical constants, independently of
tools/light01_disk.py (which is imported only for comparison).

Quantities kept apart
  lambda = L / L_Edd           L_Edd = 4 pi G M m_p c / sigma_T
  mdot   = Mdot / Mdot_Edd     Mdot_Edd = L_Edd / (0.1 c^2) (a common convention; with it mdot = lambda 0.1 / eta)
  L_full                       eta Mdot c^2 = int_6^inf 4 pi r F E dr: the whole disk, energy at infinity, both faces
  L_annulus                    the same integral over the modelled 6-18 r_g
  L_escape                     L less the photons captured by the hole (emitter-frame isotropic emission, b < sqrt 27)
F is the Page-Thorne flux per face in the orbiting gas's frame (zero torque at 6). The vertical structure is a one-zone
alpha disk (hydrostatic, gas + radiation pressure, electron scattering + Kramers opacity, alpha P stress).
Run from the project venv: python tools/light02_scenario.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/scenario"
G, C, MP, SIGMA_T = 6.67430e-11, 299792458.0, 1.67262192e-27, 6.6524587e-29
SB, KB, MSUN, AU, YR = 5.670374419e-8, 1.380649e-23, 1.98841e30, 1.495978707e11, 365.25 * 86400
A_RAD = 4 * SB / C
KAPPA_ES = 0.034          # m^2/kg (X = 0.7)
MU = 0.62
SCENARIOS = {"A": (1e8, 0.10), "B": (1e9, 0.03), "C": (1e10, 0.03)}


def pt_closed(r):
    """Page & Thorne (1974) flux in closed form for a = 0 (M = Mdot = 1), x = sqrt r, s = sqrt 3:
    F = 3 / (8 pi) / (x^4 (x^3 - 3 x)) [x - x0 + (s / 2) ln((x + s)(x0 - s) / ((x - s)(x0 + s)))]."""
    x, x0, s = np.sqrt(np.asarray(r, float)), math.sqrt(6.0), math.sqrt(3.0)
    br = x - x0 + 0.5 * s * np.log((x + s) * (x0 - s) / ((x - s) * (x0 + s)))
    return 3 / (8 * math.pi) / (x ** 4 * (x ** 3 - 3 * x)) * br


def energy(r):
    return (1 - 2 / r) / np.sqrt(1 - 3 / r)


def capture_fraction(r, n=400):
    """Fraction of the energy (at infinity) radiated upward from radius r that the hole captures: isotropic specific
    intensity in the orbiting frame, dP ~ cos(theta) dOmega g_inf; a photon is captured if it starts inward with
    b = L/E < sqrt 27 (r > 3)."""
    ct = (np.arange(n) + 0.5) / n
    ph = (np.arange(2 * n) + 0.5) / (2 * n) * 2 * np.pi
    ct, ph = np.meshgrid(ct, ph, indexing="ij")
    st = np.sqrt(1 - ct ** 2)
    k_r, k_p, k_z = st * np.cos(ph), st * np.sin(ph), ct
    v = 1 / math.sqrt(r - 2)
    gam = 1 / math.sqrt(1 - v * v)
    e_s, kp_s = gam * (1 + v * k_p), gam * (k_p + v)               # static frame
    e_inf = e_s * math.sqrt(1 - 2 / r)
    b = r * np.sqrt(kp_s ** 2 + k_z ** 2) / e_inf
    w = ct * e_inf
    return float((w * ((k_r < 0) & (b < math.sqrt(27)))).sum() / w.sum())


def vertical(m, r, flux, alpha=0.1):
    """One-zone structure at radius r (r_g), flux per face (W/m^2): H, Sigma, T_mid, pressures, optical depths, Toomre Q."""
    rg = G * m * MSUN / C ** 2
    om = C / rg * r ** -1.5

    def state(t):
        kap = KAPPA_ES
        for _ in range(200):
            sig = 8 * SB * t ** 4 / (3 * kap * flux)
            h = math.sqrt(flux / (0.75 * alpha * sig * om ** 3))
            rho = sig / (2 * h)
            kff = 6.4e18 * rho * t ** -3.5           # Kramers free-free, SI (6.4e22 cgs)
            new = KAPPA_ES + kff
            if abs(new / kap - 1) < 1e-10:
                break
            kap = math.sqrt(kap * new)
        pg, pr = rho * KB * t / (MU * MP), A_RAD * t ** 4 / 3
        return 0.5 * sig * om ** 2 * h - pg - pr, sig, h, rho, kff, pg, pr
    ts = np.geomspace(1e3, 1e9, 1500)
    res = [state(t)[0] for t in ts]
    out = []
    for i in range(len(ts) - 1):
        if res[i] * res[i + 1] < 0:
            lo, hi = ts[i], ts[i + 1]
            s0 = res[i] > 0
            for _ in range(80):
                mid = math.sqrt(lo * hi)
                lo, hi = (mid, hi) if (state(mid)[0] > 0) == s0 else (lo, mid)
            _, sig, h, rho, kff, pg, pr = state(lo)
            tau_es, tau_ff = KAPPA_ES * sig / 2, kff * sig / 2
            out.append(dict(T_mid=lo, Sigma_kg_m2=sig, H_over_r=h / (r * rg), rad_over_gas=pr / pg, tau_es=tau_es,
                            tau_eff=math.sqrt(tau_ff * (tau_ff + tau_es)), toomre_Q=om ** 2 * h / (math.pi * G * sig)))
    return out


def main():
    from cosmic_engine import spectral as S, spectral_gpu as SG
    from cosmic_engine.offline import InfallTimeline, RadialInfall
    OUT.mkdir(parents=True, exist_ok=True)
    r = np.unique(np.concatenate([6 + np.geomspace(1e-6, 12, 3000), np.geomspace(18, 1e7, 6000)]))
    quad = SG.page_thorne_flux(np.linspace(6.5, 60, 60))
    closed = pt_closed(np.linspace(6.5, 60, 60))
    f = pt_closed(r)
    eta = 1 - math.sqrt(8 / 9)
    dl = 4 * np.pi * r * f * energy(r)
    lum = np.trapezoid(dl, r)
    ann = r <= 18.0
    f_ann = np.trapezoid(dl[ann], r[ann]) / eta
    rc = np.linspace(6.05, 60, 60)
    cap = np.interp(r, rc, [capture_fraction(x) for x in rc], right=0.0)
    res = dict(checks=dict(closed_vs_quadrature_max_rel=float(np.abs(quad / closed - 1).max()), eta=eta,
                           luminosity_integral_over_eta=float(lum / eta), far_limit_F_r3_over_3_8pi=float(f[-1] * r[-1] ** 3 / (3 / (8 * np.pi))),
                           L_Edd_per_Msun_W=4 * np.pi * G * MSUN * MP * C / SIGMA_T),
               annulus_fraction_of_L=float(f_ann), captured_fraction_full=float(np.trapezoid(dl * cap, r) / lum),
               captured_fraction_annulus=float(np.trapezoid((dl * cap)[ann], r[ann]) / np.trapezoid(dl[ann], r[ann])), scenarios={})
    i_pk = int(f.argmax())
    res["checks"]["peak_r"], res["checks"]["peak_f"] = float(r[i_pk]), float(f[i_pk])
    vis = S.grid(1.0)
    fall, tl = RadialInfall(60.0), InfallTimeline(300.0)
    tau = lambda a, b: (a ** 1.5 - b ** 1.5) / (1.5 * math.sqrt(2))
    film = [dict(t=t, r=float(fall.radius_at_time(tl.proper_time_at(t, fall))),
                 rate=float((tl.proper_time_at(min(t + .05, 300), fall) - tl.proper_time_at(max(t - .05, 0), fall)) / (min(t + .05, 300) - max(t - .05, 0))))
            for t in (0.0, 60.0, 120.0, 180.0, 230.0, 239.0, 241.0, 270.0, 300.0)]
    for name, (m, lam) in SCENARIOS.items():
        ledd = 4 * np.pi * G * m * MSUN * MP * C / SIGMA_T
        L = lam * ledd
        mdot = L / (eta * C ** 2)
        rg = G * m * MSUN / C ** 2
        tg = rg / C
        flux = f * mdot * C ** 2 / rg ** 2
        t_eff = (flux / SB) ** 0.25
        sel = r <= 2000
        vis_rad = np.array([np.trapezoid(S.planck_lam(vis, max(t, 1.0)), vis) * np.pi for t in t_eff[sel]])     # W/m^2 per face
        vis_l = 4 * np.pi * r[sel] * vis_rad * rg ** 2                                  # local frame, both faces
        vis_ann = np.trapezoid(vis_l[r[sel] <= 18], r[sel][r[sel] <= 18])
        vs = {str(x): vertical(m, x, float(np.interp(x, r, flux))) for x in (7.0, 9.55, 18.0, 30.0, 60.0, 100.0, 300.0)}
        edge = None
        for x in np.geomspace(7, 5000, 120):
            v = vertical(m, float(x), float(np.interp(x, r, flux)))
            if v and v[0]["toomre_Q"] < 1:
                edge = float(x); break
        hr = G * m * MSUN * 2 * 2.0 / (2 * rg) ** 3
        res["scenarios"][name] = dict(
            mass_msun=m, lambda_edd=lam, mdot_over_mdotedd_eta0p1=lam * 0.1 / eta, L_edd_W=ledd, L_full_W=L, L_full_erg_s=L * 1e7,
            Mdot_kg_s=mdot, Mdot_msun_yr=mdot * YR / MSUN, L_annulus_W=float(L * f_ann), L_escape_full_W=float(L * (1 - res["captured_fraction_full"])),
            T_max_K=float(t_eff.max()), peak_flux_W_m2=float(flux.max()), visible_local_annulus_W=float(vis_ann),
            visible_local_to_2000rg_W=float(np.trapezoid(vis_l, r[sel])),
            r_g_m=rg, horizon_radius_AU=2 * rg / AU, horizon_diameter_AU=4 * rg / AU, annulus_inner_AU=6 * rg / AU, annulus_outer_AU=18 * rg / AU,
            start_60rg_AU=60 * rg / AU, GM_c3_s=tg, infall_60_to_horizon_days=tau(60, 2) * tg / 86400, horizon_to_film_end_h=tau(2, 0.75) * tg / 3600,
            film_end_to_singularity_h=tau(0.75, 0) * tg / 3600, orbital_period_days={str(x): 2 * math.pi * x ** 1.5 * tg / 86400 for x in (6, 9.55, 12, 18)},
            film_compression_mean=tau(60, 0.75) * tg / 300.0, film_compression={f"{q['t']:g}s r={q['r']:.2f}": q["rate"] * tg for q in film},
            tidal_2m_horizon_m_s2=hr, vertical_alpha0p1=vs, toomre_edge_rg=edge,
            vertical_alpha0p01={str(x): vertical(m, x, float(np.interp(x, r, flux)), 0.01) for x in (9.55, 18.0)})
    from light01_disk import OUT as OLD
    old = json.loads((OLD / "scenario.json").read_text())
    res["old_data_check"] = {n: {k: [o[a], res["scenarios"][n][b]] for k, a, b in (("L", "luminosity_w", "L_full_W"), ("T_max", "t_max_k", "T_max_K"), ("Mdot", "mdot_kg_s", "Mdot_kg_s"))}
                             for n, (m, lam) in SCENARIOS.items() for o in old["rows"] if o["mass_msun"] == m and o["eddington_ratio"] == lam}
    (OUT / "scenario.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "scenarios"}, indent=1))
    for n, s in res["scenarios"].items():
        print(n, json.dumps({k: v for k, v in s.items() if not k.startswith("vertical")}, default=float))
        for a, b in s["vertical_alpha0p1"].items():
            print("   r", a, [{k: f"{v:.3g}" for k, v in x.items()} for x in b])
        print("   alpha .01", s["vertical_alpha0p01"])


if __name__ == "__main__":
    main()
