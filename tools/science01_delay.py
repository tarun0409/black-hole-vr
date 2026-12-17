"""SCIENCE-01/01: how long ago did each disk crossing emit? Lookback in Painleve-Gullstrand time (CPU, float64).

Conventions. G = c = M = 1. T is PG time; along the film's E = 1 fall it equals the observer's proper time. T = 0 is the opening event at 300 r_g.
    D = T_obs - T_em > 0 (a lookback). tools/journey02_retarded.py returns dT = T_em - T_obs = -D.
    generator argument = material_clock_scale * T_em / 4, converted once, here: generator_time().
Ray: Killing energy E = 1 + V cos(alpha), V = sqrt(2 / r_obs), alpha from the outward radial; b = r_obs sin(alpha) / E. u = 1/r, v = sqrt(2u).

Past the ray, with Q = |dr/dlambda| / E = b |du/dphi| and Q^2 = 1 - b^2 u^2 (1 - 2u):
    inward past leg   dD = (1/Q + v) / (1 - 2u) |dr|        outward past leg   dD = (1/Q - v) / (1 - 2u) |dr|
Since (1/Q - 1) / (1 - 2u) dr = b / (1 + Q) dphi, both split into a bounded integral in orbital angle and a closed radial form:
    D = int b / (1 + Q) dphi + [inward: F-(r0) - F-(r1)] or [outward: F+(r1) - F+(r0)]
    F-(r) = r + 2 sqrt(2r) + 4 ln(sqrt r - sqrt 2),   F+(r) = r - 2 sqrt(2r) + 4 ln(sqrt r + sqrt 2)
An outward past leg is regular through r = 2 (interior observers); an inward one never reaches it. No division by 1 - 2u, Q or E + v r'.

Gradient. D is the phase of the past light cone, so at a fixed observer event a source displaced by dx in the disk changes D by p.dx with the
covector p = (dD/dr, dD/dphi) = (-(Q + v)/(1 - 2u) inward, (1 - b^2 u^2)/(Q + v) outward; b). It feeds the mapped texture derivatives.

Three paths, none sharing an integrator:
    angle   trace(): u(phi) by RK4 landing exactly on every crossing angle, with the split above (Simpson)
    affine  journey02_retarded.trace(): r(lambda), phi, T by RK4 with the unsplit T' and linear-then-Newton crossing search
    radial  fixture(): the first integral and dD/dr by Gauss-Legendre quadrature on one branch, b by bisection
Run: python tools/science01_delay.py check"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from journey01_reach import NORMAL  # noqa: E402

DELIVERED = ROOT / "renders/refinements/SCIENCE-01/01"          # the evidence of SCIENCE-01/01 as delivered: read only
OUT = ROOT / "renders/refinements/SCIENCE-01/02"
AX = np.cross(NORMAL, [0.0, 1.0, 0.0]) / np.linalg.norm(np.cross(NORMAL, [0.0, 1.0, 0.0]))
AY = np.cross(NORMAL, AX)
CLOCK = 0.19440394783993475
B_CRIT = math.sqrt(27.0)


def generator_time(pg_time, scale=CLOCK):
    """The one conversion from PG time (M) to the material generator's argument."""
    return scale * pg_time / 4.0


def omega(r):
    return np.asarray(r, float) ** -1.5


def f_in(r):
    return r + 2 * np.sqrt(2 * r) + 4 * np.log(np.sqrt(r) - math.sqrt(2))


def f_out(r):
    return r - 2 * np.sqrt(2 * r) + 4 * np.log(np.sqrt(r) + math.sqrt(2))


def turning_u(b):
    """1 / periapsis of an orbit from outside the barrier (b > sqrt 27): the smaller positive root of b^2 u^2 (1 - 2u) = 1."""
    return 1 / 6 + np.cos((np.arccos(np.clip(1 - 54 / b ** 2, -1, 1)) + 4 * math.pi) / 3) / 3


