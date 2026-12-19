"""SCIENCE-01/07 headline tables from the survey, convergence, probe and display outputs (all JSON); writes summary07.json and prints.

  film       main survey (21 states, N 768, B 1024, ds 0.0125, midpoint), estimators of tools/science07_film.py, slopes 2.06, 1.5, 1.0, 0;
             the dense 41-state survey at the same settings beside it.
  states     per state V/P - 1, E/P - 1, V/E - 1 at each slope and the paired V/E shifts.
  milne      the plane and the surface with the flux-normalised Thomson Milne law instead of the linear law: E/P - 1 and the change of
             each against the 2.06 linear law, per state and as frame means.
  where      at 5 r_g, the horizon and the last frame (main): shares of |V - E| by grid angle t (t -> 0 is the escape boundary for R <= 3),
             by surface emission radius and cosine, on rays with no surface; the sampling concentration of V.
Usage: python tools/science07_summary.py CPU_DIR OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science07_film as F  # noqa: E402
from science07_survey import MU_EDGES, RHO_EDGES  # noqa: E402

KEY = {"14rg": 14.0, "8rg": 8.0, "5rg": 5.0, "horizon": 2.0, "last": 0.750363429512}


def main(cpu, out):
    cpu = Path(cpu)
    sv = cpu / "surveys"
    res = {}
    for name in ("main", "dense"):
        e = F.estimates(sv / (name + ".json"))
        res["film_" + name] = {b: {"frame_mean": e["slopes"][b]["frame_mean"], "integral_ratio": e["slopes"][b]["integral_ratio"],
                                   "abs_VE_over_P_frame_mean": e["slopes"][b].get("abs_VE_over_P_frame_mean"),
                                   "redistributed_VE_over_P_frame_mean": e["slopes"][b].get("redistributed_VE_over_P_frame_mean")} for b in e["slopes"]}
        res["shifts_" + name] = {k: v["frame_mean_pp"] for k, v in e["slope_shifts"].items()}
        if name == "main":
            R = np.array(e["R"])
            res["states"] = {"R": e["R"], **{b: e["slopes"][b]["by_state"] for b in e["slopes"]},
                             "shifts_pp": {k: v["by_state_pp"] for k, v in e["slope_shifts"].items()},
                             "abs_VE_over_P": {b: e["slopes"][b].get("abs_VE_over_P_by_state") for b in e["slopes"]},
                             "redistributed_VE_over_P": {b: e["slopes"][b].get("redistributed_VE_over_P_by_state") for b in e["slopes"]},
                             "residual_change_over_P2.06": e["residual_change_over_P2.06"]}
            res["film_main_residual_change_over_P2.06"] = {k: float(F.interp(R, np.array(v)).mean()) for k, v in e["residual_change_over_P2.06"].items()}
    d = json.loads((sv / "main.json").read_text(encoding="utf-8"))
    st = sorted(d["states"], key=lambda s: -s["R"])
    R = np.array([s["R"] for s in st])
    lin = lambda s, m, b: (s["sum_" + m + "A"] + b * s["sum_" + m + "B"]) / (1 + 2 * b / 3)
    mil = {}
    for law in ("thomson", "isotropic"):
        Pm = np.array([s["milne"][law]["plane"] for s in st])
        Em = np.array([s["milne"][law]["es"] for s in st])
        P2, E2 = np.array([lin(s, "p", 2.06) for s in st]), np.array([lin(s, "e", 2.06) for s in st])
        V2 = np.array([lin(s, "v", 2.06) for s in st])
        q = {"E/P": Em / Pm - 1, "P_milne/P_2.06": Pm / P2 - 1, "E_milne/E_2.06": Em / E2 - 1, "V_2.06/E_milne": V2 / Em - 1}
        mil[law] = {"by_state": {k: v.tolist() for k, v in q.items()}, "frame_mean": {k: float(F.interp(R, v).mean()) for k, v in q.items()}}
    res["milne"] = mil
    where = {}
    for lab, Rk in KEY.items():
        s = next(x for x in st if abs(x["R"] / Rk - 1) < 1e-9)
        row = {"samples": {b: s["samples"][b]["v"] for b in ("2.06", "1.5", "0.0")}, "dark_surface_entries_weight": s["sum_dark"],
               "wall_weight": s["sum_wall"]}
        for b in ("2.06", "1.5", "0.0"):
            wv = s["where"][b]
            tot = sum(wv["t16_abs"])
            row[b] = {"abs_VE_total_over_P": tot / lin(s, "p", 2.06),
                      "t16_abs_share": [x / tot for x in wv["t16_abs"]], "t16_signed_over_E": [x / lin(s, "e", float(b)) for x in wv["t16_signed"]],
                      "rho_e_abs_share": dict(zip(["%g-%g" % (a, c) for a, c in zip(RHO_EDGES[:-1], RHO_EDGES[1:])], [x / tot for x in wv["rho_e_abs"]])),
                      "mu_e_abs_share": dict(zip(["%g-%g" % (a, c) for a, c in zip(MU_EDGES[:-1], MU_EDGES[1:])], [x / tot for x in wv["mu_e_abs"]])),
                      "no_surface_abs_share": wv["no_surface_abs"] / tot, "no_surface_signed_over_E": wv["no_surface_signed"] / lin(s, "e", float(b))}
        vl = s["where"]["t16_volume_light_2.06"]
        row["t16_volume_light_share_2.06"] = [x / sum(vl) for x in vl]
        where[lab] = row
    res["where"] = where
    conv = json.loads((cpu / "converge.json").read_text(encoding="utf-8"))
    res["convergence_film_pp_max_abs"] = {k: max(abs(conv["film_minus_main_pp"][n][k]) for n in conv["film_minus_main_pp"] if n not in ("main", "ffc", "ffe"))
                                          for k in ("frame_mean 2.06 V/E", "frame_mean 1.5 V/E", "frame_mean 0.0 V/E", "shift_VE_1.5_pp", "shift_VE_0_pp",
                                                    "frame_mean 2.06 V/P", "frame_mean 2.06 E/P", "integral_ratio 2.06 V/E")}
    res["free_free_film_pp"] = {n: {k: conv["film_minus_main_pp"][n][k] for k in ("frame_mean 2.06 V/E", "frame_mean 2.06 V/P", "frame_mean 2.06 E/P")} for n in ("ffc", "ffe")}
    res["jitter"] = conv["jitter"]
    Path(out).write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2])
    for b in ("2.06", "1.5", "1.0", "0.0"):
        f = r["film_main"][b]
        print("slope %s frame-mean V/P %+.4f E/P %+.4f V/E %+.4f | integral V/P %+.4f E/P %+.4f V/E %+.4f | |V-E|/P %.4f%% redistributed %.4f%%" % (
            b, *(100 * f["frame_mean"][k] for k in ("V/P", "E/P", "V/E")), *(100 * f["integral_ratio"][k] for k in ("V/P", "E/P", "V/E")),
            100 * f["abs_VE_over_P_frame_mean"], 100 * f["redistributed_VE_over_P_frame_mean"]))
    print("dense V/E", {b: round(100 * r["film_dense"][b]["frame_mean"]["V/E"], 5) for b in r["film_dense"]})
    print("shifts main", {k: round(v, 4) for k, v in r["shifts_main"].items()})
    print("shifts dense", {k: round(v, 4) for k, v in r["shifts_dense"].items()})
    print("residual change film", r["film_main_residual_change_over_P2.06"])
    for law, m in r["milne"].items():
        print("milne", law, {k: round(100 * v, 4) for k, v in m["frame_mean"].items()}, "last", {k: round(100 * v[-1], 3) for k, v in m["by_state"].items()})
    print("convergence max |pp|", {k: round(v, 4) for k, v in r["convergence_film_pp_max_abs"].items()})
    print("free-free", r["free_free_film_pp"])
    for lab, w in r["where"].items():
        b = w["2.06"]
        print(lab, "n_eff", round(w["samples"]["2.06"]["n_eff"]), "top2 %.2e" % w["samples"]["2.06"]["top2"], "dark", w["dark_surface_entries_weight"],
              "t16 |VE| share first4 %.3f last4 %.3f" % (sum(b["t16_abs_share"][:4]), sum(b["t16_abs_share"][-4:])),
              "rho", {k: round(v, 3) for k, v in b["rho_e_abs_share"].items()}, "mu", {k: round(v, 3) for k, v in b["mu_e_abs_share"].items()},
              "nosurf %.3f" % b["no_surface_abs_share"])
