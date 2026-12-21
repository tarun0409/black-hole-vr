"""SCIENCE-01/12: the /11 review clarifications, recomputed from the /11 outputs plus two local solves (nothing in /11 is rerun).

  1. V images of the uniform f70 and height-matched Gaussian hg70 (identical E): fraction of the sphere whose maximum-channel change exceeds
     1, 3, 10 RGB16/257 codes, from the /11 compact lossless files (last frame, 1.25 r_g); E identity checked.
  2. Last-frame 100 (V/E - 1) for f70, skm70, hg70 from the /11 state integrals.
  3. skm70: where d ln rho / d(z/H) > 0 near tau_es = 1 (the /11 table): extent in z/H and tau_es per row, the column it holds, rows affected.
  4. Local sensitivity of the depth-one height at the row nearest 14.14945 r_g, uniform f = 0.70: centred differences of z1/H in f (+-1e-4,
     then halved), and per unit amplitude of delta f [1 - exp(-(tau_es/50)^2)] applied at depth. Relaxation (tools/science11_support.solve_bvp).
Writes renders/refinements/SCIENCE-01/12/clarifications/clarifications11.json.
Usage: python tools/science12_clarifications.py [OUT.json]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science08_display as D8  # noqa: E402
import science10_structure as ST  # noqa: E402
import science10_vertical as V  # noqa: E402
import science11_support as S  # noqa: E402
from science06_analysis import code_difference, pixel_weights  # noqa: E402

S11 = ROOT / "renders/refinements/SCIENCE-01/11"
OUT = ROOT / "renders/refinements/SCIENCE-01/12/clarifications/clarifications11.json"


def images():
    w = pixel_weights()
    res = {}
    for lab in ("last", "1.25rg"):
        F = D8.decode(S11 / "analysis" / f"compact-rgb16-{lab}.npz")
        d = code_difference(F["volume_hg70"], F["volume_f70"])
        e = code_difference(F["es_hg70"], F["es_f70"])
        res[lab] = {**{f"over_{k}_percent": 100 * float((w * (d > 257 * k)).sum()) for k in (1, 3, 10)}, "max_codes": float(d.max() / 257),
                    "E_identical": bool(e.max() == 0)}
    return res


def ratios():
    si = json.loads((S11 / "tables/state_integrals.json").read_text(encoding="utf-8"))
    out = {}
    for n in ("f70", "skm70", "hg70"):
        L = [s for s in si[n]["states"] if s.get("label") == "last"][0]
        out[n] = 100 * (L["sum_V"] / L["sum_E"] - 1)
    return out


def skm70_inversion():
    t = ST.read_table(S11 / "cpu/models/skm70.vprof")
    rows = ST.read_model(S11 / "cpu/models/skm70.dat")[1]
    x = np.arange(t["lg"].shape[1]) * t["dx"]
    per = []
    for j in range(len(rows)):
        r, tau0 = rows[j, 0], rows[j, 2]
        if tau0 <= 1 or r > 200:
            continue
        lk, lg = t["lk"][j], t["lg"][j]
        tau = tau0 * np.exp(lg)
        d = np.gradient(lk, t["dx"])
        win = (tau > 0.01) & (tau < 100)                        # the neighbourhood of tau_es = 1
        pos = win & (d > 1e-9)
        if not pos.any():
            per.append({"r": float(r), "positive": False})
            continue
        xs = x[pos]
        per.append({"r": float(r), "positive": True, "z_over_H": [float(xs.min()), float(xs.max())], "extent_H": float(xs.max() - xs.min()),
                    "tau_range": [float(tau[pos].min()), float(tau[pos].max())], "max_dlnrho_dx": float(d[pos].max()),
                    "column_fraction_in_range": float((tau[pos].max() - tau[pos].min()) / tau0)})
    p = [q for q in per if q["positive"]]
    sel = [q for q in p if 8 <= q["r"] <= 40]
    return {"rows_checked": len(per), "rows_with_positive_slope": len(p),
            "summary_8_40": {"rows": len(sel), "extent_H": [min(q["extent_H"] for q in sel), max(q["extent_H"] for q in sel)] if sel else None,
                             "tau_min": min(q["tau_range"][0] for q in sel) if sel else None, "tau_max": max(q["tau_range"][1] for q in sel) if sel else None,
                             "max_dlnrho_dx": max(q["max_dlnrho_dx"] for q in sel) if sel else None,
                             "column_fraction_max": max(q["column_fraction_in_range"] for q in sel) if sel else None},
            "rows": per}


def h1(sol, tau0):
    mu, z = sol["mu"][:, 0], sol["zeta"][:, 0]
    return float(np.interp(math.log(1 / tau0), np.log(mu), z))


def sensitivity(n=6000):
    rows = V.model_rows()
    j = int(np.argmin(np.abs(rows[:, 0] - 14.14945)))
    a = V.annuli(rows[[j], 0], rows[[j], 1], rows[[j], 2])
    tau0 = float(a["tau0"][0])
    base0 = S.solve_bvp(a, S.Support(1, 0.0), n=n)
    lam = list(np.linspace(0.05, 1.0, 20))
    b = S.solve_bvp(a, S.Support(1, 0.70), n=n, guess=(base0["zeta"], np.log(base0["P"])), lam_steps=lam)
    g = (b["zeta"], np.log(b["P"]))
    z0 = h1(b, tau0)
    out = {"row": j, "r": float(a["r"][0]), "tau0": tau0, "h_tau1_f070": z0, "uniform": {}, "deep": {}}
    for d in (1e-4, 5e-5, 2.5e-5):
        hp = h1(S.solve_bvp(a, S.Support(1, 0.70 + d), n=n, guess=g, lam_steps=[1.0]), tau0)
        hm = h1(S.solve_bvp(a, S.Support(1, 0.70 - d), n=n, guess=g, lam_steps=[1.0]), tau0)
        out["uniform"][f"{d:g}"] = (hp - hm) / (2 * d)
    lm = np.linspace(math.log(1e-16), 0.0, 20001)
    shape = 1 - np.exp(-(tau0 * np.exp(lm) / 50.0) ** 2)

    def deep(dv):
        sup = S.Support(1, table=(lm, 0.70 + dv * shape))
        return h1(S.solve_bvp(a, sup, n=n, guess=g, lam_steps=[1.0]), tau0)
    for d in (1e-4, 5e-5, 2.5e-5):
        out["deep"][f"{d:g}"] = (deep(d) - deep(-d)) / (2 * d)
    return out


def main(out=OUT):
    res = {"f70_vs_hg70_V": images(), "last_V/E-1": ratios(), "skm70_inversion": skm70_inversion(), "local_sensitivity": sensitivity()}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    r = main(*(sys.argv[1:2] or [OUT]))
    print(json.dumps({k: v for k, v in r.items() if k != "skm70_inversion"}, indent=1))
    print(json.dumps({k: v for k, v in r["skm70_inversion"].items() if k != "rows"}, indent=1))