def launch(r0, d):
    """Per ray: energy, b, sine, unit tangent, first crossing angle. d: (n, 3), +z outward radial, the film looks along -z."""
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    s = np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-12)
    t = np.stack([d[:, 0] / s, d[:, 1] / s, 0 * s], -1)
    E = 1 + math.sqrt(2 / r0) * d[:, 2]
    phi1 = np.mod(np.arctan2(-NORMAL[2], t @ NORMAL), math.pi)
    return E, r0 * s / np.where(E == 0, 1, E), d[:, 2], s, t, np.where(phi1 < 1e-9, phi1 + math.pi, phi1)


def orbits(r0, cosine, sine, b, targets, step=0.01):
    """u, u', the angle integral and the 'turned' flag at each target angle (n, k), increasing along k; nan once the ray has ended."""
    n, K = targets.shape
    out = np.full((4, n, K), np.nan)
    u, up = np.full(n, 1 / r0), -(math.sqrt(2 / r0) + cosine) / (r0 * sine)
    phi, acc, turned = np.zeros(n), np.zeros(n), np.zeros(n, bool)
    idx, k = np.arange(n), np.zeros(n, int)
    f = lambda a: 3 * a * a - a
    g = lambda q, bb: bb / (1 + np.abs(bb * q))
    while idx.size:
        bb, to = b[idx], targets[idx, k[idx]]
        x, y, left = u[idx], up[idx], to - phi[idx]
        h = np.minimum(np.minimum(step, 2 * step / np.maximum(np.abs(y), 1e-9)), left)
        land = h >= left
        k1, l1 = y, f(x)
        k2, l2 = y + h / 2 * l1, f(x + h / 2 * k1)
        k3, l3 = y + h / 2 * l2, f(x + h / 2 * k2)
        k4, l4 = y + h * l3, f(x + h * k3)
        x1, y1 = x + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4), y + h / 6 * (l1 + 2 * l2 + 2 * l3 + l4)
        mid = 0.5 * (y + y1) - h / 8 * (f(x1) - f(x))                 # the Hermite midpoint of u': fourth order
        crossed = (y > 0) & (y1 <= 0)
        w = h / 6 * (g(y, bb) + 4 * g(mid, bb) + g(y1, bb))
        if crossed.any():                                               # |u'| has a corner at the turning point: integrate its two sides apart
            j = np.nonzero(crossed)[0]
            z = h[j] * y[j] / (y[j] - y1[j])
            for _ in range(4):
                s_ = z / h[j]
                val = (2 * s_ ** 3 - 3 * s_ ** 2 + 1) * y[j] + (s_ ** 3 - 2 * s_ ** 2 + s_) * h[j] * f(x[j]) + (3 * s_ ** 2 - 2 * s_ ** 3) * y1[j] + (s_ ** 3 - s_ ** 2) * h[j] * f(x1[j])
                der = ((6 * s_ ** 2 - 6 * s_) * (y[j] - y1[j]) / h[j] + (3 * s_ ** 2 - 4 * s_ + 1) * f(x[j]) + (3 * s_ ** 2 - 2 * s_) * f(x1[j]))
                z = np.clip(z - val / der, 0, h[j])
            herm = lambda s_: (2 * s_ ** 3 - 3 * s_ ** 2 + 1) * y[j] + (s_ ** 3 - 2 * s_ ** 2 + s_) * h[j] * f(x[j]) + (3 * s_ ** 2 - 2 * s_ ** 3) * y1[j] + (s_ ** 3 - s_ ** 2) * h[j] * f(x1[j])
            bj = bb[j]
            w[j] = z / 6 * (g(y[j], bj) + 4 * g(herm(0.5 * z / h[j]), bj) + bj) + (h[j] - z) / 6 * (bj + 4 * g(herm(0.5 * (1 + z / h[j])), bj) + g(y1[j], bj))
        u[idx], up[idx], phi[idx], acc[idx] = x1, y1, np.where(land, to, phi[idx] + h), acc[idx] + w
        turned[idx] |= crossed
        ended = (x1 <= 0) | ((x1 >= 0.5) & (y1 >= 0))                     # escaped past infinity; an inward past ray at the horizon
        hit = land & ~ended
        j = idx[hit]
        out[:, j, k[j]] = u[j], up[j], acc[j], turned[j]
        k[idx[land]] += 1
        alive = ~ended
        alive &= np.where(land, k[idx] < K, True)
        idx = idx[alive]
    return out


