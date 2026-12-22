"""SCIENCE-01/16 film and V consequence of the matched controls, on the /14 traced rays (camera, geometry, exposure and motion unchanged).

  eval OUT CASE TAG[,TAG] [41]         P and E re-weighted at the traced states for every table set (TAG = LAW-MODEL, or 15-LAW for the /15 tables), with the light by radius
  vsample OUT CASE STATE REP N TAGS    paired V draws, all table sets on one path per ray (tools/science16_vray); the estimator of tools/science15_film
  vsum OUT                             direct totals V/E - 1 with standard errors, paired differences, the new electron-depth crossing
  dark OUT CASE STATE N                rays without prescribed volume light: gas on the path and light under the new sources
  vcheck OUT CASE STATE N              the same rays with half the path step, half the wavelength step and the prescribed source read through the tables
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science09_film as F9  # noqa: E402
import science13_film as FI  # noqa: E402
import science14_film as F14  # noqa: E402

BASE, S14, S15 = (ROOT / "renders/refinements/SCIENCE-01" / n for n in ("16", "14", "15"))
SRC = BASE / "source"
EDGES = np.unique(np.concatenate([[6.0], 6 + np.geomspace(2e-4, 1, 140), np.geomspace(7.0, 200.0, 420)]))
STRATA = ("bright-E", "grazing", "other-E", "V-only")
fld = F14.S9.FIELDS.index


def folder(tag):
    return S15 / "source" / tag[3:] if tag.startswith("15-") else SRC / tag


def tables(case, tags):
    out = {}
    for t in tags:
        FI.SRC = folder(t)
        out[t] = FI.Tables(case)
    return out


def hits(raw, L):
    """Per ray and surface: weight, prescribed light, radius, Doppler factor, emission angle (tools/science13_film.evaluate)."""
    _, Tf, To = L
    w = raw[:, fld("w")]
    out = {}
    for q, a, b, rr, val in (("P", "pA", "pB", "rhop", "plane"), ("E", "eA", "eB", "rhoe", "es")):
        A = raw[:, fld(a)]
        i = np.flatnonzero(A > 0)
        r = raw[i, fld(rr)]
        out[q] = {"i": i, "w": w[i], "old": raw[i, fld(val)], "r": r, "g": To(A[i]) / Tf(r), "u": raw[i, fld(b)] / A[i]}
    return w, out


def evaluate(out, case, tags, rays):
    L, T = FI.light(), tables(case, tags)
    names = ["prescribed"] + tags
    st, H, ev = [], [], []
    for f in sorted((rays / case).glob("*.npz")):
        R, N, raw = F14.load_raw(f)
        w, h = hits(raw, L)
        B = np.zeros((2, len(names), EDGES.size - 1))
        for q, k in (("P", 0), ("E", 1)):
            x = h[q]
            b = np.clip(np.searchsorted(EDGES, x["r"], side="right") - 1, 0, EDGES.size - 2)
            B[k, 0] = np.bincount(b, weights=x["w"] * x["old"], minlength=EDGES.size - 1)
            for j, t in enumerate(tags):
                B[k, j + 1] = np.bincount(b, weights=x["w"] * x["old"] * T[t].lookup(T[t].ratio, x["r"], x["u"], x["g"]), minlength=EDGES.size - 1)
            t = T[tags[0]]
            lg = np.log(np.maximum(x["g"], 1e-30))
            lt = (x["w"] * x["old"]).sum()
            ev.append({"R": R, "surface": q, "g": [float(x["g"].min()), float(x["g"].max())] if x["g"].size else None, "g_outside_light": float((x["w"] * x["old"])[(lg < t.lng[0]) | (lg > t.lng[-1])].sum() / max(lt, 1e-300)),
                       "r_outside_light": float((x["w"] * x["old"])[(x["r"] < t.r[0]) | (x["r"] > t.r[-1])].sum() / max(lt, 1e-300)),
                       "g_quantiles_of_light_10_50_90": quantiles(x["g"], x["w"] * x["old"]), "r_quantiles_of_light_10_50_90": quantiles(x["r"], x["w"] * x["old"])})
        st.append((R, f.stem, float((w * raw[:, fld("volume")]).sum())))
        H.append(B)
    o = np.argsort([-s[0] for s in st])
    d = Path(out) / "film"
    d.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(d / f"{case}.npz", R=np.array([st[i][0] for i in o]), state=np.array([st[i][1] for i in o]), V0=np.array([st[i][2] for i in o]), tags=np.array(names), edges=EDGES, light=np.array([H[i] for i in o]))
    (d / f"{case}-range.json").write_text(json.dumps(ev, indent=1), encoding="utf-8", newline="\n")
    s = np.array([H[i] for i in o]).sum(-1)
    for i, k in enumerate(o):
        if st[k][1] in ("300rg", "14rg", "horizon", "last"):
            print("%-12s %-8s" % (case, st[k][1]), " ".join("%s E/E0 %.4f E/P-1 %+.3f%% |" % (n, s[i, 1, j] / s[i, 1, 0], 100 * (s[i, 1, j] / s[i, 0, j] - 1)) for j, n in enumerate(names)), flush=True)


def quantiles(v, w):
    if not v.size:
        return None
    k = np.argsort(v)
    c = np.cumsum(w[k])
    return [float(v[k][min(np.searchsorted(c, q * c[-1]), v.size - 1)]) for q in (0.1, 0.5, 0.9)]


# ---------------------------------------------------------------- V
def setup(case, state, tag):
    import science15_vsample as V
    return V.strata_of(case, state, folder(tag))


def e_new(case, state, tags):
    """E per ray for every table set, on the state's own rays."""
    L, T = FI.light(), tables(case, tags)
    _, _, raw = F14.load_raw(S14 / "cpu/rays" / case / f"{state}.npz")
    _, h = hits(raw, L)
    x = h["E"]
    out = {}
    for t in tags:
        e = np.zeros(raw.shape[0])
        e[x["i"]] = x["old"] * T[t].lookup(T[t].ratio, x["r"], x["u"], x["g"])
        out[t] = e
    return out


