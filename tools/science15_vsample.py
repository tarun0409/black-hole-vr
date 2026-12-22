"""SCIENCE-01/15 V totals from sampled rays with the converged path integrator (tools/science15_vray).

  redo OUT CASE STATE REP        the /14 draws of repeat REP (same ray ids and probabilities) re-integrated: prescribed, rho and ramp on one path
  population OUT CASE STATE      a small population (600 rays, stratified by the /14 strata) integrated completely: the sampler's bias, spread and
                                 quoted error against the known totals over 4,000 synthetic experiments
  support OUT CASE STATE         rays with cached w V0 = 0 (random, and with an E or P hit): any light there would be missed by p ~ w V0
  tables OUT CASE STATE          the prescribed source passed through the table reader against its exact ray integral (the /14 draws of repeat 0), and the /14 rho
                                 source read the old way (redo-lnS files: ln S at equal column fraction) against the new reading
  sample OUT TAG=SRC_DIR[,...] CASE STATE REP N SEED      new paired draws for several table sets (mixture p = 0.9 w V0/V0_h + 0.1 uniform on the
                                 stratum's lit rays), totals by Hansen-Hurwitz with the control variate c = min(E_new/E0, 1.5)
Direct total: V_new = sum_h [known_h + mean_h((w V_new - w V0 c)/p)], known_h = sum_h w V0 c. No ratio to the re-integrated V_old is taken.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_film as FI  # noqa: E402
import science14_film as F14  # noqa: E402
import science15_vray as V15  # noqa: E402

S14 = ROOT / "renders/refinements/SCIENCE-01/14"
VR = V15.VR


def load(case, state):
    R, N, raw = F14.load_raw(S14 / "cpu/rays" / case / f"{state}.npz")
    return R, {c: raw[:, F14.S9.FIELDS.index(c)] for c in F14.COLS}, raw


def sources(dirs, case):
    out = []
    for d in dirs:
        VR.SRC = Path(d)
        out.append(V15.Source(case))
    return out


def integrate(srcs, case, R, c, i):
    tab = str(FI.TABLE[case])
    return V15.ray(srcs, tab + ".dat", tab + ".vprof", R, float(c["alpha"][i]), float(c["psi"][i]))


def write(out, name, d):
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / name).write_text(json.dumps(d, indent=1), encoding="utf-8", newline="\n")


def redo(out, case, state, rep):
    s = json.loads((S14 / "cpu/vsample/rho" / f"{case}-{state}.json").read_text(encoding="utf-8"))
    R, c, _ = load(case, state)
    srcs = sources([S14 / "source/rho", S14 / "source/ramp"], case)
    rows = []
    for r in s["repeats"][rep]["rays"]:
        o = integrate(srcs, case, R, c, r["i"])
        rows.append({"stratum": r["stratum"], "i": r["i"], "p": r["p"], "w": r["w"], "V0": r["V0"], "V_old_14": r["V_old"], "V_new_rho_14": r["V_new"],
                     "V_old": o["V_old"], "V_new_rho": o["V_new"][0], "V_new_ramp": o["V_new"][1], "steps": o["steps"]})
    write(out, f"redo-{case}-{state}-{rep}.json", {"case": case, "state": state, "rep": rep, "rays": rows})
    q = np.array([[r["V_old_14"] / r["V0"] - 1, r["V_old"] / r["V0"] - 1] for r in rows])
    print(case, state, rep, "V_old/V0-1: /14 max %+.4f mean %+.5f | converged max %+.5f mean %+.6f" % (abs(q[:, 0]).max(), q[:, 0].mean(), abs(q[:, 1]).max(), q[:, 1].mean()), flush=True)


def tables(out, case, state):
    s = json.loads((S14 / "cpu/vsample/rho" / f"{case}-{state}.json").read_text(encoding="utf-8"))
    R, c, _ = load(case, state)
    VR.SRC = S14 / "source/rho"
    srcs = [V15.Source(case, control=True), V15.Source(case)]
    old = json.loads((Path(out) / f"redo-lnS-{case}-{state}-0.json").read_text(encoding="utf-8"))["rays"]      # the same rays with VR.Source (ln S at equal m/m0)
    q = {h: [] for h in s["strata"]}
    for r, o14 in zip(s["repeats"][0]["rays"], old):
        o = integrate(srcs, case, R, c, r["i"])
        q[r["stratum"]].append([o["V_new"][0] / o["V_old"] - 1, o14["V_new_rho"] / o["V_new"][1] - 1])
    sh = {h: e["V0_share"] for h, e in s["strata"].items()}
    m = sum(sh[h] * np.mean(v, 0) for h, v in q.items() if v)
    d = {"case": case, "state": state, "control_percent": 100 * m[0], "rho_old_reading_over_new_percent": 100 * m[1],
         "control_max_ray_percent": 100 * float(max(abs(np.array(v)[:, 0]).max() for v in q.values() if v))}
    write(out, f"tables-{case}-{state}.json", d)
    print("TABLES", json.dumps(d), flush=True)


def strata_of(case, state, src):
    """The /14 strata, the E_new of one table set and the control variate."""
    FI.SRC = Path(src)
    L, Tf, To = FI.light()
    R, c, raw = load(case, state)
    _, hits = FI.evaluate(case, raw, FI.Tables(case), L, Tf, To)
    w, V0, E0, En, u = c["w"], c["volume"], c["es"], hits["E"]["new"], hits["E"]["u"]
    wv, ehit = w * V0, (E0 > 0) & (w * V0 > 0)
    q = np.quantile((w * E0)[ehit], 0.98)
    st = {"bright-E": ehit & (w * E0 >= q), "grazing": ehit & (w * E0 < q) & (u < 0.2), "other-E": ehit & (w * E0 < q) & (u >= 0.2), "V-only": (wv > 0) & ~ehit}
    cv = np.clip(np.divide(En, E0, out=np.zeros_like(E0), where=E0 > 0), 0, 1.5)
    return R, c, st, En, cv


def population(out, case, state, n=150):
    R, c, st, En, cv = strata_of(case, state, S14 / "source/rho")
    srcs = sources([S14 / "source/rho"], case)
    rng = np.random.default_rng(3)
    P = {}
    for h, m in st.items():
        idx = np.flatnonzero(m)
        wv = (c["w"] * c["volume"])[idx]
        pick = np.unique(rng.choice(idx, min(n, idx.size), replace=False, p=0.5 * wv / wv.sum() + 0.5 / idx.size))
        V = np.array([integrate(srcs, case, R, c, i)["V_new"][0] for i in pick])
        P[h] = (c["w"][pick], c["volume"][pick], V, cv[pick])
    true = sum(float((w * V).sum()) for w, _, V, _ in P.values())
    est, se = np.zeros((4000, 4)), None
    for e in range(4000):
        for k in range(4):
            tot = 0.0
            for w, v0, V, cc in P.values():
                p = 0.9 * w * v0 / (w * v0).sum() + 0.1 / w.size
                j = rng.choice(w.size, 50, p=p)
                tot += (w * v0 * cc).sum() + ((w * V - w * v0 * cc)[j] / p[j]).mean()
            est[e, k] = tot
    m, s = est.mean(1), est.std(1, ddof=1) / 2
    d = {"case": case, "state": state, "rays": {h: len(x[0]) for h, x in P.items()}, "true_total": true, "bias_percent": 100 * float(m.mean() / true - 1),
         "bias_error_percent": 100 * float(m.std() / true / np.sqrt(4000)), "spread_percent": 100 * float(m.std() / true), "mean_quoted_se_percent": 100 * float(s.mean() / true),
         "coverage_t3_68": float((np.abs(m - true) < 1.197 * s).mean()), "coverage_t3_95": float((np.abs(m - true) < 3.182 * s).mean())}
    write(out, f"population-{case}-{state}.json", d)
    print(json.dumps(d), flush=True)


def support(out, case, state, n=150):
    R, c, raw = load(case, state)
    srcs = sources([S14 / "source/rho"], case)
    rng = np.random.default_rng(5)
    zero = (c["w"] > 0) & (c["volume"] <= 0)
    res = {"case": case, "state": state, "rays": int(c["w"].size), "w_zero": int((c["w"] <= 0).sum()), "V0_zero": int(zero.sum()),
           "V0_zero_with_E": int((zero & (c["es"] > 0)).sum()), "V0_zero_with_P": int((zero & (c["plane"] > 0)).sum()),
           "weight_share_V0_zero": float(c["w"][zero].sum() / c["w"].sum())}
    # The survey is a full alpha x psi grid. Dark rays with a lit neighbour in alpha are the only ones light could reach; those within 1e-4 rad of
    # the outermost lit alpha are the photon-ring edge (hit or miss is chaotic between neighbours): bounded by weight x the brightest lit ray.
    A_, P_ = np.unique(c["alpha"]), np.unique(c["psi"])
    G = np.full((A_.size, P_.size), -1)
    G[np.searchsorted(A_, c["alpha"]), np.searchsorted(P_, c["psi"])] = np.arange(c["alpha"].size)
    if (G < 0).any():
        raise RuntimeError("not a full grid")
    M = c["volume"][G] > 0
    nb = np.zeros_like(M)
    nb[1:] |= M[:-1]
    nb[:-1] |= M[1:]
    amax = A_[np.flatnonzero(M.any(1))[-1]]
    crit = zero & (np.abs(c["alpha"] - amax) < 1e-4)
    edge = np.setdiff1d(G[(~M) & nb], np.flatnonzero(crit))
    tot, top = float((c["w"] * c["volume"]).sum()), float(c["volume"].max())
    res["photon_ring_edge"] = {"alpha_deg": float(np.degrees(amax)), "dark_rays": int(crit.sum()), "bound_share_of_V0": float(c["w"][crit].sum() * top / tot)}
    ci = np.flatnonzero(crit)                                                              # and its light, drawn with probability proportional to weight
    pick = rng.choice(ci, 300, p=c["w"][ci] / c["w"][ci].sum())
    V = np.array([integrate(srcs, case, R, c, i)["V_old"] for i in pick])
    res["photon_ring_edge"] |= {"sampled": 300, "with_light": int((V > 1e-12 * top).sum()), "estimated_share_of_V0": float(c["w"][ci].sum() * V.mean() / tot),
                                "se": float(c["w"][ci].sum() * V.std(ddof=1) / 300 ** 0.5 / tot)}
    for name, idx in (("edge", edge), ("elsewhere", np.setdiff1d(np.flatnonzero(zero & ~crit), edge))):
        pick = rng.choice(idx, min(n, idx.size), replace=False)
        V = np.array([integrate(srcs, case, R, c, i)["V_old"] for i in pick])
        res[name] = {"population": int(idx.size), "sampled": int(pick.size), "with_light_above_1e-12_of_max": int((V > 1e-12 * top).sum()), "max_V_over_brightest": float(V.max() / top),
                     "estimated_share_of_V0": float((c["w"][pick] * V).mean() * idx.size / tot)}
    write(out, f"support-{case}-{state}.json", res)
    print(json.dumps(res), flush=True)


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "redo":
        redo(a[2], a[3], a[4], int(a[5]))
    elif a[1] == "population":
        population(a[2], a[3], a[4])
    elif a[1] == "tables":
        tables(a[2], a[3], a[4])
    elif a[1] == "support":
        support(a[2], a[3], a[4])
