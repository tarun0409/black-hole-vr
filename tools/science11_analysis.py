"""SCIENCE-01/11 film and state tables: forward solutions with added vertical support against the zero-force control.

Per case and state (all survey states; percent unless named), from tools/science10_analysis.row plus:
  changes against the zero-force control f0b (the /10 table traced with aligned blending, paired on identical rays): dE/P, dV/P, d(V - E)/P
  and the absolute per-ray totals; no-hit (missed-surface) shares of V and of the net V - E; radial origin of the no-hit light and of the
  net by emission radius: 8-40, >= 100 and >= 180 r_g.
Film (tools/science09_film.py estimators over the 27,000 frames): frame means, ratios of integrated light, the 2,024 strict-interior
frames, the horizon frame 24,975 apart, the last frame; extrema over every state; 21 against 41 states for the dense cases.
Usage: python tools/science11_analysis.py SURVEYS_DIR MODELS_DIR OUT_DIR [CONV_DIR]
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

S10 = ROOT / "renders/refinements/SCIENCE-01/10/cpu/surveys"
EDGES = A10.EDGES
LO = EDGES[:-1]
BANDS = {"8_40": (LO >= 8) & (EDGES[1:] <= 40), "ge100": LO >= 100, "ge180": LO >= 180, "lt8": EDGES[1:] <= 8}
CASES = ("f0b", "f25", "f50", "f70", "f80", "skin70-t10", "skin70-t3", "skm70", "hg70", "f70-in40w20", "f70-out40w20", "f70-rel")
REUSED = {"10-solved": "solved", "10-g10": "g10"}
KEYS = ("300rg", "14rg", "5rg", "3rg", "2rg", "1.6rg", "1.25rg", "1rg", "horizon", "last")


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
    return out


def row(s, b=None):
    r = A10.row(s, b)
    r.update(bands(s))
    r["abs_VE/E"] = 100 * s["abs_VE"] / s["sum_E"]
    return r


def film(d):
    f = A10.film(d)
    st = d["states"]
    last = [s for s in st if s.get("label") == "last"]
    if last:
        L = last[0]
        f["last_V/E-1"] = 100 * (L["sum_V"] / L["sum_E"] - 1)
        f["last_E/P-1"] = 100 * (L["sum_E"] / L["sum_P"] - 1)
        f["last_V/P-1"] = 100 * (L["sum_V"] / L["sum_P"] - 1)
    vals = {k: [100 * (s["sum_V"] / s["sum_E"] - 1) for s in st] for k in ("V/E",)}
    k = int(np.argmax(vals["V/E"]))
    f["extremum_V/E-1"] = {"value": vals["V/E"][k], "state": key(st[k]), "R": st[k]["R"]}
    ep = [100 * (s["sum_E"] / s["sum_P"] - 1) for s in st]
    k = int(np.argmax(ep))
    f["extremum_E/P-1"] = {"value": ep[k], "state": key(st[k]), "R": st[k]["R"]}
    return f


def structure(models, name):
    """Heights and the support budget of a table's rows in the emitting annuli (8-40 r_g) and outside."""
    p = Path(models) / f"{name}.json"
    if not p.exists():
        return None
    m = json.loads(p.read_text(encoding="utf-8"))
    rows = m.get("rows") or []
    if not rows:
        return {"face_over_H_8_40": None, "note": m.get("note")}
    r = np.array([d["r"] for d in rows])
    sel = (r >= 8) & (r <= 40)
    out_ = (r > 40) & (r <= 200)
    h1 = np.array([d["heights_over_H"]["1"] or np.nan for d in rows])
    rms = np.array([d["rms_over_H"] for d in rows])
    px = np.array([d["balance"]["extra_share_of_weight"] for d in rows])
    fs = np.array([d["f_at_tau1"] if d["f_at_tau1"] is not None else np.nan for d in rows])
    inv = np.array([d["inverted_column_fraction"] for d in rows])
    return {"h_tau1_8_40": [float(np.nanmin(h1[sel])), float(np.nanmax(h1[sel]))], "h_tau1_40_200": [float(np.nanmin(h1[out_])), float(np.nanmax(h1[out_]))],
            "rms_8_40": [float(rms[sel].min()), float(rms[sel].max())], "extra_share_of_weight_8_40": [float(px[sel].min()), float(px[sel].max())],
            "f_at_tau1_8_40": [float(np.nanmin(fs[sel])), float(np.nanmax(fs[sel]))], "inverted_8_40": float(inv[sel].max()),
            "invalid_weight_disk": m.get("invalid_weight_disk"), "max_residual": m.get("max_residual"), "match": m.get("match")}


