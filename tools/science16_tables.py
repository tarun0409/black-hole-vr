"""SCIENCE-01/16 coverage and film tables from the saved state checks and the radius-binned film light (tools/science16_film eval).

  coverage OUT            numerical acceptance and credible physical coverage by radius, structure, law and model; sensitivity to the thresholds; light affected -> coverage16.json
  film OUT                E/E0, P/P0, E/P - 1 and the incremental effects A->B->C->D(->N) on matched domains -> film16.json
  scan OUT                invalid cells and spikes in the source tables, in and outside the wavelengths the film uses -> scan16.json
  text OUT                the main rows as text

Numerical acceptance (the /15 targets): converged, surface and independent emergent flux within 0.001 F0, depth flux 0.003 F0, integrated absolute gas imbalance 0.001 F0.
Credible coverage is a statement about the omitted physics, judged on the light: each local property is weighted by the contribution of the layers to the escaping intensity at
550 nm, 2 um and the wavelengths seen at 550 nm for g = 4.4 and 7. A radius is credible for model C (H I bound-free) or D (with He) when, in the worst of these views,
  H- would supply at most H_MAX of the absorption, and at most LIGHT_MAX of the light leaves gas cooler than T_MIN (metals, molecules and lines are not modelled there).
The domain is the contiguous run of accepted and credible radii around 14 r_g; its ends are solved radii, so nothing is extrapolated across a failed one.
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science09_film as F9  # noqa: E402

BASE = ROOT / "renders/refinements/SCIENCE-01/16"
CASES = ("skin70-C0.1", "skinmu-C0.1", "none-C1")
SEEN = ("550", "2000", "obs550 g4.4", "obs550 g7")
H_MAX, T_MIN, LIGHT_MAX = 0.10, 7000, 0.10
NAMED = ("300rg", "14rg", "5rg", "horizon", "1.25rg", "1rg", "last")
TARGET = {"surface_flux/F0-1": 1e-3, "emergent_formal/F0-1": 1e-3, "depth_flux_error/F0": 3e-3, "int_abs_residual/F0": 1e-3}


def checks(case, law, model):
    out = [json.loads(f.read_text(encoding="utf-8")) for f in (BASE / "checks").glob(f"{case}-{law}-{model}-*.json")]
    return sorted(out, key=lambda d: d["r"])


def settled(d):
    """Balanced to 1e-6 F0 with steps below 1e-5 although /15's rule rejects the last joint step (negative photon numbers in empty cells); see science16_solve.settled."""
    s = [t["dlnT"] for t in d["tried"] if t["start"] == d["start"] and t["dlnT"] is not None]
    return bool(s) and s[-1] < 1e-5 and d["int_abs_residual/F0"] < 1e-6 and d["field_recheck"] < 1e-5


def failures(d):
    why = [] if d["converged"] or settled(d) else ["not converged"]
    return why + [f"{k} {d[k]:+.2e}" for k, v in TARGET.items() if d.get(k) is None or not abs(d[k]) <= v]


def view(d, key):
    return max(d["formation"][v][key] for v in SEEN)


def cool(d, t):
    return max(d["formation"][v]["light_from_T_below"][str(t)] for v in SEEN)


def credible(d, h=H_MAX, t=T_MIN, light=LIGHT_MAX):
    return view(d, "Hminus/(ka+Hminus)") <= h and cool(d, t) <= light


def departed(d, f=1.5):
    """True where the estimated LTE departure of H n = 2 or n = 3 at the median contribution depth of any of the four views exceeds a factor f either way."""
    return max(max(x, 1 / x) for v in SEEN for x in d["formation"][v]["b2_b3"]) > f


def doubtful(case, dom, f=1.5):
    """Radii of the credible domain where LTE is in doubt, as [first, last, number, number of domain radii in between that pass]."""
    dd = [d for d in checks(case, "uniform", "C") if dom[0] <= d["r"] <= dom[1]]
    bad = [d["r"] for d in dd if departed(d, f)]
    return [bad[0], bad[-1], len(bad), sum(bad[0] <= d["r"] <= bad[-1] for d in dd) - len(bad)] if bad else None


