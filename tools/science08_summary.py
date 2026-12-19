"""SCIENCE-01/08 headline tables from the survey JSONs: film estimates per variant, key-state values, the no-hit accounting, the
numerical spread at the key states, and the hybrid. Writes summary08.json.
Usage: python tools/science08_summary.py SURVEY_DIR OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science08_film as F  # noqa: E402

KEY = {"14rg": 14.0, "5rg": 5.0, "3rg": 3.0, "horizon": 2.0, "1.6rg": 1.6, "1.25rg": 1.25, "1rg": 1.0, "last": 0.750363429512}
FILM = ("base", "p3", "p15", "p3m", "p15m", "p2m", "proper", "rot1", "rot2", "shp", "shm", "dense", "dense-p15", "dense-p3", "combo", "dense-combo")
CHECKS = {"base": ("k-base-n1536", "k-base-n3072", "k-base-ds", "k-base-orb", "k-base-off25", "k-base-jit1", "k-base-jit2", "k-p2m-eps15", "p2m"),
          "p15": ("k-p15-n1536", "k-p15-n3072", "k-p15-ds", "k-p15-off25", "k-p15-jit1", "k-p15-eps15")}
NOHIT = ("missed", "thin", "inner", "outer", "shallow", "deep")


def state_rows(d):
    out = {}
    for lab, R in KEY.items():
        s = next((x for x in d["states"] if abs(x["R"] / R - 1) < 1e-9), None)
        if s is None:
            continue
        net = s["sum_V"] - s["sum_E"]
        acc = s["accounting"]
        out[lab] = {"V/E-1": s["sum_V"] / s["sum_E"] - 1, "1-E/V": 1 - s["sum_E"] / s["sum_V"], "V/P-1": s["sum_V"] / s["sum_P"] - 1, "E/P-1": s["sum_E"] / s["sum_P"] - 1,
                    "Hy/V-1": s["sum_Hy"] / s["sum_V"] - 1, "Hy/E-1": s["sum_Hy"] / s["sum_E"] - 1, "abs_HyV/V": s["abs_HyV"] / s["sum_V"],
                    "nohit_V_share": sum(acc[c]["V"] for c in NOHIT if c in acc) / s["sum_V"],
                    "nohit_net_share": sum(acc[c]["signed_VE"] for c in NOHIT if c in acc) / net,
                    "nohit_abs_share": sum(acc[c]["abs_VE"] for c in NOHIT if c in acc) / s["abs_VE"],
                    "class_net_share": {c: acc[c]["signed_VE"] / net for c in acc}, "class_V_share": {c: acc[c]["V"] / s["sum_V"] for c in acc},
                    "class_sky": {c: acc[c]["weight"] for c in acc},
                    "hit_above_over_V": acc["hit"]["V_above"] / s["sum_V"], "hit_below_minus_E_over_net": acc["hit"]["below_minus_E"] / net,
                    "hit_above_over_net": acc["hit"]["V_above"] / net,
                    "nohit": s["nohit"], "shear_weighted": s["shear_weighted"], "n_eff": s["samples_V"]["n_eff"], "where": s["where"]}
    return out


def main(folder, out):
    folder = Path(folder)
    res = {"film": {}, "states": {}, "checks": {}}
    for name in FILM:
        p = folder / (name + ".json")
        if p.exists():
            e = F.estimates(p)
            res["film"][name] = {k: e[k] for k in ("variant", "N", "ds", "states", "frame_mean", "integral_ratio", "interior_frame_mean", "interior_integral_ratio",
                                                  "inside_share", "abs_VE_over_P_frame_mean", "abs_HyV_over_P_frame_mean", "redistributed_VE_over_P_frame_mean", "nohit")}
    for p in sorted(folder.glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if "states" in d:
            res["states"][p.stem] = state_rows(d)
    for ref, names in CHECKS.items():
        rows = {}
        for n in names:
            if n not in res["states"] or ref not in res["states"]:
                continue
            rows[n] = {lab: {k: 100 * (res["states"][n][lab][k] - res["states"][ref][lab][k]) for k in ("V/E-1", "Hy/V-1", "nohit_net_share", "nohit_V_share")}
                       for lab in res["states"][n] if lab in res["states"][ref]}
        spread = {}
        for lab in KEY:
            vals = [rows[n][lab]["V/E-1"] for n in rows if lab in rows[n]]
            if vals:
                spread[lab] = {"max_abs_pp": float(max(abs(v) for v in vals)), "n": len(vals)}
        res["checks"][ref] = {"rows": rows, "spread_V/E_pp": spread}
    Path(out).write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2])
    for n, f in r["film"].items():
        print("%-11s fm V/P %+.3f E/P %+.3f V/E %+.4f Hy/V %+.4f | int V/E %+.4f | interior fm V/E %+.3f | inside %.3f/%.3f | nohit net film %.3f" % (
            n, 100 * f["frame_mean"]["V/P"], 100 * f["frame_mean"]["E/P"], 100 * f["frame_mean"]["V/E"], 100 * f["frame_mean"]["Hy/V"], 100 * f["integral_ratio"]["V/E"],
            100 * f["interior_frame_mean"]["V/E"], f["inside_share"]["integrated_light"], f["inside_share"]["direct_ratio"], f["nohit"]["share_of_film_net_integrated"]))
    for n in ("base", "p3", "p15", "p3m", "p15m", "proper", "rot1", "rot2", "shp", "shm"):
        if n in r["states"]:
            print(n, {lab: "%+.2f%% nh%.2f" % (100 * v["V/E-1"], v["nohit_net_share"]) for lab, v in r["states"][n].items()})
    for ref, c in r["checks"].items():
        print("checks", ref, {lab: round(v["max_abs_pp"], 4) for lab, v in c["spread_V/E_pp"].items()})
