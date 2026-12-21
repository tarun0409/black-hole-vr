"""SCIENCE-01/12: column consistency of the vertical-profile interpolation between model rows, and the anchored mapping.

Blending modes between bracketing rows j, j+1 at cylindrical radius r (weight w linear in r; H, tau0 and the depth-one face linear in r; s = |z|/H(r);
each row's shapes log-linear in x as in the tracer, tools/science10/atmosphere10.cpp VTable::row):
  fixed     (/10, atm11 vblend=0)  g = (1-w) g_j(s) + w g_j+1(s),  k likewise
  aligned   (/11, atm11 vblend=1)  s_j = max(0, s - F + f_j) with F = face(r)/H(r), f_j = face_j/H_j; tau0 g and tau0 k blended, / tau0(r).
                                   The clamp holds g_j at 1 below a shifted midplane while k_j stays positive: column is double-counted or lost.
  anchored  (/12, atm12 vblend=2)  a monotone map anchored at the midplane and the face: for s < F, s_j = s + (f_j - F) phi(s/F) with
                                   phi(u) = 3u^2 - 2u^3 (C1; ds_j/ds = 1 + (f_j - F) 6u(1-u)/F), falling back to s_j = s f_j/F where that is not
                                   monotone (f_j < F/3); above the face s_j = s - F + f_j. k_j is multiplied by ds_j/ds, so k = -dg/ds exactly,
                                   g(0) = 1 and tau_es(face) = 1 by construction. Rows without a face (tau0 <= 1) use s_j = s (column kept; the
                                   E surface is marked missing there by the face test of the tracer, unchanged).
Diagnostics per radius: g(0), int k ds, max |k + dg/ds| (relative), monotonicity and positivity of g, tau_es on the interpolated face, and the
heights of tau_es = 0.01, 0.1, 1, 10 against a direct vertical solve at that radius (one-zone H and tau0 interpolated as the tracer does, F0 and
Q from the radius; tools/science11_support.solve_bvp).

  python tools/science12_interp.py probe OUT.json CASE=MODEL.dat:MODEL.vprof:SPEC [...]
      SPEC: f=0.7 | skin=FS,TAU,Q,FB | skinrows=JSON (per-row f_skin from a /11 table json) | inner=R1,W,f | none
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_structure as ST  # noqa: E402
import science10_vertical as V  # noqa: E402
import science11_support as S  # noqa: E402

MODES = ("fixed", "aligned", "anchored")


def row_eval(arr, j, x, dx):
    """exp of the log-linear interpolation of row j of arr at x (zero beyond the table), vectorised in x."""
    f = x / dx
    i = np.floor(f).astype(int)
    out = np.zeros_like(x, dtype=float)
    ok = (i >= 0) & (i < arr.shape[1] - 1)
    ii, ff = i[ok], f[ok] - i[ok]
    out[ok] = np.exp(arr[j, ii] + ff * (arr[j, ii + 1] - arr[j, ii]))
    return out


def anchored_map(s, F, fj):
    """s_j and ds_j/ds for the anchored map (vectorised in s)."""
    s = np.asarray(s, float)
    if F <= 0 or fj <= 0:
        return s.copy(), np.ones_like(s)
    u = s / F
    below = u < 1
    sj = np.where(below, 0.0, s - F + fj)
    dj = np.ones_like(s)
    if fj >= F / 3:
        ub = u[below]
        sj[below] = s[below] + (fj - F) * (3 * ub * ub - 2 * ub ** 3)
        dj[below] = 1 + (fj - F) * 6 * ub * (1 - ub) / F
    else:
        sj[below] = s[below] * fj / F
        dj[below] = fj / F
    return sj, dj


def blend(rows, t, r, s, mode):
    """tau_v(s) / tau0(r) and k(s) (per unit s, / tau0(r)) at radius r for mode."""
    R = rows[:, 0]
    j = int(np.clip(np.searchsorted(R, r, side="right") - 1, 0, len(R) - 2))
    w = (r - R[j]) / (R[j + 1] - R[j])
    H = rows[j, 1] + w * (rows[j + 1, 1] - rows[j, 1])
    t0 = rows[j, 2] + w * (rows[j + 1, 2] - rows[j, 2])
    fc = rows[j, 3] + w * (rows[j + 1, 3] - rows[j, 3])
    F = fc / H
    dx = t["dx"]
    parts = []
    for q, wt in ((j, 1 - w), (j + 1, w)):
        fq = rows[q, 3] / rows[q, 1]
        both = rows[j, 3] > 0 and rows[j + 1, 3] > 0
        if mode == "fixed" or not both:
            sq, dq = s, np.ones_like(s)
        elif mode == "aligned":
            sq, dq = np.maximum(0.0, s - F + fq), np.ones_like(s)
        else:
            sq, dq = anchored_map(s, F, fq)
        g, k = row_eval(t["lg"], q, sq, dx), row_eval(t["lk"], q, sq, dx) * dq
        if mode == "fixed" or not both:
            parts.append((wt * g, wt * k))
        else:
            parts.append((wt * rows[q, 2] * g / t0, wt * rows[q, 2] * k / t0))
    g = parts[0][0] + parts[1][0]
    k = parts[0][1] + parts[1][1]
    return g, k, dict(j=j, w=w, H=H, tau0=t0, F=F)


def heights(s, g, tau0, taus=(0.01, 0.1, 1.0, 10.0)):
    tau = tau0 * g
    out = {}
    for tt in taus:
        idx = np.flatnonzero(tau >= tt)
        if not len(idx) or tt >= tau[0]:
            out[f"{tt:g}"] = None
            continue
        i = idx[-1]
        if i + 1 >= len(s):
            out[f"{tt:g}"] = float(s[i])
            continue
        a, b = math.log(tau[i]), math.log(max(tau[i + 1], 1e-300))
        out[f"{tt:g}"] = float(s[i] + (math.log(tt) - a) / (b - a) * (s[i + 1] - s[i])) if b != a else float(s[i])
    return out


def direct(r, rows, spec, n=6000):
    """Direct relaxation solve at radius r with the tracer's interpolated H and tau0; the support law evaluated at r."""
    R = rows[:, 0]
    j = int(np.clip(np.searchsorted(R, r, side="right") - 1, 0, len(R) - 2))
    w = (r - R[j]) / (R[j + 1] - R[j])
    H = rows[j, 1] + w * (rows[j + 1, 1] - rows[j, 1])
    t0 = rows[j, 2] + w * (rows[j + 1, 2] - rows[j, 2])
    a = V.annuli(np.array([r]), np.array([H]), np.array([t0]))
    base = S.solve_bvp(a, S.Support(1, 0.0), n=n)
    kind = spec.get("kind", "none")
    if kind == "none":
        sol = base
    else:
        if kind == "f":
            sup = S.Support(1, spec["f"])
        elif kind == "inner":
            wr = S.radial_weight(np.array([r]), inner=(spec["R1"], spec["W"]))
            sup = S.Support(1, spec["f"], w=wr)
        else:
            fs = spec["fs"] if kind == "skin" else float(np.interp(r, spec["r"], spec["fs_rows"]))
            sup = S.Support(1, f_body=spec.get("fb", 0.0), f_skin=fs, tau_t=np.array([spec["tau_t"]]), tau0=np.array([t0]), q=spec.get("q", 2.0))
        sol = S.solve_bvp(a, sup, n=n, guess=(base["zeta"], np.log(base["P"])), lam_steps=list(np.linspace(0.05, 1, 20)))
    mu, z = sol["mu"][:, 0], sol["zeta"][:, 0]
    s = z[::-1]
    g = mu[::-1]
    return s, g, t0, float(sol["residual"][0])


