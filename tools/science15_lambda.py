"""SCIENCE-01/15 the coupling strength: lam = 0 against /14, and uniform heating as lam -> 0.
  zero OUT CASE        lam = 0 at the benchmark: rho and ramp against the saved /14 solutions (T, spectrum); uniform (expected: no admissible top)
  scan OUT CASE        uniform heating at lam = 1, 0.3, 0.1, 0.03, 0.01: finite T, T(top) x lam, spectrum; and continuation from the ramp control
                       (heating ramp -> uniform in five steps at lam = 1, each started from the previous state)"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science15_solve as S  # noqa: E402

A, BL, C = S.A, S.BL, S.C


def zero(out, case):
    res = {}
    for law in ("rho", "ramp"):
        c = S.state(case, BL.R14, law, lam=0.0)
        k = S.check(c)
        z = np.load(S.S14 / "balance" / case / "bench" / f"{case}-{law}.npz")
        T14 = np.exp(np.interp(np.log(c.m), np.log(z["m"]), np.log(z["T"])))
        tes = S.KES * c.m
        d = np.log(c.T / T14)
        nu = z["nu"]
        F = 2 * np.pi * (S.emergent(c, A.C_L / nu[(nu > c.nu[2]) & (nu < c.nu[-3])] * 1e9, c.mu) * c.mu * c.w).sum(1)
        F14 = z["Fnu"][(nu > c.nu[2]) & (nu < c.nu[-3])]
        big = F14 * nu[(nu > c.nu[2]) & (nu < c.nu[-3])] > 1e-4 * (F14 * nu[(nu > c.nu[2]) & (nu < c.nu[-3])]).max()
        res[law] = {"converged": c.converged, "emergent_formal/F0-1": k["emergent_formal/F0-1"], "max_dlnT_vs_14_tau_1e-2_300": float(np.abs(d[(tes > 1e-2) & (tes < 300)]).max()),
                    "max_dlnT_vs_14_tau_1e-6_1e-2": float(np.abs(d[(tes > 1e-6) & (tes < 1e-2)]).max()), "max_dlnFnu_vs_14": float(np.abs(np.log(F / F14))[big].max()),
                    "band_ratio_u0.5": k["band_ratio_u0.5"], "Tmax": k["T"]["max"]}
        print(case, law, "lam 0", {a: (round(b, 5) if isinstance(b, float) else b) for a, b in res[law].items()}, flush=True)
    c = S.state(case, BL.R14, "uniform", lam=0.0, iters=25)
    h = c.hist[-1]
    ff = (c.q / (BL.A_FF * c.rho)) ** 2
    res["uniform"] = {"converged": c.converged, "Tmax": float(c.T.max()), "required_T_top": float(ff[0]), "frequency_edge_over_kT_top": float(c.y[-1] * c.Teff / ff[0]), "last": h,
                      "history_Tmax": [x["Tmax"] for x in c.hist]}
    print(case, "uniform lam 0: converged", c.converged, "T_top reached %.3g, required %.3g; last dlnT %s" % (c.T[0], ff[0], h["dlnT"]), flush=True)
    S.write(Path(out) / f"zero-{case}.json", res)


def scan(out, case):
    res = {"lambda": {}, "continuation": []}
    for lam in (1.0, 0.3, 0.1, 0.03, 0.01):
        c = S.state(case, BL.R14, "uniform", lam=lam)
        k = S.check(c)
        res["lambda"][f"{lam:g}"] = {"converged": c.converged, "T_top": float(c.T[0]), "lam_T_top": float(lam * c.T[0]), "theta_top": k["validity"]["theta_e_max"], "band_ratio_u0.5": k["band_ratio_u0.5"],
                                     "emergent_formal/F0-1": k["emergent_formal/F0-1"]}
        print(case, "uniform lam %g" % lam, res["lambda"][f"{lam:g}"], flush=True)
    ref = S.state(case, BL.R14, "uniform")
    c = S.state(case, BL.R14, "ramp")
    st = S.structure(case, BL.R14)
    col = C.Column(st, S.heat("ramp", st), y_hi=float(ref.y[-1]) * 1.0001)
    J, T = None, np.exp(np.interp(np.log(col.m), np.log(c.m), np.log(c.T)))
    for s in (0.0, 0.25, 0.5, 0.75, 1.0):                                                 # heating (1 - s) ramp + s uniform, integrated heating fixed
        col.set_heating(lambda mu, rho: (1 - s) * np.minimum(1, mu / 0.01) / 0.995 + s)
        col.solve(T, 1.0, J0=J, start="none", tol=3e-8)
        J, T = col.J, col.T
        ok = S.accepted(S.clean(col.hist))
        res["continuation"].append({"s": s, "converged": ok, "iterations": col.hist[-1]["it"], "T_top": float(T[0]), "max_dlnT_vs_direct_uniform": float(np.abs(np.log(T / np.exp(np.interp(np.log(col.m), np.log(ref.m), np.log(ref.T))))).max())})
        print(case, "continuation", res["continuation"][-1], flush=True)
    S.write(Path(out) / f"scan-{case}.json", res)


if __name__ == "__main__":
    {"zero": zero, "scan": scan}[sys.argv[1]](sys.argv[2], sys.argv[3])
