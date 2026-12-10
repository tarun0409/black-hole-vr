"""LIGHT-01/01 sections 15-17: the physical accretion scenario and the disk emission candidates.

  scenario   thin-disk (Page-Thorne) effective temperatures, luminosities, visible fractions, colours and regimes for
             stellar-mass and supermassive black holes over Eddington ratios; tidal acceleration at the horizon; the
             disk's surface luminance against the background starlight; the visible-band response to g.
Run from the project venv: python tools/light01_disk.py scenario
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import spectral as S  # noqa: E402
from cosmic_engine import spectral_gpu as SG  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/01/disk"
G_SI = 6.67430e-11
C = S.C
M_SUN = 1.98892e30
L_EDD_PER_MSUN = 1.2572e31         # W (electron scattering, hydrogen)
ETA = 1 - math.sqrt(8 / 9)         # Schwarzschild thin-disk efficiency (ISCO binding energy), 0.0572


def scenario():
    r = np.linspace(6.0, 18.0, 1201)
    f = SG.page_thorne_flux(r)                  # F in units of Mdot c^2 / r_g^2
    i_peak = int(f.argmax())
    lam_fine = np.geomspace(10.0, 1e6, 6000)    # nm, for bolometric and visible fractions
    vis = S.grid(1.0)
    out = dict(efficiency=ETA, page_thorne_peak_r=float(r[i_peak]), page_thorne_peak_f=float(f[i_peak]), rows=[])
    for m in (10.0, 1e5, 4e6, 1e8, 1e9, 1e10):
        r_g = G_SI * m * M_SUN / C ** 2
        for edd in (0.01, 0.03, 0.1, 0.3, 1.0):
            mdot = edd * L_EDD_PER_MSUN * m / (ETA * C ** 2)
            flux = f * mdot * C ** 2 / r_g ** 2
            t = (np.maximum(flux, 0) / S.SIGMA_SB) ** 0.25
            t_max = float(t.max())
            # Disk-integrated rest-frame spectrum over the 6-18 r_g annulus (area-weighted), its visible share and colour.
            w = r * np.gradient(r)
            spec_fine = (S.planck_lam(lam_fine, t[::10, None]) * w[::10, None]).sum(0)
            bol = np.trapezoid(spec_fine, lam_fine)
            spec_vis = (S.planck_lam(vis, t[::10, None]) * w[::10, None]).sum(0)
            vis_frac = float(np.trapezoid(spec_vis, vis) / bol)
            xyz = S.xyz(vis, spec_vis)
            peak_nm = 2.897771955e6 / t_max
            # Tidal acceleration across 2 m at the horizon (radial stretching, 2 G M L / r^3).
            r_h = 2 * r_g
            tidal = 2 * G_SI * m * M_SUN * 2.0 / r_h ** 3
            regime = "ADAF / RIAF (optically thin, hot; not a thin disk)" if edd < 0.01 else \
                ("thin disk (optically thick)" if edd <= 0.3 else "slim disk (H/r ~ 1, advective)")
            out["rows"].append(dict(mass_msun=m, eddington_ratio=edd, mdot_kg_s=mdot, luminosity_w=edd * L_EDD_PER_MSUN * m,
                                    t_max_k=t_max, peak_wavelength_nm=peak_nm, visible_fraction=vis_frac,
                                    disk_xy=[float(v) for v in S.chromaticity(xyz)], tidal_m_s2_over_2m=tidal,
                                    r_g_m=r_g, regime=regime))
    # Disk surface luminance against the starlight background.
    sky = dict(dark_sky_22_mag_arcsec2_cd_m2=10.8e4 * 10 ** (-0.4 * 22.0), milky_way_band_cd_m2=1e-3)
    for t in (3000.0, 6000.0, 2e4, 1e5, 1e7):
        sky[f"blackbody_{t:.0f}K_cd_m2"] = float(S.xyz(vis, S.planck_lam(vis, t))[1] * S.KM)
    out["surface_luminance"] = sky
    # The visible-band response to g of blackbody surfaces: Y(g) / Y(1) against g^4 (bolometric) and g^3, and colour.
    resp = {}
    for t in (5000.0, 1e4, 2e4, 6e4, 1e5, 1e7):
        y1 = S.xyz(vis, S.planck_lam(vis, t))
        row = {}
        for g in (0.4, 0.5, 0.7, 1.4, 2.0, 3.0, 4.5, 6.5, 8.2):
            x = S.xyz(vis, S.planck_lam(vis, g * t))
            row[str(g)] = dict(Y_ratio=float(x[1] / y1[1]), log_slope=float(math.log(x[1] / y1[1]) / math.log(g)),
                               xy=[float(v) for v in S.chromaticity(x)])
        resp[f"{t:.0f}K"] = row
    out["visible_response_to_g"] = resp
    # Colour correction (D3): f^-4 B(f T) against B(T): the observed visible luminance and colour at fixed T_eff.
    cc = {}
    for t in (2e4, 1e5):
        b = S.xyz(vis, S.planck_lam(vis, t))
        for fc in (1.4, 1.7, 2.4):
            x = S.xyz(vis, S.planck_lam(vis, fc * t)) / fc ** 4
            cc[f"T{t:.0f}_f{fc}"] = dict(Y_ratio=float(x[1] / b[1]), duv=float(S.delta_uv(x, b)))
    out["colour_correction"] = cc
    # Newtonian (legacy) versus Page-Thorne radial temperature profiles.
    tn, rr = SG.temperature_profile(model="newtonian")
    tp, _ = SG.temperature_profile()
    out["profiles"] = dict(r=[float(v) for v in rr[::4]], newtonian=[float(v) for v in tn[::4]], page_thorne=[float(v) for v in tp[::4]])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "scenario.json").write_text(json.dumps(out, indent=1))
    for row in out["rows"]:
        print(f"M {row['mass_msun']:8.0e} Edd {row['eddington_ratio']:5.2f}  T_max {row['t_max_k']:10.3g} K  peak {row['peak_wavelength_nm']:8.1f} nm  "
              f"vis {row['visible_fraction']:.3g}  xy {row['disk_xy'][0]:.3f},{row['disk_xy'][1]:.3f}  tidal {row['tidal_m_s2_over_2m']:.3g} m/s2  {row['regime']}")
    print(json.dumps(out["surface_luminance"], indent=1))
    for k, v in out["visible_response_to_g"].items():
        print(k, " ".join(f"g{g}:{d['Y_ratio']:.3g}(n={d['log_slope']:.2f})" for g, d in v.items()))
    print(json.dumps(out["colour_correction"]))


if __name__ == "__main__":
    {"scenario": scenario}[sys.argv[1]]()
