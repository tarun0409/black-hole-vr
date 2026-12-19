"""SCIENCE-01/07 convergence and source-sensitivity tables from the survey JSONs (tools/science07_survey.py).

  film      for every 21- or 41-state survey: frame means of direct ratios and ratios of integrated light, slopes 0, 1.5, 2.06, and the
            paired slope shifts of V/E - 1 (tools/science07_film.py), each as a signed difference from the reference survey "main"
            (N 768, B 1024, ds 0.0125, midpoint offset 0.5) in percentage points.
  states    per-state V/E - 1 and its slope shifts at 5 r_g, the horizon and the last frame for every survey that has them, including the
            locally refined key-state surveys; differences from main.
  jitter    the stratified-jitter surveys give a sampling spread: their mean and standard deviation, and the deviation of main from it.
Usage: python tools/science07_converge.py SURVEY_DIR OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science07_film as F  # noqa: E402

KEY = {"5rg": 5.0, "horizon": 2.0, "last": 0.750363429512}


def light(s, m, b):
    return (s["sum_" + m + "A"] + b * s["sum_" + m + "B"]) / (1 + 2 * b / 3)


def state_values(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    out = {}
    for lab, R in KEY.items():
        s = next((x for x in d["states"] if abs(x["R"] / R - 1) < 1e-9), None)
        if s is None:
            continue
        row = {}
        for b in (2.06, 1.5, 0.0):
            row["V/E %g" % b] = light(s, "v", b) / light(s, "e", b) - 1
            row["V/P %g" % b] = light(s, "v", b) / light(s, "p", b) - 1
            row["E/P %g" % b] = light(s, "e", b) / light(s, "p", b) - 1
        row["dVE 1.5-2.06"] = row["V/E 1.5"] - row["V/E 2.06"]
        row["dVE 0-2.06"] = row["V/E 0"] - row["V/E 2.06"]
        row["n_eff V 2.06"] = s["samples"]["2.06"]["v"]["n_eff"]
        row["top2 V 2.06"] = s["samples"]["2.06"]["v"]["top2"]
        out[lab] = row
    return d, out


def main(folder, out):
    folder = Path(folder)
    files = sorted(p for p in folder.glob("*.json") if not p.name.startswith(("film-", "converge")))
    film, states, meta = {}, {}, {}
    for p in files:
        d, sv = state_values(p)
        meta[p.stem] = {"N": d["N"], "B": d["B"], "ds": d["ds"], "offset": d["offset"], "ff": d["ff"], "ffmode": d["ffmode"],
                        "states": len(d["states"]), "total_seconds": d.get("total_seconds")}
        states[p.stem] = sv
        if len(d["states"]) in (21, 41):
            e = F.estimates(p)
            film[p.stem] = {"frame_mean": {b: e["slopes"][b]["frame_mean"] for b in ("2.06", "1.5", "0.0")},
                            "integral_ratio": {b: e["slopes"][b]["integral_ratio"] for b in ("2.06", "1.5", "0.0")},
                            "shift_VE_1.5_pp": e["slope_shifts"]["V/E 1.5-2.06"]["frame_mean_pp"],
                            "shift_VE_0_pp": e["slope_shifts"]["V/E 0-2.06"]["frame_mean_pp"]}
    ref = film["main"]
    delta = {}
    for name, f in film.items():
        dd = {}
        for est in ("frame_mean", "integral_ratio"):
            for b in ("2.06", "1.5", "0.0"):
                for k in ("V/P", "E/P", "V/E"):
                    dd["%s %s %s" % (est, b, k)] = 100 * (f[est][b][k] - ref[est][b][k])
        dd["shift_VE_1.5_pp"] = f["shift_VE_1.5_pp"] - ref["shift_VE_1.5_pp"]
        dd["shift_VE_0_pp"] = f["shift_VE_0_pp"] - ref["shift_VE_0_pp"]
        delta[name] = dd
    sdelta = {}
    for name, sv in states.items():
        sdelta[name] = {lab: {k: 100 * (v - states["main"][lab][k]) for k, v in row.items() if not k.startswith(("n_eff", "top2"))}
                        for lab, row in sv.items() if lab in states["main"]}
    jit = [n for n in film if n.startswith("jit")]
    spread = {}
    if jit:
        for key in delta["main"]:
            vals = np.array([delta[n][key] for n in jit])
            spread[key] = {"mean_minus_main_pp": float(vals.mean()), "std_pp": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0}
        for lab in KEY:
            for k in ("V/E 2.06", "dVE 1.5-2.06", "dVE 0-2.06"):
                vals = np.array([100 * (states[n][lab][k] - states["main"][lab][k]) for n in jit])
                spread["%s %s" % (lab, k)] = {"mean_minus_main_pp": float(vals.mean()), "std_pp": float(vals.std(ddof=1))}
    res = {"meta": meta, "film": film, "film_minus_main_pp": delta, "states": states, "states_minus_main_pp": sdelta, "jitter": spread}
    Path(out).write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    r = main(sys.argv[1], sys.argv[2])
    for n, d in r["film_minus_main_pp"].items():
        print("%-8s fm2.06 V/E %+.4f  fm1.5 V/E %+.4f  fm0 V/E %+.4f  shift1.5 %+.4f  shift0 %+.4f   (pp vs main)" % (
            n, d["frame_mean 2.06 V/E"], d["frame_mean 1.5 V/E"], d["frame_mean 0.0 V/E"], d["shift_VE_1.5_pp"], d["shift_VE_0_pp"]))
    for n, sv in r["states"].items():
        print(n, {lab: "V/E %+.3f%% d1.5 %+.3fpp d0 %+.3fpp neff %.0f" % (100 * v["V/E 2.06"], 100 * v["dVE 1.5-2.06"], 100 * v["dVE 0-2.06"], v["n_eff V 2.06"])
                  for lab, v in sv.items()})
