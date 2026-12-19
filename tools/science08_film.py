"""SCIENCE-01/08 film estimates from the variant surveys (tools/science08_survey.py JSON), b = 2.06.

  frame_mean       mean over the 27,000 playback frames of X(R)/Y(R) - 1, the direct ratio interpolated linearly in ln R between states
  integral_ratio   mean_frames X / mean_frames Y - 1, each light interpolated linearly in ln R
  interior         the same estimators over the interior frames only (R < 2: frames 24,976-26,999), a separate time-weighted summary
  inside_share     the share of the film's excess that originates inside the horizon: of sum_frames (V - E) (integrated light), and of
                   sum_frames (V/E - 1) (direct ratios)
  nohit            frame means of the no-hit share of V, of the net V - E and of |V - E|
Models: P plane, E depth-one surface, V volume, Hy hybrid (E on E rays, V on the rest).
Usage: python tools/science08_film.py SURVEY.json [...] --out OUT.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from science07_film import frames  # noqa: E402

PAIRS = (("V", "P"), ("E", "P"), ("V", "E"), ("Hy", "V"), ("Hy", "E"), ("Hy", "P"))
NOHIT = ("missed", "thin", "inner", "outer", "shallow", "deep")


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return d, sorted(d["states"], key=lambda s: -s["R"])


def interp(R, z, fr):
    return np.interp(np.log(fr), np.log(R[::-1]), z[::-1])


def estimates(path):
    meta, st = load(path)
    fr = frames()
    inside = fr < 2.0
    R = np.array([s["R"] for s in st])
    L = {k: np.array([s["sum_" + k] for s in st]) for k in ("P", "E", "V", "Hy")}
    out = {"name": meta["name"], "variant": meta["variant"], "N": meta["N"], "ds": meta["ds"], "offset": meta["offset"], "states": len(st), "R": R.tolist(),
           "by_state": {}, "frame_mean": {}, "integral_ratio": {}, "interior_frame_mean": {}, "interior_integral_ratio": {}}
    for x, y in PAIRS:
        k = x + "/" + y
        r = L[x] / L[y] - 1
        f = interp(R, r, fr)
        out["by_state"][k] = r.tolist()
        out["frame_mean"][k] = float(f.mean())
        out["interior_frame_mean"][k] = float(f[inside].mean())
        X, Y = interp(R, L[x], fr), interp(R, L[y], fr)
        out["integral_ratio"][k] = float(X.mean() / Y.mean() - 1)
        out["interior_integral_ratio"][k] = float(X[inside].mean() / Y[inside].mean() - 1)
    d = interp(R, L["V"] - L["E"], fr)
    q = interp(R, L["V"] / L["E"] - 1, fr)
    out["inside_share"] = {"integrated_light": float(d[inside].sum() / d.sum()), "direct_ratio": float(q[inside].sum() / q.sum()),
                           "interior_frames": int(inside.sum())}
    for k in ("abs_VE", "abs_HyV"):
        a = np.array([s[k] for s in st])
        out[k + "_over_P_frame_mean"] = float(interp(R, a / L["P"], fr).mean())
        out[k + "_over_P_by_state"] = (a / L["P"]).tolist()
    red = (np.array([s["abs_VE"] for s in st]) - np.abs(L["V"] - L["E"])) / 2 / L["P"]
    out["redistributed_VE_over_P_frame_mean"] = float(interp(R, red, fr).mean())
    out["redistributed_VE_over_P_by_state"] = red.tolist()
    nhV = np.array([sum(s["accounting"][c]["V"] for c in NOHIT if c in s["accounting"]) for s in st])
    nhN = np.array([sum(s["accounting"][c]["signed_VE"] for c in NOHIT if c in s["accounting"]) for s in st])
    nhA = np.array([sum(s["accounting"][c]["abs_VE"] for c in NOHIT if c in s["accounting"]) for s in st])
    net = L["V"] - L["E"]
    out["nohit"] = {"share_V_by_state": (nhV / L["V"]).tolist(), "share_net_by_state": (nhN / net).tolist(),
                    "share_abs_by_state": (nhA / np.array([s["abs_VE"] for s in st])).tolist(),
                    "net_over_E_by_state": (nhN / L["E"]).tolist(),
                    "net_over_E_frame_mean": float(interp(R, nhN / L["E"], fr).mean()),
                    "share_of_film_net_integrated": float(interp(R, nhN, fr).sum() / interp(R, net, fr).sum())}
    out["classes_net_over_E_by_state"] = {c: [s["accounting"][c]["signed_VE"] / s["sum_E"] for s in st] for c in st[0]["accounting"]}
    out["hit_above_over_V_by_state"] = [s["accounting"]["hit"]["V_above"] / s["sum_V"] for s in st]
    out["shear_weighted_by_state"] = [s["shear_weighted"] for s in st]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surveys", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = {Path(p).stem: estimates(p) for p in a.surveys}
    a.out.write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    for n, r in res.items():
        f, g = r["frame_mean"], r["integral_ratio"]
        print("%-9s fm V/P %+.4f E/P %+.4f V/E %+.4f Hy/V %+.4f | int V/E %+.4f | interior fm V/E %+.3f | inside share %.3f/%.3f | no-hit net film %.3f" % (
            n, 100 * f["V/P"], 100 * f["E/P"], 100 * f["V/E"], 100 * f["Hy/V"], 100 * g["V/E"], 100 * r["interior_frame_mean"]["V/E"],
            r["inside_share"]["integrated_light"], r["inside_share"]["direct_ratio"], r["nohit"]["share_of_film_net_integrated"]))


if __name__ == "__main__":
    main()
