"""SCIENCE-01/07 film estimates from the two-basis surveys (tools/science07_survey.py JSON).

Estimators, for each slope b and each pair of models X/Y (V volume, E depth-one surface, P thin plane):
  frame_mean      mean over the 27,000 playback frames of the direct ratio X_b(R)/Y_b(R) - 1, the ratio interpolated linearly in ln R
                  between survey states (the /06 summary.py rule; the first and last frames lie on survey states).
  integral_ratio  mean_frames X_b / mean_frames Y_b - 1, each light interpolated linearly in ln R.
  slope shifts    the change of a frame mean between two slopes, on the same rays and frames, in signed percentage points.
Frames: B-7.5min PacedTimeline with RadialInfall(300), frame f at proper time t(f/60), f = 0..26999 (frame 24,975 is R = 2, frame
26,999 is R = 0.750363429512).
Usage: python tools/science07_film.py SURVEY.json [...] --out OUT.json
"""
from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SLOPES = (0.0, 1.0, 1.5, 2.06)
PAIRS = (("v", "p"), ("e", "p"), ("v", "e"))
NAMES = {"v": "V", "e": "E", "p": "P"}


@lru_cache(maxsize=1)
def frames():
    sys.path.insert(0, str(ROOT))
    from cosmic_engine.journey import PacedTimeline, SCHEDULES
    from cosmic_engine.infall import RadialInfall
    t = PacedTimeline(*SCHEDULES["B-7.5min"])
    fall = RadialInfall(300.0)
    r = np.array([fall.radius_at_time(t.proper_time_at(f / 60, fall)) for f in range(27000)])
    assert abs(r[24975] - 2) < 1e-10 and abs(r[-1] - 0.750363429512) < 1e-10
    return r


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    st = sorted(d["states"], key=lambda s: -s["R"])
    return d, st


def light(states, m, b):
    return np.array([(s["sum_" + m + "A"] + b * s["sum_" + m + "B"]) / (1 + 2 * b / 3) for s in states])


def interp(R, z, fr=None):
    fr = frames() if fr is None else fr
    return np.interp(np.log(fr), np.log(R[::-1]), z[::-1])


def estimates(path, slopes=SLOPES):
    meta, st = load(path)
    R = np.array([s["R"] for s in st])
    assert np.all(np.diff(R) < 0)
    out = {"name": meta["name"], "N": meta["N"], "ds": meta["ds"], "ff": meta["ff"], "ffmode": meta["ffmode"], "offset": meta["offset"],
           "states": len(st), "R": R.tolist(), "slopes": {}}
    for b in slopes:
        L = {m: light(st, m, b) for m in "pev"}
        row = {"by_state": {}, "frame_mean": {}, "integral_ratio": {}}
        for x, y in PAIRS:
            key = NAMES[x] + "/" + NAMES[y]
            ratio = L[x] / L[y] - 1
            row["by_state"][key] = ratio.tolist()
            row["frame_mean"][key] = float(interp(R, ratio).mean())
            row["integral_ratio"][key] = float(interp(R, L[x]).mean() / interp(R, L[y]).mean() - 1)
        pl = L["p"]
        for k in ("VE", "VP", "EP"):
            a = np.array([s["abs"][str(b)][k] for s in st]) if str(b) in st[0]["abs"] else None
            if a is not None:
                row["abs_" + k + "_over_P_frame_mean"] = float(interp(R, a / pl).mean())
                row["abs_" + k + "_over_P_by_state"] = (a / pl).tolist()
                # light moved between directions = (integral |d| - |integral d|) / 2, as a fraction of P
                net = {"VE": L["v"] - L["e"], "VP": L["v"] - L["p"], "EP": L["e"] - L["p"]}[k]
                row["redistributed_" + k + "_over_P_by_state"] = ((a - np.abs(net)) / 2 / pl).tolist()
                row["redistributed_" + k + "_over_P_frame_mean"] = float(interp(R, (a - np.abs(net)) / 2 / pl).mean())
        out["slopes"][str(b)] = row
    # paired slope shifts of the volume-vs-surface gain, same rays and frames
    sh = {}
    for b1, b0 in ((1.5, 2.06), (0.0, 2.06), (1.0, 2.06), (0.0, 1.5)):
        if str(b1) in out["slopes"] and str(b0) in out["slopes"]:
            for key in ("V/P", "E/P", "V/E"):
                d = np.array(out["slopes"][str(b1)]["by_state"][key]) - np.array(out["slopes"][str(b0)]["by_state"][key])
                sh["%s %g-%g" % (key, b1, b0)] = {"by_state_pp": (100 * d).tolist(), "frame_mean_pp": float(100 * interp(R, d).mean())}
    out["slope_shifts"] = sh
    if "residual_change" in st[0]:
        pl = light(st, "p", 2.06)
        out["residual_change_over_P2.06"] = {k: (np.array([s["residual_change"][k] for s in st]) / pl).tolist() for k in st[0]["residual_change"]}
    out["cover"] = {k: interp(R, np.array([s["sum_" + k] for s in st])).mean() for k in ("cp", "ce", "occ")}
    out["cover_by_state"] = {k: [s["sum_" + k] for s in st] for k in ("cp", "ce", "occ", "wall", "dark")}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surveys", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = {Path(p).stem: estimates(p) for p in a.surveys}
    a.out.write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    for name, r in res.items():
        for b in ("2.06", "1.5", "0.0"):
            fm, ir = r["slopes"][b]["frame_mean"], r["slopes"][b]["integral_ratio"]
            print("%-10s b=%-4s frame-mean V/P %+.5f%% E/P %+.5f%% V/E %+.5f%% | integral V/P %+.5f%% E/P %+.5f%% V/E %+.5f%%" % (
                name, b, 100 * fm["V/P"], 100 * fm["E/P"], 100 * fm["V/E"], 100 * ir["V/P"], 100 * ir["E/P"], 100 * ir["V/E"]))


if __name__ == "__main__":
    main()
