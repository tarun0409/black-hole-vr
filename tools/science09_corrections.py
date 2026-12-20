"""SCIENCE-01/09: local reproduction of the independent review's /08 findings from the existing /08 surveys and per-ray records.

Nothing is rerendered. Reads renders/refinements/SCIENCE-01/08/cpu/surveys (JSON and the kept per-ray NPZ) and writes one JSON with
  nohit_last        the no-hit shares of V, of the signed V - E and of |V - E| at the last frame
  flag_overlap      the /08 "inner" class split by the inner and outer flags (inner priority), with ray counts and light shares
  label_moves       how the inner label moves with the cutoff (p15 vs k-p15-eps15 at the horizon) and with matching (base vs p2m at 1.25 r_g)
  identity          the actual differences behind the /08 "bit-identical" statements (base vs base-recheck; E of the matched controls)
  low_rays          luminous no-hit rays below 3.5 H or reaching tau_v >= 0.5 at the last frame, with their power and thin-row membership
  film              the tested film range, the hybrid's integrated and frame-mean recovery, and the strict interior (horizon frame excluded)
Usage: python tools/science09_corrections.py SURVEY08_DIR OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science09_film as F9  # noqa: E402

NOHIT = ("missed", "thin", "inner", "outer", "shallow", "deep")


def state(d, R):
    return next(s for s in d["states"] if abs(s["R"] / R - 1) < 1e-9)


def load(folder, name):
    return json.loads((Path(folder) / (name + ".json")).read_text(encoding="utf-8"))


def flag_overlap(z):
    """The /08 classifier with the inner and outer flags kept apart."""
    w, V, E = z["w"], z["volume"], z["es"]
    ce = z["ce"] > 0
    nh = ~ce
    missed = nh & (z["missed"] > 0)
    thin = nh & ~missed & (z["thinRow"] > 0)
    fin = (z["entIn"] > 0) | (z["exIn"] > 0)
    fout = (z["entOut"] > 0) | (z["exOut"] > 0)
    base = nh & ~missed & ~thin
    net = float((w * (V - E)).sum())
    groups = {"both": base & fin & fout, "inner_only": base & fin & ~fout, "outer_only": base & ~fin & fout, "neither": base & ~fin & ~fout,
              "thin": thin, "missed": missed}
    inner = base & fin
    lum = V > 0
    out = {"inner_class_luminous_rays": int((inner & lum).sum()), "inner_class_luminous_with_outer_flag": int((inner & lum & fout).sum()),
           "inner_class_light_share_with_outer_flag": float((w * V)[inner & fout].sum() / (w * V)[inner].sum()),
           "net_share": {k: float((w * (V - E))[m].sum() / net) for k, m in groups.items()},
           "rays": {k: int((m & lum).sum()) for k, m in groups.items()}}
    return out


def main(folder, out):
    folder = Path(folder)
    res = {}
    base = load(folder, "base")
    s = state(base, 0.750363429512)
    acc = s["accounting"]
    net = s["sum_V"] - s["sum_E"]
    res["nohit_last"] = {"V_share": sum(acc[c]["V"] for c in NOHIT) / s["sum_V"], "net_share": sum(acc[c]["signed_VE"] for c in NOHIT) / net,
                         "abs_share": sum(acc[c]["abs_VE"] for c in NOHIT) / s["abs_VE"], "V/E-1": s["sum_V"] / s["sum_E"] - 1}
    n3072 = state(load(folder, "k-base-n3072"), 0.750363429512)
    res["nohit_last"]["V/E-1_N3072"] = n3072["sum_V"] / n3072["sum_E"] - 1
    z = np.load(folder / "base-last-rays.npz")
    res["flag_overlap_last"] = flag_overlap(z)
    z125 = np.load(folder / "base-1.25rg-rays.npz")
    res["flag_overlap_1.25rg"] = flag_overlap(z125)
    # label moves
    lm = {}
    for a, b, R, lab in (("p15", "k-p15-eps15", 2.0, "horizon"), ("base", "p2m", 1.25, "1.25rg"), ("base", "k-p2m-eps15", 1.25, "1.25rg")):
        row = {}
        for n in (a, b):
            t = state(load(folder, n), R)
            nn = t["sum_V"] - t["sum_E"]
            row[n] = {"inner_net_share": t["accounting"]["inner"]["signed_VE"] / nn, "outer_net_share": t["accounting"]["outer"]["signed_VE"] / nn,
                      "nohit_net_share": sum(t["accounting"][c]["signed_VE"] for c in NOHIT) / nn, "V/E-1": t["sum_V"] / t["sum_E"] - 1,
                      "sum_V": t["sum_V"], "sum_E": t["sum_E"]}
        row["V_rel_diff"] = row[b]["sum_V"] / row[a]["sum_V"] - 1
        row["E_rel_diff"] = row[b]["sum_E"] / row[a]["sum_E"] - 1
        lm["%s_vs_%s_%s" % (a, b, lab)] = row
    res["label_moves"] = lm
    # identity statements
    idn = {}
    for a, b in (("base", "base-recheck"), ("base", "p2m"), ("base", "p15m"), ("base", "p3m"), ("p15", "p15m")):
        da, db = load(folder, a), load(folder, b)
        rows = {}
        for sa in da["states"]:
            sb = next((x for x in db["states"] if abs(x["R"] / sa["R"] - 1) < 1e-12), None)
            if sb is None:
                continue
            rows["%.6g" % sa["R"]] = {k: (sb["sum_" + k] / sa["sum_" + k] - 1) if sa["sum_" + k] else 0.0 for k in ("P", "E", "V")}
        idn[a + "_vs_" + b] = {"max_abs_rel": {k: max(abs(r[k]) for r in rows.values()) for k in ("P", "E", "V")},
                               "exact_E_states": sum(1 for r in rows.values() if r["E"] == 0.0), "states": len(rows)}
    res["identity"] = idn
    # luminous no-hit rays low in the atmosphere at the last frame
    w, V, ce = z["w"], z["volume"], z["ce"] > 0
    nh = ~ce & (V > 0)
    low, deep = nh & (z["minS"] < 3.5), nh & (z["maxTau"] >= 0.5)
    tot_nh = float((w * V)[nh].sum())
    res["low_rays_last"] = {"below_3.5H": int(low.sum()), "tau_ge_0.5": int(deep.sum()),
                            "below_3.5H_in_thin": int((low & (z["thinRow"] > 0)).sum()), "tau_ge_0.5_in_thin": int((deep & (z["thinRow"] > 0)).sum()),
                            "below_3.5H_share_of_nohit_V": float((w * V)[low].sum() / tot_nh), "tau_ge_0.5_share_of_nohit_V": float((w * V)[deep].sum() / tot_nh),
                            "weighted_share_nohit_V_above_3.5H": float((w * V)[nh & (z["minS"] >= 3.5)].sum() / tot_nh),
                            "weighted_share_nohit_V_tau_lt_0.5": float((w * V)[nh & (z["maxTau"] < 0.5)].sum() / tot_nh)}
    # film
    film = {}
    for n in ("base", "p3", "p15", "p3m", "p15m", "proper", "rot1", "rot2", "shp", "shm", "combo", "combo-light"):
        p = folder / (n + ".json")
        if p.exists():
            e = F9.estimates(p)
            film[n] = {"frame_mean_V/E": e["frame_mean"]["V/E"], "integral_V/E": e["integral_ratio"]["V/E"],
                       "interior_frame_mean_V/E": e["interior_frame_mean"]["V/E"], "inside_share_integrated": e["inside_share"]["integrated_light"],
                       "inside_share_direct": e["inside_share"]["direct_ratio"], "interior_frames": e["inside_share"]["interior_frames"],
                       "hy_recovery_integrated": e["hy_recovery"]["integrated"], "hy_recovery_frame_mean_ratio": e["hy_recovery"]["frame_mean_ratio"],
                       "horizon_frame": e["horizon"]}
    res["film"] = film
    res["film_range_frame_mean_V/E"] = [min(f["frame_mean_V/E"] for f in film.values()), max(f["frame_mean_V/E"] for f in film.values())]
    Path(out).write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2])
    print(json.dumps({k: r[k] for k in ("nohit_last", "flag_overlap_last", "low_rays_last", "film_range_frame_mean_V/E")}, indent=1))
    print(json.dumps(r["label_moves"], indent=1))
    print(json.dumps(r["identity"], indent=1))
    print({n: (round(100 * f["frame_mean_V/E"], 4), round(100 * f["interior_frame_mean_V/E"], 4), round(100 * f["inside_share_integrated"], 4),
               f["interior_frames"], round(100 * f["hy_recovery_integrated"], 2), round(100 * f["hy_recovery_frame_mean_ratio"], 2)) for n, f in r["film"].items()})
