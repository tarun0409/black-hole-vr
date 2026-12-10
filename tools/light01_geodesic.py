"""LIGHT-01/01: an independent float64 photon tracer for frequency-shift validation.

Independent of the renderer's geodesic code: the renderer integrates the Binet equation u'' = 3u^2 - u in the orbital
plane with conserved (E, L) set up in closed form; this traces the full photon four-momentum with Hamilton's
equations in 3D Cartesian Painleve-Gullstrand (PG) coordinates, which are regular across the horizon:

    ds^2 = -dt^2 + (dx + beta dt)^2,   beta = sqrt(2M / r) x / r   (G = c = 1, M = 1 unless flat)
    H = (p.p - (p_t - beta.p)^2) / 2,  dx/dl = p + (p_t - beta.p) beta,  dp/dl = -(p_t - beta.p) grad(beta.p)

p_t (= -E, the Killing energy) is conserved; p (the spatial covariant components) evolves. The photon is traced
backward from the observer (dl < 0) with its physical, future-directed momentum.

Observers (all at position r_o z_hat):
  raindrop  free fall from rest at infinity: u^mu = (1, -beta), u_mu = (-1, 0). Its spatial frame is the PG slice's
            Cartesian basis (orthonormal), so a photon arriving from view direction d with frequency 1 has
            p_i = -d_i and p_t = beta.p - 1.
  static    r_o > 2: obtained from the raindrop frame by a radial boost (the static observer moves outward at
            v = sqrt(2/r) relative to the raindrop).
  flat      M = 0 (Minkowski), optionally boosted (special-relativistic tests).
Emitters:
  disk      Keplerian circular, prograde about n_d: u^t = 1/sqrt(1 - 3/r) (Schwarzschild t; PG t differs by f(r), so
            u^t is the same for dr = 0), dx/dtau = u^t Omega n_d x x, Omega = r^-1.5. -p.u = -u^t (p_t + Omega p.(n_d x x)).
  sky       static at infinity: -p.u = -p_t.
g = (-p.u_obs) / (-p.u_em) = 1 / (-p.u_em), as the observed frequency is 1.
"""
from __future__ import annotations

import numpy as np

SQ2 = np.sqrt(2.0)


def beta_of(x, mass):
    r = np.linalg.norm(x, axis=-1, keepdims=True)
    return SQ2 * np.sqrt(mass) * x * r ** -1.5


def rhs(x, p, pt, mass):
    """Hamilton's equations (vectorised: x, p (n, 3), pt (n,))."""
    if mass == 0.0:
        return p.copy(), np.zeros_like(p)
    r = np.linalg.norm(x, axis=-1, keepdims=True)
    xp = np.sum(x * p, -1, keepdims=True)
    k = SQ2 * np.sqrt(mass)
    beta = k * x * r ** -1.5
    bp = np.sum(beta * p, -1, keepdims=True)
    lapse_term = pt[:, None] - bp
    grad_bp = k * (p * r ** -1.5 - 1.5 * x * xp * r ** -3.5)
    return p + lapse_term * beta, -lapse_term * grad_bp


def rk4(x, p, pt, h, mass):
    hh = h[:, None]
    k1x, k1p = rhs(x, p, pt, mass)
    k2x, k2p = rhs(x + 0.5 * hh * k1x, p + 0.5 * hh * k1p, pt, mass)
    k3x, k3p = rhs(x + 0.5 * hh * k2x, p + 0.5 * hh * k2p, pt, mass)
    k4x, k4p = rhs(x + hh * k3x, p + hh * k3p, pt, mass)
    return x + hh / 6 * (k1x + 2 * k2x + 2 * k3x + k4x), p + hh / 6 * (k1p + 2 * k2p + 2 * k3p + k4p)


def initial(r_obs, view, observer="raindrop", mass=1.0, boost=None):
    """Position, covariant spatial momentum and p_t for photons seen along unit view directions (n, 3) with
    frequency 1 by the chosen observer at r_obs z_hat. boost: (velocity 3-vector) of a flat-space observer."""
    view = np.asarray(view, np.float64)
    n = view.shape[0]
    x = np.tile([0.0, 0.0, float(r_obs)], (n, 1))
    k = -view                                         # propagation direction in the observer's frame
    e = np.ones(n)
    if observer == "static":
        # Static -> raindrop components (the raindrop moves at -v r_hat relative to the static observer).
        v = np.sqrt(2.0 * mass / r_obs)
        gam = 1.0 / np.sqrt(1.0 - v * v)
        kz = k[:, 2]
        e_r = gam * (1.0 + v * kz)
        kz_r = gam * (kz + v)
        k = np.stack([k[:, 0], k[:, 1], kz_r], -1)
        e = e_r
    if observer == "flat" and boost is not None:
        # Observer moving at velocity b relative to the coordinate frame: transform (1, k) to the coordinate frame.
        b = np.asarray(boost, np.float64)
        bb = float(b @ b)
        gam = 1.0 / np.sqrt(1.0 - bb)
        kb = k @ b
        e = gam * (1.0 + kb)
        k = k + ((gam - 1.0) * kb / bb + gam)[:, None] * b[None, :] if bb > 0 else k
    p = k
    beta = beta_of(x, mass) if mass > 0 else np.zeros_like(x)
    pt = np.sum(beta * p, -1) - e                      # -p.u_raindrop = -p_t + beta.p = e
    return x, p, pt