def lookback(r0, u, up, acc, turned, b):
    """D from the split form, for crossings given by orbits()."""
    r = 1 / u
    with np.errstate(invalid="ignore", divide="ignore"):
        umax = turning_u(np.maximum(b, B_CRIT))
        inward = f_in(np.float64(r0)) - f_in(r) if r0 > 2 else np.full_like(r, np.nan)
        around = (f_in(np.float64(r0)) - f_in(1 / umax) + f_out(r) - f_out(1 / umax)) if r0 > 2 else np.full_like(r, np.nan)
        outward = f_out(r) - f_out(np.float64(r0))
        return acc + np.where(turned > 0.5, around, np.where(up > 0, inward, outward))


def covector(u, up, b):
    """(dD/dr, dD/dphi) of the source position at fixed observer event."""
    q, v = b * np.abs(up), np.sqrt(2 * u)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(up > 0, -(q + v) / (1 - 2 * u), (1 - b * b * u * u) / (q + v)), b


def trace(r0, d, kmax=2, step=0.01, r_in=6.0, r_out=200.0):
    """All plane crossings up to order kmax (geometric: opacity is the caller's). Arrays (n, kmax), nan where the ray has ended or the radius is
    outside [r_in, r_out]: rho, D, psi (disk azimuth), gradient of D in disk x, y, g (emitter frequency ratio), raw radius of every crossing."""
    E, b, c, s, t, phi1 = launch(r0, d)
    n = len(E)
    keys = ("rho", "D", "psi", "gx", "gy", "g", "raw")
    res = {k: np.full((n, kmax), np.nan) for k in keys}
    on = np.nonzero(E > 1e-6)[0]                                      # others left through the past horizon: no light of this exterior
    if not on.size:
        return res
    phi = phi1[on, None] + math.pi * np.arange(kmax)
    u, up, acc, turned = orbits(r0, c[on], s[on], b[on], phi, step)
    B = b[on, None]
    D = lookback(r0, u, up, acc, turned, B)
    pr, pt = covector(u, up, B)
    e = np.cos(phi)[..., None] * np.array([0, 0, 1.0]) + np.sin(phi)[..., None] * t[on, None]
    eph = -np.sin(phi)[..., None] * np.array([0, 0, 1.0]) + np.cos(phi)[..., None] * t[on, None]
    rho = 1 / u
    grad = pr[..., None] * e + (pt * u)[..., None] * eph
    vel = np.cross(NORMAL, e)
    with np.errstate(invalid="ignore"):
        speed = 1 / np.sqrt(rho - 2)
        gamma = 1 / np.sqrt(1 - speed ** 2)
        g = 1 / (E[on, None] * gamma * (1 / np.sqrt(1 - 2 * u) + speed * B * u * (eph * vel).sum(-1)))
        keep = (rho >= r_in) & (rho <= r_out)
    for k, a in (("rho", rho), ("D", D), ("psi", np.arctan2(e @ AY, e @ AX)), ("gx", grad @ AX), ("gy", grad @ AY), ("g", g)):
        res[k][on] = np.where(keep, a, np.nan)
    res["raw"][on] = rho
    return res


def visible(res):
    """First crossing on the opaque annulus: (order or -1, dict of 1D arrays)."""
    hit = np.isfinite(res["rho"])
    order = np.where(hit.any(1), hit.argmax(1), -1)
    i = np.arange(len(order))
    return order, {k: np.where(order >= 0, v[i, np.maximum(order, 0)], np.nan) for k, v in res.items() if k != "raw"}


def directions(w, h):
    x, y = np.meshgrid(np.arange(w) + 0.5, np.arange(h) + 0.5)
    la, lo = (0.5 - y / h) * np.pi, (x / w - 0.5) * 2 * np.pi
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1).reshape(-1, 3), (np.cos(la) * (np.pi / h) * (2 * np.pi / w)).ravel()


