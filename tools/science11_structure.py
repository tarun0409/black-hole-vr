"""SCIENCE-01/11 sections 1-2: inversion of the old profiles, forward solutions with an added force fraction, validation and tracer tables.

  invert OUT_DIR
      required extra acceleration and pressure for the Gaussian, p = 1.5 and p = 3 at the rows nearest 8, 10, 14, 16, 20, 30, 40, 100, 150,
      190 r_g (analytic and numerical), the manufactured check (forward solve with the Gaussian's own required force recovers the Gaussian),
      writes inversion.json and force_budget.csv (compact).
  forward OUT_DIR
      the support cases (constant fractions, depth-dependent laws) at the ten annuli: heights, RMS, density gradient, columns above, the
      extra-pressure budget and validity; mesh and top-boundary convergence and the second method; writes forward.json, forward_profiles.csv,
      validation11.json.
  table OUT_DIR NAME [--f F] [--skin FS,TAU_T,Q,FB] [--inner R1,W] [--outer R1,W] [--gravity rel] [--fskin-from JSON] [--xmax X] [--n MESH]
      one tracer table for every model row (format of tools/science10_structure.py: NAME.dat, NAME.vprof, NAME.json).
      --fskin-from takes a per-row f_skin (match output) for the skin law.
  match OUT_DIR NAME TARGET.json --skin FS0,TAU_T,Q,FB [...]
      per row, the f_skin of the skin law whose depth-one height equals the target table's (bisection), then the table.
  hgauss OUT_DIR NAME TARGET.json
      the Gaussian control (the /09 analytic path, p = 2) whose depth-one height equals the target's on every row: H' = face/x1(tau0).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_vertical as V  # noqa: E402
import science10_structure as ST  # noqa: E402
import science11_support as S  # noqa: E402

RADII11 = (8.0, 10.0, 14.0, 16.0, 20.0, 30.0, 40.0, 100.0, 150.0, 190.0)
EPS_CUT = 1e-12
jsonable = ST.jsonable


def annuli_at(radii=RADII11):
    rows = V.model_rows()
    idx = V.nearest_rows(rows, radii)
    return rows, idx, V.annuli(rows[idx, 0], rows[idx, 1], rows[idx, 2])


def support_for(a, spec):
    """Support object for the annuli in a from a spec dict: f, skin (fs, tau_t, q, fb), inner/outer (R1, W), fskin (per-annulus array)."""
    n = len(a["r"])
    w = S.radial_weight(a["r"], spec.get("inner"), spec.get("outer"))
    if "skin" in spec:
        fs, tt, q, fb = spec["skin"]
        if spec.get("fskin") is not None:
            fs = np.asarray(spec["fskin"], float)
        return S.Support(n, f_body=fb, f_skin=fs, tau_t=np.full(n, tt), tau0=a["tau0"], q=q, w=w)
    return S.Support(n, f_body=spec.get("f", 0.0), w=w)


LAM = list(np.linspace(0.05, 1.0, 20))


def solve_case(a, spec, gravity="newton", n=6000, tau_top=1e-10, base=None, guess=None, lam=None, spec0=None):
    """The decisive solution for a support spec: relaxation (S.solve_bvp) continued in the support amplitude from the f = 0 solution
    (base, computed if not given) or from a supplied guess."""
    if base is None:
        base = S.solve_bvp(a, S.Support(len(a["r"]), 0.0), gravity=gravity, n=n, tau_top=tau_top)
    sup = support_for(a, spec)
    if np.all(sup.fmax() == 0):
        return base
    g = guess if guess is not None else (base["zeta"], np.log(base["P"]))
    sup0 = support_for(a, spec0) if (guess is not None and spec0 is not None) else None
    steps = lam if lam is not None else (LAM if guess is None else list(np.linspace(0.2, 1.0, 5)))
    return S.solve_bvp(a, sup, gravity=gravity, n=n, tau_top=tau_top, guess=g, lam_steps=steps, sup0=sup0)


# ---------------------------------------------------------------- section 1
def invert(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows, idx, a = annuli_at()
    res, lines = {"annuli": {}}, []
    for j in range(len(idx)):
        a1 = {k: (v[j] if isinstance(v, np.ndarray) else v) for k, v in a.items()}
        key = f"{a['r'][j]:.6f}"
        res["annuli"][key] = {"row": int(idx[j]), "tau0": float(a["tau0"][j]), "gamma": float(V.gamma_of(a1)),
                              "eps_mid": float(V.eps_of(a1, 1.0)), "eps_top": float(V.eps_of(a1, 0.0))}
        for p in (1.5, 2.0, 3.0):
            R = S.inversion(a1, p, n=200001)
            arr = R.pop("arrays")
            res["annuli"][key][f"p{p:g}"] = R
            take = np.unique(np.concatenate([np.searchsorted(arr["mu"], np.geomspace(max(arr["mu"][1], 1e-14), 1, 90)).clip(0, len(arr["mu"]) - 1),
                                             np.linspace(0, len(arr["mu"]) - 1, 30).astype(int)]))
            for k in take:
                x = arr["x"][k]
                lines.append((a["r"][j], p, arr["mu"][k], arr["mu"][k] * a["tau0"][j], x, arr["a_req"][k], arr["a_req"][k] / x if x > 1e-9 else "",
                              arr["p_x"][k], arr["p_g"][k], arr["weight"][k]))
    V.write_csv(out / "force_budget.csv", ["r_rg", "p", "mu", "tau_es", "x_over_H", "a_req_over_QH", "a_req_over_x", "p_x_over_m0QH",
                                           "p_g_over_m0QH", "weight_above_over_m0QH"], lines)
    # manufactured check. Full shooting with the Gaussian's own required fraction f(mu) = a_req/x (tabulated in ln mu) recovers the
    # Gaussian only where the problem is well conditioned; local integrations from the exact Gaussian state measure the recovery and the
    # amplification of a perturbation (the growing mode of the vertical equations).
    man = {}
    for j in range(len(idx)):
        a1 = {k: (v[j] if isinstance(v, np.ndarray) else v) for k, v in a.items()}
        for p in (2.0, 3.0):
            R = S.inversion(a1, p, n=200001)
            arr = R["arrays"]
            sel = arr["x"] > 1e-6
            lm, fv = np.log(arr["mu"][sel]), arr["a_req"][sel] / arr["x"][sel]
            order = np.argsort(lm)
            sup = S.Support(1, table=(lm[order], fv[order]))
            m1 = 1 / a["tau0"][j]
            ent = {"h_tau1_profile": float(S.x_of_mu(p, [m1])[0]), "local": {}}
            aj = S.subset(a, [j])
            sol = S.solve_f(aj, sup, n=12000, iters=80)
            mu, z = sol["mu"][:, 0], sol["zeta"][:, 0]
            ent["shooting"] = {"h_tau1": float(np.interp(math.log(m1), np.log(mu), z)), "zeta_mid_residual": float(sol["zeta_mid"][0])}
            b0 = S.solve_bvp(aj, S.Support(1, 0.0), n=6000)
            sol = S.solve_bvp(aj, sup, n=6000, guess=(b0["zeta"], np.log(b0["P"])), lam_steps=LAM)
            mu, z = sol["mu"][:, 0], sol["zeta"][:, 0]
            sel_ = mu * a["tau0"][j] >= 1e-3
            xp = np.array([S.x_of_mu(p, [m])[0] for m in mu[sel_][::100]])
            ent["relaxation"] = {"h_tau1": float(np.interp(math.log(m1), np.log(mu), z)), "residual": float(sol["residual"][0]),
                                 "max_abs_dx_tau_ge_1e-3": float(np.max(np.abs(z[sel_][::100] - xp))), "balance": S.balance(sol, 0)}
            for m0_ in (0.5, 0.1, 0.01, 10 * m1):
                ent["local"][f"{m0_ * a['tau0'][j]:.4g}"] = local_recovery(a1, p, sup, m0_, m1, n=4000)
            man[f"{a['r'][j]:.6f}/p{p:g}"] = ent
    res["manufactured"] = man
    (out / "inversion.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


def local_recovery(a1, p, sup, mu_start, mu_end, n=20000, rel=1e-8):
    """Integrate dx/dmu = -eps/p_g, dp_g/dmu = (1 - f) x - Gamma (1 - mu) in ln mu from the exact profile state at mu_start to mu_end
    (RK4, either direction); the height error at mu_end, and the change caused by a relative perturbation rel of the starting pressure."""
    gam = float(V.gamma_of(a1))
    s0, s1 = math.log(mu_start), math.log(mu_end)

    def run(pfac):
        x0 = float(S.x_of_mu(p, [mu_start])[0])
        r0 = S.required(a1, p, np.array([x0]))
        z, P = x0, float(r0["p_g"][0]) * pfac
        h = (s1 - s0) / n
        sv = s0

        def rhs(sv, z, P):
            m = math.exp(sv)
            e = float(V.eps_of(a1, m))
            fv = float(sup(np.array([m]))[0])
            return m * (-e / P), m * ((1 - fv) * z - gam * (1 - m))
        for _ in range(n):
            k1 = rhs(sv, z, P)
            k2 = rhs(sv + h / 2, z + h / 2 * k1[0], P + h / 2 * k1[1])
            k3 = rhs(sv + h / 2, z + h / 2 * k2[0], P + h / 2 * k2[1])
            k4 = rhs(sv + h, z + h * k3[0], P + h * k3[1])
            z += h / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            P += h / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            sv += h
            if not (P > 0 and math.isfinite(z)):
                return float("nan")
        return z
    xe = float(S.x_of_mu(p, [mu_end])[0])
    z0, z1 = run(1.0), run(1.0 + rel)
    return {"x_profile": xe, "x_forward": z0, "error": z0 - xe, "amplification_dx_per_dlnP": (z1 - z0) / rel}


# ---------------------------------------------------------------- section 2 at the annuli
CASES = {
    "f0": {"f": 0.0}, "f10": {"f": 0.10}, "f25": {"f": 0.25}, "f40": {"f": 0.40}, "f50": {"f": 0.50}, "f60": {"f": 0.60}, "f65": {"f": 0.65},
    "f70": {"f": 0.70}, "f72": {"f": 0.72}, "f75": {"f": 0.75}, "f80": {"f": 0.80},
    "skin70-t10": {"skin": (0.70, 10.0, 2.0, 0.0)}, "skin70-t3": {"skin": (0.70, 3.0, 2.0, 0.0)}, "skin70-t100": {"skin": (0.70, 100.0, 2.0, 0.0)},
    "skin70-t10-q4": {"skin": (0.70, 10.0, 4.0, 0.0)}, "skin70-t10-b25": {"skin": (0.70, 10.0, 2.0, 0.25)},
    "skin50-t10": {"skin": (0.50, 10.0, 2.0, 0.0)}, "body70-skin0": {"skin": (0.0, 10.0, 2.0, 0.70)},
}


def forward(out, cases=None, n=6000):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows, idx, a = annuli_at()
    res, prof = {}, []
    base = S.solve_bvp(a, S.Support(len(idx), 0.0), n=n)
    for name, spec in (cases or CASES).items():
        sol = solve_case(a, spec, n=n, base=base)
        D = S.derived_f(sol, a)
        res[name] = {"spec": spec, "rows": D, "max_residual": float(np.max(sol["residual"])), "failed": int(np.sum(sol["failed"]))}
        for j in range(len(idx)):
            mu, z, rho, F, px, P = (sol[k][:, j] for k in ("mu", "zeta", "rho", "F", "p_x", "P"))
            take = np.unique(np.concatenate([np.searchsorted(mu, np.geomspace(mu[0], 1, 120)).clip(0, len(mu) - 1), np.linspace(0, len(mu) - 1, 40).astype(int)]))
            for k in take:
                prof.append((name, a["r"][j], mu[k], mu[k] * a["tau0"][j], z[k], rho[k], P[k], F[k], px[k]))
        print(name, " ".join("%.0f:%.3f" % (d["r"], d["heights_over_H"]["1"] or -1) for d in D), flush=True)
    V.write_csv(out / "forward_profiles.csv", ["case", "r_rg", "mu", "tau_es", "z_over_H", "rho_H_over_m0", "p_g_over_m0QH", "f", "p_x_over_m0QH"], prof)
    (out / "forward.json").write_text(json.dumps(jsonable(res), indent=1), encoding="utf-8", newline="\n")
    return res


def validate(out):
    """Mesh and top-boundary convergence of the relaxation for the decisive laws; the shooting solution (the /10 method) as the second
    method, with its midplane residual (it cannot reach the root where the growing mode exceeds double precision)."""
    out = Path(out)
    rows, idx, a = annuli_at()
    val = {"convergence": {}, "second_method": {}}
    for name in ("f0", "f50", "f70", "skin70-t10", "skin70-t100"):
        val["convergence"][name] = {}
        for n, tt in ((3000, 1e-10), (6000, 1e-10), (12000, 1e-10), (6000, 1e-8), (6000, 1e-12)):
            sol = solve_case(a, CASES[name], n=n, tau_top=tt)
            val["convergence"][name][f"n{n}_top{tt:g}"] = [{"r": d["r"], "h_tau1": d["heights_over_H"]["1"], "h_tau0.01": d["heights_over_H"]["0.01"],
                                                           "rms": d["rms_over_H"], "top": d["top_over_H"], "p_x_mid": d["p_x_mid"],
                                                           "residual": float(sol["residual"][j])} for j, d in enumerate(S.derived_f(sol, a))]
            print("conv", name, n, tt, flush=True)
        sh = S.solve_f(a, support_for(a, CASES[name]), n=6000, iters=70)
        val["second_method"][name] = [{"r": d["r"], "h_tau1": d["heights_over_H"]["1"], "rms": d["rms_over_H"], "zeta_mid_residual": d["zeta_mid_residual"]}
                                      for d in V.derived(sh, a)]
    (out / "validation11.json").write_text(json.dumps(jsonable(val), indent=1), encoding="utf-8", newline="\n")
    return val


# ---------------------------------------------------------------- tables
def shapes_f(s, j, x):
    """ln g and ln k on x for solved annulus j: interpolated inside the solution, the isothermal tail with the extra force above it."""
    mu, z, rho = s["mu"][:, j], s["zeta"][:, j], s["rho"][:, j]
    zt, mut, epst, ft = z[0], mu[0], s["eps"][0, j], s["f_top"][j]
    gf = s["gamma"][j] * (1 - mut)
    e2 = epst / (1 - ft)
    z0 = gf / (1 - ft)
    lg = np.empty_like(x)
    lk = np.empty_like(x)
    ins = x <= zt
    # z is monotone in mu except where the solver flagged failure; interpolate on the decreasing branch
    lg[ins] = np.interp(x[ins], z[::-1], np.log(mu[::-1]))
    lk[ins] = np.interp(x[ins], z[::-1], np.log(rho[::-1]))
    y = (x[~ins] - z0) / math.sqrt(2 * e2)
    yt = (zt - z0) / math.sqrt(2 * e2)

    def lerfc(v):
        v = np.atleast_1d(v)
        return np.log(V.erfcx(v)) - v ** 2
    lg[~ins] = math.log(mut) + lerfc(y) - lerfc(yt)
    lk[~ins] = math.log(mut) + math.log(2 / math.sqrt(math.pi)) - y ** 2 - 0.5 * math.log(2 * e2) - lerfc(yt)
    return lg, lk


def cached_base(out, a, gravity, n, tag):
    """The f = 0 relaxation for all rows, cached in OUT_DIR (a working file, recomputed if absent)."""
    f = Path(out) / f"_base_{tag}_{gravity}_n{n}.npz"
    if f.exists():
        z = np.load(f)
        if z["r"].shape == a["r"].shape and np.allclose(z["r"], a["r"]):
            sup = S.Support(len(a["r"]), 0.0)
            return S.solve_bvp(a, sup, gravity=gravity, n=n, guess=(z["zeta"], np.log(z["P"])), lam_steps=[1.0])
    b = S.solve_bvp(a, S.Support(len(a["r"]), 0.0), gravity=gravity, n=n)
    np.savez(f, r=a["r"], zeta=b["zeta"], P=b["P"])
    return b


def table(out, name, spec, model=V.MODEL, gravity="newton", n=6000, xmax=14.0, dx=ST.DX, base=None, guess=None, spec0=None):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    header, rows, tail = ST.read_model(model)
    x = np.arange(0, xmax + dx / 2, dx)
    a = V.annuli(rows[:, 0], rows[:, 1], rows[:, 2])
    sup = support_for(a, spec)
    if base is None:
        base = cached_base(out, a, gravity, n, Path(model).name)
    s = solve_case(a, spec, gravity=gravity, n=n, base=base, guess=guess, spec0=spec0)
    if guess is not None and not np.all(s["residual"] < 1e-8):
        s = solve_case(a, spec, gravity=gravity, n=n, base=base)
    D = S.derived_f(s, a)
    nr = len(rows)
    lg = np.empty((nr, len(x)))
    lk = np.empty((nr, len(x)))
    mono = []
    for j in range(nr):
        lg[j], lk[j] = shapes_f(s, j, x)
        mono.append(bool(np.all(np.diff(s["zeta"][:, j]) <= 1e-12)))
    cut = 0.0
    for j in range(nr):
        ok = np.flatnonzero(rows[j, 2] * np.exp(lg[j]) >= EPS_CUT)
        if len(ok):
            cut = max(cut, float(x[ok[-1]]) + 0.05)
    clipped = cut > xmax - 0.01
    cut = min(cut, xmax - 0.01)
    lg = np.maximum(lg, -690.0)
    lk = np.maximum(lk, -690.0)
    kap = np.array([ST.curvature(v, dx) for v in lk])
    errs = []
    for j in range(nr):
        k = np.exp(lk[j])
        tail_int = np.concatenate([np.cumsum(0.5 * (k[1:] + k[:-1])[::-1] * dx)[::-1], [0.0]])
        g = np.exp(lg[j])
        sel = g > 1e-9
        errs.append(float(np.max(np.abs(tail_int[sel] / g[sel] - 1))))
    faces = np.array([ST.face_of(lg[j], x, rows[j, 2]) * rows[j, 1] for j in range(nr)])
    new = rows.copy()
    new[:, 3] = faces
    ST.write_model(out / f"{name}.dat", header, new, tail)
    if abs(dx - ST.DX) > 0:
        raise ValueError("the table format's dx is fixed by tools/science10_structure.DX")
    ST.write_table(out / f"{name}.vprof", rows[:, 0], lg, lk, kap, cut)
    wts = S.emission_weights(a)
    disk = (rows[:, 0] >= 6) & (rows[:, 0] <= 200)
    invalid = np.array([not d["valid"] for d in D])
    meta = {"name": name, "spec": spec, "gravity": gravity, "support": sup.describe(), "dx": dx, "xmax": xmax, "cut": cut, "cut_clipped": clipped,
            "shape_check_max": max(errs), "shape_check_disk_max": max(e for e, d in zip(errs, disk) if d), "monotone_rows": int(sum(mono)),
            "solver": "relaxation", "max_residual": float(np.max(s["residual"])), "failed_rows": [int(j) for j in np.flatnonzero(s["failed"])],
            "face_rg": faces.tolist(), "face_over_H": (faces / rows[:, 1]).tolist(), "invalid_rows_disk": [int(j) for j in np.flatnonzero(invalid & disk)],
            "invalid_weight_disk": float(wts[invalid & disk].sum() / wts[disk].sum()), "rows": D}
    (out / f"{name}.json").write_text(json.dumps(jsonable(meta), indent=1), encoding="utf-8", newline="\n")
    return meta


def match(out, name, target_json, spec, n=6000, iters=24, xmax=14.0):
    """Per-row f_skin so that the skin law's depth-one height equals the target's (rows with tau0 > 1); bisection, each step a relaxation
    warm-started from the previous one."""
    header, rows, tail = ST.read_model(V.MODEL)
    a = V.annuli(rows[:, 0], rows[:, 1], rows[:, 2])
    tgt = np.array(json.loads(Path(target_json).read_text(encoding="utf-8"))["face_over_H"])
    base = cached_base(out, a, "newton", n, Path(V.MODEL).name)
    lo, hi = np.full(len(rows), float(spec["skin"][3])), np.full(len(rows), 0.95)
    g, prev = None, None
    sel = rows[:, 2] > 1
    for it in range(iters):
        mid = 0.5 * (lo + hi)
        sp = dict(spec, fskin=mid)
        s = solve_case(a, sp, n=n, base=base, guess=g, spec0=prev)
        if not np.all(s["residual"] < 1e-8):                 # the warm homotopy failed somewhere: continue from zero force instead
            s = solve_case(a, sp, n=n, base=base)
        g, prev = (s["zeta"], np.log(s["P"])), sp
        h1 = np.array([d["heights_over_H"]["1"] if d["heights_over_H"]["1"] is not None else 0.0 for d in V.derived(s, a)])
        up = h1 < tgt
        lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
        print("match", it, "max |dh| %.2e" % float(np.max(np.abs(h1 - tgt)[sel])), "res %.1e" % float(np.max(s["residual"])), flush=True)
    fs = 0.5 * (lo + hi)
    meta = table(out, name, dict(spec, fskin=fs.tolist()), n=n, xmax=xmax, base=base, guess=g, spec0=prev)
    got = np.array(meta["face_over_H"])
    meta["match"] = {"target": str(Path(target_json).name), "max_abs_dh_over_H": float(np.max(np.abs(got - tgt)[sel])),
                     "f_skin_range": [float(fs[sel].min()), float(fs[sel].max())]}
    (Path(out) / f"{name}.json").write_text(json.dumps(jsonable(meta), indent=1), encoding="utf-8", newline="\n")
    return meta


def hgauss(out, name, target_json):
    header, rows, tail = ST.read_model(V.MODEL)
    tgt = np.array(json.loads(Path(target_json).read_text(encoding="utf-8"))["face_over_H"])
    new = rows.copy()
    x1 = np.array([(V.gaussian_heights(t)["1"] or 0.0) for t in rows[:, 2]])
    scale = np.where(x1 > 0, tgt / np.where(x1 > 0, x1, 1), 1.0)
    new[:, 1] = rows[:, 1] * scale
    new[:, 3] = x1 * new[:, 1]
    ST.write_model(Path(out) / f"{name}.dat", header, new, tail)
    meta = {"name": name, "target": str(Path(target_json).name), "H_scale": scale.tolist(), "face_over_H_one_zone": (new[:, 3] / rows[:, 1]).tolist(),
            "note": "Gaussian control (p = 2, /09 analytic path): RMS height scaled per row so the depth-one height equals the target's; tau0 unchanged"}
    (Path(out) / f"{name}.json").write_text(json.dumps(jsonable(meta), indent=1), encoding="utf-8", newline="\n")
    return meta


def parse_spec(rest):
    spec, kw = {}, {}
    i = 0
    while i < len(rest):
        k, v = rest[i], rest[i + 1]
        if k == "--f":
            spec["f"] = float(v)
        elif k == "--skin":
            spec["skin"] = tuple(float(q) for q in v.split(","))
        elif k == "--inner":
            spec["inner"] = tuple(float(q) for q in v.split(","))
        elif k == "--outer":
            spec["outer"] = tuple(float(q) for q in v.split(","))
        elif k == "--fskin-from":
            spec["fskin"] = json.loads(Path(v).read_text(encoding="utf-8"))["support"]["f_skin"]
        elif k == "--gravity":
            kw["gravity"] = v
        elif k == "--xmax":
            kw["xmax"] = float(v)
        elif k == "--n":
            kw["n"] = int(v)
        else:
            raise SystemExit("unknown option " + k)
        i += 2
    return spec, kw


def main(argv):
    cmd = argv[0]
    if cmd == "invert":
        invert(argv[1])
    elif cmd == "forward":
        forward(argv[1])
    elif cmd == "validate":
        validate(argv[1])
    elif cmd == "table":
        spec, kw = parse_spec(argv[3:])
        m = table(argv[1], argv[2], spec, **kw)
        print(argv[2], "cut", m["cut"], "clipped" if m["cut_clipped"] else "", "shape %.2e" % m["shape_check_disk_max"], "invalid weight %.3g" % m["invalid_weight_disk"])
    elif cmd == "match":
        spec, kw = parse_spec(argv[4:])
        m = match(argv[1], argv[2], argv[3], spec, **kw)
        print(argv[2], m["match"])
    elif cmd == "hgauss":
        print(hgauss(argv[1], argv[2], argv[3])["name"])


if __name__ == "__main__":
    main(sys.argv[1:])