def vsample(out, case, state, rep, n, tags):
    import science16_vray as V
    R, c, st, _, _ = setup(case, state, tags[0])
    E = e_new(case, state, tags)
    srcs = [V.Source(folder(t) / f"{case}.npz") for t in tags]
    wv = c["w"] * c["volume"]
    cv = {t: np.clip(np.divide(E[t], c["es"], out=np.zeros_like(wv), where=c["es"] > 0), 0, 1.5) for t in tags}
    rng = np.random.default_rng([1616, rep, sum(map(ord, case + state))])
    res = {"case": case, "state": state, "R": R, "rep": rep, "n": n, "tags": tags, "E0_total": float((c["w"] * c["es"]).sum()), "V0_total": float(wv.sum()), "E_total": {t: float((c["w"] * E[t]).sum()) for t in tags},
           "strata": {}, "rays": []}
    tab = str(FI.TABLE[case])
    for h in STRATA:
        idx = np.flatnonzero(st[h])
        p = 0.9 * wv[idx] / wv[idx].sum() + 0.1 / idx.size
        res["strata"][h] = {"rays": int(idx.size), "V0_share": float(wv[idx].sum() / wv.sum()), "known": {t: float((wv * cv[t])[idx].sum()) for t in tags}}
        for k in rng.choice(idx.size, n, p=p):
            i = idx[k]
            o = V.ray(srcs, tab + ".dat", tab + ".vprof", R, float(c["alpha"][i]), float(c["psi"][i]))
            res["rays"].append({"stratum": h, "i": int(i), "p": float(p[k]), "w": float(c["w"][i]), "V0": float(c["volume"][i]), "E0": float(c["es"][i]), "V_prescribed": o["V_old"], "V": dict(zip(tags, o["V_new"])),
                                "E": {t: float(E[t][i]) for t in tags}, "tau_old": o["tau_old"], "tau_es_new": dict(zip(tags, o["tau_es_new"])), "tau_es_new_1": dict(zip(tags, o["tau_es_new_1"])), "steps": o["steps"]})
    d = Path(out) / "vsample"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{case}-{state}-{rep}.json").write_text(json.dumps(res), encoding="utf-8", newline="\n")
    print("VSAMPLE", case, state, rep, {t: round(v, 3) for t, v in totals(res)[0].items()}, flush=True)