def run(r, ok):
    """Ends of the contiguous True run that contains the radius nearest 14 r_g."""
    r, ok = np.asarray(r), np.asarray(ok)
    c = int(np.argmin(abs(r - 14.0)))
    if not ok[c]:
        return None
    i = j = c
    while i and ok[i - 1]:
        i -= 1
    while j < r.size - 1 and ok[j + 1]:
        j += 1
    return [float(r[i]), float(r[j])]


def domains():
    """{case: {"old": Teff >= 1e4, "credible": ..., variants}} for uniform heating. A and C must be numerically accepted on every domain; "credible B" also asks it of B."""
    out = {}
    for case in CASES:
        D = {m: {round(d["r"], 6): d for d in checks(case, "uniform", m)} for m in "ABCD"}
        rs = sorted(set.intersection(*(set(v) for v in D.values())))
        num, nab = ([all(not failures(D[m][r]) for m in ms) for r in rs] for ms in ("AC", "ABC"))
        f = lambda **k: run(rs, [n and credible(D["C"][r], **k) for n, r in zip(num, rs)])
        out[case] = {"radii": rs, "numerical_AC": run(rs, num), "numerical_ABC": run(rs, nab), "old": run(rs, [D["C"][r]["Teff"] >= 1e4 for r in rs]), "credible": f(), "credible B": run(rs, [n and credible(D["C"][r]) for n, r in zip(nab, rs)]),
                     "H- <= 0.02": f(h=0.02), "H- <= 0.3": f(h=0.3), "T_min 6000": f(t=6000), "T_min 8000": f(t=8000), "T_min 10000": f(t=10000), "light 0.02": f(light=0.02), "light 0.3": f(light=0.3)}
    return out


# ---------------------------------------------------------------- film light
def light(case, folder="cpu"):
    z = np.load(BASE / folder / "film" / f"{case}.npz")
    return {k: z[k] for k in z.files}


def select(z, dom):
    c = np.sqrt(z["edges"][1:] * z["edges"][:-1])
    return np.ones(c.size, bool) if dom is None else (c >= dom[0]) & (c <= dom[1])


def series(R, x):
    """A ratio given at the traced states: values there, over the 27,000 playback radii, and the extrema of both."""
    fr = F9.frames()
    ext, ins = F9.masks(fr)
    y = F9.interp(R, x, fr)
    i, j, a, b = int(np.argmin(x)), int(np.argmax(x)), int(np.argmin(y)), int(np.argmax(y))
    return {"frame_mean": float(y.mean()), "horizon_frame": float(y[F9.HORIZON_FRAME]), "interior_mean": float(y[ins].mean()), "sampled_extrema": [[float(x[i]), float(R[i])], [float(x[j]), float(R[j])]],
            "playback_extrema": [[float(y[a]), int(a)], [float(y[b]), int(b)]]}


def integral(R, num, den):
    fr = F9.frames()
    _, ins = F9.masks(fr)
    a, b = F9.interp(R, num, fr), F9.interp(R, den, fr)
    return {"integrated": float(a.sum() / b.sum()), "interior_integrated": float(a[ins].sum() / b[ins].sum())}


def ratio(z, num, den):
    R = z["R"]
    x = num / den
    return {"states": {str(s): float(v) for s, v in zip(z["state"], x) if s in NAMED}} | series(R, x) | integral(R, num, den)