# ------------------------------------------------------------------ one source, several images
def images(r0, rho, psi, orders=4, scan=4000, step=0.01):
    """Every image k of the disk point (rho, psi) that the geometry allows: launch angle, D, b, dD/dT_obs expected from the photon's energy."""
    s = rho * (math.cos(psi) * AX + math.sin(psi) * AY) / rho
    gamma = math.acos(np.clip(s[2], -1, 1))
    side = np.array([s[0], s[1], 0]) / max(math.hypot(s[0], s[1]), 1e-15)
    rows = []
    for k in range(orders):
        phi = gamma + math.pi * k if k % 2 == 0 else (k + 1) * math.pi - gamma
        def radius(alpha):
            E = 1 + math.sqrt(2 / r0) * np.cos(alpha)
            ok = E > 1e-6
            out = np.full(len(alpha), np.nan)
            b = r0 * np.sin(alpha[ok]) / E[ok]
            o = orbits(r0, np.cos(alpha[ok]), np.sin(alpha[ok]), b, np.full((ok.sum(), 1), phi), step)
            out[ok] = o[0][:, 0] - 1 / rho
            return out, ok, o, b
        a = np.linspace(1e-4, math.pi - 1e-4, scan)
        for _ in range(9):                                            # successive refinement of the bracket around the sign change
            v, *_ = radius(a)
            j = np.nonzero(np.isfinite(v[:-1]) & np.isfinite(v[1:]) & (v[:-1] * v[1:] <= 0))[0]
            if not j.size:
                break
            a = np.linspace(a[j[0]], a[j[0] + 1], 60)
        else:
            x = a[j[0]:j[0] + 2] if j[0] + 1 < len(a) else a[-2:]
            alpha = np.array([x.mean()])
            v, _, o, b = radius(alpha)
            D = lookback(r0, *(q[:, 0] for q in o), b)
            E = 1 + math.sqrt(2 / r0) * math.cos(alpha[0])
            rows.append({"order": k, "phi": phi, "alpha": float(alpha[0]), "D": float(D[0]), "b": float(b[0]), "radius_error": float(v[0] * rho ** 2),
                         "dTem_dTobs": 1 / E, "direction": (math.cos(alpha[0]) * np.array([0, 0, 1.0]) + math.sin(alpha[0]) * side * (1 if k % 2 == 0 else -1)).tolist()})
    return rows


# ------------------------------------------------------------------ the prescribed fixture
def fixture(R, rho, separation):
    """(b, D) of the inward past branch without radial turn, by Gauss-Legendre in ln r; shares no code with trace()."""
    x, w = np.polynomial.legendre.leggauss(400)
    lr = 0.5 * (math.log(R) - math.log(rho)) * x + 0.5 * (math.log(R) + math.log(rho))
    r, wr = np.exp(lr), 0.5 * math.log(R / rho) * w * np.exp(lr)
    q = lambda b: np.sqrt(1 - b * b * (1 - 2 / r) / r ** 2)
    lo, hi = 0.0, min(rho / math.sqrt(1 - 2 / rho), 1e9) * (1 - 1e-12) if rho > 3 else B_CRIT
    for _ in range(200):
        b = 0.5 * (lo + hi)
        lo, hi = (b, hi) if (wr * b / (r * r * q(b))).sum() < separation else (lo, b)
    return b, float((wr * (1 / q(b) + np.sqrt(2 / r)) / (1 - 2 / r)).sum())