def totals(res):
    """100 (V/E - 1) and V/V0 of one repeat (Hansen-Hurwitz with the control variate min(E_new/E0, 1.5)); the prescribed source against E0."""
    out, frac = {}, {}
    for t in res["tags"] + ["prescribed"]:
        tot = 0.0
        for h, e in res["strata"].items():
            rr = [r for r in res["rays"] if r["stratum"] == h]
            g = lambda f: np.array([f(r) for r in rr])
            w, V0, E0, p = (g(lambda r, k=k: r[k]) for k in ("w", "V0", "E0", "p"))
            cc = np.ones(len(rr)) if t == "prescribed" else np.clip(np.divide(g(lambda r: r["E"][t]), E0, out=np.zeros(len(rr)), where=E0 > 0), 0, 1.5)
            V = g(lambda r: r["V_prescribed"] if t == "prescribed" else r["V"][t])
            tot += (e["V0_share"] * res["V0_total"] if t == "prescribed" else e["known"][t]) + ((w * V - w * V0 * cc) / p).mean()
        out[t] = 100 * (tot / (res["E0_total"] if t == "prescribed" else res["E_total"][t]) - 1)
        frac[t] = tot / res["V0_total"]
    return out, frac


def vsum(out, pairs=(("uniform-B", "uniform-A"), ("uniform-C", "uniform-B"), ("uniform-C", "uniform-A"), ("uniform-D", "uniform-C"), ("ramp-C", "uniform-C"))):
    by = {}
    for f in sorted((Path(out) / "vsample").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        by.setdefault((d["case"], d["state"]), []).append((d, *totals(d)))
    res = {}
    ms = lambda v: [float(np.mean(v)), float(np.std(v, ddof=1) / math.sqrt(len(v)))]
    for (case, state), rr in by.items():
        t = {k: np.array([x[1][k] for x in rr]) for k in rr[0][1]}
        e = {"V/E-1": {k: ms(v) for k, v in t.items()}, "V/V0": {k: ms([x[2][k] for x in rr]) for k in rr[0][2]}, "paired": {f"{a} minus {b}": ms(t[a] - t[b]) for a, b in pairs if a in t and b in t},
             "cached_V0/E0-1": 100 * (rr[0][0]["V0_total"] / rr[0][0]["E0_total"] - 1), "repeats": len(rr), "rays": sum(len(x[0]["rays"]) for x in rr)}
        # rays of the E sample: does the new electron depth reach 1, and how much of E's light sits on rays where it does not
        q = {}
        for k in rr[0][0]["tags"]:
            miss, move = [], []
            for x in rr:
                a = [r for r in x[0]["rays"] if r["E0"] > 0]
                num = {h: [r["w"] * r["E"][k] * (r["tau_es_new_1"][k] is None) / r["p"] for r in x[0]["rays"] if r["stratum"] == h] for h in STRATA[:3]}
                miss.append(sum(np.mean(v) for v in num.values()) / x[0]["E_total"][k])
                g = [(r["w"] * r["E"][k] / r["p"], r["tau_es_new_1"][k]["tau_old_path"]) for r in a if r["tau_es_new_1"][k]]
                move.append(float(np.average([b for _, b in g], weights=[c for c, _ in g])))
            q[k] = {"light_share_without_new_crossing": ms(miss), "light_weighted_old_path_depth_at_new_1": ms(move)}
        e["new_electron_surface"] = q
        res[f"{case}-{state}"] = e
        print("%-12s %-7s" % (case, state), " ".join("%s %+.3f+-%.3f" % (k, *v) for k, v in e["V/E-1"].items()), "| cached %+.3f" % e["cached_V0/E0-1"], "|", " ".join("%s %+.3f+-%.3f" % (k, *v) for k, v in e["paired"].items()), flush=True)
    (Path(out) / "vsum.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")


def dark(out, case, state, n, tags):
    """w V0 = 0 rays: random, next to a lit ray, and on the photon-ring edge (tools/science15_vsample.support), under the new sources."""
    import science16_vray as V
    R, c, _, _, _ = setup(case, state, tags[0])
    srcs = [V.Source(folder(t) / f"{case}.npz") for t in tags]
    rng = np.random.default_rng(16)
    zero = (c["w"] > 0) & (c["volume"] <= 0)
    A_, P_ = np.unique(c["alpha"]), np.unique(c["psi"])
    G = np.full((A_.size, P_.size), -1)
    G[np.searchsorted(A_, c["alpha"]), np.searchsorted(P_, c["psi"])] = np.arange(c["alpha"].size)
    M = c["volume"][G] > 0
    nb = np.zeros_like(M)
    nb[1:] |= M[:-1]
    nb[:-1] |= M[1:]
    amax = A_[np.flatnonzero(M.any(1))[-1]]
    crit = np.flatnonzero(zero & (np.abs(c["alpha"] - amax) < 1e-4))
    edge = np.setdiff1d(G[(~M) & nb], crit)
    rest = np.setdiff1d(np.flatnonzero(zero), np.concatenate([crit, edge]))
    tab = str(FI.TABLE[case])
    tot = float((c["w"] * c["volume"]).sum())
    res = {"case": case, "state": state, "tags": tags}
    for name, idx in (("next to lit", edge), ("elsewhere", rest), ("photon-ring edge", crit)):
        if not idx.size:
            continue
        p = c["w"][idx] / c["w"][idx].sum()
        o = [V.ray(srcs, tab + ".dat", tab + ".vprof", R, float(c["alpha"][i]), float(c["psi"][i])) for i in rng.choice(idx, n, p=p)]
        res[name] = {"population": int(idx.size), "sampled": n, "with_gas_on_path": int(sum(x["steps"] > 0 for x in o)), "share_of_V0": {t: float(c["w"][idx].sum() * np.mean([x["V_new"][k] for x in o]) / tot) for k, t in enumerate(tags)},
                     "prescribed_share_of_V0": float(c["w"][idx].sum() * np.mean([x["V_old"] for x in o]) / tot)}
    d = Path(out) / "dark"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{case}-{state}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print("DARK", json.dumps(res), flush=True)


def vcheck(out, case, state, n, tags):
    """Numerical error of V on n rays of repeat 0 per stratum: half the path step; half the wavelength step; the prescribed source tabulated and read back."""
    import science16_vray as V
    s = json.loads((Path(out) / "vsample" / f"{case}-{state}-0.json").read_text(encoding="utf-8"))
    R, c, _, _, _ = setup(case, state, tags[0])
    tab = str(FI.TABLE[case])
    srcs = [V.Source(folder(t) / f"{case}.npz") for t in tags]
    fine = [V.Source(folder(t) / f"{case}.npz", V.grid(2.5)) for t in tags]
    ctl = V.Source(folder("uniform-A") / f"{case}.npz")
    tv = ctl.tau0[:, None] * ctl.mu[None, :]
    ctl.rel = np.repeat(np.log((1 + V.LIMB * tv) / (1 + 2 * V.LIMB / 3))[:, None, :], ctl.lam.size, axis=1)
    ctl.lnk, ctl.es = np.full_like(ctl.lnk, -690.0), np.ones_like(ctl.es)
    acc = {}
    for h in STRATA:
        for r in [x for x in s["rays"] if x["stratum"] == h][:n]:
            f = lambda q, **k: V.ray(q, tab + ".dat", tab + ".vprof", R, float(c["alpha"][r["i"]]), float(c["psi"][r["i"]]), **k)
            a, b, d, e = f(srcs), f(srcs, dt_max=0.05, dlk=0.2), f(fine), f([ctl])
            row = {"base": a["V_new"], "path": b["V_new"], "wavelength": d["V_new"], "control": e["V_new"][0], "V_old": e["V_old"], "V0": r["V0"]}
            acc.setdefault(h, []).append((r["w"] / r["p"], row))
    res = {"case": case, "state": state, "tags": tags}
    tot = lambda f: sum(np.mean([w * f(x) for w, x in v]) for v in acc.values())
    for k, t in enumerate(tags):
        base = tot(lambda x: x["base"][k])
        res[t] = {q: 100 * (tot(lambda x: x[q][k]) / base - 1) for q in ("path", "wavelength")} | {"max_ray_" + q: 100 * float(max(abs(x[q][k] / x["base"][k] - 1) for v in acc.values() for _, x in v if x["base"][k] > 0)) for q in ("path", "wavelength")}
    res["control_table_percent"] = 100 * (tot(lambda x: x["control"]) / tot(lambda x: x["V_old"]) - 1)
    res["prescribed_over_cached_percent"] = 100 * (tot(lambda x: x["V_old"]) / tot(lambda x: x["V0"]) - 1)
    d = Path(out) / "vcheck"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{case}-{state}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print("VCHECK", json.dumps(res), flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "eval":
        evaluate(a[2], a[3], a[4].split(","), S14 / ("cpu41/rays" if len(a) > 5 else "cpu/rays"))
    elif a[1] == "vsample":
        vsample(a[2], a[3], a[4], int(a[5]), int(a[6]), a[7].split(","))
    elif a[1] == "vsum":
        vsum(a[2])
    elif a[1] == "dark":
        dark(a[2], a[3], a[4], int(a[5]), a[6].split(","))
    elif a[1] == "vcheck":
        vcheck(a[2], a[3], a[4], int(a[5]), a[6].split(","))
