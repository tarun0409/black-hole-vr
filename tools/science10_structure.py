"""SCIENCE-01/10 sections 1-2 outputs and the vertical-profile tables for the tracer (tools/science10/atmosphere10.cpp, vprof=).

  check OUT_DIR
      force check (analytic and numerical) at the rows nearest 8, 10, 14, 16, 20, 30, 40 r_g; cumulative force residuals of the Gaussian and
      of p = 1.5 and 3 (same column and RMS height) against column and height; the grey hydrostatic solution there for the baseline heating,
      the quadratic heating and the relativistic vertical gravity (one change at a time); mesh and top-boundary convergence; the second
      method; the isothermal gas-only test. Writes force_check.json, residuals.csv, solutions.json, annulus_profiles.csv, validation.json.
  table OUT_DIR NAME [--model M.dat] [--heating linear|quadratic] [--gravity newton|rel] [--gauss] [--outer R0,W] [--inner TAU,W]
      one profile table for every row of the model table: OUT_DIR/NAME.dat (the model table with the depth-one heights of the profile, H and
      tau0 unchanged), OUT_DIR/NAME.vprof (binary shapes) and OUT_DIR/NAME.json (per-row structure, validity and the shape check).
      --gauss writes the tabulated Gaussian control (erfc shapes, cutoff 9 as in /06). --outer R0,W and --inner TAU,W build labelled MIXED
      fallback tables: the old Gaussian beyond R0 (or where tau0 < TAU), joined by a smootherstep over W r_g (in tau0: a factor W).

Table format (little-endian): b"VPRF", int32 rows, int32 nx, float64 dx, float64 cut, float64 r[rows], then float64 arrays [rows][nx]
of ln g, ln k and kap on x = z/H = i dx, where g = tau_v/tau0 (column above, per one-sided column), k = -dg/dx (density shape) and
kap = -d2 ln k/dx2 (the chord curvature the tracer uses). H is the one-zone H of the row, kept as the comparison scale.
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_vertical as V  # noqa: E402

DX, XMAX, EPS_CUT = 5e-4, 10.0, 1e-12


def jsonable(x):
    if isinstance(x, dict):
        return {k: jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [jsonable(v) for v in x]
    if isinstance(x, np.ndarray):
        return [jsonable(v) for v in x.tolist()]
    if isinstance(x, (np.floating,)):
        return float(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


# ---------------------------------------------------------------- check
def check(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = V.model_rows()
    idx = V.nearest_rows(rows)
    sc = V.scenario()
    a = V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2], sc)
    fc = V.force_check(a)
    res = {"scenario": sc, "kappa_es": V.KAPPA, "mu": V.MU_MOL, "rows": [int(i) for i in idx], "annuli": {}}
    for j, i in enumerate(idx):
        res["annuli"][f"{a['r'][j]:.6f}"] = {
            "row": int(i), "r_rg": a["r"][j], "H_rg": a["H_rg"][j], "H_m": a["H"][j], "tau0": a["tau0"][j], "Sigma_kg_m2": a["Sigma"][j],
            "m0_kg_m2": a["m0"][j], "F0_W_m2": a["F0"][j], "T_eff_K": a["T_eff"][j], "Q_s2": a["Q"][j], "Q_rel_s2": a["Q_rel"][j],
            "Gamma": V.gamma_of(a)[j], "T0_K": fc["T0"][j], "W_Pa": fc["W"][j], "dP_rad_Pa": fc["dP_rad"][j], "P_g0_Pa": fc["P_g0"][j],
            "deficit": fc["deficit"][j], "deficit_numerical": fc["deficit_num"][j], "P_g0_over_W": fc["Pg0_over_W"][j],
            "dP_rad_over_W": fc["dPrad_over_W"][j]}
    (out / "force_check.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    # residuals of the analytic family
    lines = []
    for j, i in enumerate(idx):
        for p in (1.5, 2.0, 3.0):
            rp = V.residual_profile(a, j, p)
            take = np.unique(np.concatenate([np.searchsorted(rp["mu"], np.geomspace(1e-7, 1, 120)).clip(0, len(rp["mu"]) - 1),
                                             np.linspace(0, len(rp["mu"]) - 1, 80).astype(int)]))
            take = take[(rp["mu"][take] > 1e-30) & np.isfinite(rp["local"][take])]          # drop the underflowed far tail
            for k in take:
                lines.append((a["r"][j], p, rp["mu"][k], rp["x"][k], rp["mu"][k] * a["tau0"][j], rp["required_over_W"][k], rp["provided_over_W"][k],
                              rp["integrated"][k], rp["local"][k]))
    V.write_csv(out / "residuals.csv", ["r_rg", "p", "mu_column_fraction", "z_over_H", "tau_es", "required_over_W", "provided_over_W",
                                        "integrated_residual_over_W", "local_residual_per_unit_mu_over_QH"], lines)
    # solutions: baseline, quadratic heating, relativistic gravity
    sols, prof = {}, []
    for name, kw in {"baseline": {}, "quadratic": {"kind": "quadratic"}, "relativistic": {"gravity": "rel"}}.items():
        s = V.solve(a, n=6000, iters=70, **kw)
        D = V.derived(s, a)
        sols[name] = D
        for j in range(len(idx)):
            mu, z, rho, T = s["mu"][:, j], s["zeta"][:, j], s["rho"][:, j], s["T"][:, j]
            take = np.unique(np.concatenate([np.searchsorted(mu, np.geomspace(mu[0], 1, 200)).clip(0, len(mu) - 1), np.linspace(0, len(mu) - 1, 100).astype(int)]))
            for k in take:
                prof.append((name, a["r"][j], mu[k], mu[k] * a["tau0"][j], z[k], z[k] * a["H_rg"][j], rho[k], T[k], s["P"][k, j]))
    V.write_csv(out / "annulus_profiles.csv", ["model", "r_rg", "mu_column_fraction", "tau_es", "z_over_H", "z_rg", "rho_H_over_m0", "T_K",
                                               "P_gas_over_m0QH"], prof)
    gauss = {f"{a['r'][j]:.6f}": V.gaussian_heights(a["tau0"][j]) for j in range(len(idx))}
    tails = {}
    for j in range(len(idx)):
        tails[f"{a['r'][j]:.6f}"] = {}
        for p in (1.5, 2.0, 3.0):
            s_ = 1 / p
            aH = math.sqrt(math.gamma(s_) / math.gamma(3 * s_))
            hts = {}
            for t in (10.0, 1.0, 0.1, 0.01):
                q = t / a["tau0"][j]
                lo, hi = 0.0, 40.0
                for _ in range(200):
                    mid = 0.5 * (lo + hi)
                    lo, hi = (mid, hi) if V.gammaQ(s_, (mid / aH) ** p) > q else (lo, mid)
                hts[f"{t:g}"] = 0.5 * (lo + hi)
            cols = {f"above_{h:g}H": V.gammaQ(s_, (h / aH) ** p) for h in (1.0, 1.5, 2.0, 3.0, 3.5)}
            tails[f"{a['r'][j]:.6f}"][f"p{p:g}"] = {"heights_over_H": hts, "columns_above": cols, "rms_over_H": 1.0,
                                                    "mean_abs_over_H": aH * math.gamma(2 * s_) / math.gamma(s_)}
    (out / "solutions.json").write_text(json.dumps(jsonable({"solved": sols, "gaussian_heights": gauss, "analytic_family": tails}), indent=1),
                                        encoding="utf-8", newline="\n")
    # validation
    val = {"convergence": {}, "second_method": {}, "isothermal": {}, "balance": {}}
    for n, tt in ((3000, 1e-10), (6000, 1e-10), (12000, 1e-10), (6000, 1e-8), (6000, 1e-12)):
        s = V.solve(a, n=n, iters=70, tau_top=tt)
        val["convergence"][f"n{n}_top{tt:g}"] = [{"r": d["r"], "h_tau1": d["heights_over_H"]["1"], "h_tau0.01": d["heights_over_H"]["0.01"],
                                                 "rms": d["rms_over_H"], "top": d["top_over_H"]} for d in V.derived(s, a)]
        if n == 6000 and tt == 1e-10:
            # force balance and closure on the returned arrays
            for j in range(len(idx)):
                mu, z, P = s["mu"][:, j], s["zeta"][:, j], s["P"][:, j]
                dP = np.gradient(P, mu)
                f, _ = V.heating("linear")
                lhs = dP - (z - s["gamma"][j] * f(mu))
                dz = np.gradient(z, mu)
                rhs = dz + s["eps"][:, j] / P
                sel = (mu > 1e-6) & (mu < 1 - 1e-6)
                val["balance"][f"{a['r'][j]:.6f}"] = {"max_force_residual_over_QH": float(np.max(np.abs(lhs[sel]))),
                                                      "max_height_equation_relative": float(np.max(np.abs(rhs[sel] / dz[sel]))),
                                                      "column_end": float(mu[-1]), "zeta_mid": float(z[-1]), "dP_dmu_mid": float(dP[-1]),
                                                      "P_top_over_mu_top": float(P[0] / mu[0])}
    for j in range(len(idx)):
        z = V.solve_z(a, j, n=100000, iters=60)
        mu, zz = z["mu"], z["zeta"]
        h1 = float(np.interp(math.log(1 / a["tau0"][j]), np.log(mu[::-1]), zz[::-1]))
        val["second_method"][f"{a['r'][j]:.6f}"] = {"h_tau1": h1, "rms": math.sqrt(-np.trapezoid(zz ** 2, mu)), "P_mid": z["P_c"]}
    s = V.solve(a, radiation=False, isothermal=3e4, n=6000, iters=70)
    for j in range(len(idx)):
        sub = {k: (v[j] if isinstance(v, np.ndarray) else v) for k, v in a.items()}
        e = float(V.eps_of(sub, 0.5, isothermal=3e4))
        mu, z = s["mu"][:, j], s["zeta"][:, j]
        an = np.array([math.erfc(x / math.sqrt(2 * e)) for x in z])
        sel = mu > 1e-8
        val["isothermal"][f"{a['r'][j]:.6f}"] = {"eps": e, "max_rel_error_vs_erfc": float(np.max(np.abs(mu[sel] / an[sel] - 1)))}
    (out / "validation.json").write_text(json.dumps(jsonable(val), indent=1), encoding="utf-8", newline="\n")
    return res, sols, val


# ---------------------------------------------------------------- tables
def smoother(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def shapes_from_solution(s, j, x):
    """ln g and ln k on x for solved annulus j: interpolated inside, the exact isothermal tail above the top column."""
    mu, z, rho = s["mu"][:, j], s["zeta"][:, j], s["rho"][:, j]
    zt, mut, epst = z[0], mu[0], s["eps"][0, j]
    gf = s["gamma"][j] * (1 - mut if s["kind"] == "linear" else 1 - mut * mut)
    lg = np.empty_like(x)
    lk = np.empty_like(x)
    ins = x <= zt
    lg[ins] = np.interp(x[ins], z[::-1], np.log(mu[::-1]))
    lk[ins] = np.interp(x[ins], z[::-1], np.log(rho[::-1]))
    y = (x[~ins] - gf) / math.sqrt(2 * epst)
    yt = (zt - gf) / math.sqrt(2 * epst)
    lerfc = lambda v: np.log(V.erfcx(np.atleast_1d(v))) - np.atleast_1d(v) ** 2
    lg[~ins] = math.log(mut) + lerfc(y) - lerfc(yt)
    # density of the tail: -d mu/dzeta = mu_t (2/sqrt(pi)) exp(-y^2)/(sqrt(2 eps) erfc(y_t))
    lk[~ins] = math.log(mut) + math.log(2 / math.sqrt(math.pi)) - y ** 2 - 0.5 * math.log(2 * epst) - lerfc(yt)
    return lg, lk


def gauss_shapes(x):
    lg = np.log(np.maximum(np.array([math.erfc(v / math.sqrt(2)) for v in x]), 1e-300))
    lk = math.log(math.sqrt(2 / math.pi)) - 0.5 * x * x
    return lg, lk


def curvature(lk, dx):
    kap = np.zeros_like(lk)
    kap[1:-1] = -(lk[2:] - 2 * lk[1:-1] + lk[:-2]) / dx ** 2
    return np.clip(kap, 0.0, 1e7)


def face_of(lg, x, tau0):
    if tau0 <= 1:
        return 0.0
    target = -math.log(tau0)
    k = int(np.searchsorted(-lg, -target))                               # lg decreasing
    k = min(max(k, 1), len(x) - 1)
    return float(x[k - 1] + (target - lg[k - 1]) / (lg[k] - lg[k - 1]) * (x[k] - x[k - 1]))


def read_model(path):
    lines = Path(path).read_text().splitlines()
    n = int(lines[0].split()[0])
    rows = np.array([[float(v) for v in ln.split()] for ln in lines[1:1 + n]])
    return lines[0], rows, lines[1 + n:]


def write_model(path, header, rows, tail):
    with open(path, "w", newline="\n") as f:
        f.write(header + "\n")
        for r in rows:
            f.write(" ".join("%.17g" % v for v in r) + "\n")
        f.write("\n".join(tail) + "\n")


def write_table(path, r, lg, lk, kap, cut):
    with open(path, "wb") as f:
        f.write(b"VPRF")
        f.write(struct.pack("<ii", len(r), lg.shape[1]))
        f.write(struct.pack("<dd", DX, cut))
        f.write(np.asarray(r, "<f8").tobytes())
        for arr in (lg, lk, kap):
            f.write(np.ascontiguousarray(arr, "<f8").tobytes())


def read_table(path):
    b = Path(path).read_bytes()
    assert b[:4] == b"VPRF"
    n, nx = struct.unpack("<ii", b[4:12])
    dx, cut = struct.unpack("<dd", b[12:28])
    o = 28
    r = np.frombuffer(b, "<f8", n, o)
    o += 8 * n
    arrs = []
    for _ in range(3):
        arrs.append(np.frombuffer(b, "<f8", n * nx, o).reshape(n, nx))
        o += 8 * n * nx
    return dict(r=r, dx=dx, cut=cut, lg=arrs[0], lk=arrs[1], kap=arrs[2])


def table(out, name, model=V.MODEL, heating="linear", gravity="newton", gauss=False, outer=None, inner=None, n=6000):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    header, rows, tail = read_model(model)
    x = np.arange(0, XMAX + DX / 2, DX)
    nr = len(rows)
    lg = np.empty((nr, len(x)))
    lk = np.empty((nr, len(x)))
    meta = {"name": name, "model": str(Path(model).name), "heating": heating, "gravity": gravity, "gauss": gauss, "outer": outer, "inner": inner,
            "dx": DX, "xmax": XMAX, "rows": []}
    G = gauss_shapes(x)
    if gauss:
        lg[:] = G[0]
        lk[:] = G[1]
        cut = 9.0
        derived = None
    else:
        a = V.annuli(rows[:, 0], rows[:, 1], rows[:, 2])
        s = V.solve(a, kind=heating, gravity=gravity, n=n, iters=70)
        derived = V.derived(s, a)
        for j in range(nr):
            lg[j], lk[j] = shapes_from_solution(s, j, x)
        w = np.ones(nr)
        if outer:
            r0, wd = outer
            w = np.minimum(w, 1 - smoother((rows[:, 0] - r0) / wd))
        if inner:
            t0, fac = inner
            w = np.minimum(w, smoother(np.log(np.maximum(rows[:, 2], 1e-30) / t0) / math.log(fac)))
        meta["solved_weight"] = w.tolist()
        mixed = w < 1
        if mixed.any():
            gg, kk = np.exp(G[0]), np.exp(G[1])
            for j in np.flatnonzero(mixed):
                g = w[j] * np.exp(lg[j]) + (1 - w[j]) * gg
                k = w[j] * np.exp(lk[j]) + (1 - w[j]) * kk
                lg[j], lk[j] = np.log(np.maximum(g, 1e-300)), np.log(np.maximum(k, 1e-300))
            meta["MIXED"] = "fallback sensitivity: not a fully solved disk"
        cut = 0.0
        for j in range(nr):
            ok = np.flatnonzero(rows[j, 2] * np.exp(lg[j]) >= EPS_CUT)
            if len(ok):
                cut = max(cut, float(x[ok[-1]]) + 0.05)
        cut = min(cut, XMAX - 0.01)
    lg = np.maximum(lg, -690.0)
    lk = np.maximum(lk, -690.0)
    kap = np.array([curvature(v, DX) for v in lk])
    # the shape check: int_x^inf k dx' against g (trapezoid on the table), relative where g > 1e-12
    errs = []
    for j in range(nr):
        k = np.exp(lk[j])
        tail_int = np.concatenate([np.cumsum(0.5 * (k[1:] + k[:-1])[::-1] * DX)[::-1], [0.0]])
        g = np.exp(lg[j])
        sel = g > 1e-9
        errs.append(float(np.max(np.abs(tail_int[sel] / g[sel] - 1))))
    faces = np.array([face_of(lg[j], x, rows[j, 2]) * rows[j, 1] for j in range(nr)])
    new = rows.copy()
    new[:, 3] = faces
    write_model(out / f"{name}.dat", header, new, tail)
    write_table(out / f"{name}.vprof", rows[:, 0], lg, lk, kap, cut)
    meta.update(cut=cut, shape_check_max=max(errs), shape_check_by_row=errs, face_rg=faces.tolist(), face_over_H=(faces / rows[:, 1]).tolist(),
                gaussian_face_rg=rows[:, 3].tolist())
    if derived:
        meta["rows"] = derived
    (out / f"{name}.json").write_text(json.dumps(jsonable(meta), indent=1), encoding="utf-8", newline="\n")
    return meta


def rms_gaussian(out, name, solved_json, model=V.MODEL):
    """RMS-matched Gaussian control: the Gaussian (p = 2, /09 arithmetic) with each row's H replaced by the solved profile's RMS height;
    tau0 unchanged; the depth-one face recomputed for the new H. Run with the /09 tracer path (no vprof)."""
    header, rows, tail = read_model(model)
    meta = json.loads(Path(solved_json).read_text(encoding="utf-8"))
    rms = np.array([d["rms_over_H"] for d in meta["rows"]])
    new = rows.copy()
    new[:, 1] = rows[:, 1] * rms
    x1 = []
    for t in rows[:, 2]:
        h = V.gaussian_heights(t)["1"]
        x1.append(h if h is not None else 0.0)
    new[:, 3] = np.array(x1) * new[:, 1]
    write_model(Path(out) / f"{name}.dat", header, new, tail)
    return {"rows": len(new), "rms_over_H_range": [float(rms.min()), float(rms.max())]}


def main(argv):
    if argv[0] == "rmsgauss":
        print(rms_gaussian(*argv[1:4]))
        return
    if argv[0] == "check":
        check(argv[1])
    elif argv[0] == "table":
        out, name, rest = argv[1], argv[2], argv[3:]
        kw = {}
        i = 0
        while i < len(rest):
            k = rest[i]
            if k == "--gauss":
                kw["gauss"] = True
                i += 1
                continue
            v = rest[i + 1]
            if k == "--model":
                kw["model"] = v
            elif k == "--heating":
                kw["heating"] = v
            elif k == "--gravity":
                kw["gravity"] = v
            elif k == "--outer":
                kw["outer"] = tuple(float(q) for q in v.split(","))
            elif k == "--inner":
                kw["inner"] = tuple(float(q) for q in v.split(","))
            else:
                raise SystemExit("unknown option " + k)
            i += 2
        m = table(out, name, **kw)
        print(name, "cut", m["cut"], "shape check", "%.2e" % m["shape_check_max"], "MIXED" if "MIXED" in m else "")


if __name__ == "__main__":
    main(sys.argv[1:])
