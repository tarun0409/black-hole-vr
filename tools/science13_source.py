"""SCIENCE-01/13 spectral source tables for the film analysis.

  tables OUT_DIR CASE        per radius on a grid spanning 6-200 r_g (plus withheld radii for the interpolation check): the /12 structure,
                             the free-free continuum atmosphere (tools/science13_atmos.run), the emergent intensity I_nu(u) on 16 angles and 100
                             emitted wavelengths 10 nm - 5 um, the depth-dependent source S_nu(mu) on 240 column points, the column structure
                             (T, rho), F_bol/F0 -> OUT_DIR/CASE.npz and CASE.json
  bands OUT_DIR CASE         observer-frame CIE XYZ of g^3 I_nu,em(nu/g) on a ln g grid, per radius and angle (1 nm, 360-830 nm, the project's
                             spectral response), and the same for the prescribed source (the shifted Planck control):
                             B_nu(T_film(r)) (1 + 2.06 u)/(1 + 2.06 x 2/3) -> OUT_DIR/CASE-bands.npz
Cases: none-C1, f70-C1, skin70-C0.1, skinmu-C0.1, f70-C0.04 (tools/science13_transfer.CASES).
Units: I in W m^-2 Hz^-1 sr^-1 for scenario B (no renormalisation). The film's source temperature is scenario B's T_eff (peak 29,225 K), so
both tables share the source flux scale. XYZ use the same integration as tools/science06_reference.Light (cosmic_engine.spectral.xyz of a
per-nm spectrum); the constant converting I_nu to that convention is fixed by the Planck control.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science13_transfer as TR  # noqa: E402

LAM_EM = np.geomspace(10.0, 12000.0, 110)                         # nm: 830 nm x g up to 14 (the film reaches g = 8.63)
U = np.array([0.0, 0.02, 0.05, 0.1, 0.15, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 0.98, 1.0])
MU_S = np.concatenate([np.geomspace(1e-12, 0.5, 200), 1 - np.geomspace(0.5, 1e-6, 40)])
LNG = np.linspace(math.log(0.02), math.log(12.0), 301)                 # g to 12 (/13 first pass stopped at 4: see SCIENCE-01-13 §3.1)
B_LIMB = 2.06


def radii():
    main = np.unique(np.concatenate([[6.0002, 6.0005, 6.001, 6.003, 6.01, 6.03, 6.1, 6.3, 6.6, 7.0, 7.5],
                                     np.geomspace(8.0, 199.9, 22)]))
    held = np.array([6.05, 9.0, 14.149450944479696, 30.0, 70.0, 150.0])
    return main, held


def one(case, r):
    law, C = TR.CASES[case]
    st = A.structure(law, C, r=r)
    nu = A.C_L / (LAM_EM * 1e-9)
    sol = A.run(st, kind="ff", nu=nu, nmu=8, ngrid=900)
    I = A.formal(sol, np.maximum(U, 1e-4))                                   # (F, U)
    In = A.formal(sol, sol["mu"])
    order = np.argsort(nu)
    Fnu = 2 * math.pi * (In * sol["mu"] * sol["w"]).sum(1)
    Fbol = float(np.trapezoid(Fnu[order], nu[order]))
    muc = sol["mu_col"]
    lnS = np.array([np.interp(np.log(MU_S), np.log(np.maximum(muc, 1e-300)), np.log(np.maximum(sol["S"][f], 1e-300))) for f in range(len(nu))])
    lnc = np.log(np.maximum(muc, 1e-300))
    T = np.exp(np.interp(np.log(MU_S), lnc, np.log(sol["T"])))
    rho = np.exp(np.interp(np.log(MU_S), lnc, np.log(np.maximum(sol["rho"], 1e-300))))
    return dict(I=I, lnS=lnS, T=T, rho=rho, Fbol_over_F0=Fbol / st["F0"], Teff=st["Teff"], tau0=st["tau0"], m0=st["m0"], H=st["H"], F0=st["F0"],
                residual=st["residual"])


def tables(out, case):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    main, held = radii()
    res = {}
    for tag, rs in (("main", main), ("held", held)):
        acc = {k: [] for k in ("I", "lnS", "T", "rho", "Fbol_over_F0", "Teff", "tau0", "m0", "H", "F0", "residual")}
        for r in rs:
            d = one(case, float(r))
            for k in acc:
                acc[k].append(d[k])
            print(case, tag, "%.4f Teff %.0f tau0 %.3g Fbol/F0 %.4f" % (r, d["Teff"], d["tau0"], d["Fbol_over_F0"]), flush=True)
        res[tag] = {k: np.array(v) for k, v in acc.items()}
        res[tag]["r"] = rs
    np.savez_compressed(out / f"{case}.npz", lam_em=LAM_EM, u=U, mu_s=MU_S, **{f"{t}_{k}": v for t, d in res.items() for k, v in d.items()})
    meta = {"case": case, "radii_main": main.tolist(), "radii_held": held.tolist(), "Fbol_over_F0_main": res["main"]["Fbol_over_F0"].tolist(),
            "Teff_main": res["main"]["Teff"].tolist(), "tau0_main": res["main"]["tau0"].tolist()}
    (out / f"{case}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8", newline="\n")


# ---------------------------------------------------------------- observer bands
_CMF = None


def cmf():
    global _CMF
    if _CMF is None:
        from cosmic_engine import spectral as SP
        lam = SP.grid(1)
        _CMF = (lam, SP.cmf(lam), SP)
    return _CMF


def xyz_of_Inu(lam_obs, I_lam_fn):
    lam, c, SP = cmf()
    return SP.xyz(lam, I_lam_fn(lam))


def convention_constant():
    """k such that k * xyz(I_lambda from B_nu) equals cosmic_engine.spectral.xyz(planck_lam) (the Light convention)."""
    lam, c, SP = cmf()
    T = 20000.0
    nu = A.C_L / (lam * 1e-9)
    Ilam = A.planck_nu(nu, T) * A.C_L / (lam * 1e-9) ** 2
    ref = SP.xyz(lam, SP.planck_lam(lam, T))[1]
    mine = SP.xyz(lam, Ilam)[1]
    return ref / mine


def band_table(I_em, lam_em):
    """I_em (R, F, U) on lam_em (nm) -> XYZ (R, U, G, 3) over the ln g grid: I_nu,obs(lam) = g^3 I_nu,em(lam g)."""
    lam, c, SP = cmf()
    k = convention_constant()
    R, F, Un = I_em.shape
    out = np.zeros((R, Un, LNG.size, 3))
    lle = np.log(lam_em)
    lnI = np.log(np.maximum(I_em, 1e-300))
    for gi, lg in enumerate(LNG):
        g = math.exp(lg)
        x = np.log(lam * g)
        for ri in range(R):
            Ie = np.exp(np.array([np.interp(x, lle, lnI[ri, :, ui], left=-690, right=-690) for ui in range(Un)]))   # (U, L)
            Iobs = g ** 3 * Ie * A.C_L / (lam * 1e-9) ** 2                               # W m^-2 sr^-1 m^-1 x (1e-9: per nm via k)
            out[ri, :, gi] = k * SP.xyz(lam, Iobs)
    return out


def control_table(Teff_r, R=None):
    """The prescribed source: B_nu(T) (1 + b u)/(1 + 2b/3) on the same grids (XYZ (R, U, G, 3))."""
    lam_em = LAM_EM
    nu = A.C_L / (lam_em * 1e-9)
    I = np.array([[A.planck_nu(nu, T) * (1 + B_LIMB * uu) / (1 + 2 * B_LIMB / 3) for uu in U] for T in Teff_r])   # (R, U, F)
    return band_table(np.transpose(I, (0, 2, 1)), lam_em)


def bands(out, case):
    out = Path(out)
    z = np.load(out / f"{case}.npz")
    res = {}
    for tag in ("main", "held"):
        res[f"{tag}_xyz"] = band_table(z[f"{tag}_I"], z["lam_em"])
        res[f"{tag}_xyz_control"] = control_table(z[f"{tag}_Teff"])
        print(case, tag, "bands done", flush=True)
    np.savez_compressed(out / f"{case}-bands.npz", lng=LNG, u=U, **res, main_r=z["main_r"], held_r=z["held_r"], main_Teff=z["main_Teff"],
                        held_Teff=z["held_Teff"], main_Fbol=z["main_Fbol_over_F0"], held_Fbol=z["held_Fbol_over_F0"])


if __name__ == "__main__":
    if sys.argv[1] == "tables":
        tables(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "bands":
        bands(sys.argv[2], sys.argv[3])