def coverage(out):
    dom = domains()
    res = {"thresholds": {"H-": H_MAX, "T_min": T_MIN, "light": LIGHT_MAX}, "views": SEEN, "domains": dom, "numerical": {}, "light_outside": {}, "physical": {}}
    for f in sorted({"-".join(p.stem.split("-")[:-1]) for p in (BASE / "checks").glob("*.json")}):
        case, law, model = f.rsplit("-", 2)
        dd = checks(case, law, model)
        bad = {f"{d['r']:.6g}": failures(d) for d in dd if failures(d)}
        res["numerical"][f] = {"radii": len(dd), "accepted_by_the_/15_rule": sum(d["converged"] for d in dd), "settled_only": [d["r"] for d in dd if not d["converged"] and settled(d)], "failed": bad}
        res["physical"][f] = [{"r": d["r"], "Teff": d["Teff"], "ok": not failures(d), "H-": view(d, "Hminus/(ka+Hminus)"), "He/ka": view(d, "He_bf/ka"), "Hbf/ka": view(d, "H_bf/ka"), "Rayleigh": view(d, "Rayleigh/chi"), "H2": view(d, "H2/HI"),
                               "cool7000": cool(d, 7000), "cool10000": cool(d, 10000), "HII_550": d["formation"]["550"]["HII_mean"], "T_550": d["formation"]["550"]["T_mean"], "T_g7": d["formation"]["obs550 g7"]["T_mean"],
                               "tes1": d["ionisation"]["tau_old_where_tau_es_new_1"], "band": {g: d["band_ratio"][g]["0.5"] for g in d["band_ratio"]}} for d in dd]
    for case in CASES:
        if not (BASE / "cpu/film" / f"{case}.npz").exists():
            continue
        z = light(case)
        tags = [str(t) for t in z["tags"]]
        e = {}
        for name, d in dom[case].items():
            if name == "radii":
                continue
            if d is None:
                e[name] = None
                continue
            s = select(z, d)
            for t in ("prescribed", "uniform-A", "uniform-C", "uniform-D"):
                if t not in tags:
                    continue
                k = tags.index(t)
                for q, nm in ((1, "E"), (0, "P")):
                    L = z["light"][:, q, k]
                    x = ratio(z, L[:, ~s].sum(1), L.sum(1))
                    e.setdefault(name, {"r": d})[f"{t} {nm}"] = x
        res["light_outside"][case] = e
        for f in (1.5, 2.0):
            q = doubtful(case, dom[case]["credible"], f)
            x = {"radii": q}
            if q:
                s, c = select(z, q[:2]), select(z, dom[case]["credible"])
                for t in ("prescribed", "uniform-C"):
                    L = z["light"][:, 1, tags.index(t)]
                    x[f"{t} E share of all light"] = ratio(z, L[:, s].sum(1), L.sum(1))
                    x[f"{t} E share of the credible light"] = ratio(z, L[:, s & c].sum(1), L[:, c].sum(1))
            res.setdefault("lte_doubtful", {}).setdefault(case, {})[f"factor {f}"] = x
    write(out, "coverage16.json", res)
    for f, v in res["numerical"].items():
        print(f, v["radii"], "strict", v["accepted_by_the_/15_rule"], "settled", len(v["settled_only"]), "FAILED " + "; ".join(f"{r}: {', '.join(w)}" for r, w in v["failed"].items()) if v["failed"] else "all accepted")
    for case, d in dom.items():
        print(case, {k: [round(x, 3) for x in v] if v else v for k, v in d.items() if k != "radii"})
    for case, e in res.get("lte_doubtful", {}).items():
        for f, x in e.items():
            print(case, "LTE in doubt,", f, x["radii"], *("" if not x["radii"] else " ".join("%s %.1f%%" % (s, 100 * v) for s, v in x["uniform-C E share of the credible light"]["states"].items()),))
    for case, e in res["light_outside"].items():
        for name in ("old", "credible"):
            if e.get(name):
                for t in ("prescribed E", "uniform-C E"):
                    x = e[name][t]
                    print(case, name, t, "outside: " + " ".join("%s %.2f%%" % (s, 100 * x["states"][s]) for s in x["states"]), "integrated %.2f%% interior %.2f%%" % (100 * x["integrated"], 100 * x["interior_integrated"]))


