"""SCIENCE-01/12 film and state tables: the numerical correction (anchored against /11 aligned blending at C = 1) and the column sensitivity
(reduced column against its C = 1 partner), all with the /11 estimators.

Per case and state: E/P - 1, V/P - 1, V/E - 1, 100 (V - E)/P; changes against the reference case (paired on identical rays where the survey
was paired): dE/P, dV/P, d(V - E)/P and the absolute per-ray totals; no-hit (missed-surface) light; shares of the attenuated no-hit light and
of the net V - E by emission radius in 6-8, 8-15, 15-40, 40-100 and >= 100 r_g (finer edge bins kept in the survey files).
Film: frame means, integrated ratios, strict interior (frames 24,976-26,999), horizon (24,975), last frame, extrema over states; 21 against
41 states. Usage: python tools/science12_analysis.py SURVEYS_DIR OUT_DIR [CONV_DIR]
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
import science10_analysis as A10  # noqa: E402
import science11_analysis as A11  # noqa: E402

S11 = ROOT / "renders/refinements/SCIENCE-01/11/cpu/surveys"
EDGES = A10.EDGES
LO, HI = EDGES[:-1], EDGES[1:]
BANDS = {"6_8": HI <= 8, "8_15": (LO >= 8) & (HI <= 15), "15_40": (LO >= 15) & (HI <= 40), "40_100": (LO >= 40) & (HI <= 100), "ge100": LO >= 100}
# case -> reference case for changes (C = 1 cases against /11; reduced columns against their C = 1 partner)
REF = {"none-C1": "11-f0b", "f70-C1": "11-f70", "skm70-C1": "11-skm70", "skin70-C1": "11-skin70-t10", "f70in-C1": "11-f70-in40w20",
       "none-C0.1": "none-C1", "f70-C0.1": "f70-C1", "skin70-C0.1": "skin70-C1", "none-C0.04": "none-C1", "f70-C0.04": "f70-C1",
       "skin70-C0.04": "skin70-C1", "f70-Cin0.1": "f70-C1", "skinmu-C0.1": "skin70-C1"}
REUSED = {"11-f0b": "f0b", "11-f70": "f70", "11-skm70": "skm70", "11-skin70-t10": "skin70-t10", "11-f70-in40w20": "f70-in40w20", "10-g10": None}


def key(s):
    return s["label"] or "R=%.6g" % s["R"]


def bands(s):
    r = s["radial"]
    va, vn, eh = np.array(r["V_all"]), np.array(r["V_nohit"]), np.array(r["E_by_hit_radius"])
    net = va - eh
    out = {}
    for b, m in BANDS.items():
        out["nohit_" + b] = 100 * vn[m].sum() / vn.sum() if vn.sum() > 0 else None
        out["net_" + b] = 100 * net[m].sum() / net.sum() if net.sum() else None
        out["V_" + b] = 100 * va[m].sum() / va.sum()
    return out


def row(s, b=None):
    r = A10.row(s, b)
    r.update(bands(s))
    r["abs_VE/E"] = 100 * s["abs_VE"] / s["sum_E"]
    r["nohit_V/P"] = 100 * s["nohit"]["V"] / s["sum_P"]
    return r


def main(surveys, outdir, conv=None):
    surveys, outdir = Path(surveys), Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    D = IV.load(surveys)
    for k, v in REUSED.items():
        src = ROOT / "renders/refinements/SCIENCE-01/10/cpu/surveys/g10.json" if v is None else S11 / f"{v}.json"
        D[k] = json.loads(src.read_text(encoding="utf-8"))
    import science09_summary as SM
    (outdir / "state_integrals.json").write_text(json.dumps({n: SM.compact(d) for n, d in D.items()}, allow_nan=False), encoding="utf-8")
    np.savetxt(outdir / "frames.txt", F9.frames(), fmt="%.17g")
    res = {"states": {}, "film": {}, "film_changes": {}, "dense": {}, "convergence": {}}
    for n, d in D.items():
        if n.startswith("dense-"):
            continue
        ref = REF.get(n)
        base = {key(s): s for s in D[ref]["states"]} if ref in D else {}
        res["states"][n] = {key(s): row(s, base.get(key(s))) for s in d["states"]}
        if len(d["states"]) >= 21:
            res["film"][n] = A11.film(d)
    for n, ref in REF.items():
        if n in res["film"] and ref in res["film"]:
            a, b = res["film"][n], res["film"][ref]
            res["film_changes"][n] = {"against": ref, **{k: a[k] - b[k] for k in a if isinstance(a.get(k), float) and isinstance(b.get(k), float)}}
    for n in [x for x in D if x.startswith("dense-")]:
        f41, f21 = A11.film(D[n]), res["film"].get(n[len("dense-"):])
        if f21:
            res["dense"][n] = {"41": f41, "21": f21, "difference_21_minus_41": {k: f21[k] - f41[k] for k in f41 if isinstance(f41.get(k), float) and isinstance(f21.get(k), float)}}
    if conv and Path(conv).exists():
        C = IV.load(conv)
        for n, d in C.items():
            res["convergence"][n] = {key(s): {"V/E-1": 100 * (s["sum_V"] / s["sum_E"] - 1), "E/P-1": 100 * (s["sum_E"] / s["sum_P"] - 1),
                                              "(V-E)/P": 100 * (s["sum_V"] - s["sum_E"]) / s["sum_P"]} for s in d["states"]}
    (outdir / "analysis12.json").write_text(json.dumps(res, indent=1, allow_nan=False, default=lambda x: None), encoding="utf-8", newline="\n")
    return res


def show(res):
    for n, f in res["film"].items():
        print("film %-15s V/E-1 fm %+.4f int %+.4f inter %+.4f last %+.4f | E/P-1 fm %+.3f inter %+.3f last %+.3f" % (
            n, f["frame_mean_V/E-1"], f["integral_V/E-1"], f["interior_V/E-1"], f["last_V/E-1"], f["frame_mean_E/P-1"], f["interior_E/P-1"], f["last_E/P-1"]))
    for n, c in res["film_changes"].items():
        print("change %-15s vs %-15s V/E fm %+.5f last %+.5f | E/P fm %+.5f last %+.5f" % (n, c["against"], c["frame_mean_V/E-1"], c["last_V/E-1"],
                                                                                          c["frame_mean_E/P-1"], c["last_E/P-1"]))
    for n, d in res["dense"].items():
        print("dense", n, {k: round(v, 5) for k, v in d["difference_21_minus_41"].items()})


if __name__ == "__main__":
    show(main(*sys.argv[1:4]))
