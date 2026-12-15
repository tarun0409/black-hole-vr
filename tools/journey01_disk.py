"""JOURNEY-01/01 sections 5-7, 13, 16: the extended thin disk of scenario B, radius by radius.

Scenario B: M = 1e9 Msun, L = 0.03 L_Edd (L_Edd = 4 pi G M m_p c / sigma_T), Schwarzschild, zero torque at r_in = 6 M,
eta = 1 - E(6) = 0.0572, Mdot = L / (eta c^2). F(r): Page & Thorne (1974) flux per face in the orbiting gas's frame.
Checks: the closed form (tools/light02_scenario.pt_closed) against the renderer's own quadrature
(cosmic_engine.spectral_gpu.page_thorne_flux, the implemented law), and T_max against the accepted 29,225 K.

Luminosities, both faces, for outer radii R:
  L_inf(R)    = int_6^R 4 pi r F E dr        energy at infinity (Page-Thorne's conserved luminosity; r dr is the
                                              equatorial sqrt(-g) element in Schwarzschild coordinates; L_inf(inf) = eta Mdot c^2)
  L_loc(R)    = int_6^R 2 F dA_co             energy emitted in the gas's own frame, dA_co = 2 pi r gamma dr / sqrt(1 - 2/r)
                                              (comoving proper area: radial proper length, azimuth lengthened by gamma)
  coordinate area 2 pi r dr and the static proper area 2 pi r dr / sqrt(1 - 2/r) are reported for comparison
  visible     the same integrals of the 380-780 nm band power and of the luminous flux (CIE Y) of B(T(r)) (local, rest
              frame; the observed share depends on the observer and is measured by rendering, not here)
Emission-weighted radius: the mean radius weighted by dL_inf (bolometric) and by the visible luminous flux.
Per radius: T_eff, the one-zone alpha disk (tools/light02_scenario.vertical: H/r, P_rad/P_gas, tau_es, tau_eff, Toomre Q)
at alpha = 0.1, orbital period, thermal time 1/(alpha Omega), viscous time (r/H)^2 / (alpha Omega) (seconds and days),
and the self-gravity radius where Q = 1.
Output: renders/refinements/JOURNEY-01/01/disk/disk.json. Run from the project venv: python tools/journey01_disk.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light02_scenario as LS  # noqa: E402
from cosmic_engine import spectral as S  # noqa: E402
from cosmic_engine.spectral_gpu import page_thorne_flux  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/01/disk"
M, LAMBDA = 1e9, 0.03
RADII = (18.0, 30.0, 60.0, 100.0, 200.0, 400.0, 600.0, 1000.0, 2000.0)
DAY = 86400.0


def scenario():
    m = M * LS.MSUN
    rg = LS.G * m / LS.C ** 2
    l_edd = 4 * math.pi * LS.G * m * LS.MP * LS.C / LS.SIGMA_T
    eta = 1 - LS.energy(6.0)
    mdot = LAMBDA * l_edd / (eta * LS.C ** 2)
    return dict(m_kg=m, rg_m=rg, tg_s=rg / LS.C, l_edd_W=l_edd, eta=eta, mdot_kg_s=mdot, mdot_msun_yr=mdot / LS.MSUN * LS.YR,
                l_W=LAMBDA * l_edd)


def band(t, lo=380e-9, hi=780e-9):
    """Per unit area of a blackbody surface (one face): W/m^2 in [lo, hi] and lm/m^2 (CIE Y, 683 lm/W at 555 nm)."""
    lam = S.grid(1.0)
    t = np.atleast_1d(np.asarray(t, float))
    spec = S.planck_lam(lam, t[:, None])                           # spectral radiance, W m^-3 sr^-1 (pi for exitance)
    sel = (lam >= lo) & (lam <= hi)
    power = math.pi * np.trapezoid(spec[:, sel], lam[sel], axis=1)
    lum = math.pi * S.xyz(lam, spec)[:, 1] * S.KM / S.KM * 683.0 if False else math.pi * S.xyz(lam, spec)[:, 1] * S.KM
    return power, lum


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sc = scenario()
    r = np.geomspace(6.0, 4000.0, 60001)
    f = LS.pt_closed(r)
    f[0] = 0.0
    e = LS.energy(r)
    v = 1 / np.sqrt(r - 2)
    gam = 1 / np.sqrt(1 - v * v)
    flux_si = f * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2           # W/m^2 per face
    t_eff = (flux_si / LS.SB) ** 0.25
    i_max = int(np.argmax(t_eff))
    # The implemented law against the closed form.
    rc = np.array([6.5, 9.55, 12.0, 18.0, 30.0, 100.0, 1000.0])
    check = {"r": rc.tolist(), "closed": LS.pt_closed(rc).tolist(), "implemented_quadrature": page_thorne_flux(rc).tolist()}
    check["max_rel_diff"] = float(np.max(np.abs(np.array(check["implemented_quadrature"]) / np.array(check["closed"]) - 1)))
    rg2 = sc["rg_m"] ** 2
    d_inf = 4 * math.pi * r * f * e                                      # dL_inf/dr per M=Mdot=1
    d_loc = 2 * flux_si * 2 * math.pi * r * gam / np.sqrt(1 - 2 / r) * rg2  # W per r_g
    d_coord = 2 * flux_si * 2 * math.pi * r * rg2
    pw, lm = band(t_eff)
    d_vis = 2 * pw * 2 * math.pi * r * gam / np.sqrt(1 - 2 / r) * rg2
    d_lum = 2 * lm * 2 * math.pi * r * gam / np.sqrt(1 - 2 / r) * rg2
    cum = lambda d: np.concatenate([[0.0], np.cumsum(0.5 * (d[1:] + d[:-1]) * np.diff(r))])
    c_inf, c_loc, c_coord, c_vis, c_lum = map(cum, (d_inf, d_loc, d_coord, d_vis, d_lum))
    c_rinf, c_rlum = cum(d_inf * r), cum(d_lum * r)
    total_inf = sc["eta"]                                                # analytic L_inf(inf) / (Mdot c^2)
    rows = {}
    for R in RADII:
        k = int(np.searchsorted(r, R))
        vert = LS.vertical(M, R, float(flux_si[k]))
        vert = vert[-1] if vert else {}
        om = LS.C / sc["rg_m"] * R ** -1.5
        rows[str(int(R))] = {
            "L_inf_W": float(c_inf[k] * sc["mdot_kg_s"] * LS.C ** 2), "L_inf_fraction": float(c_inf[k] / total_inf),
            "L_local_W": float(c_loc[k]), "L_coordinate_area_W": float(c_coord[k]),
            "visible_380_780_W": float(c_vis[k]), "luminous_flux_lm": float(c_lum[k]),
            "emission_weighted_r_bolometric": float(c_rinf[k] / c_inf[k]), "emission_weighted_r_visible": float(c_rlum[k] / c_lum[k]),
            "T_eff_at_R_K": float(t_eff[k]), "flux_per_face_W_m2": float(flux_si[k]),
            "H_over_r": vert.get("H_over_r"), "rad_over_gas": vert.get("rad_over_gas"), "tau_es": vert.get("tau_es"),
            "tau_eff": vert.get("tau_eff"), "toomre_Q": vert.get("toomre_Q"), "T_mid_K": vert.get("T_mid"),
            "orbital_period_days": float(2 * math.pi / om / DAY), "thermal_time_days": float(1 / (0.1 * om) / DAY),
            "viscous_time_years": float((1 / vert["H_over_r"]) ** 2 / (0.1 * om) / LS.YR) if vert else None,
            "R_AU": float(R * sc["rg_m"] / LS.AU)}
    # Visible fractions relative to the disk out to 4,000 r_g (beyond which T < 1,000 K and the visible light is negligible).
    for R, row in rows.items():
        row["visible_fraction_of_4000"] = row["luminous_flux_lm"] / float(c_lum[-1])
        row["visible_fraction_inner_18"] = float(c_lum[int(np.searchsorted(r, 18.0))]) / row["luminous_flux_lm"]
    # Self-gravity radius (Q = 1) and the radiation/gas pressure transition.
    qs, rs = [], np.geomspace(100, 4000, 120)
    for R in rs:
        k = int(np.searchsorted(r, R))
        vv = LS.vertical(M, R, float(flux_si[k]))
        qs.append((vv[-1]["toomre_Q"], vv[-1]["rad_over_gas"]) if vv else (np.nan, np.nan))
    qs = np.array(qs)
    r_sg = float(np.interp(0.0, -np.log(qs[:, 0]), rs)) if np.nanmin(qs[:, 0]) < 1 < np.nanmax(qs[:, 0]) else None
    r_pt = float(np.interp(0.0, -np.log(qs[:, 1]), rs)) if np.nanmin(qs[:, 1]) < 1 < np.nanmax(qs[:, 1]) else None
    out = {"scenario": sc, "flux_check": check, "T_max_K": float(t_eff[i_max]), "r_T_max": float(r[i_max]),
           "L_inf_fraction_18_check": rows["18"]["L_inf_fraction"], "rows": rows,
           "self_gravity_radius_Q1": r_sg, "radiation_gas_equality_radius": r_pt,
           "profile": {"r": r[::600].tolist(), "T_eff_K": t_eff[::600].tolist(), "dLinf_dlnr_frac": (d_inf * r / total_inf)[::600].tolist(),
                       "dLum_dlnr_frac": (d_lum * r / c_lum[-1])[::600].tolist()}}
    (OUT / "disk.json").write_bytes(json.dumps(out, indent=1).encode())
    print("T_max", round(out["T_max_K"]), "at", round(out["r_T_max"], 2), "flux check", check["max_rel_diff"])
    print("R_sg(Q=1)", r_sg, "P_rad = P_gas at", r_pt)
    for R, row in rows.items():
        print(f"{R:>5} Linf {row['L_inf_fraction']*100:5.1f}%  vis {row['visible_fraction_of_4000']*100:5.1f}%  T {row['T_eff_at_R_K']:7.0f}  "
              f"r_bol {row['emission_weighted_r_bolometric']:6.1f} r_vis {row['emission_weighted_r_visible']:6.1f}  "
              f"H/r {row['H_over_r'] or 0:.4f} Prad/Pgas {row['rad_over_gas'] or 0:8.2f} tau_eff {row['tau_eff'] or 0:9.1f} Q {row['toomre_Q'] or 0:9.2f} "
              f"P {row['orbital_period_days']:7.1f} d  t_th {row['thermal_time_days']:7.1f} d  t_visc {row['viscous_time_years'] or 0:9.0f} yr  {row['R_AU']:7.0f} AU")


if __name__ == "__main__":
    main()
