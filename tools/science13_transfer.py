"""SCIENCE-01/13 sections 1-2 driver: depth checks, benchmarks, convergence, full-continuum spectra and energy budgets.

  depths OUT_DIR     the 16 /12 combinations (C = 1, 0.3, 0.1, 0.04 x none, f70, skin70-t10, skin70-mu) at the ten /12 annuli: grey and
                     free-free depths, unity crossings, midplane values -> depths.json, depths.csv; also the /12 one-zone estimate for comparison
  bench OUT_DIR      analytic benchmarks (pure isothermal absorption through both halves, a constant source, the conservative isotropic Milne
                     problem with deep flux against tools/science07_milne.py, the exact linear-source limit including the film's limb law) and
                     the reviewer's table at r = 14.14945 r_g with depth and angle convergence -> bench.json
  spectra OUT_DIR    the transfer cases at the row nearest 14.14945 r_g (and the other annuli with --all): free-free and grey full continua,
                     F_bol/F0 with tail bounds, F(m)/F0 against 1 - mu, 4 pi int kappa_a (B - J) dnu against F0/m0, emergent angular spectra and
                     the diluted-blackbody fit -> spectra.json, angular_spectra.csv, energy.csv
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_vertical as V  # noqa: E402
import science12_column as C12  # noqa: E402
import science13_atmos as A  # noqa: E402

LAWS = C12.LAWS
CS = C12.CS
ROW14 = 60
CASES = {"none-C1": ("none", 1.0), "f70-C1": ("f70", 1.0), "skin70-C0.1": ("skin70-t10", 0.1), "skinmu-C0.1": ("skin70-mu", 0.1), "f70-C0.04": ("f70", 0.04)}
BANDS_NM = (200.0, 365.0, 450.0, 550.0, 650.0, 800.0, 2000.0)


def jsonable(x):
    if isinstance(x, dict):
        return {k: jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, np.ndarray):
        return jsonable(x.tolist())
    if isinstance(x, np.generic):
        return x.item()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def depths(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = V.model_rows()
    idx = V.nearest_rows(rows, C12.RADII)
    res, lines = {}, []
    for C in CS:
        for law in LAWS:
            key = f"C{C:g}/{law}"
            res[key] = []
            for j in idx:
                st = A.structure(law, C, row=int(j))
                d = A.depths(st)
                # the /12 shared one-zone estimate: tau_ff from the model table scaled by C^2 (T0/T0(1))^-3.5
                a1 = V.annuli(rows[[j], 0], rows[[j], 1], rows[[j], 2])
                T01 = float(V.temperature(a1, np.ones(1))[0])
                d["tau_star_12"] = C12.thermal(rows[j, 4], rows[j, 2], C, float(st["T"][-1]), T01)
                d["residual"] = st["residual"]
                res[key].append(d)
                u = d["grey_local_unity"]
                lines.append((C, law, d["r"], d["tau0"], d["midplane"]["tau_eff_local"], d["midplane"]["tau_eff_integrated"], d["tau_star_12"],
                              d["midplane"]["tau_a"], d["midplane"]["T"], "" if u is None else u["x"], "" if u is None else u["tau_es"],
                              "" if u is None else u["T"], d["ff"]["550nm"]["tau_eff_local_mid"],
                              "" if d["ff"]["550nm"]["unity"] is None else d["ff"]["550nm"]["unity"]["x"]))
            print(key, " ".join("%.0f:%.3g" % (d["r"], d["midplane"]["tau_eff_local"]) for d in res[key]), flush=True)
    V.write_csv(out / "depths.csv", ["C", "law", "r_rg", "tau0", "tau_eff_local_mid", "tau_eff_integrated_mid", "tau_star_12", "tau_a_mid", "T_mid_K",
                                     "grey_unity_z_over_H", "grey_unity_tau_es", "grey_unity_T_K", "ff550_tau_eff_local_mid", "ff550_unity_z_over_H"], lines)
    (out / "depths.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")


def bench(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    umu = np.array([0.05, 0.2, 0.5, 0.8, 1.0])
    # 1. pure isothermal absorption through both halves: I(u) = B (1 - exp(-2 tau_mid/u))
    for tmid in (0.1, 1.0, 10.0):
        m = np.concatenate([[0.0], np.geomspace(1e-6, tmid, 400)])
        sol = A.solve(m, np.ones((1, m.size)), np.ones((1, m.size)), nmu=8, kes=0.0)
        I = A.formal(sol, umu)[0]
        exact = 1 - np.exp(-2 * tmid / umu)
        res[f"absorption_tau{tmid:g}"] = {"max_rel_error": float(np.max(np.abs(I / exact - 1))), "u": umu, "I": I, "exact": exact}
    # 2. constant source: the formal integral of S = 1 through 2 tau_mid
    sol = {"tau": np.concatenate([[0.0], np.geomspace(1e-6, 5.0, 300)])[None, :], "S": np.ones((1, 301))}
    I = A.formal(sol, umu)[0]
    res["constant_source"] = {"max_abs_error": float(np.max(np.abs(I - (1 - np.exp(-10.0 / umu)))))}
    # 3. exact linear source S = a + b tau (deep): I(u) = a + b u (also the film's limb law b = 2.06)
    tt = np.concatenate([[0.0], np.geomspace(1e-7, 200.0, 4000)])
    for b in (1.5, 2.06):
        sol = {"tau": tt[None, :], "S": (1 + b * tt)[None, :]}
        # one half only for a semi-infinite comparison: mirror adds e^-400 terms (negligible)
        I = A.formal(sol, umu)[0]
        res[f"linear_b{b:g}"] = {"max_rel_error": float(np.max(np.abs(I / (1 + b * umu) - 1)))}
    # 4. conservative isotropic Milne problem with deep flux (diffusion lower condition), against /07
    import science07_milne as M7
    m = np.concatenate([[0.0], np.geomspace(1e-6, 2e3, 900)])
    sol = A.solve(m, np.zeros((1, m.size)), np.zeros((1, m.size)), nmu=24, kes=1.0, bottom="diffusion", Hdeep=1.0 / (4 * math.pi))
    mu7, w7 = sol["mu"], sol["w"]
    Ief = A.formal(sol, mu7, mirror=False)[0]                                     # semi-infinite: no mirror half
    f = Ief / (2 * (Ief * mu7 * w7).sum())
    law = M7.law("isotropic", m=24)
    ref = np.interp(mu7, np.asarray(law["mu"]), np.asarray(law["f"])) if isinstance(law, dict) and "mu" in law else None
    res["milne_isotropic"] = {"emergent_law_f": f, "mu": mu7, "f_at_1": float(np.interp(1.0, mu7, f)), "ref_07": ref,
                              "max_rel_vs_07": None if ref is None else float(np.max(np.abs(f / ref - 1))),
                              "flux_conservation": float(2 * math.pi * (Ief * mu7 * w7).sum() / (4 * math.pi * (1.0 / (4 * math.pi))))}
    # 5. the reviewer's table, with depth and angle convergence
    want = {"f70-C1": (22.7620, 0.981322, 0.108824, 0.534599), "skin70-C0.1": (2.8740, 0.673104, 0.053304, 0.266895),
            "skinmu-C0.1": (3.3203, 0.724117, 0.074642, 0.360897), "f70-C0.04": (0.7250, 0.118656, 0.018133, 0.394471)}
    res["table"] = {}
    for name, w_ in want.items():
        law, C = CASES[name]
        st = A.structure(law, C, row=ROW14)
        ent = {"review": w_, "tau_eff_local": A.depths(st)["midplane"]["tau_eff_local"], "runs": {}}
        for ng, nm in ((450, 8), (900, 8), (1800, 8), (3600, 8), (1800, 4), (1800, 16), (1800, 24)):
            fb = A.grey_bolometric(st, nmu=nm, ngrid=ng)[0]
            g5 = A.flux_550(st, "grey", nmu=nm, ngrid=ng)[0]
            f5 = A.flux_550(st, "ff", nmu=nm, ngrid=ng)[0]
            ent["runs"][f"D{ng}_mu{nm}"] = {"Fbol": fb, "grey550": g5, "ff550": f5}
        res["table"][name] = ent
        print(name, ent["tau_eff_local"], {k: tuple(round(v, 6) for v in r.values()) for k, r in ent["runs"].items()}, flush=True)
    (out / "bench.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


def dilute_fit(nu, I, Teff, umu):
    """Fit I_nu(u) by w B_nu(fc Teff) (1 + b u)/(1 + 2b/3) over the visible-to-near-UV band (200-2000 nm), least squares in ln I; returns
    parameters and residuals per band and angle."""
    lam = A.C_L / nu * 1e9
    sel = (lam >= 200) & (lam <= 2000)
    best = None
    for fc in np.linspace(0.6, 3.0, 241):
        Bn = A.planck_nu(nu[sel][:, None], fc * Teff)
        for b in np.linspace(0.0, 4.0, 81):
            model = Bn * (1 + b * umu[None, :]) / (1 + 2 * b / 3)
            lr = np.log(np.maximum(I[sel], 1e-300)) - np.log(np.maximum(model, 1e-300))
            lw = lr.mean()
            r = lr - lw
            e = float(np.sqrt((r ** 2).mean()))
            if best is None or e < best[0]:
                best = (e, fc, b, math.exp(lw), r)
    e, fc, b, w, r = best
    return {"rms_ln_residual": e, "fc": fc, "limb_b": b, "dilution": w, "max_abs_ln_residual": float(np.max(np.abs(r)))}


def spectra(out, rows_sel=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = V.model_rows()
    rows_sel = rows_sel or [ROW14]
    umu = np.array([0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    res, ang, en = {}, [], []
    for name, (law, C) in CASES.items():
        res[name] = {}
        for j in rows_sel:
            st = A.structure(law, C, row=int(j))
            ent = {"r": st["r"], "Teff": st["Teff"], "tau0": st["tau0"]}
            for kind in ("ff", "grey"):
                nu, wts = A.frequency_grid(st["Teff"], n=120, lo=0.01, hi=80.0)
                sol = A.run(st, kind=kind, nu=nu, nmu=8, ngrid=1800, umu=umu)
                In = A.formal(sol, sol["mu"])                                  # at the quadrature nodes for fluxes
                Fnu = 2 * math.pi * (In * sol["mu"] * sol["w"]).sum(1)
                Fbol = float(np.trapezoid(Fnu, nu))
                Tmax = float(st["T"].max())
                tail = {"Teff_below": float(np.trapezoid(A.planck_nu(np.geomspace(1e9, nu[0], 400), st["Teff"]), np.geomspace(1e9, nu[0], 400)) * math.pi / (A.SB * st["Teff"] ** 4)),
                        "Tmax_above": float(np.trapezoid(A.planck_nu(np.geomspace(nu[-1], nu[-1] * 50, 400), Tmax), np.geomspace(nu[-1], nu[-1] * 50, 400)) * math.pi / (A.SB * Tmax ** 4))}
                # energy: flux with depth against 1 - mu; heating against F0/m0
                Hd = A.flux_depth(sol)                                          # (F, D)
                Fd = 4 * math.pi * np.trapezoid(Hd, nu, axis=0)
                heat = 4 * math.pi * np.trapezoid(sol["kap_a"] * (sol["B"] - sol["J"]), nu, axis=0)
                muc = sol["mu_col"]
                sel = (muc > 1e-6) & (muc < 0.999)
                F_rel = Fd / st["F0"]
                ent[kind] = {"Fbol_over_F0": Fbol / st["F0"], "tail_bounds": tail,
                             "flux_vs_1_minus_mu": {"max_abs": float(np.max(np.abs(F_rel[sel] - (1 - muc[sel])))), "at_tau1_es": float(np.interp(1 / st["tau0"], muc, F_rel)),
                                                    "at_mid_half": float(np.interp(0.5, muc, F_rel))},
                             "heating_over_F0_m0": {"median": float(np.median(heat[sel] / (st["F0"] / st["m0"]))), "min": float(np.min(heat[sel] / (st["F0"] / st["m0"]))),
                                                    "max": float(np.max(heat[sel] / (st["F0"] / st["m0"]))), "integral_over_F0": float(np.trapezoid(heat, sol["m"]) / st["F0"])},
                             "solver_conservation": {"top_flux_formal_vs_moment": float(Fd[0] / Fbol - 1) if Fbol else None},
                             "bands": {}}
                Iu = sol["I"]                                                   # (F, len(umu))
                for lam in BANDS_NM:
                    nb = A.C_L / (lam * 1e-9)
                    i = int(np.argmin(np.abs(nu - nb)))
                    Ib = np.array([np.interp(np.log(nb), np.log(nu), np.log(np.maximum(Iu[:, k], 1e-300))) for k in range(len(umu))])
                    Ib = np.exp(Ib)
                    Bt = float(A.planck_nu(nb, st["Teff"]))
                    ent[kind]["bands"][f"{lam:g}nm"] = {"I_over_B_Teff": Ib / Bt, "limb_ratio_0.1_to_1": float(Ib[2] / Ib[-1]),
                                                        "linear_b_fit": float(np.polyfit(umu, Ib / Ib[-1], 1)[0] / np.polyfit(umu, Ib / Ib[-1], 1)[1])}
                    if j == ROW14:
                        for k, uu in enumerate(umu):
                            ang.append((name, kind, st["r"], lam, uu, Ib[k] / Bt, Ib[k] / Ib[-1], (1 + 2.06 * uu) / (1 + 2.06)))
                ent[kind]["dilute_fit"] = dilute_fit(nu, Iu, st["Teff"], umu)
                if j == ROW14:
                    k = np.unique(np.round(np.geomspace(1, len(muc), 60)).astype(int) - 1)
                    for kk in k:
                        en.append((name, kind, st["r"], muc[kk], muc[kk] * st["tau0"], F_rel[kk], 1 - muc[kk], heat[kk] / (st["F0"] / st["m0"])))
            res[name][f"{st['r']:.6f}"] = ent
            print(name, "%.2f" % st["r"], "ff Fbol %.5f grey %.5f | fit ff fc %.2f b %.2f rms %.3f" % (ent["ff"]["Fbol_over_F0"], ent["grey"]["Fbol_over_F0"],
                  ent["ff"]["dilute_fit"]["fc"], ent["ff"]["dilute_fit"]["limb_b"], ent["ff"]["dilute_fit"]["rms_ln_residual"]), flush=True)
    V.write_csv(out / "angular_spectra.csv", ["case", "opacity", "r_rg", "lambda_nm", "u", "I_over_B_Teff", "I_over_I_normal", "film_limb_law_over_normal"], ang)
    V.write_csv(out / "energy.csv", ["case", "opacity", "r_rg", "mu_column", "tau_es", "F_over_F0", "one_minus_mu", "heating_over_F0_per_m0"], en)
    (out / "spectra.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "depths":
        depths(sys.argv[2])
    elif cmd == "bench":
        bench(sys.argv[2])
    elif cmd == "spectra":
        rows = V.model_rows()
        sel = V.nearest_rows(rows, C12.RADII) if "--all" in sys.argv else None
        spectra(sys.argv[2], sel)
