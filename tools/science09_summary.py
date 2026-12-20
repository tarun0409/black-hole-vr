"""SCIENCE-01/09 compact state integrals and headline tables.

Writes
  OUT_DIR/state_integrals.json   per survey and state: R, label, sum_P/E/V/Hy, the absolute per-ray differences, the paired totals, the
                                 crossing cross-tabulations (legacy, slab, gas), the baseline group sums, the radial bins and the sky
                                 (enough for tools/science09/reconstruct.py to rebuild the overlap, intervention and film tables)
  OUT_DIR/frames.txt             R of the 27,000 playback frames (the film estimators' abscissa)
  OUT_DIR/summary09.json         the intervention tables (tools/science09_interventions.py) and the convergence spread
Usage: python tools/science09_summary.py SURVEY_DIR [CONV_DIR [EXTRA_DIR [IWALL_DIR]]] OUT_DIR
  EXTRA_DIR: x-* (outer taper width toward zero at the opening radii) and dense-* (41 states); IWALL_DIR: iw-* black inner-wall controls
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science09_film as F9  # noqa: E402
import science09_interventions as IV  # noqa: E402

KEEP = ("R", "label", "sum_P", "sum_E", "sum_V", "sum_Hy", "abs_VE", "abs_HyV", "crosstab", "group_sums", "group_P", "sky", "paired", "rays", "weight_sum")
CONV_CASES = ("base", "ti1", "to20", "tio1-20", "ti0.25", "to5")


def compact(d):
    out = {"name": d["name"], "N": d["N"], "B": d["B"], "ds": d["ds"], "offset": d["offset"], "variant": d["variant"], "model_sha256": d["model_sha256"],
           "source_sha256": d["source_sha256"], "states": []}
    for s in d["states"]:
        row = {k: s[k] for k in KEEP if k in s}
        row["radial"] = {k: s["radial"][k] for k in ("V_all", "V_hit_before", "V_hit_after", "V_nohit", "V_nohit_by_slab", "E_by_hit_radius", "P_by_radius", "closure_V")}
        row["accounting"] = s["accounting"]
        out["states"].append(row)
    return out


def convergence(folder):
    """Paired changes (case - base) at the key states under each numerical setting; the spread of each change over the settings."""
    folder = Path(folder)
    D = IV.load(folder)
    settings = sorted({n.split("@")[1] for n in D if "@" in n})
    res = {"settings": settings, "cases": {}}
    for case in CONV_CASES[1:]:
        rows = {}
        for st in ["main"] + settings:
            b = D.get("base@" + st) if st != "main" else None
            c = D.get(case + "@" + st) if st != "main" else None
            if b is None or c is None:
                continue
            Lb, Lc = IV.by_label(b), IV.by_label(c)
            rows[st] = {lab: {"dD/P": ((Lc[lab]["sum_V"] - Lc[lab]["sum_E"]) - (Lb[lab]["sum_V"] - Lb[lab]["sum_E"])) / Lb[lab]["sum_P"],
                              "dV/P": (Lc[lab]["sum_V"] - Lb[lab]["sum_V"]) / Lb[lab]["sum_P"], "dE/P": (Lc[lab]["sum_E"] - Lb[lab]["sum_E"]) / Lb[lab]["sum_P"],
                              "dVE": Lc[lab]["sum_V"] / Lc[lab]["sum_E"] - Lb[lab]["sum_V"] / Lb[lab]["sum_E"],
                              "base_VE": Lb[lab]["sum_V"] / Lb[lab]["sum_E"] - 1} for lab in Lb if lab in Lc}
        res["cases"][case] = rows
    return res


def outer_limit(X):
    """V/E - 1 and (V - E)/P at the opening radii as the outer taper width goes to zero (x-base is the sharp black outer wall)."""
    rows = {}
    for n, d in sorted(X.items()):
        if n.startswith("x-"):
            rows[n[2:]] = {"%.6g" % s["R"]: {"V/E-1": s["sum_V"] / s["sum_E"] - 1, "(V-E)/P": (s["sum_V"] - s["sum_E"]) / s["sum_P"],
                                            "V/P": s["sum_V"] / s["sum_P"], "E/P": s["sum_E"] / s["sum_P"]} for s in d["states"]}
    return rows


def dense_check(X, res):
    """Film estimators from 41 states against the 21-state ones for the same case."""
    out = {}
    for n, d in sorted(X.items()):
        if n.startswith("dense-"):
            case = n[6:]
            f41 = IV.film(d)
            f21 = res["film"].get(case)
            keys = ("frame_mean_(V-E)/P", "interior_frame_mean_(V-E)/P", "early_exterior_frame_mean_(V-E)/P")
            row = {"41": {k: f41[k] for k in keys}, "41_frame_mean_V/E": f41["frame_mean"]["V/E"], "41_integral_V/E": f41["integral_ratio"]["V/E"],
                   "41_interior_V/E": f41["interior_frame_mean"]["V/E"]}
            if f21:
                row["21"] = {k: f21[k] for k in keys}
                row["21_frame_mean_V/E"], row["21_integral_V/E"] = f21["frame_mean"]["V/E"], f21["integral_ratio"]["V/E"]
                row["21_interior_V/E"] = f21["interior_frame_mean"]["V/E"]
            out[case] = row
    for case, row in out.items():
        if case != "base" and "base" in out:
            b = out["base"]
            row["change_41"] = {"frame_mean_V/E": row["41_frame_mean_V/E"] - b["41_frame_mean_V/E"], "integral_V/E": row["41_integral_V/E"] - b["41_integral_V/E"],
                                "interior_V/E": row["41_interior_V/E"] - b["41_interior_V/E"]}
            if "21" in row and "21" in b:
                row["change_21"] = {"frame_mean_V/E": row["21_frame_mean_V/E"] - b["21_frame_mean_V/E"], "integral_V/E": row["21_integral_V/E"] - b["21_integral_V/E"],
                                    "interior_V/E": row["21_interior_V/E"] - b["21_interior_V/E"]}
    return out


def main(folder, conv, out, extra=None, iwall=None):
    folder, out = Path(folder), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    D = IV.load(folder)
    X = IV.load(extra) if extra else {}
    W = IV.load(iwall) if iwall else {}
    (out / "state_integrals.json").write_text(json.dumps({n: compact(d) for n, d in {**D, **X, **W}.items()}, allow_nan=False), encoding="utf-8")
    np.savetxt(out / "frames.txt", F9.frames(), fmt="%.17g")
    res = IV.main(folder, out / "interventions09.json", *([iwall] if iwall else []))
    if conv:
        res["convergence"] = convergence(conv)
    if X:
        res["outer_limit"] = outer_limit(X)
        res["dense"] = dense_check(X, res)
    (out / "summary09.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    r = main(a[0], a[1] if len(a) > 2 else None, a[-1], a[2] if len(a) > 3 else None, a[3] if len(a) > 4 else None)
    IV.show(r)
