"""SCIENCE-01/05 section 4: film integrals of the raised surface against the thin disk (CPU).

Inputs: sphere/survey-512.json (22 observer radii, 300 to the last stored frame; 0.75 r_g is a diagnostic beyond the film and is not used),
sphere/converge.json and velocity-384.json (numerical and model sensitivity), present/present.json (on-screen measures at the pixel states), and
the film's 27,000 stored frames (renders/refinements/SCIENCE-01/04/timeline.csv: radius and time per frame, equal weight per frame).
Estimators, each per frame then averaged over the frames:
  mean_of_fractions   the state's fractional change S_k / S_0 - 1, interpolated linearly in ln r between surveyed radii
  ratio_of_integrals  S_k - S_0 and S_0 interpolated separately, summed over frames, then divided
  nearest_state       the surveyed radius nearest in ln r (a check of the interpolation)
  held_below_3        /04's method: radii below 3 take the value at 3 (to show what it missed)
Edges: frame 0 is at 300 r_g and the last frame at 0.7503634 r_g, both surveyed, so nothing is extrapolated.
Run: python tools/science05_film.py -> renders/refinements/SCIENCE-01/05/film.json"""
import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "renders/refinements/SCIENCE-01/05"
STAGES = ("proxy", "iso", "limb", "visY", "limb_annular")


def frames():
    rows = list(csv.DictReader((ROOT / "renders/refinements/SCIENCE-01/04/timeline.csv").open()))
    return np.array([float(r["observer_radius_rg"]) for r in rows])


def interp(R, v, r):
    x = np.log(np.asarray(R))
    o = np.argsort(x)
    return np.interp(np.log(r), x[o], np.asarray(v, float)[o])


def nearest(R, v, r):
    x = np.log(np.asarray(R))
    return np.asarray(v, float)[np.abs(np.log(r)[:, None] - x[None, :]).argmin(1)]


def estimates(R, base, cand, r):
    base, cand = np.asarray(base, float), np.asarray(cand, float)
    f = cand / base - 1
    held = np.where(np.asarray(R) < 3.0, f[np.argmin(np.abs(np.asarray(R) - 3.0))], f)
    return {"mean_of_fractions": float(interp(R, f, r).mean()), "ratio_of_integrals": float(interp(R, cand - base, r).sum() / interp(R, base, r).sum()),
            "nearest_state": float(nearest(R, f, r).mean()), "held_below_3": float(interp(R, held, r).mean())}


def film_states(records):
    """Only production-grid anchor states belong in the film interpolant."""
    chosen = {name: row for name, row in records.items()
              if isinstance(row, dict) and "observer_radius" in row and not name.startswith("f19")
              and row.get("reference") == "2048" and "@" not in name}
    r = [float(row["observer_radius"]) for row in chosen.values()]
    if len(r) < 2 or not all(np.isfinite(r)) or min(r) <= 0 or len(set(r)) != len(r):
        raise ValueError("Need distinct, positive, finite 2K film anchors")
    return chosen