def disk_gfactor(x, p, pt, n_d, mass=1.0):
    r = np.linalg.norm(x, axis=-1)
    with np.errstate(invalid="ignore", divide="ignore"):         # no circular orbits inside r = 3 (nan there)
        ut = 1.0 / np.sqrt(1.0 - 3.0 * mass / r)
    omega = np.sqrt(mass) * r ** -1.5
    rot = np.cross(np.broadcast_to(n_d, x.shape), x)
    return 1.0 / (-ut * (pt + omega * np.sum(p * rot, -1)))


def trace(r_obs, view, n_d, observer="raindrop", mass=1.0, rel_step=0.01, max_crossings=8, r_escape=3000.0,
          r_stop=0.03, max_steps=200000, boost=None):
    """Trace photons backward. Returns a dict of arrays:
      cross_r, cross_g (n, K): radius and disk g at the k-th crossing of the disk PLANE (nan if none),
      escaped (n,), sky_g (n,) = 1 / E for escaped rays, steps (n,)."""
    x, p, pt = initial(r_obs, view, observer, mass, boost)
    n = x.shape[0]
    cross_r = np.full((n, max_crossings), np.nan)
    cross_g = np.full((n, max_crossings), np.nan)
    cross_dir = np.full((n, max_crossings, 3), np.nan)   # backward travel direction (unit, coordinate) at the crossing
    cross_pos = np.full((n, max_crossings, 3), np.nan)
    count = np.zeros(n, int)
    alive = np.ones(n, bool)
    escaped = np.zeros(n, bool)
    past = np.zeros(n, bool)
    esc_dir = np.full((n, 3), np.nan)
    steps = np.zeros(n, int)
    side = x @ n_d
    alive &= -pt > 0          # E <= 0: excluded (cannot come from the exterior; the renderer shows black)
    for _ in range(max_steps):
        idx = np.nonzero(alive)[0]
        if idx.size == 0:
            break
        xi, pi_, pti = x[idx], p[idx], pt[idx]
        r = np.linalg.norm(xi, axis=-1)
        h = -rel_step * np.maximum(r, 0.05)
        xn, pn = rk4(xi, pi_, pti, h, mass)
        sn = xn @ n_d
        so = side[idx]
        hit = (np.sign(sn) != np.sign(so)) & (so != 0)
        if hit.any():
            j = np.nonzero(hit)[0]
            # Bisection on the step fraction with partial RK4 steps (accurate to the integrator).
            lo = np.zeros(j.size)
            hi = np.ones(j.size)
            s_lo = so[j]
            for _ in range(40):
                mid = 0.5 * (lo + hi)
                xm, _ = rk4(xi[j], pi_[j], pti[j], h[j] * mid, mass)
                sm = xm @ n_d
                same = np.sign(sm) == np.sign(s_lo)
                lo = np.where(same, mid, lo)
                hi = np.where(same, hi, mid)
            xc, pc = rk4(xi[j], pi_[j], pti[j], h[j] * 0.5 * (lo + hi), mass)
            g = disk_gfactor(xc, pc, pti[j], n_d, mass) if mass > 0 else np.full(j.size, np.nan)
            dxdl, _ = rhs(xc, pc, pti[j], mass)
            back = -dxdl / np.linalg.norm(dxdl, axis=-1, keepdims=True)
            rays = idx[j]
            # A crossing recorded while a ray runs into the past horizon (diverging momentum) is an artefact of the
            # singular coordinates, not a crossing: a photon at r >= 2.5 has |p| of order E there.
            sane = np.linalg.norm(pc, axis=-1) < 50.0
            for a, ray in enumerate(rays):
                if not sane[a]:
                    continue
                c = count[ray]
                if c < max_crossings:
                    cross_r[ray, c] = np.linalg.norm(xc[a])
                    cross_g[ray, c] = g[a]
                    cross_dir[ray, c] = back[a]
                    cross_pos[ray, c] = xc[a]
                count[ray] += 1
        x[idx], p[idx] = xn, pn
        side[idx] = sn
        steps[idx] += 1
        rn = np.linalg.norm(xn, axis=-1)
        outward = np.sum(xn * (xn - xi), -1) > 0
        esc = (rn > r_escape) & outward
        # A past-directed ray that runs into the past horizon (E <= 0, or b > sqrt(27) from the interior) never reaches
        # the exterior; PG coordinates are singular there and the momentum diverges: stop it as not escaping.
        diverged = ~np.isfinite(rn) | (np.linalg.norm(pn, axis=-1) > 1e5)
        esc &= ~diverged
        cap = (rn < r_stop) | diverged
        past[idx[diverged]] = True
        escaped[idx[esc]] = True
        if esc.any():
            v, _ = rhs(xn[esc], pn[esc], pti[esc], mass)
            esc_dir[idx[esc]] = -v / np.linalg.norm(v, axis=-1, keepdims=True)
        alive[idx[esc | cap]] = False
    sky_g = np.where(escaped, 1.0 / (-pt), np.nan)
    return dict(cross_r=cross_r, cross_g=cross_g, cross_dir=cross_dir, cross_pos=cross_pos, count=count,
                escaped=escaped, past_horizon=past, sky_g=sky_g, esc_dir=esc_dir, steps=steps, pt=pt)


