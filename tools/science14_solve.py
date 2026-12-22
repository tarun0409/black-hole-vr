"""SCIENCE-01/14 driver for the thermal-balance solutions (tools/science14_rt.py) on fixed /12 density columns.

  bench OUT_DIR [CASE ...]     at r = 14.14945 r_g: each structure x heating law (uniform reference, rho and ramp controls); the fixed-T
                               /13 control (iteration 0), numerical refinement (depth 600 -> 1200, angles 8 -> 16, frequencies 201 -> 401 and
                               the upper limit 500 -> 2000 kT_eff), a second initial guess (isothermal at T_eff), the top boundary (drop the
                               layers above tau_es 1e-8), forces, contribution functions and the emergent spectrum -> bench/CASE-LAW.npz, bench.json
  radii OUT_DIR R ... -- CASE ...   the controls at other radii -> radii/CASE-LAW-R.npz, radii.json
Diagnostics per solution:
  energy      F_surface/F0, the formal-integral F_bol/F0, max depth flux error, int |cooling - q| dm / F0, signed, worst layers, the failed
              mass and heating (local relative imbalance > 1e-2), emitted and absorbed power separately, the grid emission against A rho T^1/2
  forces      at fixed density: d p_g/dm with the new T against the original, and the radiative acceleration int kappa_ext F_nu dnu / c against
              the /12 closure's kappa_es F/c; residual in units of the local vertical gravity Q z, over the emitting layers
  depths      thermalisation (int sqrt(3 kappa (kappa + kappa_es)) dm = 1) and last scattering (tau_nu = 1) at emitted 550 nm and 2 um, in tau_es;
              contribution functions S e^-tau/u dtau/u: the tau_es range of the central 80% of the emergent intensity at u = 1 and 0.3
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science10_vertical as V  # noqa: E402
import science13_atmos as A  # noqa: E402
import science14_balance as BL  # noqa: E402
import science14_rt as RT  # noqa: E402

LAWS = ("uniform", "rho", "ramp")
LAMS = (550.0, 2000.0)


def jsonable(x):
    if isinstance(x, dict):
        return {k: jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, (np.floating, np.integer)):
        return x.item()
    if isinstance(x, np.ndarray):
        return x.tolist()
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def forces(st, o):
    """Fixed-density force residual relative to the /12 balance: [d(p_g' - p_g)/dm + (a_rad' - a_rad,12)] / (Q z)."""
    k = o["k"]
    m, rho, T = o["m"], o["rho"], o["T"]
    T12 = st["T"][k]
    pg = lambda TT: rho * A.KB * TT / (V.MU_MOL * A.MP)
    dpg = np.gradient(pg(T), m) - np.gradient(pg(T12), m)
    nu, wn, Hf, kap = o["nu"], o["wn"], o["Hf"], o["kap"]
    kf = 0.5 * (kap[:, 1:] + kap[:, :-1]) + A.KAPPA_ES
    arad_f = 4 * math.pi * (wn[:, None] * kf * Hf).sum(0) / A.C_L                       # faces
    arad = np.interp(m, o["mf"], arad_f)
    arad12 = A.KAPPA_ES * st["F0"] * (1 - o["mu"]) / A.C_L
    z = st["z"][k]
    g = st["a"]["Q"][0] * np.maximum(z, 1e-300)
    ok = z > 1e-6 * st["H"]                                                            # exclude the midplane (z = 0, no gravity)
    g = np.where(ok, g, np.nan)
    res = (dpg + (arad - arad12)) / g
    tes = A.KAPPA_ES * m
    out = {}
    for lo, hi in ((0.01, 0.1), (0.1, 1.0), (1.0, 10.0), (10.0, 100.0)):
        s = (tes >= lo) & (tes < hi) & ok
        if s.any():
            out[f"tau_es_{lo:g}-{hi:g}"] = {"max_abs": float(np.max(np.abs(res[s]))), "median_abs": float(np.median(np.abs(res[s]))),
                                           "gas_term_max": float(np.max(np.abs(dpg[s] / g[s]))),
                                           "radiation_term_max": float(np.max(np.abs((arad[s] - arad12[s]) / g[s]))),
                                           "arad_over_arad12_median": float(np.median(arad[s] / np.maximum(arad12[s], 1e-300)))}
    return out, res


def depth_marks(o):
    nu, kap, m = o["nu"], o["kap"], o["m"]
    sol = o["sol"]
    out = {}
    for lam in LAMS:
        i = int(np.argmin(np.abs(nu - A.C_L / (lam * 1e-9))))
        kf = kap[i]
        tth = A.cumulative(np.sqrt(3 * kf * (kf + A.KAPPA_ES)), m)
        tnu = sol["tau"][i]
        tes = A.KAPPA_ES * m
        e = {"lambda_nm": float(A.C_L / nu[i] * 1e9),
             "thermalisation_tau_es": float(np.interp(1.0, tth, tes)) if tth[-1] > 1 else None,
             "last_scattering_tau_es": float(np.interp(1.0, tnu, tes)) if tnu[-1] > 1 else None}
        S = sol["S"][i]
        for uu in (1.0, 0.3):
            x = tnu / uu
            c = S * np.exp(-np.minimum(x, 700)) / uu
            cf = A.cumulative(c, tnu)
            cf = cf / cf[-1] if cf[-1] > 0 else cf
            e[f"contribution_u{uu:g}_tau_es_10_50_90"] = [float(np.interp(p, cf, tes)) for p in (0.1, 0.5, 0.9)]
        out[f"{lam:g}nm"] = e
    return out


def summary(st, o):
    h = o["hist"][-1]
    fo, _ = forces(st, o)
    q = o["q"]
    imb = o["Em"] - o["Ab"] - q
    k = int(np.argmax(np.abs(imb) / (o["Em"] + o["Ab"] + q)))
    return {"law": o["law"], "iterations": h["it"], "seconds": o["seconds"], "converged_criteria": o["converged"],
            "Fsurf/F0": h["Fsurf/F0"], "Fbol_formal/F0": o["Fbol_formal"] / o["F0"], "max_depth_err/F0": h["max_depth_err"],
            "int_abs_imbalance/F0": h["int_abs_imbalance"], "int_signed_imbalance/F0": h["int_signed_imbalance"],
            "max_local_rel": h["max_local_rel"], "worst_layer": {"tau_es": float(A.KAPPA_ES * o["m"][k]), "T": float(o["T"][k]),
                                                                "q_W_per_kg": float(q[k]), "cooling_W_per_kg": float(o["Em"][k]),
                                                                "absorbed_W_per_kg": float(o["Ab"][k])},
            "failed_mass_fraction": h["failed_mass_fraction"], "failed_heating_fraction": h["failed_heating_fraction"],
            "emitted_over_F0": float(np.trapezoid(o["Em"], o["m"]) / o["F0"]), "absorbed_over_F0": float(np.trapezoid(o["Ab"], o["m"]) / o["F0"]),
            "grid_emission_completeness_min": float(o["grid_emission_completeness"].min()),
            "T_min": float(o["T"].min()), "T_max": float(o["T"].max()), "T_surface": float(o["T"][0]),
            "T_at_tau_es": {f"{t:g}": float(np.exp(np.interp(math.log(t), np.log(A.KAPPA_ES * np.maximum(o["m"], 1e-300)), np.log(o["T"]))))
                            for t in (1e-4, 1e-2, 0.1, 0.3, 1, 3, 10, 100)},
            "forces": fo, "depths": depth_marks(o), "Fsurf_history": [x["Fsurf/F0"] for x in o["hist"]]}


def save(path, st, o):
    I = o["I"]
    np.savez_compressed(path, m=o["m"], mu=o["mu"], rho=o["rho"], T=o["T"], T12=st["T"][o["k"]], q=o["q"], Em=o["Em"], Ab=o["Ab"], F=o["F"],
                        F_target=o["F_target"], mf=o["mf"], nu=o["nu"], wn=o["wn"], Fnu=o["Fnu"], I=I, umu=o["umu"],
                        J_bol=(o["wn"][:, None] * o["J"]).sum(0), tau_es=A.KAPPA_ES * o["m"], F0=o["F0"], Teff=o["Teff"], m0=st["m0"], r=st["r"])


def structure(case, r):
    law, C = BL.CASES[case]
    return A.structure(law, C, r=r)


def bench(out, cases):
    out = Path(out)
    (out / "bench").mkdir(parents=True, exist_ok=True)
    res = json.loads((out / "bench.json").read_text(encoding="utf-8")) if (out / "bench.json").exists() else {}
    for case in cases:
        st = structure(case, BL.R14)
        res[case] = {"feasibility": {lw: BL.feasibility(st, lw)[0] for lw in LAWS}, "solutions": {}}
        for lw in LAWS:
            o = RT.solve_balance(st, lw, iters=300)
            s = summary(st, o)
            s["fixed_T_iteration0_Fsurf/F0"] = o["hist"][0]["Fsurf/F0"]
            save(out / "bench" / f"{case}-{lw}.npz", st, o)
            conv = {}
            if lw != "uniform":
                for name, kw in (("depth1200", dict(ngrid=1200)), ("angles16", dict(nmu=16)), ("freq401_hi2000", dict(nfreq=401, hi=2000.0)),
                                 ("guess_isothermal", dict(T0=np.full(len(o["T"]), st["Teff"])))):
                    oo = RT.solve_balance(st, lw, iters=300, **kw)
                    ss = summary(st, oo)
                    kk = np.interp(np.log(o["m"]), np.log(oo["m"]), np.log(oo["T"]))
                    conv[name] = {"Fsurf/F0": ss["Fsurf/F0"], "Fbol_formal/F0": ss["Fbol_formal/F0"], "max_local_rel": ss["max_local_rel"],
                                  "iterations": ss["iterations"], "max_abs_dlnT_vs_main": float(np.max(np.abs(kk - np.log(o["T"])))),
                                  "dlnT_tau_es_0.01_100": float(np.max(np.abs((kk - np.log(o["T"]))[(A.KAPPA_ES * o["m"] > 0.01) & (A.KAPPA_ES * o["m"] < 100)]))),
                                  "depths": ss["depths"]}
                # the top boundary: drop the layers above tau_es = 1e-8
                st2 = dict(st)
                keep = A.KAPPA_ES * st["m"] >= 1e-8
                for key in ("m", "rho", "T", "z", "x", "mu"):
                    st2[key] = st[key][keep]
                oo = RT.solve_balance(st2, lw, iters=300)
                ss = summary(st2, oo)
                conv["top_1e-8"] = {"Fsurf/F0": ss["Fsurf/F0"], "Fbol_formal/F0": ss["Fbol_formal/F0"], "max_local_rel": ss["max_local_rel"]}
            s["convergence"] = conv
            res[case]["solutions"][lw] = s
            print(case, lw, "it %d Fs %.5f formal %.5f depth %.1e imb %.1e local %.1e failed mass %.1e | T %.3g-%.3g | %.0fs" % (
                s["iterations"], s["Fsurf/F0"], s["Fbol_formal/F0"], s["max_depth_err/F0"], s["int_abs_imbalance/F0"], s["max_local_rel"],
                s["failed_mass_fraction"], s["T_min"], s["T_max"], s["seconds"]), {k: (round(v["Fsurf/F0"], 5), round(v.get("max_abs_dlnT_vs_main", 0), 4)) for k, v in conv.items()}, flush=True)
            (out / "bench.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


def radii(out, rs, cases, laws=("rho", "ramp")):
    out = Path(out)
    (out / "radii").mkdir(parents=True, exist_ok=True)
    fn = out / f"radii-{'_'.join(cases)}.json"
    res = json.loads(fn.read_text(encoding="utf-8")) if fn.exists() else {}
    for case in cases:
        res.setdefault(case, {})
        for r in rs:
            st = structure(case, r)
            e = {"Teff": st["Teff"], "tau0": st["tau0"], "feasibility": {lw: BL.feasibility(st, lw)[0] for lw in ("uniform",) + tuple(laws)}}
            for lw in laws:
                o = RT.solve_balance(st, lw, iters=300)
                e[lw] = summary(st, o)
                save(out / "radii" / f"{case}-{lw}-{r:g}.npz", st, o)
                print(case, r, lw, "it %d Fs %.5f depth %.1e imb %.1e local %.1e | T %.3g-%.3g | %.0fs" % (
                    e[lw]["iterations"], e[lw]["Fsurf/F0"], e[lw]["max_depth_err/F0"], e[lw]["int_abs_imbalance/F0"], e[lw]["max_local_rel"],
                    e[lw]["T_min"], e[lw]["T_max"], e[lw]["seconds"]), flush=True)
            res[case][f"{r:g}"] = e
            fn.write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "bench":
        bench(sys.argv[2], sys.argv[3:] or list(BL.CASES))
    elif cmd == "radii":
        i = sys.argv.index("--")
        radii(sys.argv[2], [float(x) for x in sys.argv[3:i]], sys.argv[i + 1:])
