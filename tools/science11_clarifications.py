"""SCIENCE-01/11: reproduce the /10 independent review's clarifications from the archived /10 outputs (nothing is rerun).

Reads renders/refinements/SCIENCE-01/10/{structure/force_check.json, tables/analysis10.json, cpu/surveys/*.json, cpu/conv/*.json,
analysis/display10.json, cpu/models/solved.vprof}; writes renders/refinements/SCIENCE-01/11/clarifications/clarifications10.json.
Usage: python tools/science11_clarifications.py [OUT.json]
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

S10 = ROOT / "renders/refinements/SCIENCE-01/10"
OUT = ROOT / "renders/refinements/SCIENCE-01/11/clarifications/clarifications10.json"
EDGES = np.array([6, 6.0003, 6.001, 6.003, 6.01, 6.03, 6.05, 6.1, 6.15, 6.2, 6.25, 6.3, 6.4, 6.5, 6.75, 7, 7.5, 8, 8.5, 9, 10, 11, 12, 13.5, 15, 17, 20,
                  23, 27, 32, 40, 50, 65, 80, 100, 120, 140, 160, 170, 180, 185, 190, 193, 195, 197, 198, 199, 199.5, 199.8, 200])


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def last(d):
    return [s for s in d["states"] if s.get("label") == "last"][0]


def nohit_split(s):
    """No-hit light by the radial bin it was emitted in (attenuated), the shares at >= 100, >= 180 and 8-40 r_g."""
    vn = np.array(s["radial"]["V_nohit"])
    lo = EDGES[:-1]
    tot = vn.sum()
    return {"V_nohit": float(tot), "share_ge100": 100 * vn[lo >= 100].sum() / tot, "share_ge180": 100 * vn[lo >= 180].sum() / tot,
            "share_8_40": 100 * vn[(lo >= 8) & (EDGES[1:] <= 40)].sum() / tot, "share_lt8": 100 * vn[EDGES[1:] <= 8].sum() / tot}


def main(out=OUT):
    res = {}
    fc = load(S10 / "structure/force_check.json")
    d = np.array([a["deficit"] for a in fc["annuli"].values()])
    res["deficit"] = {"of_weight_percent": [100 * d.min(), 100 * d.max()],
                      "weight_over_support_minus_1_percent": [100 * (1 / (1 - d.min()) - 1), 100 * (1 / (1 - d.max()) - 1)],
                      "note": "deficit = 1 - support/weight; the weight exceeds the support by 1/(1 - deficit) - 1"}
    a = load(S10 / "tables/analysis10.json")
    res["film_V/E"] = {k: {"frame_mean": a["film"][k]["frame_mean_V/E-1"], "interior": a["film"][k]["interior_V/E-1"]} for k in ("solved", "rel", "g10")}
    for k in ("solved", "rel", "g10"):
        s = load(S10 / f"cpu/surveys/{k}.json")
        L = last(s)
        res["film_V/E"][k].update({"last_V/E-1": 100 * (L["sum_V"] / L["sum_E"] - 1), "last_E/P-1": 100 * (L["sum_E"] / L["sum_P"] - 1)})
    s = last(load(S10 / "cpu/surveys/solved.json"))
    V, E = s["sum_V"], s["sum_E"]
    nh = s["nohit"]["V"]
    res["last_nohit"] = {"nohit_share_of_V": 100 * nh / V, "nohit_share_of_net_V_minus_E": 100 * nh / (V - E),
                         "sum_abs_ray_V_minus_E_over_E": 100 * s["abs_VE"] / E, "N768": nohit_split(s)}
    for c in sorted((S10 / "cpu/conv").glob("solved@*.json")):
        try:
            res["last_nohit"][c.stem.split("@")[1]] = nohit_split(last(load(c)))
        except IndexError:
            pass
    g = last(load(S10 / "cpu/surveys/g10.json"))
    res["last_nohit"]["gaussian_g10"] = nohit_split(g)
    dd = load(S10 / "analysis/display10.json")["states"]
    res["display"] = {lab: {"over_10_percent": 100 * dd[lab]["matched"]["volume_solved_vs_es_solved"]["over_10"],
                            "max_codes": dd[lab]["matched"]["volume_solved_vs_es_solved"]["max"]} for lab in dd}
    t = ST.read_table(S10 / "cpu/models/solved.vprof")
    rows = ST.read_model(S10 / "cpu/models/solved.dat")[1]
    j = int(np.argmin(np.abs(rows[:, 0] - 8)))
    x = np.arange(t["lg"].shape[1]) * t["dx"]
    res["skin_tail_r8"] = {"r": float(rows[j, 0]), "tau0": float(rows[j, 2]),
                           **{f"tau_es_at_{h:g}H": float(rows[j, 2] * math.exp(np.interp(h, x, t["lg"][j]))) for h in (1.1, 1.2, 1.5, 2.0)}}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    print(json.dumps(main(*(sys.argv[1:2] or [OUT])), indent=1))