# ------------------------------------------------------------------------------------------ the renderer's formulas
def shader_sky_g(r_obs, view):
    """black_hole.frag: energy = 1 + sqrt(2/r) cos(alpha), alpha from the outward radial; g = 1 / energy."""
    cosine = np.asarray(view)[:, 2]
    return 1.0 / (1.0 + np.sqrt(2.0 / r_obs) * cosine)


def shader_disk_g(r_obs, view, point, back_dir, n_d):
    """black_hole.frag thin-disk crossing (infalling observer): emitted_frequency = gamma (E / sqrt(1 - 2/r)
    + v L / r (t_ray . v_hat)), v = 1 / sqrt(r - 2), with t_ray the backward ray's unit tangent in the orbital plane
    perpendicular to the radial, v_hat = normalize(n_d x r_hat). Evaluated at a given crossing point and backward
    direction (from the reference trace), so this isolates the formula from the integrator."""
    view = np.asarray(view)
    cosine = view[:, 2]
    sine = np.sqrt(np.maximum(0.0, 1.0 - cosine * cosine))
    energy = 1.0 + np.sqrt(2.0 / r_obs) * cosine
    ang = r_obs * sine
    r = np.linalg.norm(point, axis=-1)
    rhat = point / r[:, None]
    t = back_dir - np.sum(back_dir * rhat, -1, keepdims=True) * rhat
    t = t / np.linalg.norm(t, axis=-1, keepdims=True)
    vhat = np.cross(np.broadcast_to(n_d, point.shape), rhat)
    vhat = vhat / np.linalg.norm(vhat, axis=-1, keepdims=True)
    speed = 1.0 / np.sqrt(r - 2.0)
    gamma = 1.0 / np.sqrt(1.0 - speed * speed)
    emitted = gamma * (energy / np.sqrt(1.0 - 2.0 / r) + speed * ang / r * np.sum(t * vhat, -1))
    return 1.0 / emitted


def binet_crossings(r_obs, view, n_d, accurate=True, max_crossings=8, step_limit=1152):
    """A float64 port of the renderer's ordinary path (schwarzschild.glsl + the crossing code of black_hole.frag,
    infalling observer): the k-th plane crossing's radius (inverse radius by cubic Hermite in the accurate mode).
    Returns (n, K) radii (nan where none) and the escape flag."""
    view = np.asarray(view, np.float64)
    n = view.shape[0]
    radial = np.array([0.0, 0.0, 1.0])
    out = np.full((n, max_crossings), np.nan)
    escaped = np.zeros(n, bool)
    for i in range(n):
        d = view[i]
        cosine = d @ radial
        energy = 1.0 + np.sqrt(2.0 / r_obs) * cosine
        if energy <= 0:
            continue
        transverse = np.cross(np.cross(radial, d), radial)
        sine = np.linalg.norm(transverse)
        if sine < 1e-5:
            continue
        tangent = transverse / sine
        u, up = 1.0 / r_obs, -(np.sqrt(2.0 / r_obs) + cosine) / (r_obs * sine)
        plane = np.array([n_d @ radial, n_d @ tangent])
        crossing = np.mod(np.arctan2(-plane[0], plane[1]), np.pi) if np.linalg.norm(plane) > 1e-6 else 1e20
        if crossing < 1e-5:
            crossing += np.pi
        angle = 0.0
        k = 0
        for _ in range(step_limit):
            h = min(0.025 if accurate else 0.12, 0.05 / max(abs(up), 0.05))
            def der(s):
                return np.array([s[1], s[0] * (3 * s[0] - 1)])
            s0 = np.array([u, up])
            k1 = der(s0); k2 = der(s0 + 0.5 * h * k1); k3 = der(s0 + 0.5 * h * k2); k4 = der(s0 + h * k3)
            s1 = s0 + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            while crossing <= angle + h:
                t = (crossing - angle) / h
                t2, t3 = t * t, t * t * t
                uc = (2 * t3 - 3 * t2 + 1) * s0[0] + (t3 - 2 * t2 + t) * h * s0[1] + (-2 * t3 + 3 * t2) * s1[0] + (t3 - t2) * h * s1[1]
                if uc > 0 and k < max_crossings:
                    out[i, k] = 1.0 / uc
                k += 1
                crossing += np.pi
            if s1[0] <= 0.0:
                escaped[i] = True
                break
            if s1[0] >= 0.5 and s1[1] >= 0.0:
                break
            angle += h
            u, up = s1
    return out, escaped
