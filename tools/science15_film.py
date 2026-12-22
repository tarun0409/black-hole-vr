"""SCIENCE-01/15 film and V consequence of the Compton-coupled source tables, on the /14 traced rays (geometry, exposure and motion unchanged).

  eval OUT LAW CASE ...            P and E re-weighted at the 21 states (tools/science14_film.evaluate) -> OUT/film/LAW/CASE.json
  eval41 OUT LAW CASE ...          the 41-state check
  domain OUT CASE ...              the supported-domain mask per law, and the light and solid angle it leaves out per state (prescribed source as reference)
  vsample OUT CASE STATE REP N     paired V draws for the three laws on one path per ray, direct totals (tools/science15_vsample estimator)
  vsum OUT                         V/E - 1 per law with standard errors over repeats, paired differences, prescribed re-integration
  tables OUT                       film estimators over the 27,000 playback radii (tools/science13_analysis.film_of) for prescribed, /14 and /15 sources
Supported domain (tools/science15_film.supported): T_eff(r) >= 1e4 K (fully ionised emitting gas; interpolated in ln r), and at every table radius there an
accepted state for every law with theta_e < 0.01 throughout. Outside it the prescribed source is substituted for P and E alike in the labelled 'masked' composite only.
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_film as FI  # noqa: E402
import science14_film as F14  # noqa: E402

BASE = ROOT / "renders/refinements/SCIENCE-01/15"
S14 = ROOT / "renders/refinements/SCIENCE-01/14"
LAWS = ("uniform", "rho", "ramp")
STRATA = ("bright-E", "grazing", "other-E", "V-only")


def supported(case):
    """Radii of the source table inside the supported domain, common to the three laws."""
    ok, why = None, {}
    for law in LAWS:
        d = json.loads((BASE / "source" / law / f"{case}.json").read_text(encoding="utf-8"))["diagnostics"]
        rows = sorted(d["main"] + d["held"], key=lambda e: e["r"])
        r = np.array([e["r"] for e in rows])
        a = np.array([e["Teff"] >= 1e4 for e in rows])
        b = np.array([bool(e["converged"]) for e in rows])
        t = np.array([e["validity"]["theta_e_max"] < 0.01 for e in rows])
        why[law] = {"cool": r[~a].tolist(), "not_accepted": r[~b].tolist(), "theta": r[~t].tolist()}
        ok = (a & b & t) if ok is None else ok & a & b & t
    return r, ok, why


def domain(out, cases):
    L, Tf, To = FI.light()
    res = {}
    for case in cases:
        r, ok, why = supported(case)
        bad = [x for law in LAWS for k in ("not_accepted", "theta") for x in why[law][k] if x not in why[law]["cool"]]
        if bad:
            raise SystemExit("an annulus with T_eff >= 1e4 K is unsupported: " + repr(bad))
        FI.SRC = BASE / "source/uniform"
        T = FI.Tables(case)
        rf = np.geomspace(6.0002, 199.9, 200001)
        hot = rf[np.interp(np.log(rf), np.log(T.r), T.Teff) >= 1e4]
        res[case] = {"supported_r": [float(hot.min()), float(hot.max())], "why": why, "states": {}}
        for f in sorted((S14 / "cpu/rays" / case).glob("*.npz")):
            R, N, raw = F14.load_raw(f)
            c = lambda n: raw[:, F14.S9.FIELDS.index(n)]
            w = c("w")
            e = {"R": R}
            for tag, v, rh in (("P", "plane", "rhop"), ("E", "es", "rhoe")):
                lit = c(v) > 0
                teff = np.interp(np.log(np.maximum(c(rh), 6.0)), np.log(T.r), T.Teff)
                inn = lit & (teff >= 1e4)
                e[tag] = {"light_outside": float(1 - (w * c(v))[inn].sum() / (w * c(v))[lit].sum()), "solid_angle_lit": float(w[lit].sum() / w.sum()), "solid_angle_outside": float(w[lit & ~inn].sum() / w[lit].sum())}
            res[case]["states"][f.stem] = e
        print(case, "supported %.4f-%.2f r_g" % tuple(res[case]["supported_r"]), {k: {q: x[q]["light_outside"] for q in "PE"} for k, x in res[case]["states"].items() if k in ("300rg", "14rg", "horizon", "last")}, flush=True)
    (Path(out)).mkdir(parents=True, exist_ok=True)
    f = Path(out) / "domain15.json"
    if f.exists():
        res = json.loads(f.read_text(encoding="utf-8")) | res
    f.write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def vsample(out, case, state, rep, n):
    import science15_vsample as V
    R, c, st, En, cv = V.strata_of(case, state, BASE / "source/uniform")
    srcs = V.sources([BASE / "source" / law for law in LAWS], case)
    E = {}
    for law in LAWS:
        _, _, _, e_, cv_ = V.strata_of(case, state, BASE / "source" / law)
        E[law] = (e_, cv_)
    wv = c["w"] * c["volume"]
    rng = np.random.default_rng([1515, rep, sum(map(ord, case + state))])
    res = {"case": case, "state": state, "R": R, "rep": rep, "n": n, "E0_total": float((c["w"] * c["es"]).sum()), "V0_total": float(wv.sum()),
           "E_total": {law: float((c["w"] * E[law][0]).sum()) for law in LAWS}, "strata": {}, "rays": []}
    for h in STRATA:
        idx = np.flatnonzero(st[h])
        p = 0.9 * wv[idx] / wv[idx].sum() + 0.1 / idx.size
        j = rng.choice(idx.size, n, p=p)
        res["strata"][h] = {"rays": int(idx.size), "V0_share": float(wv[idx].sum() / wv.sum()), "known": {law: float((wv * E[law][1])[idx].sum()) for law in LAWS}}
        for k in j:
            i = idx[k]
            o = V.integrate(srcs, case, R, c, i)
            res["rays"].append({"stratum": h, "i": int(i), "p": float(p[k]), "w": float(c["w"][i]), "V0": float(c["volume"][i]), "E0": float(c["es"][i]), "V_prescribed": o["V_old"],
                                **{f"V_{law}": v for law, v in zip(LAWS, o["V_new"])}, **{f"E_{law}": float(E[law][0][i]) for law in LAWS}})
    d = Path(out) / "vsample"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{case}-{state}-{rep}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print("VSAMPLE DONE", case, state, rep, {law: round(v, 3) for law, v in totals(res).items()}, flush=True)


def totals(res):
    """100 (V/E - 1) of one repeat: Hansen-Hurwitz with the control variate c = min(E_law/E0, 1.5); the prescribed source against E0."""
    out = {}
    for law in LAWS + ("prescribed",):
        tot = 0.0
        for h, e in res["strata"].items():
            rr = [r for r in res["rays"] if r["stratum"] == h]
            g = lambda k: np.array([r[k] for r in rr])
            w, V0, E0 = g("w"), g("V0"), g("E0")
            cc = np.ones(len(rr)) if law == "prescribed" else np.clip(np.divide(g(f"E_{law}"), E0, out=np.zeros(len(rr)), where=E0 > 0), 0, 1.5)
            known = e["V0_share"] * res["V0_total"] if law == "prescribed" else e["known"][law]
            tot += known + ((w * g(f"V_{law}") - w * V0 * cc) / g("p")).mean()
        out[law] = 100 * (tot / (res["E0_total"] if law == "prescribed" else res["E_total"][law]) - 1)
    return out


def vsum(out):
    by = {}
    for f in sorted((Path(out) / "vsample").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        by.setdefault((d["case"], d["state"]), []).append((d, totals(d)))
    res = {}
    for (case, state), rr in by.items():
        t = {k: np.array([x[1][k] for x in rr]) for k in rr[0][1]}
        ms = lambda v: [float(v.mean()), float(v.std(ddof=1) / math.sqrt(v.size))]
        e = {k: ms(v) for k, v in t.items()}
        e |= {f"{a}-{b}": ms(t[a] - t[b]) for a, b in (("uniform", "ramp"), ("rho", "ramp"), ("uniform", "rho"))}
        e["cached_V0/E0-1"] = 100 * (rr[0][0]["V0_total"] / rr[0][0]["E0_total"] - 1)
        e["repeats"] = len(rr)
        e["V_only_share_of_V"] = {law: float(np.mean([sum(r["w"] * r[f"V_{law}"] / r["p"] for r in x[0]["rays"] if r["stratum"] == "V-only") / x[0]["n"] / (x[0]["E_total"][law] * (1 + x[1][law] / 100)) for x in rr])) for law in LAWS}
        res[f"{case}-{state}"] = e
        print("%-12s %-7s" % (case, state), {k: ("%+.3f+-%.3f" % tuple(v) if isinstance(v, list) else v) for k, v in e.items()}, flush=True)
    (Path(out) / "vsum.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def tables(out, cases=("skin70-C0.1", "skinmu-C0.1", "none-C1")):
    import science13_analysis as AN
    res = {}
    for case in cases:
        res[case] = {}
        for tag, d in [("prescribed", BASE / "cpu/film/uniform")] + [(f"14-{x}", S14 / "cpu/film" / x) for x in ("rho", "ramp")] + [(x, BASE / "cpu/film" / x) for x in LAWS]:
            st = json.loads((d / f"{case}.json").read_text(encoding="utf-8"))["states"]
            n = ("0", "0") if tag == "prescribed" else ("_new", "_new")
            e = {"E/P-1": AN.film_of(st, "sum_E" + n[0], "sum_P" + n[1])}
            last = [s for s in st if s["label"] == "last"][0]
            e["E/P-1"]["last"] = 100 * (last["sum_E" + n[0]] / last["sum_P" + n[0]] - 1)
            if tag != "prescribed":
                for q in "EP":
                    v = AN.film_of(st, f"sum_{q}_new", f"sum_{q}0")
                    e[f"{q}/{q}0"] = {k: 1 + x / 100 for k, x in v.items()} | {"last": last[f"sum_{q}_new"] / last[f"sum_{q}0"], "extrema": [min(s[f"sum_{q}_new"] / s[f"sum_{q}0"] for s in st), max(s[f"sum_{q}_new"] / s[f"sum_{q}0"] for s in st)]}
                for nm, a, b in (("E/P-1 masked composite", "sum_E_masked", "sum_P_masked"), ("E/P-1 restricted", "sum_E_warm_new", "sum_P_warm_new")):
                    e[nm] = AN.film_of(st, a, b) | {"last": 100 * (last[a] / last[b] - 1)}
                e["states"] = {s["label"]: {"E/P-1": 100 * (s["sum_E_new"] / s["sum_P_new"] - 1), "E/E0": s["sum_E_new"] / s["sum_E0"], "P/P0": s["sum_P_new"] / s["sum_P0"], "cool_share_E": s["E_cool_share_new"], "ctrl": s["E_ctrl_sum_rel"],
                                                "outside_light": max(max(x["light_old"] for x in s["extras"][q].values() if isinstance(x, dict) and "light_old" in x) for q in "PE")} for s in st if s["label"]}
            res[case][tag] = e
            f = lambda v: " ".join("%s %+.3f" % (k[:5], x) for k, x in v.items() if isinstance(x, float))
            print("%-12s %-10s E/P-1 %s %s" % (case, tag, f(e["E/P-1"]), "| E/E0 " + f(e["E/E0"]) if tag != "prescribed" else ""), flush=True)
    (Path(out)).mkdir(parents=True, exist_ok=True)
    (Path(out) / "film15.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def evaluate_saved(out, law, cases, rays):
    """tools/science14_film.evaluate reads OUT/rays: here the /14 traced rays are read in place and nothing is copied."""
    real = Path(out)
    keep = F14.Path
    F14.Path = lambda p: _Redirect(real, Path(rays)) if str(p) == str(out) else keep(p)
    try:
        F14.evaluate(out, BASE / "source" / law, law, cases)
    finally:
        F14.Path = keep


class _Redirect:
    def __init__(self, out, rays):
        self.o, self.r = out, rays

    def __truediv__(self, k):
        return self.r if k == "rays" else self.o / k


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "eval":
        evaluate_saved(a[2], a[3], a[4:], S14 / "cpu/rays")
    elif a[1] == "eval41":
        evaluate_saved(a[2], a[3], a[4:], S14 / "cpu41/rays")
    elif a[1] == "domain":
        domain(a[2], a[3:])
    elif a[1] == "vsample":
        vsample(a[2], a[3], a[4], int(a[5]), int(a[6]))
    elif a[1] == "vsum":
        vsum(a[2])
    elif a[1] == "tables":
        tables(a[2])
