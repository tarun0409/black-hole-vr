"""SCIENCE-01/16: the /15 review figures recomputed from the saved /15 records, and the force gradients at the inner edge under refinement -> OUT/clarifications15.json.
  main OUT             from saved records only
  force OUT CASE R     the /15 uniform state at R with the /15 grid, twice the depth points, and the derivative taken by finite volumes instead of numpy.gradient"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science09_film as F9  # noqa: E402
import science15_solve as S15  # noqa: E402

B15 = ROOT / "renders/refinements/SCIENCE-01/15"
CASES = ("skin70-C0.1", "skinmu-C0.1", "none-C1")
RNG = ("0.0001-0.001", "0.001-0.01", "0.01-0.1", "0.1-1", "1-10", "10-100")
rd = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))


def main(out):
    res = {"force_by_radius": {}, "selection": {}, "theta": {}, "excluded_light": {}, "V": {}}
    for law in ("uniform", "rho", "ramp"):
        for case in CASES:
            d = rd(B15 / "source" / law / f"{case}.json")["diagnostics"]
            rows = sorted(d["main"] + d["held"], key=lambda e: e["r"])
            warm = [e for e in rows if e["Teff"] >= 1e4]
            res["selection"][f"{law}-{case}"] = {"selected": len(warm), "with_gas_below_1e4": sum(e["T"]["min"] < 1e4 for e in warm)}
            res["force_by_radius"][f"{law}-{case}"] = [{"r": e["r"], "Teff": e["Teff"], **{k: e["forces"].get(k, {}).get("max") for k in RNG}} for e in warm]
            res["theta"][f"{law}-{case}"] = max(e["validity"]["theta_e_max"] for e in warm)
    for law in ("uniform", "ramp"):
        s = [res["selection"][f"{law}-{c}"] for c in CASES]
        res["selection"][law] = {"selected": sum(x["selected"] for x in s), "with_gas_below_1e4": sum(x["with_gas_below_1e4"] for x in s)}
    extra = [(e["validity"]["theta_e_max"], f.name) for d_ in ("screen", "bench") for f in (B15 / d_).rglob("*.json") for e in [rd(f)] if isinstance(e, dict) and "validity" in e and e.get("Teff", 0) >= 1e4]
    res["theta"]["extra_warm_columns_max"] = max(extra) if extra else None
    res["theta"]["film_max"] = max(v for k, v in res["theta"].items() if k.startswith("uniform-"))
    fr = F9.frames()
    for case in CASES:
        st = sorted(rd(B15 / "cpu/film/uniform" / f"{case}.json")["states"], key=lambda s: -s["R"])
        R = np.array([s["R"] for s in st])
        e = {}
        for tag, tot, sh in (("prescribed E", "sum_E0", "E_cool_share_old"), ("uniform E", "sum_E_new", "E_cool_share_new")):
            L, c = np.array([s[tot] for s in st]), np.array([s[sh] for s in st])
            e[tag] = {"opening": 100 * c[0], "integrated": 100 * float(F9.interp(R, L * c, fr).sum() / F9.interp(R, L, fr).sum()), "last": 100 * c[-1]}
        res["excluded_light"][case] = e
    v = rd(B15 / "cpu/vsum.json")
    res["V"] = {k: {q: x.get(q) for q in ("uniform", "rho", "ramp", "prescribed")} for k, x in v.items()}
    c14 = rd(B15 / "clarifications/clarifications14.json")["V"]["none-C1-last"]
    res["V14_none_last_rho"] = {q: c14[f"{q}_rho"] for q in ("ratio14", "direct_14path", "direct_path_only", "direct")}
    m = lambda e: max((e[k] or 0, k) for k in ("0.1-1", "1-10"))
    for case in CASES:
        q = res["force_by_radius"][f"uniform-{case}"]
        print(case, "selection", res["selection"][f"uniform-{case}"], "force max tau 0.1-10 by r:", " ".join("%.4g:%.3f" % (e["r"], m(e)[0]) for e in q))
    print({k: res["selection"][k] for k in ("uniform", "ramp")}, "theta", res["theta"]["film_max"], res["theta"]["extra_warm_columns_max"])
    print(json.dumps(res["excluded_light"]), json.dumps(res["V"]["skin70-C0.1-last"]))
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "clarifications15.json").write_text(json.dumps(S15.clean(res), indent=1), encoding="utf-8", newline="\n")


def force(out, case, r):
    """|gradient of the gas-pressure change + change of radiative acceleration| / gravity by depth range (tools/science15_solve.check), and what dominates it."""
    A, V, KB, KES, C = S15.A, S15.V, S15.KB, S15.KES, S15.C
    res = {"case": case, "r": r}
    for name, g in (("grid of /15", {}), ("depth x2", dict(per_decade=28, dense=56, dlnrho=0.06, mid=72)), ("depth x4", dict(per_decade=56, dense=112, dlnrho=0.03, mid=144))):
        c = S15.state(case, r, "uniform", grid=g, save=False, iters=60)
        told = KES * c.m
        chi, S = c.source(c.J, c.T, 1.0)
        dt = 0.5 * (chi[1:] + chi[:-1]) * c.dmf[:, None]
        _, _, _, Hf, _ = C.formal(dt, chi * c.dm[:, None], S, c.mu, c.w)
        mf = 0.5 * (c.m[1:] + c.m[:-1])
        dp = np.diff(c.rho * KB * (c.T - c.T12) / (V.MU_MOL * A.MP)) / c.dmf                       # on faces, second order
        ar = 4 * np.pi * (c.wn * 0.5 * (chi[1:] + chi[:-1]) * Hf).sum(1) / A.C_L - KES * c.F0 * (1 - mf / c.m0) / A.C_L
        gz = c.st["Q"] * np.maximum(0.5 * (c.z[1:] + c.z[:-1]), 1e-300)
        f, tf = (dp + ar) / gz, KES * mf
        e = {"converged": c.converged, "D": c.m.size, "stored_estimator": {k: S15.check(c, bands=False)["forces"].get(k) for k in RNG[2:]}, "faces": {}}
        for a, b in ((0.01, 0.1), (0.1, 1), (1, 10), (10, 100)):
            s = (tf >= a) & (tf < b)
            i = np.flatnonzero(s)[np.argmax(np.abs(f[s]))]
            e["faces"][f"{a:g}-{b:g}"] = {"max": float(abs(f[i])), "median": float(np.median(abs(f[s]))), "at_tau": float(tf[i]), "pressure_part": float((dp / gz)[i]), "radiation_part": float((ar / gz)[i])}
        res[name] = e
        print(case, r, name, c.converged, c.m.size, {k: (round(v["max"], 4), round(v["at_tau"], 3), round(v["pressure_part"], 4), round(v["radiation_part"], 4)) for k, v in e["faces"].items()}, flush=True)
        Path(out).mkdir(parents=True, exist_ok=True)
        (Path(out) / f"force-{case}-{r:g}.json").write_text(json.dumps(S15.clean(res), indent=1), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(sys.argv[2]) if sys.argv[1] == "main" else force(sys.argv[2], sys.argv[3], float(sys.argv[4]))