def parse(spec):
    if spec in ("", "none"):
        return {"kind": "none"}
    k, v = spec.split("=", 1)
    if k == "f":
        return {"kind": "f", "f": float(v)}
    if k == "skin":
        fs, tt, q, fb = (float(x) for x in v.split(","))
        return {"kind": "skin", "fs": fs, "tau_t": tt, "q": q, "fb": fb}
    if k == "skinrows":
        m = json.loads(Path(v).read_text(encoding="utf-8"))
        fs, tt, q, fb = m["spec"]["skin"]
        return {"kind": "skinrows", "fs_rows": np.array(m["support"]["f_skin"]), "r": np.array([d["r"] for d in m["rows"]]), "tau_t": tt, "q": q, "fb": fb}
    if k == "inner":
        R1, W, f = (float(x) for x in v.split(","))
        return {"kind": "inner", "R1": R1, "W": W, "f": f}
    raise ValueError(spec)


def probe_radii(rows):
    """Interval midpoints at the inner edge, the tau0 = 1 crossing, smooth rows, the radial transition and the outer edge, plus a sample
    of all intervals in 6-200 r_g."""
    R = rows[:, 0]
    mids = 0.5 * (R[1:] + R[:-1])
    disk = mids[(mids > 6) & (mids < 200)]
    want = [disk[0], disk[1], disk[2], disk[4]]
    cross = int(np.argmax(rows[:, 2] > 1))
    if 0 < cross < len(R):
        want.append(0.5 * (R[cross - 1] + R[cross]))
    for x in (8.1, 14.1, 20.0, 30.0, 40.0, 46.1, 50.0, 60.0, 100.0, 150.0, 199.0):
        want.append(disk[int(np.argmin(np.abs(disk - x)))])
    return sorted(set(float(v) for v in want))


