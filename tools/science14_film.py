"""SCIENCE-01/14 film consequence of the energy-balanced source tables (tools/science14_source) with the /13 machinery.

  trace OUT CASE [RADII] [N]     trace each playback state once (the /12 tracer at the structure's fixed density, tools/science13_film.run_state)
                                 and keep the per-ray hit data compactly: OUT/rays/CASE/STATE.npz (w, alpha, psi, P0, E0, V0, ce, and the
                                 plane and E hits' A = Y(gT), B = A u and radius)
  eval OUT SRC_DIR TAG CASE ...  re-weight every saved state with the tables in SRC_DIR (P and E: raw, flux-normalised shape, cool-masked) by
                                 tools/science13_film.evaluate -> OUT/film/TAG/CASE.json (the /13 film format, read by science13_analysis), with
                                 range events (g outside the ln g grid, hit radius outside the table, emitted wavelength beyond 10-12,000 nm),
                                 the light they carry, and the restricted-domain E/P (hits with T_eff >= 1e4 K only, in P and E alike)
  vsample OUT SRC_DIR TAG CASE STATE N_PER REPEATS SEED   V with the tables' local source and extinction on a stratified probability sample:
                                 strata bright-E (top 2% of w E0), grazing (E hit, u < 0.2), other-E, V-only (no E hit); see vsample()
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science09_survey as S9  # noqa: E402
import science13_film as FI  # noqa: E402

COLS = ("w", "alpha", "psi", "plane", "es", "volume", "ce", "pA", "pB", "rhop", "eA", "eB", "rhoe")
RADII = ROOT / "tools/data/science06/radii.txt"


def label(R):
    lab = next((v for k, v in FI.LABELS.items() if abs(k - R) < 1e-6), None)
    return lab or f"R{R:.6g}"


def trace(out, case, radii=None, N=768):
    d = Path(out) / "rays" / case
    d.mkdir(parents=True, exist_ok=True)
    for R in [float(x) for x in Path(radii or RADII).read_text().split()]:
        f = d / f"{label(R)}.npz"
        if f.exists():
            continue
        raw = FI.run_state(case, R, N)
        cols = {c: raw[:, S9.FIELDS.index(c)] for c in COLS}
        np.savez_compressed(f, R=R, N=N, w=cols["w"], **{c: cols[c].astype(np.float32) for c in COLS if c != "w"})
        print(case, "traced", R, raw.shape[0], flush=True)


def load_raw(f):
    z = np.load(f)
    n = z["w"].size
    raw = np.zeros((n, len(S9.FIELDS)))
    for c in COLS:
        raw[:, S9.FIELDS.index(c)] = z[c]
    return float(z["R"]), int(z["N"]), raw


def extras(T, hits, w):
    out = {}
    lng0, lng1 = T.lng[0], T.lng[-1]
    for tag, h in hits.items():
        lit = h["old"] > 0
        g, rho, old, new = h["g"], h["rho"], h["old"], h["new"]
        tot_old, tot_new = (w * old)[lit].sum(), (w * new)[lit].sum()
        gl = lit & ((np.log(np.maximum(g, 1e-30)) < lng0) | (np.log(np.maximum(g, 1e-30)) > lng1))
        rl = lit & ((rho < T.r[0]) | (rho > T.r[-1]))
        ll = lit & ((830.0 * g > 12000.0) | (360.0 * g < 10.0))
        teff = np.interp(np.log(np.maximum(rho, 6.0)), np.log(T.r), T.Teff)
        warm = lit & (teff >= FI.COOL)
        out[tag] = {"g_outside_grid": {"rays": int(gl.sum()), "light_old": float((w * old)[gl].sum() / max(tot_old, 1e-300))},
                    "r_outside_table": {"rays": int(rl.sum()), "light_old": float((w * old)[rl].sum() / max(tot_old, 1e-300)),
                                        "r_range": [float(rho[lit].min()), float(rho[lit].max())] if lit.any() else None},
                    "lambda_em_outside_10_12000nm": {"rays": int(ll.sum()), "light_old": float((w * old)[ll].sum() / max(tot_old, 1e-300))},
                    "g_max": float(g[lit].max()) if lit.any() else None,
                    "warm_old": float((w * old)[warm].sum()), "warm_new": float((w * new)[warm].sum()),
                    "cool_share_old": float(1 - (w * old)[warm].sum() / max(tot_old, 1e-300)),
                    "cool_share_new": float(1 - (w * new)[warm].sum() / max(tot_new, 1e-300))}
    out["restricted_E/P-1_old"] = 100 * (out["E"]["warm_old"] / max(out["P"]["warm_old"], 1e-300) - 1)
    out["restricted_E/P-1_new"] = 100 * (out["E"]["warm_new"] / max(out["P"]["warm_new"], 1e-300) - 1)
    return out


def evaluate(out, src, tag, cases):
    FI.SRC = Path(src)
    L, T_film, Tobs = FI.light()
    d = Path(out) / "film" / tag
    d.mkdir(parents=True, exist_ok=True)
    for case in cases:
        T = FI.Tables(case)
        states = []
        for f in sorted((Path(out) / "rays" / case).glob("*.npz")):
            R, N, raw = load_raw(f)
            st, hits = FI.evaluate(case, raw, T, L, T_film, Tobs)
            w = raw[:, S9.FIELDS.index("w")]
            st["extras"] = extras(T, hits, w)
            for tg in ("P", "E"):                                                      # restricted domain (T_eff >= 1e4 K) at top level
                st[f"sum_{tg}_warm_old"] = st["extras"][tg]["warm_old"]
                st[f"sum_{tg}_warm_new"] = st["extras"][tg]["warm_new"]
            lab = next((v for k, v in FI.LABELS.items() if abs(k - R) < 1e-6), None)
            st.update(R=R, label=lab, N=N, sum_P=st["sum_P0"], sum_E=st["sum_E0"], sum_V=st["sum_V0"])
            states.append(st)
        states.sort(key=lambda s: -s["R"])
        (d / f"{case}.json").write_text(json.dumps({"case": case, "tag": tag, "src": Path(src).resolve().relative_to(ROOT).as_posix(), "N": states[0]["N"],
                                                    "states": states}, indent=1), encoding="utf-8", newline="\n")
        for s in states:
            if s["label"]:
                print(tag, case, s["label"], "E/P-1 %+.3f -> %+.3f (restricted %+.3f -> %+.3f) Enew/E0 %.4f Pnew/P0 %.4f ctrl %+.4f cool %.3f g %.2f-%.2f outside %s" % (
                    100 * (s["sum_E0"] / s["sum_P0"] - 1), 100 * (s["sum_E_new"] / s["sum_P_new"] - 1), s["extras"]["restricted_E/P-1_old"],
                    s["extras"]["restricted_E/P-1_new"], s["sum_E_new"] / s["sum_E0"], s["sum_P_new"] / s["sum_P0"], s["E_ctrl_sum_rel"],
                    s["E_cool_share_new"], *(s["E_g_range"] or [0, 0]),
                    {t: (s["extras"][t]["g_outside_grid"]["rays"], s["extras"][t]["r_outside_table"]["rays"], s["extras"][t]["lambda_em_outside_10_12000nm"]["rays"])
                     for t in ("P", "E")}), flush=True)


_CACHED = False


def cache_ray_setup():
    """tools/science13_vray.ray rebuilds the light table, model and profile tables for every ray (about 90% of its time); memoise them. The
    arithmetic per ray is unchanged (test_science14)."""
    global _CACHED
    import functools
    import science13_vray as VR
    if _CACHED:
        return VR
    for mod, name in ((VR.SR, "Light"), (VR.ST, "read_table"), (VR.R10, "setup")):
        setattr(mod, name, functools.lru_cache(maxsize=None)(getattr(mod, name)))
    anch, memo = VR.R12.anchored, {}

    def anchored(table, model_dat):
        k = (id(table), str(model_dat))
        if k not in memo:
            memo[k] = (table, anch(table, model_dat))
        return memo[k][1]
    VR.R12.anchored = anchored
    _CACHED = True
    return VR


def vsample(out, src, tag, case, state, n_per=40, repeats=4, seed=1414):
    """V under the tables' source from a stratified sample. Within stratum h rays are drawn with replacement with known probability
    p_i = w_i V0_i / V0_h (Hansen-Hurwitz), so sum_h V0_h mean(V_new/V_old) is unbiased for the total; on E-hit strata the exactly known
    E_new/E0 of every ray is a control variate c = min(E_new/E0, 1.5): V_new,h = sum_h w V0 c + V0_h mean(V_new/V_old - c). V/E divides by the exact
    E_new total. The same seed gives the same rays for every table set (paired comparisons)."""
    VR = cache_ray_setup()
    FI.SRC = VR.SRC = Path(src)
    L, T_film, Tobs = FI.light()
    T = FI.Tables(case)
    R, N, raw = load_raw(Path(out) / "rays" / case / f"{state}.npz")
    st, hits = FI.evaluate(case, raw, T, L, T_film, Tobs)
    col = lambda c: raw[:, S9.FIELDS.index(c)]
    w, V0, E0 = col("w"), col("volume"), col("es")
    En, u = hits["E"]["new"], hits["E"]["u"]
    wv = w * V0
    ehit, lit = (E0 > 0) & (wv > 0), wv > 0
    q98 = np.quantile((w * E0)[ehit], 0.98)
    strata = {"bright-E": ehit & (w * E0 >= q98), "grazing": ehit & (w * E0 < q98) & (u < 0.2), "other-E": ehit & (w * E0 < q98) & (u >= 0.2),
              "V-only": lit & ~ehit}
    # clipped: at the cool inner edge the prescribed light vanishes and E_new/E0 is unbounded; any fixed bounded function is a valid control
    cv = np.clip(np.divide(En, E0, out=np.zeros_like(E0), where=E0 > 0), 0.0, 1.5)
    src_obj, tab = VR.Source(case), str(FI.TABLE[case])
    run = lambda i: VR.ray(src_obj, tab + ".dat", tab + ".vprof", R, float(col("alpha")[i]), float(col("psi")[i]), samples=16384)
    Et, V0t = float((w * En).sum()), float(wv.sum())
    res = {"case": case, "state": state, "R": R, "tag": tag, "n_per": n_per, "seed": seed, "E_new_total": Et, "E0_total": float((w * E0).sum()), "V0_total": V0t,
           "E_light_with_V0_zero": float((w * E0)[(E0 > 0) & ~lit].sum() / max((w * E0).sum(), 1e-300)),
           "strata": {k: {"rays": int(m.sum()), "V0_share": float(wv[m].sum() / V0t), "E_new_share": float((w * En)[m].sum() / Et),
                          "control_total": float((wv * cv)[m].sum())} for k, m in strata.items()},
           "V0/E0-1": 100 * (V0t / float((w * E0).sum()) - 1), "repeats": []}
    rng = np.random.default_rng(seed)
    for rep in range(repeats):
        tot_cv = tot_hh = var = 0.0
        rows, per = [], {}
        for name, mk in strata.items():
            idx = np.flatnonzero(mk)
            if not idx.size:
                continue
            Vh = wv[idx].sum()
            p = wv[idx] / Vh
            pick = rng.choice(idx, n_per, p=p)
            o = [run(i) for i in pick]
            ratio = np.array([x["V_new"] / x["V_old"] for x in o])
            d = ratio - cv[pick]
            known = float((wv * cv)[idx].sum())
            tot_hh += Vh * ratio.mean()
            tot_cv += known + Vh * d.mean()
            var += Vh ** 2 * d.var(ddof=1) / n_per
            per[name] = {"V_new_total": known + float(Vh * d.mean()), "mean_ratio": float(ratio.mean()), "sd_ratio": float(ratio.std(ddof=1)),
                         "sd_difference": float(d.std(ddof=1)), "max_abs_V_old_vs_V0": float(max(abs(x["V_old"] / V0[i] - 1) for x, i in zip(o, pick)))}
            rows += [{"stratum": name, "i": int(i), "p": float(wv[i] / Vh), "w": float(w[i]), "V0": float(V0[i]), "V_old": x["V_old"], "V_new": x["V_new"],
                      "E0": float(E0[i]), "E_new": float(En[i])} for x, i in zip(o, pick)]
        res["repeats"].append({"V/E-1": 100 * (tot_cv / Et - 1), "V/E-1_no_control_variate": 100 * (tot_hh / Et - 1), "se_within": 100 * math.sqrt(var) / Et,
                               "V_new/V0": tot_cv / V0t, "per_stratum": per, "rays": rows})
    r = np.array([x["V/E-1"] for x in res["repeats"]])
    res["V/E-1"], res["V/E-1_se"] = float(r.mean()), float(r.std(ddof=1) / math.sqrt(len(r)))
    res["V_new/V0"] = float(np.mean([x["V_new/V0"] for x in res["repeats"]]))
    vo = np.flatnonzero(strata["V-only"])
    res["extreme_V_only"] = [{"i": int(i), "w": float(w[i]), "V0": float(V0[i]), **{k: v for k, v in run(i).items() if k in ("V_old", "V_new")}}
                             for i in vo[np.argsort(-wv[vo])[:10]]]
    d = Path(out) / "vsample" / tag
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{case}-{state}.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(tag, case, state, "V0/E0-1 %+.3f -> V/E-1 %+.3f +- %.3f (within %.3f; no cv %s) V_new/V0 %.4f V-only V0 share %.4f" % (
        res["V0/E0-1"], res["V/E-1"], res["V/E-1_se"], np.mean([x["se_within"] for x in res["repeats"]]),
        np.round([x["V/E-1_no_control_variate"] for x in res["repeats"]], 2), res["V_new/V0"], res["strata"]["V-only"]["V0_share"]),
        {k: round(v["V0_share"], 3) for k, v in res["strata"].items()}, flush=True)
    return res


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "trace":
        trace(sys.argv[2], sys.argv[3], sys.argv[4] if len(sys.argv) > 4 else None, int(sys.argv[5]) if len(sys.argv) > 5 else 768)
    elif c == "eval":
        evaluate(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
    elif c == "vsample":
        vsample(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5], sys.argv[6], int(sys.argv[7]), int(sys.argv[8]), int(sys.argv[9]))
