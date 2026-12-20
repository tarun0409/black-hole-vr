"""SCIENCE-01/10: reproduce the independent review's corrections to SCIENCE-01/09 from the existing /09 outputs (nothing is rerun).

Reads renders/refinements/SCIENCE-01/09/tables/{summary09,state_integrals}.json and analysis/display09.json; writes
renders/refinements/SCIENCE-01/10/corrections/corrections09.json and prints the values quoted in docs/SCIENCE-01-09-corrections.md.
Usage: python tools/science10_corrections.py [OUT.json]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
S9 = ROOT / "renders/refinements/SCIENCE-01/09"
OUT = ROOT / "renders/refinements/SCIENCE-01/10/corrections/corrections09.json"
EDGES = np.array([6, 6.0003, 6.001, 6.003, 6.01, 6.03, 6.05, 6.1, 6.15, 6.2, 6.25, 6.3, 6.4, 6.5, 6.75, 7, 7.5, 8, 8.5, 9, 10, 11, 12, 13.5, 15, 17, 20,
                  23, 27, 32, 40, 50, 65, 80, 100, 120, 140, 160, 170, 180, 185, 190, 193, 195, 197, 198, 199, 199.5, 199.8, 200])


def load():
    s = json.loads((S9 / "tables/summary09.json").read_text(encoding="utf-8"))
    si = json.loads((S9 / "tables/state_integrals.json").read_text(encoding="utf-8"))
    d = json.loads((S9 / "analysis/display09.json").read_text(encoding="utf-8"))
    return s, si, d


def key(x):
    return x["label"] or "R=%.6g" % x["R"]


def by_label(si, name):
    """All 21 states, keyed by label where one exists, else by R (the /09 summary tables keyed only the labelled states)."""
    return {key(x): x for x in si[name]["states"]}


def dD(si, case, base):
    """100 (V - E)/P0 change of case against base, per state (P0 the base's plane sum)."""
    a, b = by_label(si, case), by_label(si, base)
    return {lab: 100 * ((a[lab]["sum_V"] - a[lab]["sum_E"]) - (b[lab]["sum_V"] - b[lab]["sum_E"])) / b[lab]["sum_P"] for lab in b if lab in a}


def main(out=OUT):
    s, si, d = load()
    res = {"survey": {}, "combined_taper_max": {}, "interaction_max": {}, "interior_mean_shift": {}, "display": {}, "radial": {}}
    base = si["base"]
    res["survey"] = {"N": base["N"], "B": base["B"], "rays_per_state": int(base["states"][0]["rays"]), "ds": base["ds"],
                     "note": "N x N rays per state (768^2 = 589,824); B = orbit steps per pi"}
    for prof, (b, c) in {"gaussian": ("base", "tio1-20"), "p15": ("p15", "p15-tio1-20"), "p3": ("p3", "p3-tio1-20")}.items():
        ch = dD(si, c, b)
        inner = {k: v for k, v in ch.items() if by_label(si, b)[k]["R"] < 250}   # the 300 r_g opening (outer-rim effect) reported apart
        lab = max(inner, key=lambda k: inner[k])
        R = by_label(si, b)[lab]["R"]
        res["combined_taper_max"][prof] = {"observable": "change of 100 (V - E)/P, all states except the 300 r_g opening", "state": lab, "R": R,
                                           "max": ch[lab], "opening_300": ch["300rg"], "all_states": ch}
    conv = s["convergence"]["cases"]["tio1-20"]
    lab = res["combined_taper_max"]["gaussian"]["state"]
    vals = {st: 100 * rows[lab]["dD/P"] for st, rows in conv.items() if lab in rows}
    res["combined_taper_max"]["gaussian"]["seven_checks"] = {"state": lab, "values": vals, "min": min(vals.values()), "max": max(vals.values())}
    for fam, (q0, qi, qo, qio) in {"gaussian": ("base", "ti1", "to20", "tio1-20"), "p15": ("p15", "p15-ti1", "p15-to20", "p15-tio1-20"),
                                   "p3": ("p3", "p3-ti1", "p3-to20", "p3-tio1-20")}.items():
        a, i, o, io = (dD(si, n, q0) for n in (q0, qi, qo, qio))
        x = {lab: io[lab] - i[lab] - o[lab] for lab in io}
        k = max(x, key=lambda q: abs(x[q]))
        res["interaction_max"][fam] = {"observable": "interaction in 100 (V - E)/P (wide tapers, all 21 states)", "state": k, "value": x[k]}
    for n in ("tio1-20", "p15-tio1-20", "p3-tio1-20"):
        res["interior_mean_shift"][n] = {"observable": "strict-interior frame mean of 100 (V/E - 1), change", "value": 100 * s["film_changes"][n]["interior_frame_mean_V/E"]}
    last = d["states"]["last"]
    res["display"] = {"observable": "fraction of the sphere over 10 codes, change of the signed V - E residual, Gaussian combined 1 + 20 r_g tapers, last frame",
                      "value_percent": 100 * last["residual"]["tio"]["over_10"], "states": list(d["states"].keys())}
    sel = (EDGES[:-1] >= 8) & (EDGES[1:] <= 40)
    for lab in ("horizon", "last"):
        st = by_label(si, "base")[lab]
        r = st["radial"]
        vn, va, eh = np.array(r["V_nohit"]), np.array(r["V_all"]), np.array(r["E_by_hit_radius"])
        net = va - eh
        res["radial"][lab] = {"nohit_V_share_8_40": 100 * vn[sel].sum() / vn.sum(), "net_share_8_40": 100 * net[sel].sum() / net.sum(),
                              "net_definition": "per bin: attenuated V emitted in the bin minus E light whose hit lies in the bin"}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    r = main(*(sys.argv[1:2] or [OUT]))
    print(json.dumps({k: v for k, v in r.items()}, indent=1)[:6000])