def probe(out, cases, dense=True):
    res = {}
    for c in cases:
        name, rest = c.split("=", 1)
        dat, vprof, spec = rest.split(":", 2)
        rows = ST.read_model(dat)[1]
        t = ST.read_table(vprof)
        sp = parse(spec)
        cut = t["cut"]
        s = np.arange(0, cut, 2.5e-4)
        ent = {"radii": {}, "all_intervals": {}}
        for r in probe_radii(rows):
            e = {}
            ds, dg, dt0, dres = direct(r, rows, sp)
            e["direct"] = {"heights": heights(ds, dg, dt0), "residual": dres}
            for m in MODES:
                g, k, info = blend(rows, t, r, s, m)
                dgds = np.gradient(g, s)
                sel = (g > 1e-12) & (g < 1)
                cons = float(np.max(np.abs(k[sel] + dgds[sel]) / np.maximum(k[sel], 1e-300))) if sel.any() else None
                ik = float(np.trapezoid(k, s))
                fe = info["F"]
                tauE = float(info["tau0"] * np.interp(fe, s, g)) if fe > 0 else None
                hh = heights(s, g, info["tau0"])
                e[m] = {"g0": float(g[0]), "int_k": ik, "consistency_max_rel": cons, "monotone": bool(np.all(np.diff(g) <= 1e-15)),
                        "positive": bool(np.all(g >= 0) and np.all(k >= 0)), "tau_on_face": tauE, "heights": hh,
                        "dh_vs_direct": {kk: (None if (hh[kk] is None or e["direct"]["heights"][kk] is None) else hh[kk] - e["direct"]["heights"][kk]) for kk in hh}}
            e["info"] = {k_: float(v) for k_, v in info.items()}
            ent["radii"][f"{r:.6f}"] = e
            print(name, "%.4f" % r, " ".join("%s g0 %.5f ik %.5f tauE %s dh1 %s" % (m, e[m]["g0"], e[m]["int_k"], ("%.4f" % e[m]["tau_on_face"]) if e[m]["tau_on_face"] else "-",
                                                                     ("%+.4f" % e[m]["dh_vs_direct"]["1"]) if e[m]["dh_vs_direct"]["1"] is not None else "-") for m in MODES), flush=True)
        if dense:
            R = rows[:, 0]
            mids = 0.5 * (R[1:] + R[:-1])
            mids = mids[(mids > 6) & (mids < 200)]
            for m in MODES:
                g0, ik, te = [], [], []
                for r in mids:
                    g, k, info = blend(rows, t, r, s, m)
                    g0.append(g[0]), ik.append(np.trapezoid(k, s))
                    if info["F"] > 0:
                        te.append(info["tau0"] * np.interp(info["F"], s, g))
                g0, ik, te = map(np.array, (g0, ik, te))
                ent["all_intervals"][m] = {"n": int(len(mids)), "g0_range": [float(g0.min()), float(g0.max())], "int_k_range": [float(ik.min()), float(ik.max())],
                                           "tau_face_range": [float(te.min()), float(te.max())] if len(te) else None,
                                           "worst_g0_r": float(mids[int(np.argmax(np.abs(g0 - 1)))]), "worst_int_k_r": float(mids[int(np.argmax(np.abs(ik - 1)))])}
        res[name] = ent
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    return res


if __name__ == "__main__":
    if sys.argv[1] == "probe":
        probe(sys.argv[2], sys.argv[3:])