def film(out, folder="cpu"):
    dom = domains()
    res = {}
    for case in CASES:
        f = BASE / folder / "film" / f"{case}.npz"
        if not f.exists():
            continue
        z = light(case, folder)
        tags = [str(t) for t in z["tags"]]
        L = z["light"]
        res[case] = {"R": z["R"].tolist(), "state": [str(s) for s in z["state"]]}
        for name, d in (("all radii", None), ("old", dom[case]["old"]), ("credible", dom[case]["credible"]), ("credible B", dom[case]["credible B"])):
            if name != "all radii" and d is None:
                continue
            s = select(z, d)
            S = L[:, :, :, s].sum(-1)                                          # state, surface (P, E), tag
            e = {"domain": d}
            for t in tags:
                k = tags.index(t)
                e[t] = {"E/P": ratio(z, S[:, 1, k], S[:, 0, k])}
                if k:
                    e[t] |= {"E/E0": ratio(z, S[:, 1, k], S[:, 1, 0]), "P/P0": ratio(z, S[:, 0, k], S[:, 0, 0])}
                    if d is not None:                                         # prescribed light outside the domain: a labelled composite
                        o = L[:, :, 0, ~s].sum(-1)
                        e[t]["composite E/P"] = ratio(z, S[:, 1, k] + o[:, 1], S[:, 0, k] + o[:, 0])
                        e[t]["composite E/E0"] = ratio(z, S[:, 1, k] + o[:, 1], S[:, 1, 0] + o[:, 1])
            for a, b in (("uniform-B", "uniform-A"), ("uniform-C", "uniform-B"), ("uniform-C", "uniform-A"), ("uniform-D", "uniform-C"), ("uniform-N", "uniform-D"), ("ramp-A", "uniform-A"), ("ramp-B", "uniform-B"), ("ramp-C", "uniform-C"),
                         ("rho-A", "uniform-A"), ("rho-C", "uniform-C"), ("uniform-A", "15-uniform")):
                if a in tags and b in tags:
                    i, j = tags.index(a), tags.index(b)
                    e[f"{a} / {b}"] = {"E": ratio(z, S[:, 1, i], S[:, 1, j]), "P": ratio(z, S[:, 0, i], S[:, 0, j])}
            res[case][name] = e
    write(out, "film16.json" if folder == "cpu" else "film16-41.json", res)
    text(out, "film16.json" if folder == "cpu" else "film16-41.json")


GAPS = {"skin70-C0.1": (6.35, 7.2, 11.7, 40.0, 44.6, 48.0), "skinmu-C0.1": (7.2, 11.7, 21.5, 48.0), "none-C1": (6.35, 7.2, 22.0, 25.0)}


def held(out, case, model, r):
    """The film's table ratio at a radius it does not contain against a direct solve there (observer bands, same u and g grid)."""
    import science13_film as FI
    import science16_solve as S
    r = float(r)
    c = S.state(case, r, model)
    FI.SRC = BASE / "source" / f"uniform-{model}"
    t = FI.Tables(case)
    u, g = np.array([0.1, 0.3, 0.5, 0.75, 1.0]), np.array([1.0, 2.0, 4.4, 6.0, 7.0])
    d = np.array([S.band_ratio(c, float(x), u) for x in g])
    q = np.array([t.lookup(t.ratio, np.full(u.size, r), u, np.full(u.size, x)) for x in g])
    e = q / d - 1
    i = int(np.searchsorted(t.r, r))
    res = {"case": case, "model": model, "r": r, "between": [float(t.r[i - 1]), float(t.r[i])], "accepted": bool(c.converged) or S.settled(c.hist[-1]), "u": u.tolist(), "g": g.tolist(), "direct": d.tolist(), "table/direct-1": e.tolist(), "worst": float(np.abs(e).max())}
    write(out, f"held-{case}-{model}-{r:.6g}.json", res)
    print("%-12s %s r %-7.5g in %.4g-%.4g ok %s u=0.5: g1 %+.2f%% g4.4 %+.2f%% g7 %+.2f%% worst %.2f%%" % (case, model, r, *res["between"], res["accepted"], 100 * e[0, 2], 100 * e[2, 2], 100 * e[4, 2], 100 * res["worst"]), flush=True)


def fine(out):
    """Film change when the withheld and gap radii are added to the model C tables (science16_source fine, science16_film eval OUT CASE uniform-C,uniform-Cfine) -> OUT/fine16.json."""
    dom, res = domains(), {}
    for case in CASES:
        z = np.load(Path(out) / "film" / f"{case}.npz")
        tags, st = [str(t) for t in z["tags"]], [str(x) for x in z["state"]]
        i, j, k = tags.index("uniform-C"), tags.index("uniform-Cfine"), [st.index(n) for n in NAMED]
        for nm, d in (("credible", dom[case]["credible"]), ("all radii", None)):
            L = z["light"][:, :, :, select(z, d)].sum(-1)
            e, p = L[:, 1, j] / L[:, 1, i] - 1, 100 * (L[:, 1, j] / L[:, 0, j] - L[:, 1, i] / L[:, 0, i])
            res[f"{case} {nm}"] = {"E fine/table-1": dict(zip(NAMED, e[k].tolist())), "E/P points": dict(zip(NAMED, p[k].tolist())), "worst E": float(np.abs(e).max()), "worst E/P points": float(np.abs(p).max())}
            print(case, nm, "E worst %.3f%%, E/P worst %.3f points" % (100 * np.abs(e).max(), np.abs(p).max()))
    write(out, "fine16.json", res)


