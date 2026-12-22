"""SCIENCE-01/14: the /13 review clarifications, recomputed.

1. depths     effective depth one at emitted 550 nm and 2 um (tau_es) at 14.14945 r_g from the /13 depth survey (depths/depths.json)
2. flux       the fixed-T free-free F_bol/F0 at 14.14945 r_g refined independently: Simpson in ln nu over h nu/(k T_eff) = 0.001-500 with 200
              and 400 intervals, depth subgrids 900 and 1800, 8, 10 and 16 angles; against the /13 grid (trapezoid, 0.02-40, 96 points)
3. tails      the omitted flux relative to F0 with the correct denominator: an upper bound pi int B_nu(T_max) dnu beyond each grid edge (LTE:
              I_nu <= B_nu(T_max)), divided by F0 = sigma T_eff^4; and the direct difference against the wide grid
4. table      the 10-12,000 nm source-table window (tools/science13_source): the share of the refined F_bol emitted outside it, and the
              table's own F_bol from its held 14.149 r_g intensities
5. film       the /13 skin70-C0.1 E/P values quoted by the review, from tables/film13.json
Usage: python tools/science14_clarifications.py OUT_JSON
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
import science14_balance as BL  # noqa: E402
import science14_rt as RT  # noqa: E402

S13 = ROOT / "renders/refinements/SCIENCE-01/13"
KEYS = {"none-C1": "C1/none", "f70-C1": "C1/f70", "skin70-C0.1": "C0.1/skin70-t10", "skinmu-C0.1": "C0.1/skin70-mu", "f70-C0.04": "C0.04/f70"}


def fbol(st, nu, wn, ngrid=900, nmu=8, chunk=100):
    k = A.grid(st, ngrid)
    m, rho, T = st["m"][k], st["rho"][k], st["T"][k]
    tot = 0.0
    for i in range(0, len(nu), chunk):
        nn = nu[i:i + chunk]
        sol = A.solve(m, A.kappa_ff(nn[:, None], rho[None, :], T[None, :]), A.planck_nu(nn[:, None], T[None, :]), nmu=nmu)
        I = A.formal(sol, sol["mu"])
        tot += float((wn[i:i + chunk] * 2 * math.pi * (I * sol["mu"] * sol["w"]).sum(1)).sum())
    return tot / st["F0"]


def tail_bound(Tmax, F0, nu_lo, nu_hi):
    def band(a, b):
        x = np.geomspace(a, b, 2000)
        return float(np.trapezoid(math.pi * A.planck_nu(x, Tmax) * x, np.log(x)))
    return {"below": band(nu_lo * 1e-6, nu_lo) / F0, "above": band(nu_hi, nu_hi * 1e4) / F0}


def main(out):
    res = {"depths": {}, "flux": {}, "film": {}}
    d = json.loads((S13 / "depths/depths.json").read_text(encoding="utf-8"))
    for c, key in KEYS.items():
        e = [x for x in d[key] if abs(x["r"] - BL.R14) < 1e-3][0]
        res["depths"][c] = {lam: e["ff"][lam]["unity"]["tau_es"] for lam in ("550nm", "2000nm")}
    sp = json.loads((S13 / "transfer/spectra.json").read_text(encoding="utf-8"))
    for c in KEYS:
        law, C = BL.CASES[c]
        st = A.structure(law, C, r=BL.R14)
        Teff, Tmax, F0 = st["Teff"], float(st["T"].max()), st["F0"]
        e = {"13_grid": next(iter(sp[c].values()))["ff"]["Fbol_over_F0"], "Teff": Teff, "Tmax": Tmax}
        for name, n, ng, nmu in (("s200_d900_a8", 201, 900, 8), ("s400_d900_a8", 401, 900, 8), ("s200_d1800_a8", 201, 1800, 8),
                                 ("s200_d900_a10", 201, 900, 10), ("s200_d900_a16", 201, 900, 16)):
            nu, wn = RT.freq_grid(Teff, 1e-3, 500.0, n)
            e[name] = fbol(st, nu, wn, ngrid=ng, nmu=nmu)
        nu13 = np.geomspace(0.02, 40.0, 96) * A.KB * Teff / A.H_PL
        e["tail_bound_13_grid"] = tail_bound(Tmax, F0, nu13[0], nu13[-1])
        nuw = np.geomspace(1e-3, 500.0, 2) * A.KB * Teff / A.H_PL
        e["tail_bound_wide_grid"] = tail_bound(Tmax, F0, nuw[0], nuw[-1])
        # the source-table window 10-12,000 nm: refined flux outside it
        nu, wn = RT.freq_grid(Teff, 1e-3, 500.0, 401)
        lo, hi = A.C_L / 12000e-9, A.C_L / 10e-9
        inside = (nu >= lo) & (nu <= hi)
        e["table_window_share_inside"] = fbol(st, nu[inside], wn[inside]) / e["s400_d900_a8"]
        res["flux"][c] = e
        print(c, {k: (round(v, 6) if isinstance(v, float) else v) for k, v in e.items()}, flush=True)
    f = json.loads((S13 / "tables/film13.json").read_text(encoding="utf-8"))["skin70-C0.1"]["film"]
    res["film"] = {"frame_mean_old": f["old"]["frame_mean"], "frame_mean_new": f["new"]["frame_mean"], "integral_old": f["old"]["integral"],
                   "integral_new": f["new"]["integral"], "last_old": f["last"]["E0/P0-1"], "last_new": f["last"]["Enew/Pnew-1"],
                   "last_masked": f["last"]["Emasked/Pmasked-1"]}
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(ROOT / "renders/refinements/SCIENCE-01/14/clarifications/clarifications13.json"))
