"""SCIENCE-01/05: an independent float64 reference for a thin disk and a raised emitting surface, seen by the radially falling observer (CPU).

Schwarzschild, G = c = M = 1. Observer at R falling from rest at infinity (E_obs = 1). A backward ray leaves along the unit direction d (the
observer's frame; the outward radial direction is +z). Its orbit lies in the plane of r = +z and d: e1 = +z, e2 = the part of d across z,
x(phi) = cos(phi) e1 + sin(phi) e2, and u = 1/r obeys u'' = 3u^2 - u with u(0) = 1/R, u'(0) = -(cos a + sqrt(2/R)) / (R sin a) (a: angle
of d from +z; the infalling frame's aberration). Conserved (photon normalised to unit frequency at the observer):
  E = 1 + sqrt(2/R) cos a   the Killing energy (not a locally measured energy);  b = L / E with 1/b^2 = u'(0)^2 + u0^2 (1 - 2 u0)
The disk's normal n (68 degrees from +z, rolled 8 degrees; the renderer's) and the disk turning in +phi about n (the renderer's
cross(n, outward)). Cylindrical rho = sqrt(r^2 - z^2), z = r x.n.
Surfaces: the plane (k = 0) or the slab |z| <= k H(rho), 6 <= rho <= outer, with H the scenario B pressure scale height table of /04
(piecewise linear, H(6) = 0). The signed function s = max(|z| - kH(rho), 6 - rho, rho - outer) is continuous and negative inside; an entry
is a + -> - change. Every RK4 step (phi step h) tests each surface; brackets are refined by bisection (RK4 sub-steps from the bracket's
start, never interpolation); steps where s stays positive but comes within a margin are probed at three interior RK4 points to reduce the risk of a missed
graze (counted). The plane is hit where z changes sign at 6 <= rho <= outer. An entry through the outer rim (rho - outer the
largest term) absorbs and emits nothing. Up to MAX_ENTRIES entries are kept per surface (repeated entries, the tapered opacity).
Termination: escape (u <= 0, or beyond every surface moving out), the horizon reached moving in (also for interior observers, whose rays
leave outward first), E <= 0 (cannot reach any exterior source), or phi = 12 pi (counted, unresolved).
Along the ray PG time is integrated: dT/dphi = (E^2 + 2u L^2 u^2) / ((E - sqrt(2u) L u') L u^2), the emitter-to-observer delay T_obs - T_em,
regular at the horizon (JOURNEY-01/02's reference, in phi).
At a hit (forward photon p, emitter to observer): p^r = L u', p_theta and p_phi from the covariant tangential momentum -L t(phi);
emitter u = u^t (1, 0, 0, Omega), Omega = rho^-3/2 (circular, supported off the plane), u^t = 1 / sqrt(1 - 2/r - rho^2 Omega^2);
g = 1 / (u^t (E - Omega L_z));  outward unit normal from the metric gradient of +-z - kH(rho) (already orthogonal to u: no t, phi parts);
mu = (p.n) / (-p.u) = g (p.n).  Checked: -p.u_obs = 1, unit normal, mu in (0, 1] on every face hit, the plane's g against the shader's.
Run: python tools/science05_surface.py check"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "renders/refinements/SCIENCE-01/05"
INC, ROLL = math.radians(68.0), math.radians(8.0)
NORMAL = np.array([math.sin(ROLL) * math.sin(INC), math.cos(ROLL) * math.sin(INC), math.cos(INC)])
INNER, PHI_MAX, MAX_ENTRIES = 6.0, 12 * math.pi, 3
# image label of an entry: the plane crossing it belongs to, counted from 1 (the plane: the crossing hit; a slab: the next crossing after the
# entry, i.e. completed crossings + 1). Earlier pixel files (meta without "image_label") stored completed crossings for slabs.
IMAGE_LABEL = "next crossing" 
EXTENTS = {"C200": (200.0, 1.8), "O563": (563.0, 100.0)}
LIMB = 2.06
LIMB_NORM = 1 + 2 * LIMB / 3


def thickness_table():
    """(rho, H) of /04 (renders/refinements/SCIENCE-01/04/height/thickness.json), as used there."""
    d = json.loads((ROOT / "renders/refinements/SCIENCE-01/04/height/thickness.json").read_text())
    return np.array(d["rho"]), np.array(d["H"])


RHO_T, H_T = thickness_table()
SLOPE_T = np.diff(H_T) / np.diff(RHO_T)


def H(rho):
    return np.interp(rho, RHO_T, H_T, left=0.0, right=H_T[-1])


def dH(rho):
    j = np.clip(np.searchsorted(RHO_T, rho) - 1, 0, SLOPE_T.size - 1)
    return np.where((rho < RHO_T[0]) | (rho > RHO_T[-1]), 0.0, SLOPE_T[j])


def critical_angle(R):
    from cosmic_engine.lens import critical_angle as c
    return c(R)


def launch(R, d):
    """Per ray: alpha, E, L, u0, w0 (= u'(0)), e2 (unit), for unit directions d (N, 3) in the observer's frame."""
    ca = np.clip(d[:, 2], -1, 1)
    sa = np.sqrt(np.maximum(1 - ca * ca, 1e-300))
    e2 = d.copy()
    e2[:, 2] = 0
    e2 /= np.maximum(np.linalg.norm(e2, axis=1, keepdims=True), 1e-300)
    v = math.sqrt(2.0 / R)
    E = 1 + v * ca
    u0 = 1.0 / R
    w0 = -(ca + v) / (R * sa)
    inv_b2 = w0 * w0 + u0 * u0 * (1 - 2 * u0)
    L = np.where(E > 0, E / np.sqrt(inv_b2), 0.0)
    return np.arccos(ca), E, L, u0, w0, e2


def _deriv(u, w, E, L):
    dT = (E * E + 2 * u * L * L * u * u) / ((E - np.sqrt(np.maximum(2 * u, 0.0)) * L * w) * L * u * u)
    return w, 3 * u * u - u, dT


def _rk4(u, w, T, E, L, h):
    a1, b1, c1 = _deriv(u, w, E, L)
    a2, b2, c2 = _deriv(u + 0.5 * h * a1, w + 0.5 * h * b1, E, L)
    a3, b3, c3 = _deriv(u + 0.5 * h * a2, w + 0.5 * h * b2, E, L)
    a4, b4, c4 = _deriv(u + h * a3, w + h * b3, E, L)
    un = u + h / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
    wn = w + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
    Tn = T + h / 6 * (c1 + 2 * c2 + 2 * c3 + c4)
    # On rays moving out to a distant source the 1/u^2 term is poorly
    # sampled. Integrate the large radial term analytically. From the null
    # constraint, T' = r'/(1+sqrt(2/r)) + 1/(E/L-w), w=u'. Only switch
    # on rapidly outward steps. No change to the orbit or surface bracket.
    fast = (un > 0) & (un < .97 * u) & (wn < 0) & (w < 0)
    if np.any(fast):
        r0, r1 = 1 / u[fast], 1 / un[fast]
        q0, q1 = np.sqrt(2*r0), np.sqrt(2*r1)
        radial = r1-r0 - 2*(q1-q0) + 4*np.log1p((q1-q0)/(q0+2))
        inv_b = E[fast]/L[fast]
        residual = (1/(inv_b-a1[fast]) + 2/(inv_b-a2[fast])
                    + 2/(inv_b-a3[fast]) + 1/(inv_b-a4[fast]))
        Tn[fast] = T[fast] + radial + (h if np.ndim(h)==0 else h[fast]) / 6 * residual
    return un, wn, Tn


def _geom(u, phi, nz1, nz2):
    """r, z, rho at orbit angle phi (nz1 = n.e1, nz2 = n.e2)."""
    r = 1.0 / np.where(u > 0, u, np.nan)
    z = r * (np.cos(phi) * nz1 + np.sin(phi) * nz2)
    rho = np.sqrt(np.maximum(r * r - z * z, 0.0))
    return r, z, rho


def _s(z, rho, k, outer, Hr):
    return np.maximum(np.maximum(np.abs(z) - k * Hr, INNER - rho), rho - outer)


def trace(R, d, surfaces, h=math.pi / 512, chunk=200_000, margin=1.2, bisect=48):
    """Follow every ray; per surface (extent, k) the first MAX_ENTRIES entries. Returns dict of arrays and counters."""
    n = d.shape[0]
    alpha, E, L, u0, w0, e2 = launch(R, d)
    nz1, nz2 = NORMAL[2], e2 @ NORMAL
    S = len(surfaces)
    rec = {"phi": np.full((S, MAX_ENTRIES, n), np.nan), "u": np.full((S, MAX_ENTRIES, n), np.nan), "w": np.full((S, MAX_ENTRIES, n), np.nan),
           "T": np.full((S, MAX_ENTRIES, n), np.nan), "kind": np.zeros((S, MAX_ENTRIES, n), np.int8), "crossings": np.full((S, MAX_ENTRIES, n), -1, np.int16),
           "entries": np.zeros((S, n), np.int16)}
    end = np.zeros(n, np.int8)       # 1 escape, 2 horizon, 3 dark (E <= 0), 4 unresolved at 12 pi
    counters = {"jumps_recovered": 0, "grazes_recovered": 0, "probe_steps": 0, "bisections": 0, "max_steps": 0}
    rmax = max(EXTENTS[e][0] for e, _ in surfaces) + 30.0
    kmax = max(k for _, k in surfaces)
    for a in range(0, n, chunk):
        idx = np.arange(a, min(n, a + chunk))
        Ei, Li, z2 = E[idx], L[idx], nz2[idx]
        dark = Ei <= 0
        end[idx[dark]] = 3
        live = ~dark
        idx, Ei, Li, z2 = idx[live], Ei[live], Li[live], z2[live]
        u = np.full(idx.size, u0)
        w = w0[idx].copy()
        T = np.zeros(idx.size)
        phi = 0.0
        planes = np.zeros(idx.size, np.int16)                 # disk-plane crossings so far
        r, z, rho = _geom(u, phi, nz1, z2)
        Hr = H(rho)
        prev_s = [(_s(z, rho, k, EXTENTS[e][0], Hr) if k else z) for e, k in surfaces]
        steps = 0
        while idx.size:
            steps += 1
            un, wn, Tn = _rk4(u, w, T, Ei, Li, h)
            phin = phi + h
            rn, zn, rhon = _geom(un, phin, nz1, z2)
            Hn = H(rhon)
            # A finite plane hit can precede u=0 in the terminal step.
            # Test z/r, which remains well-defined beyond that step. The
            # positive-radius check below discards roots after escape.
            direction_z = np.cos(phin)*nz1 + np.sin(phin)*z2
            crossed = np.sign(direction_z) != np.sign(z)
            for si, (e, k) in enumerate(surfaces):
                outer = EXTENTS[e][0]
                if k == 0:
                    cur = zn
                    cand = crossed
                else:
                    cur = np.where(un > 0, _s(zn, rhon, k, outer, Hn), np.inf)
                    cand = (prev_s[si] > 0) & (cur <= 0)
                    first_in = np.full(cur.size, h)
                    # a step that jumps over the whole slab: both ends outside, the plane crossed between them at 6 <= rho <= outer
                    jump = (prev_s[si] > 0) & (cur > 0) & crossed
                    if jump.any():
                        j = np.nonzero(jump)[0]
                        lo_, hi_ = np.zeros(j.size), np.full(j.size, h)
                        for _ in range(bisect):
                            mid = 0.5 * (lo_ + hi_)
                            uh, wh, _ = _rk4(u[j], w[j], T[j], Ei[j], Li[j], mid)
                            rr, zz, ro = _geom(uh, phi + mid, nz1, z2[j])
                            over = np.sign(np.cos(phi + mid)*nz1 + np.sin(phi + mid)*z2[j]) != np.sign(z[j])
                            hi_, lo_ = np.where(over, mid, hi_), np.where(over, lo_, mid)
                        uh, wh, _ = _rk4(u[j], w[j], T[j], Ei[j], Li[j], hi_)
                        rr, zz, ro = _geom(uh, phi + hi_, nz1, z2[j])
                        inside = _s(zz, ro, k, outer, H(ro)) <= 0
                        counters["jumps_recovered"] += int(inside.sum())
                        cand[j[inside]] = True
                        first_in[j[inside]] = hi_[inside]
                    near = (prev_s[si] > 0) & (cur > 0) & (np.minimum(prev_s[si], cur) < margin * h * np.where(np.isfinite(rn), rn, 0.0)) & ~cand & ~jump
                    if near.any():
                        counters["probe_steps"] += int(near.sum())
                        j = np.nonzero(near)[0]
                        for frac in (0.25, 0.5, 0.75):
                            uh, wh, _ = _rk4(u[j], w[j], T[j], Ei[j], Li[j], frac * h)
                            rr, zz, ro = _geom(uh, phi + frac * h, nz1, z2[j])
                            inside = (_s(zz, ro, k, outer, H(ro)) <= 0) & ~cand[j]
                            if inside.any():
                                counters["grazes_recovered"] += int(inside.sum())
                                cand[j[inside]] = True
                                first_in[j[inside]] = frac * h
                if cand.any():
                    j = np.nonzero(cand)[0]
                    lo, hi = np.zeros(j.size), (np.full(j.size, h) if k == 0 else first_in[j].copy())
                    sgn0 = np.sign(z[j]) if k == 0 else None
                    for _ in range(bisect):
                        mid = 0.5 * (lo + hi)
                        uh, wh, _ = _rk4(u[j], w[j], T[j], Ei[j], Li[j], mid)
                        rr, zz, ro = _geom(uh, phi + mid, nz1, z2[j])
                        ins = (np.sign(np.cos(phi + mid)*nz1 + np.sin(phi + mid)*z2[j]) != sgn0) if k == 0 else (_s(zz, ro, k, outer, H(ro)) <= 0)
                        # for a probed graze the first inside point may lie before the end sample: bisect on [0, first inside]
                        hi, lo = np.where(ins, mid, hi), np.where(ins, lo, mid)
                    counters["bisections"] += j.size
                    uh, wh, Th = _rk4(u[j], w[j], T[j], Ei[j], Li[j], hi)
                    rr, zz, ro = _geom(uh, phi + hi, nz1, z2[j])
                    if k == 0:
                        hit = (uh > 0) & (ro >= INNER) & (ro <= outer)
                        kind = np.where(z[j] > 0, 1, -1)      # the side the backward ray arrives from (its emitting face)
                    else:
                        hit = np.ones(j.size, bool)
                        # Evaluate all constraints at the same converged event. The start
                        # radius can still lie inside the hole while the face hit is outside.
                        terms = np.stack([np.abs(zz) - k * H(ro), INNER - ro, ro - outer])
                        top = terms.argmax(0)
                        side = np.where(zz == 0, z[j], zz)  # zero-height face approached from z[j]
                        kind = np.where(top == 0, np.where(side > 0, 1, -1), np.where(top == 2, 2, 3))   # +-1 face, 2 outer rim, 3 inner rim
                    gj = idx[j[hit]]
                    m = rec["entries"][si, gj]
                    ok = m < MAX_ENTRIES
                    gj, mm, jj = gj[ok], m[ok], np.nonzero(hit)[0][ok]
                    rec["phi"][si, mm, gj] = phi + hi[jj]
                    rec["u"][si, mm, gj], rec["w"][si, mm, gj], rec["T"][si, mm, gj] = uh[jj], wh[jj], Th[jj]
                    rec["kind"][si, mm, gj] = kind[jj]
                    rec["crossings"][si, mm, gj] = planes[j[hit][ok]] + 1
                    rec["entries"][si, idx[j[hit]]] += 1
                prev_s[si] = cur
            planes += crossed.astype(np.int16)
            u, w, T, phi, z = un, wn, Tn, phin, zn
            esc = (u <= 0) | ((u < 1.0 / rmax) & (w < 0))
            hor = (u >= 0.5) & (w > 0)
            stop = esc | hor | (phi >= PHI_MAX)
            if stop.any():
                end[idx[esc]] = 1
                end[idx[hor & ~esc]] = 2
                end[idx[stop & ~esc & ~hor]] = 4
                keep = ~stop
                idx, Ei, Li, z2, u, w, T, z, planes = idx[keep], Ei[keep], Li[keep], z2[keep], u[keep], w[keep], T[keep], z[keep], planes[keep]
                prev_s = [p[keep] for p in prev_s]
        counters["max_steps"] = max(counters["max_steps"], steps)
    return {"alpha": alpha, "E": E, "L": L, "e2": e2, "nz2": nz2, "end": end, "surfaces": surfaces, "counters": counters, **rec}


def emission(R, tr, si, m=0, omega="cyl"):
    """omega: "cyl" Omega = rho^-3/2 (the reference), "sph" Omega = r^-3/2 (the alternative: angular speed of a circular orbit of radius r,
    tilted to pass the point, projected; slower off the plane). At entry m of surface si: r, rho, z, g, mu, kind, delay, and the checks. NaN where there is no such entry."""
    e, k = tr["surfaces"][si]
    u, w, phi, T = tr["u"][si, m], tr["w"][si, m], tr["phi"][si, m], tr["T"][si, m]
    E, L, e2, kind = tr["E"], tr["L"], tr["e2"], tr["kind"][si, m]
    r = 1.0 / u
    e1 = np.array([0.0, 0.0, 1.0])
    x = np.cos(phi)[:, None] * e1 + np.sin(phi)[:, None] * e2
    t = -np.sin(phi)[:, None] * e1 + np.cos(phi)[:, None] * e2
    cz = x @ NORMAL
    z = r * cz
    rho = np.sqrt(np.maximum(r * r - z * z, 0.0))
    st = rho / r
    theta_hat = (cz[:, None] * x - NORMAL) / np.maximum(st, 1e-300)[:, None]       # increasing polar angle from n
    P = -L[:, None] * t                                                               # covariant tangential momentum (forward photon)
    p_theta = np.einsum("ij,ij->i", P, theta_hat)
    Lz = np.einsum("ij,ij->i", P, np.cross(NORMAL, x))
    pr = L * w
    Om = rho ** -1.5 if omega == "cyl" else r ** -1.5
    ut = 1.0 / np.sqrt(1 - 2 / r - rho * rho * Om * Om)
    g = 1.0 / (ut * (E - Om * Lz))
    s = np.where(kind == -1, -1.0, 1.0)
    kk = k if k else 0.0
    dF_r = s * cz - kk * dH(rho) * st
    dF_t = -s * r * st - kk * dH(rho) * r * cz
    N = np.sqrt((1 - 2 / r) * dF_r ** 2 + dF_t ** 2 / r ** 2)
    pn = (pr * dF_r + (p_theta / r ** 2) * dF_t) / N
    mu = g * pn
    face = (kind == 1) | (kind == -1)
    return {"r": r, "rho": rho, "z": z, "g": g, "mu": mu, "kind": kind, "face": face & np.isfinite(r), "delay": T, "Lz": Lz, "ut": ut,
            "timelike": 1 - 2 / r - rho * rho * Om * Om, "x": x, "t": t, "pr": pr, "p_theta": p_theta}


def check():
    """Small self-checks: -p.u_obs = 1, the plane's g against the shader's formula, mu range and unit normals."""
    rng = np.random.default_rng(1)
    d = rng.normal(size=(20000, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    out = {}
    for R in (300.0, 30.0, 8.0, 3.0, 1.25):
        alpha, E, L, u0, w0, e2 = launch(R, d)
        ok = E > 0
        # -p.u_obs: u_obs = (1/(1-2/R), -sqrt(2/R)); p_t = -E, p_r = p^r/(1-2/R), p^r = L u'(0)
        pr = L * w0
        pu = E / (1 - 2 / R) + (pr / (1 - 2 / R)) * math.sqrt(2 / R)
        tr = trace(R, d, [("C200", 0.0), ("C200", 4.0)])
        em = emission(R, tr, 0)
        hit = em["face"]
        # the shader: g = 1 / (gamma (E / sqrt(1 - 2/r) + v (L / r) t.vhat)), with t the backward ray's tangent, vhat = n x x / |n x x|
        vh = np.cross(NORMAL, em["x"])
        vh /= np.linalg.norm(vh, axis=1, keepdims=True)
        rr = em["r"]
        v = 1 / np.sqrt(rr - 2)
        gs = 1 / ((1 / np.sqrt(1 - v * v)) * (tr["E"] / np.sqrt(1 - 2 / rr) + v * tr["L"] / rr * np.einsum("ij,ij->i", em["t"], vh)))
        mu_s = np.abs(tr["L"] / rr * (em["t"] @ NORMAL)) * gs
        em4 = emission(R, tr, 1)
        f4 = em4["face"]
        out[f"{R:g}"] = {"max |-p.u_obs - 1|": float(np.abs(pu[ok] - 1).max()) if ok.any() else None,
                         "plane hits": int(hit.sum()), "max |g - g_shader| / g": float(np.nanmax(np.abs(em["g"] - gs)[hit] / em["g"][hit])) if hit.any() else None,
                         "max |mu - mu_shader|": float(np.nanmax(np.abs(em["mu"] - mu_s)[hit])) if hit.any() else None,
                         "4H face hits": int(f4.sum()), "4H mu range": [float(np.nanmin(em4["mu"][f4])), float(np.nanmax(em4["mu"][f4]))] if f4.any() else None,
                         "4H min timelike": float(np.nanmin(em4["timelike"][f4])) if f4.any() else None, "counters": tr["counters"]}
        print(R, out[f"{R:g}"], flush=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "check":
        check()
