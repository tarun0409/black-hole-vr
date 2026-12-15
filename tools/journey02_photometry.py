"""JOURNEY-01/02 section 5: corrected radial photometry of scenario B (CPU).

Correction: tools/journey01_disk.py integrated the 380-780 nm band with limits in metres (380e-9) against a wavelength grid in
nanometres, so the band selected nothing and visible_380_780_W was 0 for every radius. Its luminous flux (CIE Y over the whole
360-830 nm grid) was correct. JOURNEY-01/01's tool and outputs are kept unchanged (frozen); this tool replaces the diagnostic.

Quantities (both faces, scenario B, Page-Thorne flux F(r) per face in the gas frame; conventions of JOURNEY-01/01):
  L_bol_local      locally emitted bolometric power   int 2 F dA_co, comoving proper area dA_co = 2 pi r gamma dr / sqrt(1 - 2/r)
  L_inf            conserved luminosity at infinity   int 4 pi r F E dr (Page-Thorne's conserved quantity; analytic total eta Mdot c^2)
  P_vis            local visible-band radiant power   int 2 (pi int_380^780 B_lambda(T_eff) dlambda) dA_co        [W]
  Phi_v            local CIE photopic luminous flux    int 2 (pi K_m int ybar B_lambda(T_eff) dlambda) dA_co   [lm]
  (observer-dependent received radiance is measured from renders: section 12 of the report and tools/journey02_received.py)
Reference cutoffs: fractions are given against the disk to 4,000 r_g (JOURNEY-01/01's reference), 10^4 and 10^5 r_g.
Taper: the renderer's 1.8 r_g linear coverage ramp (R - 1.8 to R) applied to the untapered integrand, reported separately.
Independent check: the visible band and luminous efficacy of single blackbodies against closed-form values (Wien peak, the
5,800 K and 2,856 K (CIE A) luminous efficacies of about 93 and 15 lm/W).
Output: renders/refinements/JOURNEY-01/02/photometry/photometry.json"""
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
from journey01_disk import scenario  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/photometry"
RADII = (18.0, 30.0, 60.0, 100.0, 200.0, 300.0, 400.0, 563.0, 600.0, 1000.0, 2000.0, 4000.0)
CUTOFFS = (4000.0, 1e4, 1e5)
RAMP = 1.8


def band(t, lo_nm=380.0, hi_nm=780.0):
    """Per unit area of one blackbody face: (W/m^2 in [lo, hi] nm, lm/m^2 photopic, W/m^2 bolometric)."""
    lam = S.grid(0.5)
    t = np.atleast_1d(np.asarray(t, float))
    spec = S.planck_lam(lam, t[:, None])                 # W m^-2 sr^-1 nm^-1
    sel = (lam >= lo_nm) & (lam <= hi_nm)
    power = math.pi * np.trapezoid(spec[:, sel], lam[sel], axis=1)
    lum = math.pi * S.xyz(lam, spec)[:, 1] * S.KM
    return power, lum, LS.SB * t ** 4


