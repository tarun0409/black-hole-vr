"""SCIENCE-01/09 disk-edge interventions as model tables for the /09 tracer (tools/science09/atmosphere09.cpp).

The /06 table (tools/data/science06/model.dat: rho, H, tau_es0, Gaussian depth-one height, tau_ff0 per row, then the spectral table) is
changed only inside the named bands; every other row is copied exactly.

  taper     the scattering column multiplied by T(rho), a monotone C2 ramp (smootherstep 6x^5 - 15x^4 + 10x^3) from 0 at the edge to 1 at
            the band's far side: inner band 6 <= rho <= 6 + wi, outer band 200 - wo <= rho <= 200. H, tau_ff0 and the prescribed temperature
            (the tracer's flux law) are unchanged; the depth-one height is recomputed from the tapered column, z1 = sqrt 2 H erfc^-1(1/tau0)
            where tau0 >= 1 and 0 where tau0 < 1 (no E face; V keeps the thin gas). Inside each band the table is resampled on a fine grid
            (H and tau_ff0 interpolated linearly, as the tracer does, the column interpolated linearly and then tapered) and the radius where
            the tapered column crosses 1 is inserted as a row with zero face, so the E locus ends exactly there.
  removed   the removed one-sided column, int tau0 (1 - T) rho drho (an area-weighted column), and the sharp displacement d with the same
            removed column: int_6^(6+d) tau0 rho drho, or int_(200-d)^200 tau0 rho drho (the sharp control uses the tracer's rin/rout)
  refine    the table recomputed from the /05 height model (tools/science05_height_model.py's physics: light02_scenario.vertical, last root)
            on the original radii plus the geometric midpoints between them (a genuine radial refinement; rows are not interpolated)
  profile   the column and depth-one height before and after, on a fixed radius grid, for the report

Usage: python tools/science09_edges.py taper OUT.dat WI WO [BASE.dat]
       python tools/science09_edges.py refine OUT.dat
       python tools/science09_edges.py describe OUT.json WI[,WI..] WO[,WO..]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
INNER, OUTER = 6.0, 200.0
FINE = 400


def read(path=MODEL):
    lines = Path(path).read_text().split("\n")
    n = int(lines[0].split()[0])
    rows = np.array([[float(t) for t in l.split()] for l in lines[1:n + 1]])
    return {"header": lines[0], "rows": rows, "tail": "\n".join(lines[n + 1:])}


def write(m, path):
    rows = m["rows"]
    head = "%d %s" % (len(rows), m["header"].split()[1])
    body = "\n".join(" ".join("%.17g" % v for v in r) for r in rows)
    Path(path).write_text(head + "\n" + body + "\n" + m["tail"], newline="\n")


def erfcinv(y):
    lo, hi = 0.0, 30.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if math.erfc(mid) > y else (lo, mid)
    return 0.5 * (lo + hi)


def face(H, tau0):
    return math.sqrt(2) * erfcinv(1 / tau0) * H if tau0 > 1 else 0.0


def ramp(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def taper_of(rho, wi, wo):
    t = np.ones_like(np.asarray(rho, float))
    if wi > 0:
        t = t * ramp((np.asarray(rho) - INNER) / wi)
    if wo > 0:
        t = t * ramp((OUTER - np.asarray(rho)) / wo)
    return t


def column(rows, rho):
    return np.interp(rho, rows[:, 0], rows[:, 2])


def taper(m, wi, wo):
    rows = m["rows"]
    r = rows[:, 0]
    bands = []
    if wi > 0:
        bands.append((INNER, INNER + wi))
    if wo > 0:
        bands.append((OUTER - wo, OUTER))
    keep = np.ones(len(r), bool)
    for a, b in bands:
        keep &= ~((r >= a) & (r <= b))
    new = [rows[i].copy() for i in np.flatnonzero(keep)]
    for a, b in bands:
        # dense near the zero end (the column and depth-one height change fastest there) plus uniform
        q = np.linspace(0, 1, FINE + 1) ** 3
        g = np.unique(np.concatenate([a + (b - a) * q if a == INNER else b - (b - a) * q, np.linspace(a, b, FINE + 1)]))
        if a == INNER:
            g = g[g >= r[0]]                       # the table starts at 6.0001
        g = np.unique(np.concatenate([g, r[(r >= a) & (r <= b)]]))
        tau = column(rows, g) * taper_of(g, wi, wo)
        # where the tapered column crosses 1 (bisection between grid points)
        ones = []
        for k in np.flatnonzero((tau[:-1] - 1) * (tau[1:] - 1) < 0):
            lo, hi = g[k], g[k + 1]
            f = lambda x: column(rows, x) * taper_of(x, wi, wo) - 1
            for _ in range(200):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if f(mid) * f(lo) > 0 else (lo, mid)
            g = np.append(g, 0.5 * (lo + hi))
            ones.append(0.5 * (lo + hi))
        g = np.unique(g)
        tau = column(rows, g) * taper_of(g, wi, wo)
        H = np.interp(g, r, rows[:, 1])
        ff = np.interp(g, r, rows[:, 4])
        for x, h, t, q in zip(g, H, tau, ff):
            t = 1.0 if any(x == o for o in ones) else t
            new.append(np.array([x, h, t, face(h, t), q]))
    new = np.array(sorted(new, key=lambda v: v[0]))
    assert np.all(np.diff(new[:, 0]) > 0)
    return {"header": m["header"], "rows": new, "tail": m["tail"]}


def removed(m, wi=0.0, wo=0.0):
    """Removed area-weighted column of the taper and the sharp displacement with the same removed column."""
    rows = m["rows"]
    out = {}
    for side, w in (("inner", wi), ("outer", wo)):
        if w <= 0:
            continue
        a, b = (INNER, INNER + w) if side == "inner" else (OUTER - w, OUTER)
        x = np.linspace(max(a, rows[0, 0]), b, 200001)
        t = taper_of(x, wi if side == "inner" else 0, wo if side == "outer" else 0)
        col = column(rows, x)
        rem = np.trapezoid(col * (1 - t) * x, x)
        # sharp displacement d with the same removed column
        xs = np.linspace(rows[0, 0], INNER + 3 * w, 400001) if side == "inner" else np.linspace(OUTER, OUTER - 3 * w, 400001)
        c = column(rows, xs) * xs
        cum = np.concatenate([[0.0], np.cumsum(0.5 * (c[1:] + c[:-1]) * np.abs(np.diff(xs)))])
        d = float(np.interp(rem, cum, np.abs(xs - (INNER if side == "inner" else OUTER))))
        out[side] = {"width": w, "removed_column": float(rem), "displacement": d, "removed_fraction_of_band": float(rem / np.trapezoid(col * x, x))}
    return out


def refine(out):
    """A genuinely finer table from the /05 height model at the original radii and their geometric midpoints."""
    sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
    import light02_scenario as LS
    from journey01_disk import M, scenario
    sys.path.insert(0, str(ROOT / "tools" / "science06"))
    m = read()
    r0 = m["rows"][:, 0]
    rho = np.unique(np.concatenate([r0, np.sqrt(r0[1:] * r0[:-1])]))
    sc = scenario()
    flux = LS.pt_closed(rho) * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2
    rows = []
    for x, f in zip(rho, flux):
        v = LS.vertical(M, float(x), float(f)) if f > 0 else []
        if not v:
            raise RuntimeError("no vertical solution at %r" % x)
        d = v[-1]
        h = d["H_over_r"] * x
        tes = d["tau_es"]
        tff = (-tes + math.sqrt(tes * tes + 4 * d["tau_eff"] ** 2)) / 2
        rows.append([x, h, tes, face(h, tes), tff])
    rows = np.array(rows)
    # the original radii must reproduce the shipped table (same physics)
    idx = np.searchsorted(rho, r0)
    dev = float(np.max(np.abs(rows[idx, 1:4] / np.where(m["rows"][:, 1:4] != 0, m["rows"][:, 1:4], 1) - 1) * (m["rows"][:, 1:4] != 0)))
    write({"header": m["header"], "rows": rows, "tail": m["tail"]}, out)
    return {"rows": len(rows), "max_rel_dev_at_original_radii": dev}


def describe(out, wis, wos):
    m = read()
    rows = m["rows"]
    res = {"inner": {}, "outer": {}}
    for side, ws in (("inner", wis), ("outer", wos)):
        for w in ws:
            t = taper(m, w if side == "inner" else 0, w if side == "outer" else 0)
            r = t["rows"]
            a, b = (INNER, INNER + w) if side == "inner" else (OUTER - w, OUTER)
            x = np.linspace(a, b, 11)
            x[0] = max(x[0], rows[0, 0])
            H = np.interp(x, rows[:, 0], rows[:, 1])
            res[side]["%g" % w] = {
                "width_rg": w, "width_over_H": float(w / np.interp(b if side == "inner" else a, rows[:, 0], rows[:, 1])),
                "rho": x.tolist(), "T": taper_of(x, w if side == "inner" else 0, w if side == "outer" else 0).tolist(),
                "tau0_before": column(rows, x).tolist(), "tau0_after": np.interp(x, r[:, 0], r[:, 2]).tolist(),
                "face_before": np.interp(x, rows[:, 0], rows[:, 3]).tolist(), "face_after": np.interp(x, r[:, 0], r[:, 3]).tolist(),
                "face_over_H_before": (np.interp(x, rows[:, 0], rows[:, 3]) / H).tolist(), "face_over_H_after": (np.interp(x, r[:, 0], r[:, 3]) / H).tolist(),
                "tau1_radius": float(r[np.flatnonzero(r[:, 2] == 1.0)[0], 0]) if (r[:, 2] == 1.0).any() else None,
                **removed(m, w if side == "inner" else 0, w if side == "outer" else 0)[side]}
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    return res


if __name__ == "__main__":
    c = sys.argv[1]
    if c == "taper":
        t = taper(read(sys.argv[5]) if len(sys.argv) > 5 else read(), float(sys.argv[3]), float(sys.argv[4]))
        write(t, sys.argv[2])
        print(len(t["rows"]), "rows")
    elif c == "refine":
        print(refine(sys.argv[2]))
    elif c == "describe":
        r = describe(sys.argv[2], [float(x) for x in sys.argv[3].split(",")], [float(x) for x in sys.argv[4].split(",")])
        for side in r:
            for w, v in r[side].items():
                print(side, w, "w/H %.1f" % v["width_over_H"], "d %.4f" % v["displacement"], "removed frac %.3f" % v["removed_fraction_of_band"], "tau=1 at", v["tau1_radius"])
