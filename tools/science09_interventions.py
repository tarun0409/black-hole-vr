"""SCIENCE-01/09 edge-intervention tables from the /09 survey JSONs (tools/science09_survey.py).

Denominator P0: the baseline plane (the plane is not changed by any intervention; the script checks sum P is identical).
Observables per state: V/P0, E/P0, (V - E)/P0, V/E - 1, Hy/P0, and from the paired per-ray records the total absolute per-ray changes
|dV|/P0, |dE|/P0, |d(V - E)|/P0 against the same-grid baseline.
  factorial    for each inner/outer width pair: Q0, Qi - Q0, Qo - Q0 and Qio - Qi - Qo + Q0 (units: fractions of P0, or of 1 for V/E - 1)
  controls     sharp displacement (removed-column matched) against the taper; the source disabled at baseline opacity over the band
  radial       the change of V inside the band and outside it (transmission only: emission outside the band is unchanged), from the radial bins
  groups       signed and absolute changes on the fixed baseline ray groups; rays that gain or lose an E hit
  film         21-state playback estimates for every variant (tools/science09_film.py) and their changes against the baseline
  tails        the same for the p = 1.5 and p = 3 baselines, and the /08 profile spread (p = 3 and p = 1.5 against the Gaussian) for scale
Usage: python tools/science09_interventions.py SURVEY_DIR OUT.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science09_film as F9  # noqa: E402

STATES = ("300rg", "14rg", "5rg", "3rg", "horizon", "1.6rg", "1.25rg", "1rg", "last")
FACTORIALS = {"narrow": ("base", "ti0.05", "to1", "tio0.05-1"), "mid": ("base", "ti0.25", "to5", "tio0.25-5"), "wide": ("base", "ti1", "to20", "tio1-20"),
              "p15-wide": ("p15", "p15-ti1", "p15-to20", "p15-tio1-20"), "p3-wide": ("p3", "p3-ti1", "p3-to20", "p3-tio1-20")}
CONTROLS = {"ti0.05": ("di0.05", None, (6.0, 6.05)), "ti0.25": ("di0.25", "si0.25", (6.0, 6.25)), "ti1": ("di1", "si1", (6.0, 7.0)),
            "to1": ("do1", None, (199.0, 200.0)), "to5": ("do5", "so5", (195.0, 200.0)), "to20": ("do20", "so20", (180.0, 200.0))}
TAILS = {"p15": {"ti1": "p15-ti1", "to20": "p15-to20", "tio1-20": "p15-tio1-20", "ti0.25": "p15-ti0.25", "to5": "p15-to5"},
         "p3": {"ti1": "p3-ti1", "to20": "p3-to20", "tio1-20": "p3-tio1-20", "ti0.25": "p3-ti0.25", "to5": "p3-to5"}}
OBS = ("V/P0", "E/P0", "(V-E)/P0", "V/E-1", "Hy/P0", "|dV|/P0", "|dE|/P0", "|dD|/P0")


def load(folder):
    out = {}
    for p in sorted(Path(folder).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if "states" in d and d.get("source_sha256"):
            out[p.stem] = d
    return out


def by_label(d):
    return {s["label"]: s for s in d["states"] if s.get("label")}


def obs(s, P0):
    o = {"V/P0": s["sum_V"] / P0, "E/P0": s["sum_E"] / P0, "(V-E)/P0": (s["sum_V"] - s["sum_E"]) / P0, "V/E-1": s["sum_V"] / s["sum_E"] - 1, "Hy/P0": s["sum_Hy"] / P0}
    pr = s.get("paired")
    o["|dV|/P0"] = pr["abs_dV"] / P0 if pr else 0.0
    o["|dE|/P0"] = pr["abs_dE"] / P0 if pr else 0.0
    o["|dD|/P0"] = pr["abs_dD"] / P0 if pr else 0.0
    return o


def radial_split(s, s0, band):
    e = np.array(s["radial"]["edges"])
    dv = np.array(s["radial"]["V_all"]) - np.array(s0["radial"]["V_all"])
    lo = np.searchsorted(e, band[0] - 1e-12)
    hi = np.searchsorted(e, band[1] - 1e-12)
    inside = np.zeros(len(e) - 1, bool)
    inside[lo:hi] = True
    de = np.array(s["radial"]["E_by_hit_radius"]) - np.array(s0["radial"]["E_by_hit_radius"])
    return {"dV_in_band": float(dv[inside].sum()), "dV_outside_band": float(dv[~inside].sum()), "dE_in_band": float(de[inside].sum()),
            "dE_outside_band": float(de[~inside].sum()), "dV_by_bin": dv.tolist(), "dE_by_bin": de.tolist()}


def film(d):
    st = sorted(d["states"], key=lambda s: -s["R"])
    R = np.array([s["R"] for s in st])
    L = {k: np.array([s["sum_" + k] for s in st]) for k in ("P", "E", "V", "Hy")}
    e = F9.estimates_from(R, L)
    fr = F9.frames()
    ext, inside = F9.masks(fr)
    for k in ("V", "E"):
        x = F9.interp(R, L[k] / L["P"], fr)
        e["frame_mean_%s/P" % k] = float(x.mean())
        e["interior_frame_mean_%s/P" % k] = float(x[inside].mean())
    x = F9.interp(R, (L["V"] - L["E"]) / L["P"], fr)
    e["frame_mean_(V-E)/P"] = float(x.mean())
    e["interior_frame_mean_(V-E)/P"] = float(x[inside].mean())
    e["early_exterior_frame_mean_(V-E)/P"] = float(x[fr > 14].mean())
    return e


def main(folder, out, *extra):
    D = load(folder)
    for f in extra:   # e.g. cpu/iwall: the inner sharp controls with the black-wall rule mirrored at rin (iw-*)
        D.update(load(f))
    res = {"P_identical": {}, "states": {}, "factorial": {}, "controls": {}, "tails": {}, "film": {}, "film_changes": {}}
    # P0 per state, checked identical across variants
    P0 = {}
    for name, d in D.items():
        for lab, s in by_label(d).items():
            if lab in P0 and P0[lab] != s["sum_P"]:
                res["P_identical"][name + "|" + lab] = s["sum_P"] / P0[lab] - 1
            P0.setdefault(lab, s["sum_P"])
    for name, d in D.items():
        L = by_label(d)
        res["states"][name] = {lab: obs(L[lab], P0[lab]) for lab in STATES if lab in L}
    for fname, (b0, bi, bo, bio) in FACTORIALS.items():
        if not all(k in D for k in (b0, bi, bo, bio)):
            continue
        rows = {}
        for lab in STATES:
            q = [res["states"][k].get(lab) for k in (b0, bi, bo, bio)]
            if any(v is None for v in q):
                continue
            rows[lab] = {o: {"Q0": q[0][o], "dQi": q[1][o] - q[0][o], "dQo": q[2][o] - q[0][o], "interaction": q[3][o] - q[1][o] - q[2][o] + q[0][o]} for o in OBS}
            for o in ("|dV|/P0", "|dE|/P0", "|dD|/P0"):   # paired totals are already changes: report them as they are
                rows[lab][o] = {"i": q[1][o], "o": q[2][o], "io": q[3][o]}
        res["factorial"][fname] = {"cases": [b0, bi, bo, bio], "rows": rows}
    for t, (dname, sname, band) in CONTROLS.items():
        if t not in D:
            continue
        L0, Lt = by_label(D["base"]), by_label(D[t])
        Ld = by_label(D[dname]) if dname in D else {}
        Ls = by_label(D[sname]) if sname and sname in D else {}
        rows = {}
        for lab in STATES:
            if lab not in Lt:
                continue
            s0, st = L0[lab], Lt[lab]
            P = P0[lab]
            row = {"taper": {k: (st["sum_" + k] - s0["sum_" + k]) / P for k in ("V", "E")}, "radial": radial_split(st, s0, band),
                   "groups": st.get("paired", {}).get("by_group"), "hit_change": st.get("paired", {}).get("hit_change")}
            row["taper"]["D"] = row["taper"]["V"] - row["taper"]["E"]
            row["taper"]["V/E-1"] = st["sum_V"] / st["sum_E"] - s0["sum_V"] / s0["sum_E"]
            row["taper"]["absD"] = st["paired"]["abs_dD"] / P if "paired" in st else None
            row["radial"] = {k: (v / P if isinstance(v, float) else [x / P for x in v]) for k, v in row["radial"].items()}
            if lab in Ld:
                sd = Ld[lab]
                row["displacement"] = {k: (sd["sum_" + k] - s0["sum_" + k]) / P for k in ("V", "E")}
                row["displacement"]["D"] = row["displacement"]["V"] - row["displacement"]["E"]
                row["displacement"]["V/E-1"] = sd["sum_V"] / sd["sum_E"] - s0["sum_V"] / s0["sum_E"]
                row["displacement"]["absD"] = sd["paired"]["abs_dD"] / P if "paired" in sd else None
                row["displacement"]["dark_weight"] = sd["accounting"]["dark"]["weight"]
                row["displacement"]["hit_change"] = sd.get("paired", {}).get("hit_change")
            Lb = by_label(D["iw-" + dname]) if "iw-" + dname in D else {}
            if lab in Lb:
                sb = Lb[lab]
                row["displacement_black_wall"] = {k: (sb["sum_" + k] - s0["sum_" + k]) / P for k in ("V", "E")}
                row["displacement_black_wall"]["D"] = row["displacement_black_wall"]["V"] - row["displacement_black_wall"]["E"]
                row["displacement_black_wall"]["V/E-1"] = sb["sum_V"] / sb["sum_E"] - s0["sum_V"] / s0["sum_E"]
                row["displacement_black_wall"]["absD"] = sb["paired"]["abs_dD"] / P if "paired" in sb else None
                row["displacement_black_wall"]["wall_weight"] = sb["accounting"].get("wall", {}).get("weight") if "accounting" in sb else None
            if lab in Ls:
                ss = Ls[lab]
                row["source_off"] = {k: (ss["sum_" + k] - s0["sum_" + k]) / P for k in ("V", "E")}
                row["source_off"]["D"] = row["source_off"]["V"] - row["source_off"]["E"]
                # emission of the band as received (baseline opacity): minus the source-off change; the taper's remainder is the opacity effect
                row["opacity_effect_V"] = row["taper"]["V"] - row["source_off"]["V"]
                row["opacity_effect_E"] = row["taper"]["E"] - row["source_off"]["E"]
            rows[lab] = row
        res["controls"][t] = {"displacement": dname, "source_off": sname, "band": band, "rows": rows}
    for tail, m in TAILS.items():
        if tail not in D:
            continue
        L0 = by_label(D[tail])
        rows = {}
        for t, name in m.items():
            if name not in D:
                continue
            Lt = by_label(D[name])
            rows[t] = {lab: {"dV": (Lt[lab]["sum_V"] - L0[lab]["sum_V"]) / P0[lab], "dE": (Lt[lab]["sum_E"] - L0[lab]["sum_E"]) / P0[lab],
                             "dD": ((Lt[lab]["sum_V"] - Lt[lab]["sum_E"]) - (L0[lab]["sum_V"] - L0[lab]["sum_E"])) / P0[lab],
                             "dVE": Lt[lab]["sum_V"] / Lt[lab]["sum_E"] - L0[lab]["sum_V"] / L0[lab]["sum_E"],
                             "absD": Lt[lab]["paired"]["abs_dD"] / P0[lab] if "paired" in Lt[lab] else None} for lab in STATES if lab in Lt and lab in L0}
        res["tails"][tail] = rows
    # the /08 profile spread for scale (from the /09 baselines of the three profiles)
    if all(k in D for k in ("base", "p15", "p3")):
        Lb, L15, L3 = by_label(D["base"]), by_label(D["p15"]), by_label(D["p3"])
        res["profile_spread"] = {lab: {"p15_dVE": L15[lab]["sum_V"] / L15[lab]["sum_E"] - Lb[lab]["sum_V"] / Lb[lab]["sum_E"],
                                       "p3_dVE": L3[lab]["sum_V"] / L3[lab]["sum_E"] - Lb[lab]["sum_V"] / Lb[lab]["sum_E"],
                                       "p15_dD": ((L15[lab]["sum_V"] - L15[lab]["sum_E"]) - (Lb[lab]["sum_V"] - Lb[lab]["sum_E"])) / P0[lab],
                                       "p3_dD": ((L3[lab]["sum_V"] - L3[lab]["sum_E"]) - (Lb[lab]["sum_V"] - Lb[lab]["sum_E"])) / P0[lab]} for lab in STATES if lab in Lb}
    for name, d in D.items():
        if len(d["states"]) >= 21:
            res["film"][name] = film(d)
    for name, f in res["film"].items():
        ref = "p15" if name.startswith("p15") else ("p3" if name.startswith("p3") else "base")
        if ref in res["film"] and name != ref:
            g = res["film"][ref]
            res["film_changes"][name] = {k: f[k] - g[k] for k in ("frame_mean_V/P", "frame_mean_E/P", "frame_mean_(V-E)/P", "interior_frame_mean_(V-E)/P",
                                                                  "early_exterior_frame_mean_(V-E)/P", "interior_frame_mean_V/P", "interior_frame_mean_E/P")}
            res["film_changes"][name]["frame_mean_V/E"] = f["frame_mean"]["V/E"] - g["frame_mean"]["V/E"]
            res["film_changes"][name]["integral_V/E"] = f["integral_ratio"]["V/E"] - g["integral_ratio"]["V/E"]
            res["film_changes"][name]["interior_frame_mean_V/E"] = f["interior_frame_mean"]["V/E"] - g["interior_frame_mean"]["V/E"]
    Path(out).write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


def show(res):
    for f, r in res["factorial"].items():
        print("==", f, r["cases"])
        for lab, row in r["rows"].items():
            print("  %-8s" % lab, " ".join("%s Q0 %+.5f%% i %+.5f o %+.5f x %+.5f |" % (o, 100 * row[o]["Q0"], 100 * row[o]["dQi"], 100 * row[o]["dQo"], 100 * row[o]["interaction"])
                                           for o in ("(V-E)/P0", "V/E-1")), "|dD| i %.5f o %.5f" % (100 * row["|dD|/P0"]["i"], 100 * row["|dD|/P0"]["o"]))
    for t, c in res["controls"].items():
        print("==", t, c["displacement"], c["source_off"])
        for lab, row in c["rows"].items():
            s = "  %-8s taper dV %+.5f dE %+.5f dD %+.5f (in band %+.5f, outside %+.5f)" % (lab, 100 * row["taper"]["V"], 100 * row["taper"]["E"], 100 * row["taper"]["D"],
                                                                                           100 * row["radial"]["dV_in_band"], 100 * row["radial"]["dV_outside_band"])
            if "displacement" in row:
                s += " | sharp dV %+.5f dE %+.5f dD %+.5f" % (100 * row["displacement"]["V"], 100 * row["displacement"]["E"], 100 * row["displacement"]["D"])
            if "displacement_black_wall" in row:
                s += " | sharp+black dV %+.5f dE %+.5f dD %+.5f" % tuple(100 * row["displacement_black_wall"][k] for k in ("V", "E", "D"))
            if "source_off" in row:
                s += " | src-off dV %+.5f dE %+.5f" % (100 * row["source_off"]["V"], 100 * row["source_off"]["E"])
            print(s)
    for n, c in res["film_changes"].items():
        print("film %-12s d fm(V-E)/P %+.5f%% d fm V/E %+.5f%% d int V/E %+.5f%% d interior fm V/E %+.4f%%" % (
            n, 100 * c["frame_mean_(V-E)/P"], 100 * c["frame_mean_V/E"], 100 * c["integral_V/E"], 100 * c["interior_frame_mean_V/E"]))


if __name__ == "__main__":
    show(main(*sys.argv[1:]))
