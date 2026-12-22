"""SCIENCE-01/14 analysis.

  spectra OUT        at 14.14945 r_g, for each structure: the prescribed source (B_nu(T_eff)(1 + 2.06 u)/3.06... normalised to F0), the /13
                     fixed-temperature spectrum and the energy-balanced controls (rho, ramp; the uniform reference where it ran):
                     F_nu/[pi B_nu(T_eff)] at 365-2000 nm, limb I(u)/I(1) at 550 nm and 2 um, F_bol/F0, the visible colour (F_450/F_650)
                     and depth markers -> OUT/spectra14.json
  film OUT TAGS...   film estimators for each tag's re-weighted states (tools/science14_film eval) with tools/science13_analysis.film_of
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

BANDS = (365.0, 450.0, 550.0, 650.0, 800.0, 2000.0)
S14 = ROOT / "renders/refinements/SCIENCE-01/14"


def describe(nu, Fnu, I, umu, Teff, F0):
    out = {"Fbol/F0": float(np.trapezoid(Fnu * nu, np.log(nu)) / F0)}
    for lam in BANDS:
        nb = A.C_L / (lam * 1e-9)
        f = float(np.exp(np.interp(math.log(nb), np.log(nu), np.log(np.maximum(Fnu, 1e-300)))))
        out[f"F_{lam:g}/piB"] = f / (math.pi * float(A.planck_nu(nb, Teff)))
        if lam in (550.0, 2000.0):
            Ii = np.array([np.exp(np.interp(math.log(nb), np.log(nu), np.log(np.maximum(I[:, k], 1e-300)))) for k in range(len(umu))])
            out[f"limb_{lam:g}"] = {f"{u:g}": float(Ii[k] / Ii[-1]) for k, u in enumerate(umu)}
    out["colour_450/650_vs_prescribed"] = out["F_450/piB"] / out["F_650/piB"]
    return out


def spectra(out):
    res = {}
    umu = np.array([0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    for case in BL.CASES:
        law, C = BL.CASES[case]
        st = A.structure(law, C, r=BL.R14)
        Teff, F0 = st["Teff"], st["F0"]
        e = {}
        nu, wn = RT.freq_grid(Teff)
        # prescribed: B_nu(T_eff)(1 + 2.06 u)/(1 + 2.06 x 2/3); F = pi B exactly
        Ip = A.planck_nu(nu[:, None], Teff) * (1 + 2.06 * umu[None, :]) / (1 + 2.06 * 2 / 3)
        e["prescribed"] = describe(nu, math.pi * A.planck_nu(nu, Teff), Ip, umu, Teff, F0)
        k = A.grid(st, 600)
        m, rho, T = st["m"][k], st["rho"][k], st["T"][k]
        sol = A.solve(m, A.kappa_ff(nu[:, None], rho[None, :], T[None, :]), A.planck_nu(nu[:, None], T[None, :]), nmu=8)
        In = A.formal(sol, sol["mu"])
        e["fixed_T_13"] = describe(nu, 2 * math.pi * (In * sol["mu"] * sol["w"]).sum(1), A.formal(sol, umu), umu, Teff, F0)
        b = json.loads((S14 / "balance" / case / "bench.json").read_text(encoding="utf-8"))[case]
        for lw in ("rho", "ramp", "uniform"):
            z = np.load(S14 / "balance" / case / "bench" / f"{case}-{lw}.npz")
            e[lw] = describe(z["nu"], z["Fnu"], z["I"], z["umu"], Teff, F0)
            e[lw]["depths"] = b["solutions"][lw]["depths"]
            e[lw]["admissible"] = lw != "uniform"
        res[case] = e
        print(case, {k: (round(v["Fbol/F0"], 4), round(v["F_550/piB"], 4), round(v["F_2000/piB"], 4), round(v["limb_550"]["0.1"], 3),
                         round(v["colour_450/650_vs_prescribed"], 4)) for k, v in e.items()}, flush=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "spectra14.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def film(out, tags, cases=("skin70-C0.1", "skinmu-C0.1", "none-C1")):
    """Film estimators per tag (tools/science13_analysis.film_of on the /14 state files), plus E_new/E0, P_new/P0 and the restricted domain."""
    import science13_analysis as AN
    res = {}
    for tag in tags:
        res[tag] = {}
        for case in cases:
            f = S14 / "cpu" / "film" / tag / f"{case}.json"
            if not f.exists():
                continue
            st = json.loads(f.read_text(encoding="utf-8"))["states"]
            e = {}
            for name, kE, kP in (("E/P old", "sum_E0", "sum_P0"), ("E/P new", "sum_E_new", "sum_P_new"), ("E/P shape", "sum_E_shape", "sum_P_shape"),
                                 ("E/P masked", "sum_E_masked", "sum_P_masked"), ("E/P restricted old", "sum_E_warm_old", "sum_P_warm_old"),
                                 ("E/P restricted new", "sum_E_warm_new", "sum_P_warm_new"), ("Enew/E0", "sum_E_new", "sum_E0"),
                                 ("Pnew/P0", "sum_P_new", "sum_P0")):
                if len(st) >= 21:
                    e[name] = AN.film_of(st, kE, kP)
                last = [s for s in st if s["label"] == "last"][0]
                e.setdefault("last", {})[name] = 100 * (last[kE] / last[kP] - 1)
            vals = {k: [s["sum_E_new"] / s["sum_E0"] for s in st] for k in ("E",)}
            e["Enew/E0_extremes"] = [float(min(vals["E"])), float(max(vals["E"]))]
            e["states"] = {s["label"] or "R%.6g" % s["R"]: {"R": s["R"], "E/P old": 100 * (s["sum_E0"] / s["sum_P0"] - 1),
                                                           "E/P new": 100 * (s["sum_E_new"] / s["sum_P_new"] - 1),
                                                           "E/P masked": 100 * (s["sum_E_masked"] / s["sum_P_masked"] - 1),
                                                           "E/P restricted new": 100 * (s["sum_E_warm_new"] / s["sum_P_warm_new"] - 1),
                                                           "Enew/E0": s["sum_E_new"] / s["sum_E0"], "Pnew/P0": s["sum_P_new"] / s["sum_P0"],
                                                           "E_ctrl_sum_rel": s["E_ctrl_sum_rel"], "cool_share_E_new": s["E_cool_share_new"],
                                                           "range_events": {tg: {k: s["extras"][tg][k] for k in ("g_outside_grid", "r_outside_table",
                                                                                                                  "lambda_em_outside_10_12000nm")}
                                                                            for tg in ("P", "E")}} for s in st}
            res[tag][case] = e
            print(tag, case, {k: ({kk: round(vv, 4) for kk, vv in v.items() if isinstance(vv, float)} if isinstance(v, dict) and k != "states" else None)
                              for k, v in e.items() if k not in ("states", "Enew/E0_extremes")}, flush=True)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "film14.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def feasibility(out):
    """The feasibility scans (tools/science14_balance scan) per structure: over all table radii, the layers whose bound T_min exceeds 1e6 K
    and m_e c^2 / k for each law; their mass and heating fractions; detached intervals; and the luminosity-weighted affected heating
    (int frac F0 r dr / int F0 r dr over 6-200 r_g, trapezoid in r)."""
    res = {}
    for f in sorted((S14 / "feasibility").glob("scan-*.json")):
        case = f.stem[5:]
        rows = json.loads(f.read_text(encoding="utf-8"))
        r = np.array([x["r"] for x in rows])
        F0 = np.array([x["Teff"] ** 4 * A.SB for x in rows])
        e = {}
        for lw in ("uniform", "rho", "ramp"):
            for lev in ("1e+06", "5.93e+09"):
                fm = np.array([x[lw]["levels"][lev]["mass_fraction"] for x in rows])
                fh = np.array([x[lw]["levels"][lev]["heating_fraction"] for x in rows])
                det = [x["r"] for x in rows if len(x[lw]["levels"][lev]["tau_es_intervals"]) > 1]
                top = [x[lw]["levels"][lev]["tau_es_intervals"][0][1] for x in rows if x[lw]["levels"][lev]["tau_es_intervals"]]
                e[f"{lw}>{lev}"] = {"max_mass_fraction": float(fm.max()), "r_at_max": float(r[int(np.argmax(fm))]), "max_heating_fraction": float(fh.max()),
                                    "luminosity_weighted_heating_fraction": float(np.trapezoid(fh * F0 * r, r) / np.trapezoid(F0 * r, r)),
                                    "radii_with_detached_intervals": det, "max_tau_es_of_top_interval": float(max(top)) if top else None,
                                    "radii_affected": int((fm > 0).sum()), "radii": len(rows)}
            e[f"{lw}_Tmin_max_over_radii"] = float(max(x[lw]["Tmin_max"] for x in rows))
            e[f"{lw}_moved_fraction_range"] = [float(min(x[lw]["moved_fraction"] for x in rows)), float(max(x[lw]["moved_fraction"] for x in rows))]
        res[case] = e
        print(case, {k: (v["max_mass_fraction"], v["r_at_max"], v["luminosity_weighted_heating_fraction"], len(v["radii_with_detached_intervals"]),
                         v["max_tau_es_of_top_interval"]) if isinstance(v, dict) else v for k, v in e.items()})
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "feasibility14.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    if sys.argv[1] == "spectra":
        spectra(sys.argv[2])
    elif sys.argv[1] == "feasibility":
        feasibility(sys.argv[2])
    elif sys.argv[1] == "film":
        film(sys.argv[2], sys.argv[3:])