def blackbody_checks():
    t = np.array([2856.0, 5800.0, 10000.0, 30000.0])
    p, lm, bol = band(t)
    # independent: direct trapezoid on a fine grid of the visible fraction with Planck in SI (no project code)
    h, c, k = 6.62607015e-34, 2.99792458e8, 1.380649e-23
    lam = np.linspace(380e-9, 780e-9, 40001)
    ref = []
    for T in t:
        b = 2 * h * c ** 2 / lam ** 5 / np.expm1(h * c / (lam * k * T))
        ref.append(math.pi * np.trapezoid(b, lam))
    return {"T_K": t.tolist(), "visible_W_m2": p.tolist(), "visible_W_m2_independent": ref,
            "visible_rel_err": (p / np.array(ref) - 1).tolist(), "visible_fraction": (p / bol).tolist(),
            "efficacy_lm_per_W": (lm / bol).tolist()}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sc = scenario()
    r = np.geomspace(6.0, 1e5, 200001)
    f = LS.pt_closed(r)
    f[0] = 0.0
    e = LS.energy(r)
    v = 1 / np.sqrt(r - 2)
    gam = 1 / np.sqrt(1 - v * v)
    flux_si = f * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2
    t_eff = (flux_si / LS.SB) ** 0.25
    rg2 = sc["rg_m"] ** 2
    area = 2 * math.pi * r * gam / np.sqrt(1 - 2 / r) * rg2          # comoving proper area per r_g (one face)
    pv, lm, bol = band(t_eff)
    dens = {"L_inf_W": 4 * math.pi * r * f * e * sc["mdot_kg_s"] * LS.C ** 2,
            "L_bol_local_W": 2 * flux_si * area, "P_vis_W": 2 * pv * area, "Phi_v_lm": 2 * lm * area}
    cum = {k: np.concatenate([[0.0], np.cumsum(0.5 * (d[1:] + d[:-1]) * np.diff(r))]) for k, d in dens.items()}
    at = lambda k, R: float(np.interp(R, r, cum[k]))

    def tapered(k, R):
        """Integral to R with the coverage ramp from R - RAMP to R (linear)."""
        lo = R - RAMP
        rr = np.linspace(lo, R, 2001)
        d = np.interp(rr, r, dens[k]) * (R - rr) / RAMP
        return at(k, lo) + float(np.trapezoid(d, rr))

    rows = {}
    for R in RADII:
        row = {"T_eff_K": float(np.interp(R, r, t_eff))}
        for k in dens:
            row[k] = at(k, R)
            row[k + "_tapered"] = tapered(k, R)
            row[k + "_taper_loss_fraction"] = 1 - row[k + "_tapered"] / row[k]
            for c in CUTOFFS:
                row[f"{k}_fraction_of_{int(c)}"] = row[k] / at(k, c)
        row["L_inf_fraction_analytic_total"] = row["L_inf_W"] / (sc["eta"] * sc["mdot_kg_s"] * LS.C ** 2)
        row["visible_band_fraction_of_bolometric"] = row["P_vis_W"] / row["L_bol_local_W"]
        row["luminous_efficacy_lm_per_W"] = row["Phi_v_lm"] / row["L_bol_local_W"]
        rows[str(int(R))] = row
    out = {"scenario": sc, "blackbody_checks": blackbody_checks(), "rows": rows, "cutoffs": CUTOFFS, "ramp_r_g": RAMP,
           "totals": {k: {str(int(c)): at(k, c) for c in CUTOFFS} for k in dens},
           "note": "fractions of P_vis and Phi_v against 4,000 / 10^4 / 10^5 r_g; L_inf also against the analytic total"}
    (OUT / "photometry.json").write_bytes(json.dumps(out, indent=1).encode())
    print("blackbody checks: visible rel err", [f"{x:.1e}" for x in out["blackbody_checks"]["visible_rel_err"]],
          "efficacy", [round(x, 1) for x in out["blackbody_checks"]["efficacy_lm_per_W"]])
    print(f"{'R':>5} {'T':>6}  {'Linf%':>6} {'Lbol%4k':>7} {'Pvis%4k':>7} {'Pvis%1e5':>8} {'Phi%4k':>6} {'Phi%1e5':>7}  "
          f"{'Pvis W':>9} {'Phi lm':>9}  taper loss Linf/Pvis/Phi")
    for R, w in rows.items():
        print(f"{R:>5} {w['T_eff_K']:6.0f}  {w['L_inf_fraction_analytic_total']*100:6.1f} {w['L_bol_local_W_fraction_of_4000']*100:7.1f} "
              f"{w['P_vis_W_fraction_of_4000']*100:7.1f} {w['P_vis_W_fraction_of_100000']*100:8.1f} {w['Phi_v_lm_fraction_of_4000']*100:6.1f} "
              f"{w['Phi_v_lm_fraction_of_100000']*100:7.1f}  {w['P_vis_W']:9.2e} {w['Phi_v_lm']:9.2e}  "
              f"{w['L_inf_W_taper_loss_fraction']*100:.3f}/{w['P_vis_W_taper_loss_fraction']*100:.3f}/{w['Phi_v_lm_taper_loss_fraction']*100:.3f}%")


if __name__ == "__main__":
    main()
