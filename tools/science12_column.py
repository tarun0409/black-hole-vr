"""SCIENCE-01/12 section 3: column and support isolated. The one-sided column m0 and tau0 are multiplied by C at fixed F0, Q, one-zone H,
kappa_es, heating F/F0 = 1 - mu and the prescribed source; Gamma = kappa F0/(c Q H) is unchanged; mu = m/m0, the grey temperature
(sigma T^4 = (3/4) F0 (tau0 phi + 2/3)), eps, the hydrostatic solution, the density and the depth-one heights follow from C tau0
(tools/science11_support.solve_bvp, relaxation). A controlled sensitivity: steady accretion with the reduced column, the heating law and
thermalisation are not re-derived.

Support laws: none; uniform f = 0.70; skin70-t10, f = 0.70/(1 + (tau_es/10)^2) (transition at fixed absolute electron depth); the control
skin70-mu, the same C = 1 law held at fixed fractional column (transition at tau_es = 10 C).

  check OUT_DIR           C = 1, 0.3, 0.1, 0.04 x the four laws at the ten annuli: depth-one height (H and r_g), RMS, density slope at tau = 1,
                          inverted column, optical depth above heights, extra share of the weight, residuals; mesh and top sensitivity at the
                          decisive cases; the thermalisation estimate. Writes column_check.json and column_profiles.csv.
  table OUT_DIR NAME C LAW [--inner CIN,R1,W]
                          a tracer table: OUT_DIR/NAME-model.dat (tau0 x C(r); H unchanged; the free-free column scaled x C^2 for the record),
                          then tools/science11_structure.table with that model. C(r) = C everywhere, or with --inner CIN,R1,W: CIN inside R1,
                          rising smoothly to 1 over W r_g (smootherstep), C ignored.
Thermalisation (diagnostic only): tau_* = sqrt(3 tau_ff (tau_ff + tau_es)) at the midplane, with the model table's free-free depth at C = 1
scaled by C^2 (T0(C)/T0(1))^-3.5 (Kramers, density proportional to C at fixed H). tau_* < 1: the grey thermal closure is not valid there.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_structure as ST  # noqa: E402
import science10_vertical as V  # noqa: E402
import science11_structure as T11  # noqa: E402
import science11_support as S  # noqa: E402

CS = (1.0, 0.3, 0.1, 0.04)
RADII = T11.RADII11
LAWS = ("none", "f70", "skin70-t10", "skin70-mu")


def spec_for(law, C):
    if law == "none":
        return {"f": 0.0}
    if law == "f70":
        return {"f": 0.70}
    if law == "skin70-t10":
        return {"skin": (0.70, 10.0, 2.0, 0.0)}
    if law == "skin70-mu":
        return {"skin": (0.70, 10.0 * C, 2.0, 0.0)}
    raise ValueError(law)


def thermal(rows_tau_ff, tau0_1, C, T0C, T01):
    tff = rows_tau_ff * C * C * (T0C / T01) ** -3.5
    tes = tau0_1 * C
    return math.sqrt(3 * tff * (tff + tes))


def check(out, n=6000):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = V.model_rows()
    idx = V.nearest_rows(rows, RADII)
    res, prof = {"C": list(CS), "laws": list(LAWS), "annuli": [float(rows[i, 0]) for i in idx], "cases": {}}, []
    a1 = V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2])
    T01 = V.temperature(a1, np.ones(len(idx)))
    for C in CS:
        a = V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2] * C)
        base = S.solve_bvp(a, S.Support(len(idx), 0.0), n=n)
        T0C = V.temperature(a, np.ones(len(idx)))
        for law in LAWS:
            spec = spec_for(law, C)
            sol = T11.solve_case(a, spec, n=n, base=base)
            D = S.derived_f(sol, a)
            for j, d in enumerate(D):
                h1 = d["heights_over_H"]["1"]
                d["h_tau1_rg"] = None if h1 is None else h1 * float(a["H_rg"][j])
                d["tau_star_mid"] = thermal(rows[idx[j], 4], rows[idx[j], 2], C, float(T0C[j]), float(T01[j]))
                d["tau0"] = float(a["tau0"][j])
                mu, z = sol["mu"][:, j], sol["zeta"][:, j]
                d["tau_above"] = {f"{x:g}H": float(np.interp(x, z[::-1], mu[::-1]) * a["tau0"][j]) if x < z[0] else 0.0 for x in (1.0, 2.0, 3.0, 4.0)}
            res["cases"][f"C{C:g}/{law}"] = {"C": C, "law": law, "spec": spec, "max_residual": float(np.max(sol["residual"])), "rows": D}
            for j in range(len(idx)):
                mu, z, rho = sol["mu"][:, j], sol["zeta"][:, j], sol["rho"][:, j]
                take = np.unique(np.concatenate([np.searchsorted(mu, np.geomspace(mu[0], 1, 80)).clip(0, len(mu) - 1), np.linspace(0, len(mu) - 1, 30).astype(int)]))
                for k in take:
                    prof.append((C, law, a["r"][j], mu[k], mu[k] * a["tau0"][j], z[k], rho[k], sol["F"][k, j]))
            print("C", C, law, " ".join("%.0f:%.3f" % (d["r"], d["heights_over_H"]["1"] or -1) for d in D), "res %.0e" % res["cases"][f"C{C:g}/{law}"]["max_residual"], flush=True)
    # numerics at the decisive cases: mesh and top boundary
    res["numerics"] = {}
    for C in (1.0, 0.04):
        a = V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2] * C)
        for law in ("f70", "skin70-t10", "skin70-mu"):
            ref = None
            ent = {}
            for nn, tt in ((12000, 1e-10), (3000, 1e-10), (6000, 1e-8), (6000, 1e-12)):
                sol = T11.solve_case(a, spec_for(law, C), n=nn, tau_top=tt)
                h = np.array([d["heights_over_H"]["1"] for d in V.derived(sol, a)])
                if ref is None:
                    ref = h
                ent[f"n{nn}_top{tt:g}"] = float(np.max(np.abs(h - ref)))
            ent["n6000_vs_n12000"] = float(np.max(np.abs(np.array([d["heights_over_H"]["1"] for d in res["cases"][f"C{C:g}/{law}"]["rows"]]) - ref)))
            res["numerics"][f"C{C:g}/{law}"] = ent
            print("numerics", C, law, ent, flush=True)
    V.write_csv(out / "column_profiles.csv", ["C", "law", "r_rg", "mu", "tau_es", "z_over_H", "rho_H_over_m0_scaled", "f"], prof)
    (out / "column_check.json").write_text(json.dumps(T11.jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


def scaled_model(out, name, C, inner=None):
    header, rows, tail = ST.read_model(V.MODEL)
    r = rows[:, 0]
    if inner:
        cin, R1, W = inner
        c = cin + (1 - cin) * S.smoother((r - R1) / W)
    else:
        c = np.full(len(r), C)
    new = rows.copy()
    new[:, 2] = rows[:, 2] * c
    new[:, 4] = rows[:, 4] * c * c
    p = Path(out) / f"{name}-model.dat"
    ST.write_model(p, header, new, tail)
    return p, c


def table(out, name, C, law, inner=None, xmax=14.0, n=6000):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    model, c = scaled_model(out, name, C, inner)
    spec = spec_for(law, C)
    meta = T11.table(out, name, spec, model=model, n=n, xmax=xmax)
    meta["column_multiplier"] = c.tolist()
    meta["law"] = law
    (out / f"{name}.json").write_text(json.dumps(T11.jsonable(meta), indent=1), encoding="utf-8", newline="\n")
    return meta


def main(argv):
    if argv[0] == "check":
        check(argv[1])
    elif argv[0] == "table":
        out, name, C, law = argv[1], argv[2], float(argv[3]), argv[4]
        inner = tuple(float(x) for x in argv[argv.index("--inner") + 1].split(",")) if "--inner" in argv else None
        m = table(out, name, C, law, inner)
        print(name, "cut", m["cut"], "shape %.2e" % m["shape_check_disk_max"], "res %.1e" % m["max_residual"], "failed", len(m["failed_rows"]))


if __name__ == "__main__":
    main(sys.argv[1:])