def main():
    r = frames()
    sv = json.loads((BASE / "sphere/survey-512.json").read_text())
    rows = {float(k): v for k, v in sv.items() if float(k) >= r.min() - 1e-9}
    R = sorted(rows)
    out = {"frames": int(r.size), "radii": R, "light": {}, "cover": {}, "display": {}, "numerical": {}, "sensitivity": {}}
    for e in ("C200",):
        for k in ("1", "4", "7"):
            key = f"{e} k={k}"
            out["light"][key] = {s: estimates(R, [rows[x]["surfaces"][f"{e} k=0"]["stages"][s] for x in R], [rows[x]["surfaces"][key]["stages"][s] for x in R], r) for s in STAGES}
            out["light"][key]["taper_visY"] = estimates(R, [rows[x]["surfaces"][f"{e} k=0"]["taper"]["visY"] for x in R], [rows[x]["surfaces"][key]["taper"]["visY"] for x in R], r)
            cov = [rows[x]["surfaces"][key]["cover_sharp"] - rows[x]["surfaces"][f"{e} k=0"]["cover_sharp"] for x in R]
            mv = [rows[x]["surfaces"][key]["movement"]["moved_over_20pct"] for x in R]
            out["cover"][key] = {"added_sharp_cover_mean": float(interp(R, cov, r).mean()), "moved_over_20pct_mean": float(interp(R, mv, r).mean()),
                                 "per_radius": {f"{x:.6g}": {"added_cover": c, "moved_over_20pct": m, "limb_change": rows[x]["surfaces"][key]["stages"]["limb"] / rows[x]["surfaces"][f"{e} k=0"]["stages"]["limb"] - 1,
                                                             "visY_change": rows[x]["surfaces"][key]["stages"]["visY"] / rows[x]["surfaces"][f"{e} k=0"]["stages"]["visY"] - 1,
                                                             "proxy_change": rows[x]["surfaces"][key]["stages"]["proxy"] / rows[x]["surfaces"][f"{e} k=0"]["stages"]["proxy"] - 1,
                                                             "iso_change": rows[x]["surfaces"][key]["stages"]["iso"] / rows[x]["surfaces"][f"{e} k=0"]["stages"]["iso"] - 1}
                                                for x, c, m in zip(R, cov, mv)}}
    pres = BASE / "present/present.json"
    if pres.exists():
        p = film_states(json.loads(pres.read_text()))
        PR = [v["observer_radius"] for v in p.values()]
        for k in ("k1", "k4", "k7"):
            out["display"][k] = {q: {"interpolated": float(interp(PR, [v["k"][k][q] for v in p.values()], r).mean()), "nearest": float(nearest(PR, [v["k"][k][q] for v in p.values()], r).mean())}
                                 for q in ("over_3_codes", "over_10_codes", "mean_abs_dLstar", "mean_dE76")}
            out["display"][k]["disk_Y_change"] = estimates(PR, [v["k"][k]["light"]["disk_Y_thin"] for v in p.values()], [v["k"][k]["light"]["disk_Y_raised"] for v in p.values()], r)
            out["display"][k]["states"] = list(p)
            dec = {s_: v["k"][k]["decomposition"] for s_, v in p.items() if "decomposition" in v["k"][k]}
            if dec:
                DR = [p[s_]["observer_radius"] for s_ in dec]
                out["display"][k]["decomposition"] = {q: float(interp(DR, [d[q] for d in dec.values()], r).mean()) for q in next(iter(dec.values()))} | {"states": list(dec)}
    conv = BASE / "sphere/converge.json"
    if conv.exists():
        c = json.loads(conv.read_text())
        for key, v in c.items():
            Rk = float(key.split()[0])
            ref = rows.get(min(rows, key=lambda x: abs(x - Rk)))
            if ref is None or abs(ref["R"] - Rk) > 1e-6:
                continue
            out["numerical"][key] = {kk: {s: v["surfaces"][f"C200 k={kk}"]["stages"][s] / v["surfaces"]["C200 k=0"]["stages"][s]
                                          - ref["surfaces"][f"C200 k={kk}"]["stages"][s] / ref["surfaces"]["C200 k=0"]["stages"][s] for s in ("proxy", "limb", "visY")}
                                     | {"cover": v["surfaces"][f"C200 k={kk}"]["cover_sharp"] - ref["surfaces"][f"C200 k={kk}"]["cover_sharp"]} for kk in ("4", "7")}
    vel = BASE / "sphere/velocity-384.json"
    if vel.exists():
        v = json.loads(vel.read_text())
        VR = [float(x) for x in v]
        for k in ("4", "7"):
            for s in ("limb", "visY"):
                rel_c = [v[x][f"k={k}"][s][0] / v[x]["k=0"][s][0] - 1 for x in v]
                rel_s = [v[x][f"k={k}"][s][1] / v[x]["k=0"][s][1] - 1 for x in v]
                out["sensitivity"][f"velocity k={k} {s}"] = {"per_radius_cyl_vs_sph": {x: [a, b] for x, a, b in zip(v, rel_c, rel_s)},
                                                             "film_mean_cyl": float(interp(VR, rel_c, r).mean()), "film_mean_sph": float(interp(VR, rel_s, r).mean())}
    (BASE / "film.json").write_text(json.dumps(out, indent=1))
    for key, d in out["light"].items():
        print(key, {s: {q: round(100 * x, 3) for q, x in v.items()} for s, v in d.items()})
    for key, d in out["display"].items():
        print(key, {q: v for q, v in d.items() if q != "states"})


if __name__ == "__main__":
    main()
