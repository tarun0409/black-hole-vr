"""SCIENCE-01/10 film and state tables: the supported vertical structure against the /09 Gaussian and the /08 profile tails.

Per case and state (all 21 survey states; percent unless named):
  E/P - 1, V/P - 1, V/E - 1, 1 - E/V, 100 (V - E)/P;
  changes against the Gaussian (/09 base, paired on identical rays): dE/P, dV/P, their common part (dE + dV)/2 and their difference d(V - E)/P,
  and the absolute per-ray totals |dE|, |dV|, |dD| over P (redistribution = absolute over |signed|);
  no-hit shares of V and of the net; the 8-40 r_g shares of V, of the no-hit V and of the net by radial bin.
Film (tools/science09_film.py estimators over the 27,000 frames): frame means, ratios of integrated light, the 2,024 strict-interior frames,
the horizon frame 24,975 apart; 21 states against 41 for the solved profile and the tabulated Gaussian (the sampling bound).
Convergence: each setting's solved-minus-Gaussian changes at the key states (both traced under that setting).
Usage: python tools/science10_analysis.py SURVEYS_DIR CONV_DIR OUT_DIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science09_film as F9  # noqa: E402
import science09_interventions as IV  # noqa: E402

S9 = ROOT / "renders/refinements/SCIENCE-01/09/cpu/surveys"
EDGES = np.array([6, 6.0003, 6.001, 6.003, 6.01, 6.03, 6.05, 6.1, 6.15, 6.2, 6.25, 6.3, 6.4, 6.5, 6.75, 7, 7.5, 8, 8.5, 9, 10, 11, 12, 13.5, 15, 17, 20,
                  23, 27, 32, 40, 50, 65, 80, 100, 120, 140, 160, 170, 180, 185, 190, 193, 195, 197, 198, 199, 199.5, 199.8, 200])
SEL = (EDGES[:-1] >= 8) & (EDGES[1:] <= 40)
CASES = ("g10", "rmsg", "solved", "quad", "rel", "fb-out150w10", "fb-out150w40", "fb-in10")
TAILS = ("p15", "p3")


def key(s):
    return s["label"] or "R=%.6g" % s["R"]


def states(d):
    return {key(s): s for s in d["states"]}


def row(s, b=None):
    P, E, V = s["sum_P"], s["sum_E"], s["sum_V"]
    r = s["radial"]
    va, vn, eh = np.array(r["V_all"]), np.array(r["V_nohit"]), np.array(r["E_by_hit_radius"])
    net = va - eh
    out = {"R": s["R"], "E/P-1": 100 * (E / P - 1), "V/P-1": 100 * (V / P - 1), "V/E-1": 100 * (V / E - 1), "1-E/V": 100 * (1 - E / V),
           "(V-E)/P": 100 * (V - E) / P, "nohit_share_V": 100 * vn.sum() / va.sum(), "nohit_share_net": 100 * vn.sum() / net.sum() if net.sum() else None,
           "share_8_40_V": 100 * va[SEL].sum() / va.sum(), "share_8_40_nohit": 100 * vn[SEL].sum() / vn.sum() if vn.sum() > 0 else None,
           "share_8_40_net": 100 * net[SEL].sum() / net.sum() if net.sum() else None}
    if b is not None:
        Pb = b["sum_P"]
        dE, dV = (E - b["sum_E"]) / Pb, (V - b["sum_V"]) / Pb
        out.update({"dE/P": 100 * dE, "dV/P": 100 * dV, "common": 100 * (dE + dV) / 2, "d(V-E)/P": 100 * (dV - dE)})
        if "paired" in s:
            p = s["paired"]
            out.update({"abs_dE/P": 100 * p["abs_dE"] / Pb, "abs_dV/P": 100 * p["abs_dV"] / Pb, "abs_dD/P": 100 * p["abs_dD"] / Pb,
                        "redistribution_V": p["abs_dV"] / abs(p["signed_dV"]) if p["signed_dV"] else None,
                        "redistribution_E": p["abs_dE"] / abs(p["signed_dE"]) if p["signed_dE"] else None,
                        "hit_change": {k: {"rays": v["rays"], "dE/P": 100 * v["signed_dE"] / Pb, "dV/P": 100 * v["signed_dV"] / Pb}
                                       for k, v in p.get("hit_change", {}).items()}})
    return out


def film(d):
    f = IV.film(d)
    out = {"frame_mean_V/E-1": 100 * f["frame_mean"]["V/E"], "integral_V/E-1": 100 * f["integral_ratio"]["V/E"],
           "interior_V/E-1": 100 * f["interior_frame_mean"]["V/E"], "frame_mean_E/P-1": 100 * f["frame_mean"]["E/P"],
           "integral_E/P-1": 100 * f["integral_ratio"]["E/P"], "interior_E/P-1": 100 * f["interior_frame_mean"]["E/P"],
           "frame_mean_V/P-1": 100 * f["frame_mean"]["V/P"], "integral_V/P-1": 100 * f["integral_ratio"]["V/P"],
           "interior_V/P-1": 100 * f["interior_frame_mean"]["V/P"], "horizon_V/E-1": 100 * f["horizon"]["V/E"] if "horizon" in f else None,
           "interior_share_of_integrated_excess": 100 * f["inside_share"]["integrated_light"], "interior_share_direct_ratio": 100 * f["inside_share"]["direct_ratio"]}
    return out


def main(surveys, conv, outdir):
    surveys, outdir = Path(surveys), Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    D = IV.load(surveys)
    for n in ("base", "p15", "p3"):
        D["09-" + n] = json.loads((S9 / (n + ".json")).read_text(encoding="utf-8"))
    import science09_summary as SM
    keep = D
    (outdir / "state_integrals.json").write_text(json.dumps({n: SM.compact(d) for n, d in keep.items()}, allow_nan=False), encoding="utf-8")
    np.savetxt(outdir / "frames.txt", F9.frames(), fmt="%.17g")
    base = states(D["09-base"])
    res = {"states": {}, "film": {}, "film_changes": {}, "dense": {}, "convergence": {}}
    for n in ("09-base", "09-p15", "09-p3") + tuple(c for c in CASES if c in D):
        st = states(D[n])
        res["states"][n] = {k: row(s, base.get(k)) for k, s in st.items()}
        if len(D[n]["states"]) >= 21:
            res["film"][n] = film(D[n])
    b = res["film"]["09-base"]
    for n, f in res["film"].items():
        res["film_changes"][n] = {k: (f[k] - b[k]) if (f[k] is not None and b[k] is not None) else None for k in f}
    for n in ("dense-solved", "dense-g10"):
        if n in D:
            f41, f21 = film(D[n]), res["film"].get(n.split("-", 1)[1])
            res["dense"][n] = {"41": f41, "21": f21, "difference_21_minus_41": {k: f21[k] - f41[k] for k in f41 if f41[k] is not None and f21 and f21[k] is not None}}
    if conv and Path(conv).exists():
        C = IV.load(conv)
        C9 = IV.load(ROOT / "renders/refinements/SCIENCE-01/09/cpu/conv")      # the Gaussian at the same settings (/09 base@SETTING)
        sets = sorted({n.split("@")[1] for n in C if "@" in n})
        for st_ in sets:
            s, g = C.get("solved@" + st_), C.get("g10@" + st_) or C9.get("base@" + st_)
            if not s:
                continue
            ss = states(s)
            gg = states(g) if g else base
            res["convergence"][st_] = {k: {"(V-E)/P": row(x)["(V-E)/P"], "V/E-1": row(x)["V/E-1"], "E/P-1": row(x)["E/P-1"],
                                           "dE/P_vs_gauss": 100 * (x["sum_E"] - gg[k]["sum_E"]) / gg[k]["sum_P"] if k in gg else None,
                                           "dV/P_vs_gauss": 100 * (x["sum_V"] - gg[k]["sum_V"]) / gg[k]["sum_P"] if k in gg else None}
                                       for k, x in ss.items()}
        res["convergence"]["main"] = {k: {"(V-E)/P": res["states"]["solved"][k]["(V-E)/P"], "V/E-1": res["states"]["solved"][k]["V/E-1"],
                                          "E/P-1": res["states"]["solved"][k]["E/P-1"], "dE/P_vs_gauss": res["states"]["solved"][k]["dE/P"],
                                          "dV/P_vs_gauss": res["states"]["solved"][k]["dV/P"]}
                                      for k in res["convergence"].get(sets[0], {}) if k in res["states"].get("solved", {})}
    (outdir / "analysis10.json").write_text(json.dumps(res, indent=1, allow_nan=False, default=lambda x: None), encoding="utf-8", newline="\n")
    return res


def show(res):
    keys = ("300rg", "14rg", "5rg", "3rg", "horizon", "1.6rg", "1.25rg", "1rg", "last")
    for n, st in res["states"].items():
        print("==", n)
        for k in keys:
            if k in st:
                r = st[k]
                extra = "" if "dE/P" not in r else " | dE/P %+.4f dV/P %+.4f common %+.4f d(V-E)/P %+.4f" % (r["dE/P"], r["dV/P"], r["common"], r["d(V-E)/P"])
                print("  %-8s E/P-1 %+8.4f V/P-1 %+8.4f V/E-1 %+8.4f 1-E/V %+8.4f (V-E)/P %+8.4f nohit/V %6.3f%s" % (
                    k, r["E/P-1"], r["V/P-1"], r["V/E-1"], r["1-E/V"], r["(V-E)/P"], r["nohit_share_V"], extra))
    for n, f in res["film"].items():
        print("film %-14s fm V/E-1 %+.4f int %+.4f interior %+.4f | fm E/P-1 %+.4f int %+.4f interior %+.4f" % (
            n, f["frame_mean_V/E-1"], f["integral_V/E-1"], f["interior_V/E-1"], f["frame_mean_E/P-1"], f["integral_E/P-1"], f["interior_E/P-1"]))
    for n, d in res["dense"].items():
        print("dense", n, {k: round(v, 5) for k, v in d["difference_21_minus_41"].items()})


if __name__ == "__main__":
    show(main(*sys.argv[1:4]))
