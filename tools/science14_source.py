"""SCIENCE-01/14 spectral source tables from the energy-balanced columns (tools/science14_rt) in the /13 table format (tools/science13_source),
so that the /13 film, V-ray and map tools read them unchanged (their module-level SRC pointed at OUT_DIR/LAW).

  tables OUT_DIR LAW CASE    per /13 radius (33 main + 6 withheld): the /12 structure at fixed density, the thermal-balance solution for the
                             heating law LAW (rho or ramp), then one transfer solve at the converged temperature on the 110 table wavelengths
                             (10-12,000 nm): I_nu(u) on 16 angles, S_nu on 240 column points, T and rho -> OUT_DIR/LAW/CASE.npz, CASE.json
                             (with each radius's energy-balance diagnostics: F_surface/F0, the formal F_bol/F0, depth and local residuals)
  bands OUT_DIR LAW CASE     the /13 observer bands (g^3 I_nu,em(nu/g), ln g to ln 12) and the shifted-Planck control -> CASE-bands.npz
"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science13_source as SO  # noqa: E402
import science14_balance as BL  # noqa: E402
import science14_rt as RT  # noqa: E402


def one(case, r, law):
    t0 = time.time()
    lw, C = BL.CASES[case]
    st = A.structure(lw, C, r=r)
    o = RT.solve_balance(st, law, iters=300)
    h = o["hist"][-1]
    m, rho, T = o["m"], o["rho"], o["T"]
    nu = A.C_L / (SO.LAM_EM * 1e-9)
    sol = A.solve(m, A.kappa_ff(nu[:, None], rho[None, :], T[None, :]), A.planck_nu(nu[:, None], T[None, :]), nmu=8)
    I = A.formal(sol, np.maximum(SO.U, 1e-4))
    muc = o["mu"]
    lnS = np.array([np.interp(np.log(SO.MU_S), np.log(np.maximum(muc, 1e-300)), np.log(np.maximum(sol["S"][f], 1e-300))) for f in range(len(nu))])
    lnc = np.log(np.maximum(muc, 1e-300))
    Ts = np.exp(np.interp(np.log(SO.MU_S), lnc, np.log(T)))
    rs = np.exp(np.interp(np.log(SO.MU_S), lnc, np.log(np.maximum(rho, 1e-300))))
    diag = {"r": r, "Fsurf/F0": h["Fsurf/F0"], "Fbol_formal/F0": o["Fbol_formal"] / o["F0"], "max_depth_err/F0": h["max_depth_err"],
            "int_abs_imbalance/F0": h["int_abs_imbalance"], "max_local_rel": h["max_local_rel"], "failed_mass_fraction": h["failed_mass_fraction"],
            "iterations": h["it"], "T_min": float(T.min()), "T_max": float(T.max()), "Teff": st["Teff"], "tau0": st["tau0"], "seconds": time.time() - t0,
            "grid_emission_completeness_min": float(o["grid_emission_completeness"].min())}
    return dict(I=I, lnS=lnS, T=Ts, rho=rs, Fbol_over_F0=o["Fbol_formal"] / o["F0"], Teff=st["Teff"], tau0=st["tau0"], m0=st["m0"], H=st["H"],
                F0=st["F0"], residual=st["residual"]), diag


def tables(out, law, case):
    out = Path(out) / law
    out.mkdir(parents=True, exist_ok=True)
    main, held = SO.radii()
    res, diags = {}, {}
    for tag, rs in (("main", main), ("held", held)):
        acc = {k: [] for k in ("I", "lnS", "T", "rho", "Fbol_over_F0", "Teff", "tau0", "m0", "H", "F0", "residual")}
        diags[tag] = []
        for r in rs:
            d, g = one(case, float(r), law)
            for k in acc:
                acc[k].append(d[k])
            diags[tag].append(g)
            print(case, law, tag, "%.4f Teff %.0f Fs/F0 %.5f formal %.5f depth %.1e local %.1e failed %.1e T %.3g-%.3g %.0fs" % (
                r, g["Teff"], g["Fsurf/F0"], g["Fbol_formal/F0"], g["max_depth_err/F0"], g["max_local_rel"], g["failed_mass_fraction"],
                g["T_min"], g["T_max"], g["seconds"]), flush=True)
        res[tag] = {k: np.array(v) for k, v in acc.items()}
        res[tag]["r"] = rs
    np.savez_compressed(out / f"{case}.npz", lam_em=SO.LAM_EM, u=SO.U, mu_s=SO.MU_S, **{f"{t}_{k}": v for t, d in res.items() for k, v in d.items()})
    (out / f"{case}.json").write_text(json.dumps({"case": case, "law": law, "diagnostics": diags}, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if sys.argv[1] == "tables":
        tables(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "bands":
        SO.bands(str(Path(sys.argv[2]) / sys.argv[3]), sys.argv[4])
