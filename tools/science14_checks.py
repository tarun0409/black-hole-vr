"""SCIENCE-01/14 checks of the energy-balanced tables.

  scale OUT CASE LAW ...           the benchmark radius with other transition scales (rho3e5, rho3e6, ramp0.003, ramp0.03 against rho, ramp): F_nu against
                                   pi B_nu(T_eff) at 550 nm, 2 and 4 um and the observer-band ratio to the prescribed source at g = 1, 4.4, 7, u = 1/2
  direct OUT CASE LAW STATE K N    direct observer-band quadrature: rays K, K + N, ... of 6 drawn with probability w E_new are re-solved at their exact
                                   radius, angle and emitted wavelengths g lambda_obs (15 nm steps) and compared with the table's band ratio
  merge LAW CASE ...               a denser radial grid (33 main + 6 withheld radii) as SRC/LAW-merged/CASE-bands.npz, for the film's interpolation error
  exchange OUT CASE LAW ...        omitted Compton energy exchange at the benchmark radius (a diagnostic on the converged J, not in the solution):
                                   C = kappa_es/(m_e c^2) int 4 pi J_nu [4 k T - h nu (1 + J_nu c^2/(2 h nu^3))] dnu (W/kg, nonrelativistic, cooling
                                   positive) against q and the free-free cooling; the Compton temperature (C = 0); the local residual relative to q
  peaks RUN_DIR OUT_JSON           the largest RGB16/257 difference of the leading display pairs, its longitude and latitude (0, 0 = forward)
  slab LAW CASE ...                the flat-slab limit of the V integrator against the emergent table
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science13_film as FI  # noqa: E402
import science13_source as SO  # noqa: E402
import science14_balance as BL  # noqa: E402
import science14_rt as RT  # noqa: E402

S14 = ROOT / "renders/refinements/SCIENCE-01/14"
LAM = np.arange(362.5, 830.0, 15.0)


def band(I_nu_obs):
    lam, c, _ = SO.cmf()
    return float((I_nu_obs / (LAM * 1e-9) ** 2 * np.interp(LAM, lam, c[:, 1])).sum())


def ratios(st, o, u, gs):
    """Observer-band Y of the solved atmosphere over the prescribed source at angle u for each g, by a transfer solve at g lambda_obs."""
    out = []
    for g in gs:
        nu = A.C_L / (LAM * g * 1e-9)
        sol = A.solve(o["m"], A.kappa_ff(nu[:, None], o["rho"][None], o["T"][None]), A.planck_nu(nu[:, None], o["T"][None]), nmu=8)
        pre = A.planck_nu(nu, st["Teff"]) * (1 + 2.06 * u) / (1 + 2.06 * 2 / 3)
        out.append(band(A.formal(sol, np.array([max(u, 1e-4)]))[:, 0]) / band(pre))
    return out


def scale(out, case, laws):
    st = A.structure(*BL.CASES[case], r=BL.R14)
    d = Path(out)
    d.mkdir(parents=True, exist_ok=True)
    for law in laws:
        o = RT.solve_balance(st, law, iters=300)
        f = lambda lam: float(np.exp(np.interp(math.log(A.C_L / (lam * 1e-9)), np.log(o["nu"]), np.log(o["Fnu"]))) / (math.pi * A.planck_nu(A.C_L / (lam * 1e-9), st["Teff"])))
        e = {"case": case, "law": law, "moved_fraction": BL.feasibility(st, law)[0]["moved_fraction"], "Fsurf/F0": o["hist"][-1]["Fsurf/F0"],
             "max_local_rel": o["hist"][-1]["max_local_rel"], "T_max": float(o["T"].max()), "F/piB": {f"{x:g}": f(x) for x in (550.0, 2000.0, 4000.0)},
             "band_ratio_u0.5": dict(zip(("g1", "g4.4", "g7"), ratios(st, o, 0.5, (1.0, 4.4, 7.0))))}
        (d / f"scale-{case}-{law}.json").write_text(json.dumps(e, indent=1), encoding="utf-8", newline="\n")
        print(case, law, "moved %.5f Fs %.5f local %.1e" % (e["moved_fraction"], e["Fsurf/F0"], e["max_local_rel"]), {k: round(v, 4) for k, v in e["F/piB"].items()},
              {k: round(v, 4) for k, v in e["band_ratio_u0.5"].items()}, flush=True)


def direct(out, case, law, state, k, n):
    import science14_film as F
    import science09_survey as S9
    FI.SRC = S14 / "source" / law
    L, T_film, Tobs = FI.light()
    T = FI.Tables(case)
    R, _, raw = F.load_raw(S14 / "cpu/rays" / case / f"{state}.npz")
    _, hits = FI.evaluate(case, raw, T, L, T_film, Tobs)
    h, w = hits["E"], raw[:, S9.FIELDS.index("w")]
    p = w * h["new"]
    pick = np.random.default_rng(77).choice(p.size, 6, p=p / p.sum())[k::n]
    Path(out).mkdir(parents=True, exist_ok=True)
    for i in pick:
        r, u, g = float(h["rho"][i]), float(h["u"][i]), float(h["g"][i])
        st = A.structure(*BL.CASES[case], r=r)
        o = RT.solve_balance(st, law, iters=300)
        d = ratios(st, o, u, [g])[0]
        t = float(T.lookup(T.ratio, np.array([r]), np.array([u]), np.array([g]))[0])
        e = {"case": case, "law": law, "state": state, "ray": int(i), "r": r, "u": u, "g": g, "lambda_em_nm": [360 * g, 830 * g], "direct": d, "table": t, "table/direct-1": t / d - 1}
        (Path(out) / f"direct-{case}-{law}-{state}-{i}.json").write_text(json.dumps(e, indent=1), encoding="utf-8", newline="\n")
        print(case, law, state, "r %.3f u %.3f g %.3f direct %.5f table %.5f diff %+.2e" % (r, u, g, d, t, t / d - 1), flush=True)


def compton(nu, wn, J, T):
    """Net nonrelativistic Compton energy exchange per mass (W/kg, gas cooling positive), the Compton temperature and 4 pi J (W/m^2)."""
    Jb = 4 * math.pi * (wn[:, None] * J).sum(0)
    heat = 4 * math.pi * (wn[:, None] * J * A.H_PL * nu[:, None] * (1 + J * A.C_L ** 2 / (2 * A.H_PL * nu[:, None] ** 3))).sum(0)
    return A.KAPPA_ES / (BL.T_REL * A.KB) * (4 * A.KB * T * Jb - heat), heat / (4 * A.KB * Jb), Jb


def exchange(out, case, laws):
    st = A.structure(*BL.CASES[case], r=BL.R14)
    Path(out).mkdir(parents=True, exist_ok=True)
    for law in laws:
        o = RT.solve_balance(st, law, iters=300)
        nu, wn, J, T, q = o["nu"], o["wn"], o["J"], o["T"], o["q"]
        C, TC, Jb = compton(nu, wn, J, T)
        tes = A.KAPPA_ES * o["m"]
        imb = np.abs(o["Em"] - o["Ab"] - q) / q
        at = lambda y, x: float(np.interp(math.log(x), np.log(tes), y))
        dmu = np.gradient(o["mu"])
        big = np.abs(C) > q
        e = {"case": case, "law": law, "rows": {f"{x:g}": {"T": at(T, x), "T_compton": at(TC, x), "q": at(q, x), "compton_cooling": at(C, x),
                                                            "freefree_cooling": at(o["Em"], x), "freefree_absorption": at(o["Ab"], x)}
                                                for x in (1e-4, 1e-3, 1e-2, 0.03, 0.1, 0.3, 1, 3, 10, 30)},
             # with free-free cooling negligible, Compton cooling alone balances the uniform q0 at T = T_C + q0 m_e c^2/(4 k kappa_es 4 pi J)
             "T_compton_balance_uniform_q0": at(TC + st["F0"] / st["m0"] * BL.T_REL / (4 * A.KAPPA_ES * Jb), 1e-4),
             "mass_fraction_compton_exceeds_q": float((big * dmu).sum()), "max_tau_es_compton_exceeds_q": float(tes[big].max()) if big.any() else None,
             "int_abs_compton_over_F0": float(np.trapezoid(np.abs(C), o["m"]) / o["F0"]),
             "residual_over_q_mass_weighted": float(np.trapezoid(imb * q, o["m"]) / o["F0"]), "residual_over_q_max": float(imb.max()),
             "residual_over_q_max_tau_es": float(tes[int(np.argmax(imb))])}
        (Path(out) / f"exchange-{case}-{law}.json").write_text(json.dumps(e, indent=1), encoding="utf-8", newline="\n")
        print(case, law, "|C|>q mass %.1e to tau %.3g; int|C|/F0 %.3f; resid/q max %.2f at tau %.2g mean %.1e" % (e["mass_fraction_compton_exceeds_q"],
              e["max_tau_es_compton_exceeds_q"] or 0, e["int_abs_compton_over_F0"], e["residual_over_q_max"], e["residual_over_q_max_tau_es"],
              e["residual_over_q_mass_weighted"]), {k: "T%.2g TC%.2g C/q %.2g" % (v["T"], v["T_compton"], v["compton_cooling"] / v["q"]) for k, v in e["rows"].items()}, flush=True)


def merge(law, cases):
    out = S14 / "source" / (law + "-merged")
    out.mkdir(parents=True, exist_ok=True)
    for case in cases:
        z = np.load(S14 / "source" / law / f"{case}-bands.npz")
        k = np.argsort(np.concatenate([z["main_r"], z["held_r"]]))
        d = {key: z[key] for key in z.files}
        for q in ("r", "Teff", "Fbol", "xyz", "xyz_control"):
            d["main_" + q] = np.concatenate([z["main_" + q], z["held_" + q]])[k]
        np.savez(out / f"{case}-bands.npz", **d)
        print(law, case, "merged", k.size)


def peaks(run, out):
    from science06_analysis import code_difference, unpack_rgb16
    res = {}
    for f in sorted(Path(run).glob("*-rgb16.npz")):
        F = unpack_rgb16(f)
        lab = f.name[:-10]
        res[lab] = {}
        for a, b in (("es_skinrho", "es_skin"), ("es_skinramp", "es_skin"), ("es_skinrho", "es_skinramp"), ("es_skinrho", "es_skin13"),
                     ("es_skinmurho", "es_skinmu"), ("es_skinmurho", "es_skinmuramp")):
            d = code_difference(F[a], F[b])
            j, i = np.unravel_index(int(np.argmax(d)), d.shape)
            res[lab][f"{a}_vs_{b}"] = {"codes": float(d[j, i]) / 257, "lon_deg": (i + 0.5) / d.shape[1] * 360 - 180, "lat_deg": 90 - (j + 0.5) / d.shape[0] * 180}
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def slab(law, cases):
    import science13_vray as VR
    VR.SRC = S14 / "source" / law
    res = []
    for case in cases:
        for r, u in ((8.0, 0.5), (14.768, 0.2), (14.768, 1.0), (40.0, 0.5), (80.0, 0.5)):
            e = VR.slab(case, r, u)
            res.append({"case": case, "law": law, "r": e["r"], "u": e["u"], "max_rel": e["max_rel"]})
    print(law, [(e["case"], round(e["r"], 1), e["u"], "%.1e" % e["max_rel"]) for e in res])
    (S14 / "checks").mkdir(parents=True, exist_ok=True)
    (S14 / "checks" / f"slab-{law}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "scale":
        scale(a[2], a[3], a[4:])
    elif a[1] == "direct":
        direct(a[2], a[3], a[4], a[5], int(a[6]), int(a[7]))
    elif a[1] == "exchange":
        exchange(a[2], a[3], a[4:])
    elif a[1] == "merge":
        merge(a[2], a[3:])
    elif a[1] == "peaks":
        peaks(a[2], a[3])
    elif a[1] == "slab":
        slab(a[2], a[3:])