def spikes(lam, I, lo=130.0, hi=7300.0):
    """Largest |ln| distance of each cell of I (wavelength, angle) from the extrapolation of its two nearest neighbours on one side, the better side, never across an edge pair."""
    pair, x, y, out = np.diff(lam) / lam[:-1] < 1e-5, np.log(lam), np.log(np.maximum(I, 1e-300)), np.zeros(lam.size)
    for j in np.flatnonzero((lam > lo) & (lam < hi)):
        q = [(a, b) for a, b, u, v in ((j - 1, j - 2, j - 1, j - 2), (j + 1, j + 2, j, j + 1)) if not pair[u] and not pair[v]]
        if q:
            out[j] = np.min([np.abs(y[j] - y[a] - (y[a] - y[b]) * (x[j] - x[a]) / (x[a] - x[b])) for a, b in q], axis=0).max()
    return out


def scan(out, lo=130.0, hi=7300.0):
    """Invalid (non-finite or negative) and spiky cells of every film table -> OUT/scan16.json. The traced rays have g 0.379 to 8.63, so visible light uses 137 to 7,162 nm."""
    dom, res = domains(), []
    for f in sorted((BASE / "source").glob("*/*-bands.npz")):
        case, tag = f.stem[:-6], f.parent.name
        if tag in ("pieces", "composite-C", "uniform-Cfine") or case not in CASES:
            continue
        z, C, (a, b) = np.load(f.with_name(case + ".npz")), checks(case, *tag.split("-")), dom[case]["credible"]
        lam = z["lam_em"]
        used = (lam > lo) & (lam < hi)
        for r, I in zip(z["main_r"], z["main_I"]):
            bad = ~np.isfinite(I) | (I < 0)
            d = min(C, key=lambda d: abs(d["r"] - r))
            res.append({"case": case, "source": tag, "r": float(r), "accepted": not failures(d), "credible": bool(a - 1e-6 <= r <= b + 1e-6), "invalid": int(bad.sum()), "invalid_used": int(bad[used].sum()),
                        "invalid_nm": [float(lam[bad.any(1)].min()), float(lam[bad.any(1)].max())] if bad.any() else None, "spike": float(spikes(lam, I, lo, hi).max()) if not bad[used].any() else None})
    ok = [e for e in res if e["accepted"] and e["credible"]]
    s = {"rows": len(res), "rows_with_invalid_cells": sum(e["invalid"] > 0 for e in res), "invalid_cells_in_the_film_range": sum(e["invalid_used"] for e in res), "accepted_credible_rows": len(ok),
         "largest_spike_in_them": max(e["spike"] for e in ok), "table": res}
    write(out, "scan16.json", s)
    print({k: v for k, v in s.items() if k != "table"})
    return s


def write(out, name, d):
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / name).write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")


def text(out, name="film16.json"):
    res = json.loads((Path(out) / name).read_text(encoding="utf-8"))
    row = lambda x, f: " ".join("%s %s" % (s[:7], f % v) for s, v in x["states"].items()) + " | mean " + f % x["frame_mean"] + " int " + f % x["integrated"] + " inner " + f % x["interior_mean"] + " hor " + f % x["horizon_frame"]
    for case, c in res.items():
        for dn in ("all radii", "old", "credible", "credible B"):
            if dn not in c:
                continue
            print("==", case, dn, c[dn]["domain"])
            for k, v in c[dn].items():
                if k == "domain":
                    continue
                if " / " in k:
                    print("  %-24s E  %s" % (k, row(v["E"], "%.4f")))
                else:
                    print("  %-24s E/P %s" % (k, row(v["E/P"], "%.4f")))
                    if "E/E0" in v:
                        print("  %-24s E/E0 %s" % ("", row(v["E/E0"], "%.4f")))


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "coverage":
        coverage(a[2])
    elif a[1] == "fine":
        fine(a[2])
    elif a[1] == "held":
        held(*a[2:])
    elif a[1] == "scan":
        scan(a[2])
    elif a[1] == "film":
        film(a[2], *a[3:])
    else:
        text(a[2])
