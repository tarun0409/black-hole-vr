"""SCIENCE-01/05 section 2: scenario B's thickness table recomputed, and the emitting surface its own optical depths would suggest (CPU).

1. H(rho) again from tools/light02_scenario.vertical (one-zone alpha disk, alpha = 0.1, scenario B: 10^9 M_sun at 0.03 L_Edd, Page-Thorne flux
   per face with zero torque at 6 r_g), on /04's radii, taking the same branch (the last root); compared value by value with /04's table
   (renders/refinements/SCIENCE-01/04/height/thickness.json, SHA-256 recorded).
2. A radius-dependent sensitivity from the same model's optical depths. Assumed: an isothermal Gaussian atmosphere, density
   rho(z) ~ exp(-z^2 / 2H^2), at the midplane temperature (a crude assumption: real atmospheres are hotter or cooler and not isothermal);
   electron scattering opacity constant; Kramers free-free absorption ~ rho T^-3.5, so its depth goes as density squared. Then above z
     tau_es(z) = tau_es0 erfc(z / (sqrt 2 H)),   tau_ff(z) = tau_ff0 erfc(z / H)   (tau_es0, tau_ff0 one-sided midplane depths)
   Scattering photosphere: tau_es(z) = 1, z/H = sqrt 2 erfc^-1(1 / tau_es0) (the review's 3.29-3.89 for tau_es0 = 1e3-1e4).
   Thermalisation surface: tau_*(z) = sqrt(3 tau_ff (tau_ff + tau_es)) = 1 (the depth from which a thermal photon escapes; Rybicki & Lightman
   1979, section 1.7). Where tau_* never reaches 1 the disk is effectively thin to absorption there (no thermal surface; the model's
   blackbody assumption fails, a modified blackbody would apply).
Coordinates: rho is cylindrical (Schwarzschild r sin theta); z = r cos theta; near the plane the proper vertical distance is r dtheta = dz to first
order (g_thth = r^2), so H in r_g is both. H is the pressure scale height (Gaussian sigma), not the half-thickness of a photosphere.
Run: python tools/science05_height_model.py -> renders/refinements/SCIENCE-01/05/height-model.json"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "renders/refinements/SCIENCE-01/05"


def erfcinv(y):
    lo, hi = 0.0, 10.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if math.erfc(mid) > y else (lo, mid)
    return 0.5 * (lo + hi)


def solve(f, lo=0.0, hi=12.0):
    """The largest z/H where f changes from >= 1 (deep) to < 1; None if f(0) < 1."""
    if f(lo) < 1:
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) >= 1 else (lo, mid)
    return 0.5 * (lo + hi)


def main():
    import light02_scenario as LS
    from journey01_disk import M, scenario
    path = ROOT / "renders/refinements/SCIENCE-01/04/height/thickness.json"
    old = json.loads(path.read_text())
    sc = scenario()
    rho = np.array(old["rho"])
    flux = LS.pt_closed(rho) * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2
    rows, H = [], []
    for x, f in zip(rho, flux):
        v = LS.vertical(M, float(x), float(f)) if f > 0 else []
        h = v[-1]["H_over_r"] * x if v else 0.0
        H.append(h)
        if not v:
            continue
        d = v[-1]
        tes = d["tau_es"]
        tff = (-tes + math.sqrt(tes * tes + 4 * d["tau_eff"] ** 2)) / 2
        z_es = math.sqrt(2) * erfcinv(1 / tes) if tes > 1 else 0.0
        z_th = solve(lambda q: math.sqrt(3 * tff * math.erfc(q) * (tff * math.erfc(q) + tes * math.erfc(q / math.sqrt(2)))))
        rows.append({"rho": float(x), "H_rg": h, "H_over_r": d["H_over_r"], "T_mid_K": d["T_mid"], "tau_es0": tes, "tau_ff0": tff, "tau_eff0": d["tau_eff"],
                     "rad_over_gas": d["rad_over_gas"], "branches": len(v), "scattering_photosphere_over_H": z_es, "thermalisation_over_H": z_th})
    H = np.array(H)
    sel = [r for r in rows if any(abs(r["rho"] - x) / x < 0.03 for x in (6.5, 8, 10, 14, 20, 30, 60, 100, 150, 200))]
    out = {"source_table": str(path.relative_to(ROOT)), "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
           "max_abs_diff_rg": float(np.abs(H - np.array(old["H"])).max()), "max_rel_diff": float(np.max(np.abs(H - np.array(old["H"])) / np.maximum(np.array(old["H"]), 1e-30))),
           "gaussian_examples": {f"tau0={t:g}": math.sqrt(2) * erfcinv(1 / t) for t in (1e3, 1e4)},
           "range_over_6_200": {"scattering_photosphere_over_H": [min(r["scattering_photosphere_over_H"] for r in rows if r["rho"] <= 200), max(r["scattering_photosphere_over_H"] for r in rows if r["rho"] <= 200)],
                                "thermalisation_over_H": [min((r["thermalisation_over_H"] or 0) for r in rows if r["rho"] <= 200), max((r["thermalisation_over_H"] or 0) for r in rows if r["rho"] <= 200)],
                                "no_thermal_surface_radii": [r["rho"] for r in rows if r["thermalisation_over_H"] is None and r["rho"] <= 200]},
           "selected": sel, "rows": rows}
    (OUT / "height-model.json").write_text(json.dumps(out, indent=1))
    print("max |dH|", out["max_abs_diff_rg"], "rel", out["max_rel_diff"], out["gaussian_examples"], out["range_over_6_200"])
    for r in sel:
        print({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    main()