def check():
    """Fixture rows, agreement of the three paths, step halving, direct / turning / near-critical / interior rays, orders 1-4, null constraint,
    ordering, horizon continuity, the gradient against neighbours and dT_em/dT_obs against the photon's energy."""
    from journey02_retarded import trace as affine
    out = {}
    rows = []
    for rho, bref, dref, oref in ((10.0, 3.88131538434, 339.6321905234, 10.74011289), (60.0, 27.50993843367, 276.1690910754, 0.59422127)):
        b, D = fixture(300.0, rho, math.radians(22))
        # the same ray through trace()'s integrator: launch angle from b, target angle 22 degrees
        V = math.sqrt(2 / 300)
        lo, hi = math.pi / 2, math.pi
        for _ in range(200):
            a = 0.5 * (lo + hi)
            lo, hi = (a, hi) if 300 * math.sin(a) / (1 + V * math.cos(a)) > b else (lo, a)
        ang = []
        for st in (0.02, 0.01, 0.005):
            o = orbits(300.0, np.array([math.cos(a)]), np.array([math.sin(a)]), np.array([b]), np.array([[math.radians(22)]]), st)
            ang.append((1 / o[0][0, 0], float(lookback(300.0, *(q[:, 0] for q in o), np.array([b]))[0])))
        rows.append({"rho": rho, "b": b, "b_reference": bref, "D": D, "D_reference": dref, "omega_D": rho ** -1.5 * D, "omega_D_reference": oref, "T_em": -D, "generator_time": generator_time(-D),
                     "orbits_of_age": rho ** -1.5 * D / (2 * math.pi), "angle_path_rho_D_at_steps_0.02_0.01_0.005": ang})
        print("fixture", rho, "b", b, b - bref, "D", D, D - dref, "angle path", [(x - rho, y - D) for x, y in ang], "gen", generator_time(-D), flush=True)
    out["fixture"] = rows
    rng = np.random.default_rng(1)
    paths = []
    for r0 in (300.0, 190.0, 60.0, 30.0, 14.0, 5.0, 3.0, 2.02, 2.0, 1.98, 1.25, 0.75):
        d = rng.normal(size=(4000, 3))
        # half of the rays crowded round the critical direction, on both sides
        ac = critical_angle(r0)
        al = ac + np.sign(rng.normal(size=2000)) * 10 ** rng.uniform(-7, -0.5, 2000)
        be = rng.uniform(0, 2 * np.pi, 2000)
        d[:2000] = np.stack([np.sin(al) * np.cos(be), np.sin(al) * np.sin(be), np.cos(al)], -1)
        ref, fine = trace(r0, d, kmax=4, r_out=600.0), trace(r0, d, kmax=4, step=0.005, r_out=600.0)
        rho, dT, psi, null = affine(r0, d, r_out=600.0, kmax=4, step=0.005)
        E, b, *_ = launch(r0, d)
        both = np.isfinite(ref["rho"]) & np.isfinite(rho)
        gap = np.abs(np.arccos(np.clip(d[:, 2] / np.linalg.norm(d, axis=1), -1, 1)) - ac)[:, None] * np.ones((1, 4))
        row = {"critical_angle_deg": math.degrees(ac), "branch_mismatches": int((np.isfinite(ref["rho"]) != np.isfinite(rho)).sum()), "compared": int(both.sum()),
               "branch_mismatch_max_gap_rad": float(gap[np.isfinite(ref["rho"]) != np.isfinite(rho)].max()) if (np.isfinite(ref["rho"]) != np.isfinite(rho)).any() else 0.0,
               "by_order": []}
        for k in range(4):
            m = both[:, k]
            h = np.isfinite(ref["rho"][:, k]) & np.isfinite(fine["rho"][:, k])
            if not m.any():
                continue
            # the two paths land on slightly different radii near the critical curve; remove that part with the known gradient dD/dr
            err = np.abs(ref["D"][:, k] + dT[:, k])[m]
            far = gap[m, k] > 1e-3
            row["by_order"].append({"order": k + 1, "rays": int(m.sum()), "max_abs_dD_gap_over_1e-3": float(err[far].max()) if far.any() else None, "max_abs_dD": float(err.max()), "median_abs_dD": float(np.median(err)),
                                    "step_halving_max": float(np.abs(ref["D"] - fine["D"])[h, k].max()), "step_halving_max_gap_over_1e-3": float(np.abs(ref["D"] - fine["D"])[:, k][h & (gap[:, k] > 1e-3)].max()) if (h & (gap[:, k] > 1e-3)).any() else None,
                                    "min_D": float(np.nanmin(ref["D"][:, k]))})
        first2 = np.isfinite(ref["D"][:, :-1]) & np.isfinite(ref["D"][:, 1:])
        row["later_crossing_is_earlier_emission"] = bool((np.diff(ref["D"], axis=1)[first2] > 0).all())
        fin = np.isfinite(ref["rho"]).any(1)
        row["min_killing_energy_of_hits"] = float(E[fin].min()) if fin.any() else None
        row["affine_null_residual_max"] = float(null.max())
        paths.append({"r0": r0, **row})
        print(r0, {k: v for k, v in row.items() if k != "by_order"}, *(f"\n     order {q['order']} n {q['rays']} |dD| far {q['max_abs_dD_gap_over_1e-3']} all {q['max_abs_dD']:.2e} halving {q['step_halving_max']:.2e}" for q in row["by_order"]), flush=True)
    out["paths"] = paths
    # continuity through the horizon: the same source seen from 2 + eps and 2 - eps
    cont = []
    for rho, psi in ((8.0, 0.4), (12.0, 2.5), (60.0, -1.0)):
        a, c, e = (images(r, rho, psi, 2) for r in (2 + 1e-4, 2.0, 2 - 1e-4))
        for p, q, s in zip(a, c, e):
            cont.append({"rho": rho, "psi": psi, "order": p["order"] + 1, "D_outside_at_inside": [p["D"], q["D"], s["D"]], "second_difference": p["D"] - 2 * q["D"] + s["D"]})
    out["horizon_continuity"] = cont
    print("horizon second differences", [f"{c['second_difference']:.1e}" for c in cont])
    # gradient of D in the disk, and the rate of emission time, against finite differences of tracked images
    grads = []
    for r0 in (300.0, 60.0, 14.0, 5.0, 2.0, 1.25):
        for rho, psi in ((8.0, 0.4), (12.0, 2.5), (40.0, -1.0), (150.0, 2.0)):
            x, y, eps = rho * math.cos(psi), rho * math.sin(psi), 1e-3 * rho
            at = lambda X, Y, R=r0: {q["order"]: q for q in images(R, math.hypot(X, Y), math.atan2(Y, X), 3)}
            c, xp, xm, yp, ym = at(x, y), at(x + eps, y), at(x - eps, y), at(x, y + eps), at(x, y - eps)
            # one M earlier and later on the fall
            tau = 1.0 if r0 > 10 else 0.02
            rp, rm = ((r0 ** 1.5 - s_ * 1.5 * math.sqrt(2) * tau) ** (2 / 3) for s_ in (1, -1))
            tp, tm = at(x, y, rp), at(x, y, rm)
            for k, q in c.items():
                if not all(k in z for z in (xp, xm, yp, ym, tp, tm)):
                    continue
                g = trace(r0, np.array([q["direction"]]), kmax=k + 1, r_out=600.0)
                fd = ((xp[k]["D"] - xm[k]["D"]) / (2 * eps), (yp[k]["D"] - ym[k]["D"]) / (2 * eps))
                rate = 1 - (tp[k]["D"] - tm[k]["D"]) / (2 * tau)
                grads.append({"r0": r0, "rho": rho, "psi": psi, "order": k + 1, "gradient": [float(g["gx"][0, k]), float(g["gy"][0, k])], "finite_difference": fd, "dTem_dTobs_energy": q["dTem_dTobs"], "dTem_dTobs_difference": rate})
    out["gradient_and_rate"] = grads
    ge = max(max(abs(a - b) for a, b in zip(q["gradient"], q["finite_difference"])) for q in grads)
    re = max(abs(q["dTem_dTobs_energy"] / q["dTem_dTobs_difference"] - 1) for q in grads)
    print(len(grads), "sources: worst gradient error", ge, "worst relative rate error", re)
    out["worst"] = {"gradient_abs": ge, "rate_relative": re, "sources": len(grads)}
    path = OUT / "delay"
    path.mkdir(parents=True, exist_ok=True)
    (path / "check.json").write_bytes(json.dumps(out, indent=1).encode())


def critical_angle(r0):
    """Launch angle of b = sqrt 27 that separates captured from escaping past rays: r sin(a) - sqrt(27) V cos(a) = sqrt 27 solved exactly. Outside 3 r_g
    it is the inward root, inside the outward one (they meet at 3)."""
    q = B_CRIT * math.sqrt(2 / r0)
    a0, half = math.atan2(r0, -q), math.acos(min(1.0, B_CRIT / math.hypot(r0, q)))
    return a0 + half if r0 > 3 else a0 - half


if __name__ == "__main__":
    {"check": check}[sys.argv[1]]()
