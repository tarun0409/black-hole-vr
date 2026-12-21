"""SCIENCE-01/13: the /12 review clarifications recomputed from the /12 outputs.

  1. skin70-t10 against skin70-mu at C = 0.1, last frame: E/P and V/P changes (state integrals), and the direct E-against-E and V-against-V
     image comparisons from the /12 compact lossless RGB16 (fraction of the sphere over 1, 3, 10 codes).
  2. f70-C1 against /11 at the last frame: E identity and the V peak difference (codes).
  3. Mixed face / no-face intervals: rows where tau0 crosses 1 next to the inner edge; tau_es on the interpolated face there; the share of
     E light and of V light emitted in the radial bins covering those intervals (state integrals, every /12 survey case and the key states).
Writes renders/refinements/SCIENCE-01/13/clarifications/clarifications12.json.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science08_display as D8  # noqa: E402
import science10_structure as ST  # noqa: E402
from science06_analysis import code_difference, pixel_weights  # noqa: E402

S12 = ROOT / "renders/refinements/SCIENCE-01/12"
S11 = ROOT / "renders/refinements/SCIENCE-01/11"
OUT = ROOT / "renders/refinements/SCIENCE-01/13/clarifications/clarifications12.json"
EDGES = np.array([6, 6.0003, 6.001, 6.003, 6.01, 6.03, 6.05, 6.1, 6.15, 6.2, 6.25, 6.3, 6.4, 6.5, 6.75, 7, 7.5, 8, 8.5, 9, 10, 11, 12, 13.5, 15, 17, 20,
                  23, 27, 32, 40, 50, 65, 80, 100, 120, 140, 160, 170, 180, 185, 190, 193, 195, 197, 198, 199, 199.5, 199.8, 200])


def last(path):
    return [s for s in json.loads(Path(path).read_text(encoding="utf-8"))["states"] if s.get("label") == "last"][0]


def main(out=OUT):
    res = {}
    w = pixel_weights()
    a, b = last(S12 / "cpu/surveys/skin70-C0.1.json"), last(S12 / "cpu/surveys/skinmu-C0.1.json")
    res["skin_vs_skinmu_C0.1_last"] = {"dE/P_points": 100 * (b["sum_E"] / b["sum_P"] - a["sum_E"] / a["sum_P"]),
                                       "dV/P_points": 100 * (b["sum_V"] / b["sum_P"] - a["sum_V"] / a["sum_P"]),
                                       "V/E-1_skinmu": 100 * (b["sum_V"] / b["sum_E"] - 1), "images": {}}
    for lab in ("last", "1.25rg"):
        F = D8.decode(S12 / "analysis" / f"compact-rgb16-{lab}.npz")
        ent = {}
        for x, y in (("es_skinmu", "es_skincr"), ("volume_skinmu", "volume_skincr")):
            d = code_difference(F[x], F[y]) / 257
            ent[f"{x}_vs_{y}"] = {f"over_{k}_percent": 100 * float((w * (d > k)).sum()) for k in (1, 3, 10)}
            ent[f"{x}_vs_{y}"]["max_codes"] = float(d.max())
        res["skin_vs_skinmu_C0.1_last"]["images"][lab] = ent
    F11, F12 = D8.decode(S11 / "analysis/compact-rgb16-last.npz"), D8.decode(S12 / "analysis/compact-rgb16-last.npz")
    res["f70_C1_vs_11_last"] = {"E_max_raw": int(code_difference(F11["es_f70"], F12["es_f70c1"]).max()),
                                "V_max_raw": int(code_difference(F11["volume_f70"], F12["volume_f70c1"]).max()),
                                "V_max_codes": float(code_difference(F11["volume_f70"], F12["volume_f70c1"]).max() / 257)}
    # mixed intervals
    rows = ST.read_model(S11 / "cpu/models/f70.dat")[1]
    j = int(np.argmax(rows[:, 2] > 1))
    mixed = []
    for q in range(max(0, j - 2), j + 2):
        mixed.append({"rows": [float(rows[q, 0]), float(rows[q + 1, 0])], "tau0": [float(rows[q, 2]), float(rows[q + 1, 2])],
                      "faces_rg": [float(rows[q, 3]), float(rows[q + 1, 3])], "mixed": bool((rows[q, 3] > 0) != (rows[q + 1, 3] > 0))})
    res["mixed_intervals_f70"] = mixed
    pr = json.loads((S12 / "interp/probes.json").read_text(encoding="utf-8"))
    res["tau_on_face_probe_6.000148"] = {n: pr[n]["radii"].get("6.000148", {}).get("anchored", {}).get("tau_on_face") for n in pr}
    shares = {}
    lo = EDGES[:-1]
    inner = lo < 6.0003
    near = lo < 6.01
    for f in sorted((S12 / "cpu/surveys").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        ent = {}
        for s in d["states"]:
            if s.get("label") not in ("14rg", "horizon", "1.25rg", "last"):
                continue
            r = s["radial"]
            eh, va = np.array(r["E_by_hit_radius"]), np.array(r["V_all"])
            ent[s["label"]] = {"E_share_6_6.0003": 100 * eh[inner].sum() / eh.sum(), "V_share_6_6.0003": 100 * va[inner].sum() / va.sum(),
                               "E_share_6_6.01": 100 * eh[near].sum() / eh.sum(), "V_share_6_6.01": 100 * va[near].sum() / va.sum()}
        shares[f.stem] = ent
    res["inner_edge_shares_percent"] = shares
    res["max_inner_edge_share"] = {k: max(max(v[k] for v in e.values()) for e in shares.values() if e) for k in ("E_share_6_6.0003", "V_share_6_6.0003", "E_share_6_6.01", "V_share_6_6.01")}
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    r = main(*(sys.argv[1:2] or [OUT]))
    print(json.dumps({k: v for k, v in r.items() if k != "inner_edge_shares_percent"}, indent=1))
