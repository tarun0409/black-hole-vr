"""SCIENCE-01/13 film tables for P and E with the solved spectra, the radial-interpolation check and the selected-ray V summary.

  film OUT_DIR FILM_DIR [CASE ...]   from tools/science13_film.py state files: per state E/P - 1 with the prescribed source (frozen E0/P0) and
                                     with the solved spectra (raw, shape, masked), E_new/E0 and P_new/P0; the 27,000-frame playback estimates
                                     (tools/science09_film estimators: frame means, integrated ratios, strict interior 24,976-26,999, horizon
                                     24,975, last), extrema over states; the radial origin of E light (old and new), the cool-annulus share
  held OUT_DIR                       the observer-band Y interpolated from the main radial grid against direct solves at the withheld radii,
                                     over angles and redshifts that occur in the film (0.3 <= g <= 1.6)
Usage: python tools/science13_analysis.py film OUT FILM_DIR none-C1 f70-C1 skin70-C0.1 skinmu-C0.1
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science09_interventions as IV  # noqa: E402
import science13_film as FI  # noqa: E402

BANDS = {"6_8": (6, 8), "8_15": (8, 15), "15_40": (15, 40), "40_100": (40, 100), "ge100": (100, 201)}


def film_of(states, kE, kP):
    d = {"states": [{"R": s["R"], "label": s["label"], "sum_P": s[kP], "sum_E": s[kE], "sum_V": s["sum_V0"], "sum_Hy": s["sum_V0"]} for s in states]}   # Hy unused for E/P
    f = IV.film(d)
    return {"frame_mean": 100 * f["frame_mean"]["E/P"], "integral": 100 * f["integral_ratio"]["E/P"], "interior": 100 * f["interior_frame_mean"]["E/P"],
            "horizon": 100 * f["horizon"]["E/P"] if "horizon" in f else None}


def film(out, fdir, cases):
    out, fdir = Path(out), Path(fdir)
    out.mkdir(parents=True, exist_ok=True)
    res = {}
    E = FI.EDGES
    lo, hi = E[:-1], E[1:]
    for c in cases:
        d = json.loads((fdir / f"{c}.json").read_text(encoding="utf-8"))
        st = d["states"]
        ent = {"N": d["N"], "states": {}, "film": {}}
        for s in st:
            lab = s["label"] or "R=%.6g" % s["R"]
            row = {"R": s["R"], "E0/P0-1": 100 * (s["sum_E0"] / s["sum_P0"] - 1), "V0/E0-1": 100 * (s["sum_V0"] / s["sum_E0"] - 1),
                   "Enew/Pnew-1": 100 * (s["sum_E_new"] / s["sum_P_new"] - 1), "Enew/E0": s["sum_E_new"] / s["sum_E0"], "Pnew/P0": s["sum_P_new"] / s["sum_P0"],
                   "Eshape/Pshape-1": 100 * (s["sum_E_shape"] / s["sum_P_shape"] - 1), "Emasked/Pmasked-1": 100 * (s["sum_E_masked"] / s["sum_P_masked"] - 1),
                   "Enew/P0-1": 100 * (s["sum_E_new"] / s["sum_P0"] - 1), "V0/Enew-1": 100 * (s["sum_V0"] / s["sum_E_new"] - 1),
                   "E_ctrl_sum_rel": s["E_ctrl_sum_rel"], "P_ctrl_sum_rel": s["P_ctrl_sum_rel"], "E_ctrl_max_rel": s["E_ctrl_max_rel"],
                   "E_cool_share_new": s["E_cool_share_new"], "E_cool_share_old": s["E_cool_share_old"], "E_g_range": s["E_g_range"]}
            ro, rn = np.array(s["E_radial_old"]), np.array(s["E_radial_new"])
            for b, (a, z) in BANDS.items():
                m = (lo >= a) & (hi <= z)
                row[f"E_old_{b}"] = 100 * ro[m].sum() / max(ro.sum(), 1e-300)
                row[f"E_new_{b}"] = 100 * rn[m].sum() / max(rn.sum(), 1e-300)
            ent["states"][lab] = row
        if len(st) >= 21:
            for tag, kE, kP in (("old", "sum_E0", "sum_P0"), ("new", "sum_E_new", "sum_P_new"), ("shape", "sum_E_shape", "sum_P_shape"),
                                ("masked", "sum_E_masked", "sum_P_masked"), ("new_vs_P0", "sum_E_new", "sum_P0")):
                ent["film"][tag] = film_of(st, kE, kP)
            for tag, k in (("Enew/E0", "sum_E_new"), ("Pnew/P0", "sum_P_new")):
                vals = [s[k] / s["sum_E0" if tag[0] == "E" else "sum_P0"] for s in st]
                i = int(np.argmax(np.abs(np.array(vals) - 1)))
                ent["film"][f"extreme_{tag}"] = {"value": vals[i], "R": st[i]["R"]}
            last = [s for s in st if s["label"] == "last"][0]
            ent["film"]["last"] = ent["states"]["last"]
        res[c] = ent
        print(c, {k: ({kk: round(vv, 4) for kk, vv in v.items() if isinstance(vv, float)} if isinstance(v, dict) else v) for k, v in ent["film"].items() if k in ("old", "new", "shape", "masked")})
    (out / "film13.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


def held(out, cases=("none-C1", "f70-C1", "skin70-C0.1", "skinmu-C0.1")):
    out = Path(out)
    res = {}
    for c in cases:
        z = np.load(FI.SRC / f"{c}-bands.npz")
        T = FI.Tables(c)
        hr, hy = z["held_r"], z["held_xyz"][..., 1]
        lng = z["lng"]
        sel = (lng >= np.log(0.3)) & (lng <= np.log(1.6))
        ent = {}
        for i, r in enumerate(hr):
            gg = np.exp(lng[sel])
            U, G = np.meshgrid(T.u, gg, indexing="ij")
            interp = T.lookup(T.xyz, np.full(U.shape, r), U, G)
            direct = hy[i][:, sel]
            m = direct > 1e-6 * direct.max()
            ent[f"{r:.6g}"] = {"max_rel": float(np.max(np.abs(interp[m] / direct[m] - 1))), "median_rel": float(np.median(np.abs(interp[m] / direct[m] - 1)))}
        res[c] = ent
        print(c, {k: round(v["max_rel"], 4) for k, v in ent.items()})
    (out / "held13.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    if sys.argv[1] == "film":
        film(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif sys.argv[1] == "held":
        held(sys.argv[2])
