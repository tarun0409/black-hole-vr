"""SCIENCE-01/15 checks of the Compton-coupled tables.
  direct OUT CASE LAW STATE K N    rays K, K+N, ... of 8 drawn with probability w E: coupled solution at the ray's own radius, observer band at its own angle and
                                   Doppler factor, against the table lookup the film uses
  merge CASE LAW                   39-radius tables (33 + the 6 withheld) -> SRC/LAW-merged: the radial interpolation error
  radial OUT CASE STATE REP        the paired V draws of one repeat re-read with the 39-radius uniform table, and E with it: the change of V, E and V/E
  slab LAW CASE ...                curved-ray source tables in the flat-slab limit against the emergent table (redistribution included in S)
  held OUT                         band ratios interpolated from the 33 radii at the withheld radii, over u and g in the film's range
  inner OUT CASE LAW               new coupled solutions near both edges of the supported domain (6.16, 6.2, 6.45, 6.8, 7.25, 65 r_g) against the table over u and g
  shape OUT CASE                   absolute and shape-only comparison of the emergent spectra of the heating laws and the prescribed source at 14.149 r_g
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
import science15_solve as S  # noqa: E402

SRC, S14 = S.BASE / "source", S.S14
LAWS = S.LAWS


def direct(out, case, law, state, k, n):
    FI.SRC = SRC / law
    L, Tf, To = FI.light()
    T = FI.Tables(case)
    R, _, raw = F14.load_raw(S14 / "cpu/rays" / case / f"{state}.npz")
    _, hits = FI.evaluate(case, raw, T, L, Tf, To)
    h, w = hits["E"], raw[:, F14.S9.FIELDS.index("w")]
    p = w * h["new"]
    for i in np.random.default_rng(151).choice(p.size, 8, p=p / p.sum())[k::n]:
        r, u, g = float(h["rho"][i]), float(h["u"][i]), float(h["g"][i])
        c = S.state(case, r, law, iters=20, save=False)
        d = S.band_ratio(c, g, max(u, 1e-4))
        t = float(T.lookup(T.ratio, np.array([r]), np.array([u]), np.array([g]))[0])
        S.write(Path(out) / f"direct-{case}-{law}-{state}-{i}.json", {"case": case, "law": law, "state": state, "ray": int(i), "r": r, "u": u, "g": g, "lambda_em_nm": [360 * g, 830 * g],
                                                                     "converged": c.converged, "direct": d, "table": t, "table/direct-1": t / d - 1})
        print("DIRECT %s %s %s r %.3f u %.3f g %.3f conv %s direct %.5f table %.5f diff %+.2e" % (case, law, state, r, u, g, c.converged, d, t, t / d - 1), flush=True)


def merge(case, law):
    z = np.load(SRC / law / f"{case}-bands.npz")
    k = np.argsort(np.concatenate([z["main_r"], z["held_r"]]))
    d = {q: z[q] for q in z.files}
    for q in ("r", "Teff", "Fbol", "xyz", "xyz_control"):
        d["main_" + q] = np.concatenate([z["main_" + q], z["held_" + q]])[k]
    (SRC / (law + "-merged")).mkdir(parents=True, exist_ok=True)
    np.savez(SRC / (law + "-merged") / f"{case}-bands.npz", **d)
    s = np.load(SRC / law / f"{case}.npz")
    np.savez(SRC / (law + "-merged") / f"{case}.npz", **{q: (np.concatenate([s[q], s["held_" + q[5:]]])[k] if q.startswith("main_") else s[q]) for q in s.files if not q.startswith("held_")})


def radial(out, case, state, rep):
    import science15_vsample as V
    d = json.loads((S.BASE / "cpu/vsample" / f"{case}-{state}-{rep}.json").read_text(encoding="utf-8"))
    R, c, _, Em, _ = V.strata_of(case, state, SRC / "uniform-merged")
    src = V.sources([SRC / "uniform-merged"], case)
    tot = {h: [] for h in d["strata"]}
    for r in d["rays"]:
        tot[r["stratum"]].append(r["w"] * (V.integrate(src, case, R, c, r["i"])["V_new"][0] - r["V_uniform"]) / r["p"])
    V0 = sum(np.mean([r["w"] * r["V_uniform"] / r["p"] for r in d["rays"] if r["stratum"] == h]) for h in tot)
    dV, dE = 100 * sum(np.mean(v) for v in tot.values()) / V0, 100 * (float((c["w"] * Em).sum()) / d["E_total"]["uniform"] - 1)
    S.write(Path(out) / f"radial-{case}-{state}-{rep}.json", {"dV_percent": dV, "dE_percent": dE, "dV/E_points": dV - dE})
    print("RADIAL", case, state, rep, "V %+.3f%% E %+.3f%% V/E %+.3f" % (dV, dE, dV - dE), flush=True)


def slab(law, cases):
    import science13_vray as VR
    VR.SRC = SRC / law
    res = []
    for case in cases:
        for r, u in ((8.0, 0.5), (14.768, 0.2), (14.768, 1.0), (40.0, 0.5)):
            e = VR.slab(case, r, u)
            res.append({"case": case, "law": law, "r": e["r"], "u": e["u"], "max_rel": e["max_rel"]})
    S.write(S.BASE / "checks" / f"slab-{law}.json", res)
    print("SLAB", law, "max", max(x["max_rel"] for x in res), flush=True)


def held(out):
    res = {}
    for law in LAWS:
        FI.SRC = SRC / law
        for case in ("skin70-C0.1", "skinmu-C0.1", "none-C1"):
            T = FI.Tables(case)
            r, x, c = T.held
            q = x / np.maximum(c, 1e-300)
            e = {}
            for j, rr in enumerate(r):
                G, U = np.meshgrid(np.array([0.5, 1.0, 2.0, 4.0, 6.0, 8.0]), np.array([0.1, 0.3, 0.6, 1.0]))
                gi = np.abs(T.lng[None, :] - np.log(G.ravel())[:, None]).argmin(1)
                ui = np.abs(T.u[None, :] - U.ravel()[:, None]).argmin(1)
                t = T.lookup(T.ratio, np.full(gi.size, rr), T.u[ui], np.exp(T.lng[gi]))
                e[f"{rr:g}"] = float(np.max(np.abs(t / q[j, ui, gi] - 1)))
            res[f"{case}-{law}"] = e
            print("HELD", case, law, {k: round(v, 4) for k, v in e.items()}, flush=True)
    S.write(Path(out) / "held.json", res)


def inner(out, case, law):
    FI.SRC = SRC / law
    T = FI.Tables(case)
    res = {}
    for r in (6.16, 6.2, 6.45, 6.8, 7.25, 65.0):
        c = S.state(case, r, law, iters=20, save=False)
        e = [(u, g, float(T.lookup(T.ratio, np.array([r]), np.array([u]), np.array([g]))[0]) / S.band_ratio(c, g, u) - 1) for u in (0.1, 0.5, 1.0) for g in (1.0, 3.0, 6.0)]
        res[f"{r:g}"] = {"Teff": c.Teff, "converged": c.converged, "max_abs": max(abs(x[2]) for x in e), "rows": e}
        print("INNER", case, law, r, "Teff %.0f conv %s max %.2e" % (c.Teff, c.converged, res[f"{r:g}"]["max_abs"]), flush=True)
    S.write(Path(out) / f"inner-{case}-{law}.json", res)


def shape(out, case):
    lam = np.geomspace(100, 12000, 160)
    nu = S.A.C_L / (lam * 1e-9)
    c0 = S.state(case, S.BL.R14, "uniform")
    pre = math.pi * S.A.planck_nu(nu, c0.Teff)
    F = {"prescribed": pre}
    for law in LAWS:
        c = S.state(case, S.BL.R14, law)
        F[law] = 2 * math.pi * (S.emergent(c, lam, c.mu) * c.mu * c.w).sum(1)
    e = {"lambda_nm": lam, "F_over_piB": {k: v / pre for k, v in F.items()}}
    for nm, (a, b) in {"visible 360-830": (360, 830), "g4.4: 1.6-3.7 um": (1584, 3652), "g7: 2.5-5.8 um": (2520, 5810)}.items():
        s = (lam >= a) & (lam <= b)
        for x, y in (("uniform", "ramp"), ("rho", "ramp"), ("uniform", "rho")):
            q = np.log(F[x][s] / F[y][s])
            e.setdefault("pairs", {}).setdefault(f"{x}/{y}", {})[nm] = {"level": float(np.exp(q.mean())), "shape_rms": float(q.std()), "shape_tilt_ends": float(np.exp(q[-1] - q[0]))}
    S.write(Path(out) / f"shape-{case}.json", e)
    print("SHAPE", case, json.dumps(S.clean(e["pairs"])), flush=True)


if __name__ == "__main__":
    a = sys.argv
    {"direct": lambda: direct(a[2], a[3], a[4], a[5], int(a[6]), int(a[7])), "merge": lambda: merge(a[2], a[3]), "radial": lambda: radial(a[2], a[3], a[4], int(a[5])), "slab": lambda: slab(a[2], a[3:]), "held": lambda: held(a[2]),
     "inner": lambda: inner(a[2], a[3], a[4]), "shape": lambda: shape(a[2], a[3])}[a[1]]()
