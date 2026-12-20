"""SCIENCE-01/09 film estimates (b = 2.06) from survey JSONs (the /08 and /09 survey formats), with the horizon classified explicitly.

The scheduled horizon frame 24,975 evaluates to R = 1.9999999999998 (within 1e-10 of 2), so "R < 2" counted it as interior in /08
(2,025 frames). Here:
  horizon frame    24,975, reported separately (HORIZON_FRAME)
  strict interior  frames 24,976-26,999 (2,024 frames), R < 2 - 1e-9
  exterior         frames 0-24,974
Estimators (each light interpolated linearly in ln R between states, as /07 and /08):
  frame_mean       mean over the 27,000 frames of X(R)/Y(R) - 1
  integral_ratio   mean X / mean Y - 1
  interior_*       the same over the strict interior only
  exterior_*       the same over the exterior frames
  inside_share     the strict interior's share of sum_frames (V - E) (integrated light) and of sum_frames (V/E - 1) (direct ratios)
  hy_recovery      integrated: sum (Hy - E) / sum (V - E); frame_mean_ratio: frame_mean(Hy/E - 1) / frame_mean(V/E - 1)
Usage: python tools/science09_film.py SURVEY.json [...] --out OUT.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

HORIZON_FRAME = 24975
FRAMES = 27000
PAIRS = (("V", "P"), ("E", "P"), ("V", "E"), ("Hy", "V"), ("Hy", "E"), ("Hy", "P"))
_FR = None


def frames():
    global _FR
    if _FR is None:
        from science07_film import frames as f7
        _FR = f7()
    return _FR


def masks(fr=None):
    fr = frames() if fr is None else fr
    idx = np.arange(fr.size)
    interior = idx > HORIZON_FRAME
    exterior = idx < HORIZON_FRAME
    assert abs(fr[HORIZON_FRAME] - 2) < 1e-10
    assert np.all(fr[interior] < 2 - 1e-9) and np.all(fr[exterior] > 2 + 1e-9)
    return exterior, interior


def interp(R, z, fr):
    return np.interp(np.log(fr), np.log(R[::-1]), z[::-1])


def load(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    return d, sorted(d["states"], key=lambda s: -s["R"])


def estimates_from(R, L, fr=None):
    """R descending; L dict of arrays sum_X per state for X in P, E, V (and optionally Hy)."""
    fr = frames() if fr is None else fr
    ext, inside = masks(fr)
    out = {"frame_mean": {}, "integral_ratio": {}, "interior_frame_mean": {}, "interior_integral_ratio": {}, "exterior_frame_mean": {},
           "exterior_integral_ratio": {}, "horizon": {}}
    for x, y in PAIRS:
        if x not in L or y not in L:
            continue
        k = x + "/" + y
        f = interp(R, L[x] / L[y] - 1, fr)
        X, Y = interp(R, L[x], fr), interp(R, L[y], fr)
        out["frame_mean"][k] = float(f.mean())
        out["integral_ratio"][k] = float(X.mean() / Y.mean() - 1)
        out["interior_frame_mean"][k] = float(f[inside].mean())
        out["interior_integral_ratio"][k] = float(X[inside].mean() / Y[inside].mean() - 1)
        out["exterior_frame_mean"][k] = float(f[ext].mean())
        out["exterior_integral_ratio"][k] = float(X[ext].mean() / Y[ext].mean() - 1)
        out["horizon"][k] = float(f[HORIZON_FRAME])
    d = interp(R, L["V"] - L["E"], fr)
    q = interp(R, L["V"] / L["E"] - 1, fr)
    out["inside_share"] = {"integrated_light": float(d[inside].sum() / d.sum()), "direct_ratio": float(q[inside].sum() / q.sum()),
                           "interior_frames": int(inside.sum()), "horizon_frame_share_integrated": float(d[HORIZON_FRAME] / d.sum())}
    if "Hy" in L:
        h = interp(R, L["Hy"] - L["E"], fr)
        out["hy_recovery"] = {"integrated": float(h.sum() / d.sum()), "frame_mean_ratio": out["frame_mean"]["Hy/E"] / out["frame_mean"]["V/E"],
                              "interior_integrated": float(h[inside].sum() / d[inside].sum())}
    return out


def estimates(path):
    meta, st = load(path)
    R = np.array([s["R"] for s in st])
    L = {k: np.array([s["sum_" + k] for s in st]) for k in ("P", "E", "V", "Hy") if "sum_" + k in st[0]}
    out = {"name": meta.get("name"), "variant": meta.get("variant"), "N": meta.get("N"), "states": len(st), "R": R.tolist()}
    out.update(estimates_from(R, L))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("surveys", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    res = {Path(p).stem: estimates(p) for p in a.surveys}
    a.out.write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    for n, r in res.items():
        print("%-14s fm V/E %+.4f%% int %+.4f%% | interior fm %+.4f%% | inside share %.4f | frames %d" % (
            n, 100 * r["frame_mean"]["V/E"], 100 * r["integral_ratio"]["V/E"], 100 * r["interior_frame_mean"]["V/E"], r["inside_share"]["integrated_light"],
            r["inside_share"]["interior_frames"]))


if __name__ == "__main__":
    main()