def main(surveys, models, outdir, conv=None):
    surveys, outdir = Path(surveys), Path(outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    D = IV.load(surveys)
    for k, v in REUSED.items():
        D[k] = json.loads((S10 / (v + ".json")).read_text(encoding="utf-8"))
    import science09_summary as SM
    (outdir / "state_integrals.json").write_text(json.dumps({n: SM.compact(d) for n, d in D.items()}, allow_nan=False), encoding="utf-8")
    np.savetxt(outdir / "frames.txt", F9.frames(), fmt="%.17g")
    base = {key(s): s for s in D["f0b"]["states"]}
    res = {"states": {}, "film": {}, "structure": {}, "dense": {}, "interpolation": {}, "convergence": {}}
    for n in tuple(REUSED) + CASES:
        if n not in D:
            continue
        st = {key(s): s for s in D[n]["states"]}
        res["states"][n] = {k: row(s, base.get(k)) for k, s in st.items()}
        if len(D[n]["states"]) >= 21:
            res["film"][n] = film(D[n])
        res["structure"][n] = structure(models, n)
    # the aligned blending against the /10 blending on the same zero-force table (an interpolation error estimate)
    a, b = res["film"].get("f0b"), res["film"].get("10-solved")
    if a and b:
        res["interpolation"] = {k: a[k] - b[k] for k in a if isinstance(a.get(k), float) and isinstance(b.get(k), float)}
    for n in ("dense-f70", "dense-skm70"):
        if n in D:
            f41, f21 = film(D[n]), res["film"].get(n.split("-", 1)[1])
            res["dense"][n] = {"41": f41, "21": f21, "difference_21_minus_41": {k: f21[k] - f41[k] for k in f41
                                                                                if isinstance(f41.get(k), float) and f21 and isinstance(f21.get(k), float)}}
    if conv and Path(conv).exists():
        C = IV.load(conv)
        for n, d in C.items():
            res["convergence"][n] = {key(s): {"V/E-1": 100 * (s["sum_V"] / s["sum_E"] - 1), "E/P-1": 100 * (s["sum_E"] / s["sum_P"] - 1),
                                              "(V-E)/P": 100 * (s["sum_V"] - s["sum_E"]) / s["sum_P"]} for s in d["states"]}
    (outdir / "analysis11.json").write_text(json.dumps(res, indent=1, allow_nan=False, default=lambda x: None), encoding="utf-8", newline="\n")
    return res


def show(res):
    for n, st in res["states"].items():
        print("==", n, res["structure"].get(n))
        for k in KEYS:
            if k in st:
                r = st[k]
                extra = "" if "dE/P" not in r else " | dE/P %+.4f dV/P %+.4f d(V-E)/P %+.4f" % (r["dE/P"], r["dV/P"], r["d(V-E)/P"])
                print("  %-8s E/P-1 %+8.4f V/P-1 %+8.4f V/E-1 %+8.4f nohit/V %7.4f nohit/net %6.2f nh>=100 %s 8-40 %s%s" % (
                    k, r["E/P-1"], r["V/P-1"], r["V/E-1"], r["nohit_share_V"], r["nohit_share_net"] or 0,
                    "%.1f" % r["nohit_ge100"] if r["nohit_ge100"] is not None else "-", "%.1f" % r["nohit_8_40"] if r["nohit_8_40"] is not None else "-", extra))
    for n, f in res["film"].items():
        print("film %-14s fm V/E-1 %+.4f int %+.4f int. %+.4f last %+.4f | fm E/P-1 %+.4f int. %+.4f last %+.4f" % (
            n, f["frame_mean_V/E-1"], f["integral_V/E-1"], f["interior_V/E-1"], f.get("last_V/E-1", 0), f["frame_mean_E/P-1"], f["interior_E/P-1"],
            f.get("last_E/P-1", 0)))
    print("interpolation (aligned - /10 blending, zero force):", {k: round(v, 5) for k, v in res["interpolation"].items()})
    for n, d in res["dense"].items():
        print("dense", n, {k: round(v, 5) for k, v in d["difference_21_minus_41"].items()})


if __name__ == "__main__":
    show(main(*sys.argv[1:5]))
