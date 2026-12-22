"""SCIENCE-01/14: can the free-free atmosphere radiate the power supplied to it?

Fixed /12 density columns (tools/science13_atmos.structure), the /13 continuum: fully ionised H/He free-free absorption (Gaunt factor 1,
stimulated emission included) and coherent isotropic electron scattering, kappa_es = 0.034 m^2/kg. m is the downward mass column, mu = m/m0.

Analytic emissivity. For this opacity 4 pi int kappa_ff,nu B_nu dnu = A rho sqrt(T) (SI), with
    A = 8 pi (3.7e8)(0.85)(1e-4) k_B / [(1e3 m_p)^2 c^2]  (the Planck and stimulated-emission factors leave exp(-h nu/kT); 1e-4 and 1e3
    convert the cgs coefficient, density and proton mass; see A_FF below and the numerical check in check_A).
Local balance 4 pi int kappa_a,nu (B_nu - J_nu) dnu = q(m) with J >= 0 gives the necessary bound T >= T_min = [q/(A rho)]^2.

Heating laws (total heating int q dm = F0 per face in each):
  uniform   q = q0 = F0/m0                          the reference (the /12 closure)
  rho       w = rho/(rho + rho_t), rho_t = q0/(A sqrt(T_s)), T_s = 1e6 K      control 1 (less dissipation in tenuous gas)
  ramp      w = min(1, mu/0.01)                       control 2 (independently shaped)
  q = q0 w / int_0^1 w dmu.  These are sensitivity tests, not inferred heating prescriptions.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402

KB, H_PL, C_L, MP, SB = A.KB, A.H_PL, A.C_L, A.MP, A.SB
KAPPA_ES = A.KAPPA_ES
A_FF = 8 * math.pi * 3.7e8 * 0.85 * 1e-4 * KB / ((1e3 * MP) ** 2 * C_L ** 2)
T_S = 1.0e6
T_REL = 9.1093837015e-31 * C_L ** 2 / KB          # k T = m_e c^2  (5.93e9 K)
CASES = {"none-C1": ("none", 1.0), "f70-C1": ("f70", 1.0), "skin70-C0.1": ("skin70-t10", 0.1), "skinmu-C0.1": ("skin70-mu", 0.1),
         "f70-C0.04": ("f70", 0.04)}
R14 = 14.149450944479696


def check_A(rho=1e-6, T=3e4, n=4001):
    """Numerical frequency integral of 4 pi kappa_ff B against A rho sqrt(T)."""
    x = np.geomspace(1e-8, 80.0, n)
    nu = x * KB * T / H_PL
    f = 4 * math.pi * A.kappa_ff(nu, rho, T) * A.planck_nu(nu, T)
    return float(np.trapezoid(f * nu, np.log(nu)) / (A_FF * rho * math.sqrt(T)))


def weights(law, st, Ts=T_S):
    mu, rho = st["mu"], st["rho"]
    q0 = st["F0"] / st["m0"]
    if law == "uniform":
        w = np.ones_like(mu)
    elif law.startswith("rho"):                                # "rho" (T_s = 1e6 K) or e.g. "rho3e5" (another transition scale)
        rt = q0 / (A_FF * math.sqrt(float(law[3:] or Ts)))
        w = rho / (rho + rt)
    elif law.startswith("ramp"):
        s = float(law[4:] or 0.01)
        w = np.minimum(1.0, mu / s)
    else:
        raise ValueError(law)
    norm = float(np.trapezoid(w, mu))
    return w / norm, norm


def heating(law, st):
    w, norm = weights(law, st)
    return st["F0"] / st["m0"] * w


def intervals(mask, x):
    """Contiguous True runs of mask as (x_start, x_end) pairs (x increasing)."""
    out, i, n = [], 0, len(mask)
    while i < n:
        if mask[i]:
            j = i
            while j + 1 < n and mask[j + 1]:
                j += 1
            out.append((float(x[i]), float(x[j])))
            i = j + 1
        else:
            i += 1
    return out


def feasibility(st, law="uniform", levels=(1e6, T_REL)):
    """T_min = (q/(A rho))^2 on the structure's own points; the layers above each level, their mass fraction and heating fraction."""
    q = heating(law, st)
    rho, mu = st["rho"], st["mu"]
    tmin = (q / (A_FF * np.maximum(rho, 1e-300))) ** 2
    tau_es = KAPPA_ES * st["m"]
    out = {"law": law, "q0_W_per_kg": st["F0"] / st["m0"], "Tmin_top": float(tmin[0]), "Tmin_max": float(tmin.max()),
           "tau_es_top": float(tau_es[0]), "levels": {}}
    for L in levels:
        mk = tmin > L
        dmu = np.gradient(mu)
        frac_mass = float((mk * dmu).sum())
        frac_heat = float((mk * q * dmu).sum() / (st["F0"] / st["m0"]))
        out["levels"][f"{L:.3g}"] = {"tau_es_intervals": intervals(mk, tau_es), "mass_fraction": frac_mass, "heating_fraction": frac_heat,
                                     "power_W_m2": frac_heat * st["F0"]}
    for t in (0.01, 0.1, 0.3, 1.0):
        out[f"Tmin_at_tau_es_{t:g}"] = float(np.exp(np.interp(math.log(t), np.log(np.maximum(tau_es, 1e-300)), np.log(np.maximum(tmin, 1e-300)))))
    w, norm = weights(law, st)
    out["moved_fraction"] = float(0.5 * np.trapezoid(np.abs(w - 1), mu))
    out["norm"] = norm
    return out, tmin


if __name__ == "__main__":
    print("A_FF", A_FF, "numerical/analytic", check_A(), check_A(1e-9, 1e6), "T_rel", T_REL)


def scan(out, case):
    """Feasibility of every heating law at the /13 table radii (33 main + 6 withheld) for one structure -> OUT/scan-CASE.json."""
    import json
    import science13_source as SO
    main, held = SO.radii()
    law, C = CASES[case]
    res = []
    for r in sorted(np.concatenate([main, held])):
        st = A.structure(law, C, r=float(r))
        e = {"r": float(r), "Teff": st["Teff"], "tau0": st["tau0"], "q0_W_per_kg": st["F0"] / st["m0"]}
        for lw in ("uniform", "rho", "ramp"):
            e[lw] = feasibility(st, lw)[0]
        res.append(e)
        u = e["uniform"]["levels"]
        print(case, "%.4f" % r, "uniform >1e6 K: mass %.2e intervals %d top tau %.3g | >m_e c^2: mass %.2e | rho Tmin max %.3g ramp %.3g" % (
            u["1e+06"]["mass_fraction"], len(u["1e+06"]["tau_es_intervals"]),
            u["1e+06"]["tau_es_intervals"][0][1] if u["1e+06"]["tau_es_intervals"] else 0, u["5.93e+09"]["mass_fraction"],
            e["rho"]["Tmin_max"], e["ramp"]["Tmin_max"]), flush=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / f"scan-{case}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "scan":
    scan(sys.argv[2], sys.argv[3])
