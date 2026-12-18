"""SCIENCE-01/04 section 3: an independent float64 reference for what a thin disk covers on the falling observer's sky.

Schwarzschild, G = c = M = 1 (r in r_g = GM/c^2; horizon 2, inner edge 6). A backward ray leaves the observer, falling radially from rest at
infinity (E = 1), at local polar angle alpha from the outward radial direction. In its orbital plane u = 1/r obeys u'' = 3u^2 - u in the
orbital angle phi, with u(0) = 1/R and u'(0) = -(cos alpha + sqrt(2/R)) / (R sin alpha) (the aberration of the infalling frame). The plane
holds the radial direction; psi, the screen azimuth about it measured from the projected disk normal, sets where the plane meets the disk
plane: phi_k = atan2(cos i, -sin i cos psi) + k pi, k = 0, 1, ... (i = 68 degrees between the disk normal and the radial direction).

One orbit per alpha is integrated by RK4 in phi (step h) and stored with its derivative; u at each crossing is cubic Hermite interpolation.
The ray ends at the horizon (u >= 1/2 moving inward), at once if it comes from beyond the eternal solution's other horizon (E < 0,
observers inside the horizon only), at infinity (u <= 0) or at phi = 12 pi. Each crossing with 6 <= r <= outer is a hit:
- sharp:  covered if any crossing hits;
- smooth: a point-ray opacity smoothstep(0, 1, (outer - r) / width) for r >= 6, composited in crossing order (1 - product of 1 - opacity).
Fractions are of the whole sphere, weighted by solid angle (midpoint quadrature in alpha and psi, weights sin alpha). No pixel filter,
light or material. The review's table (8192 x 8192): C200 smooth 0.053388 / 0.274498 / 0.413249 / 0.436681 at 300 / 150 / 60 / 14 r_g.

python tools/science04_geometry.py table [N ...]  -> renders/refinements/SCIENCE-01/04/geometry/cover-N.json"""
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/SCIENCE-01/04/geometry"
INCLINATION = np.radians(68.0)
INNER, HORIZON_U, PHI_MAX = 6.0, 0.5, 12 * np.pi
EXTENTS = {"C200": (200.0, 1.8), "O563": (563.0, 100.0)}


def orbits(R, alpha, h):
    """u and du/dphi on the grid phi = 0, h, 2h, ... for every launch angle; NaN after the ray has ended. Returns (u, du, end_phi)."""
    u = np.full(alpha.shape, 1.0 / R)
    du = -(np.cos(alpha) + np.sqrt(2.0 / R)) / (R * np.sin(alpha))
    steps = int(np.ceil(PHI_MAX / h))
    U, D = np.empty((steps + 1, alpha.size)), np.empty((steps + 1, alpha.size))
    U[0], D[0] = u, du
    # Inside the horizon a ray whose photon energy E = 1 + cos(alpha) sqrt(2/R) is negative came through the other side of the eternal
    # solution, which a black hole formed by collapse does not have: it ends at once (dark). Outside the horizon E > 0 always.
    alive = 1.0 + np.cos(alpha) * np.sqrt(2.0 / R) > 0.0
    end = np.where(alive, PHI_MAX, 0.0)
    f = lambda u: 3.0 * u * u - u  # noqa: E731
    for n in range(1, steps + 1):
        k1u, k1d = du, f(u)
        k2u, k2d = du + 0.5 * h * k1d, f(u + 0.5 * h * k1u)
        k3u, k3d = du + 0.5 * h * k2d, f(u + 0.5 * h * k2u)
        k4u, k4d = du + h * k3d, f(u + h * k3u)
        u, du = u + h / 6 * (k1u + 2 * k2u + 2 * k3u + k4u), du + h / 6 * (k1d + 2 * k2d + 2 * k3d + k4d)
        U[n], D[n] = np.where(alive, u, np.nan), np.where(alive, du, np.nan)   # the step that ends a ray keeps its value
        # the horizon ends a ray moving inward; from inside it (an interior observer) every backward ray leaves outward first and cannot
        # turn inside it (du^2 = 1/b^2 - u^2 + 2u^3 > 0 for u > 1/2), so it is stopped only on coming back in
        stop = alive & (((u >= HORIZON_U) & (du > 0)) | (u <= 0.0))
        end[stop] = n * h
        alive &= ~stop
        u, du = np.where(alive, u, np.nan), np.where(alive, du, np.nan)
        if not alive.any():
            return U[:n + 1], D[:n + 1], end
    return U, D, end


def hermite(U, D, h, phi):
    """u at phi (one value per column) by cubic Hermite interpolation of the stored grid."""
    j = np.clip(np.floor(phi / h).astype(int), 0, U.shape[0] - 2)
    s = phi / h - j
    col = np.arange(U.shape[1])
    u0, u1, d0, d1 = U[j, col], U[j + 1, col], D[j, col] * h, D[j + 1, col] * h
    return (2 * s**3 - 3 * s**2 + 1) * u0 + (s**3 - 2 * s**2 + s) * d0 + (-2 * s**3 + 3 * s**2) * u1 + (s**3 - s**2) * d1


def cover(R, n, h=None, extents=EXTENTS, chunk=512):
    """Whole-sphere fractions for each extent, sharp and smooth; also the weight still in flight at phi = 12 pi."""
    h = h or np.pi / 512
    alpha = (np.arange(n) + 0.5) * np.pi / n
    psi = (np.arange(n) + 0.5) * 2 * np.pi / n
    w_alpha = np.sin(alpha) * (np.pi / n) * (2 * np.pi / n) / (4 * np.pi)
    phi0 = np.arctan2(np.cos(INCLINATION), -np.sin(INCLINATION) * np.cos(psi))           # in (0, pi): cos i > 0
    total = {f"{e} {kind}": 0.0 for e in extents for kind in ("sharp", "smooth")}
    total["unresolved_at_12pi"], total["weight"] = 0.0, 0.0
    for a in range(0, n, chunk):
        al = alpha[a:a + chunk]
        U, D, end = orbits(R, al, h)
        live = end >= PHI_MAX
        total["unresolved_at_12pi"] += float((w_alpha[a:a + chunk] * live).sum() * n)
        total["weight"] += float(w_alpha[a:a + chunk].sum() * n)
        trans = {e: np.ones((n, al.size)) for e in extents}
        hit = {e: np.zeros((n, al.size), bool) for e in extents}
        for k in range(int(np.ceil(PHI_MAX / np.pi)) + 1):
            phi = np.broadcast_to(phi0[:, None] + k * np.pi, (n, al.size))                  # (psi, alpha)
            ok = phi < end[None, :]
            if not ok.any():
                break
            u = np.empty(phi.shape)
            for q in range(n):                                                            # Hermite per psi row (columns are alpha)
                u[q] = hermite(U, D, h, np.minimum(phi[q], end - 1e-12))
            r = np.where(ok & (u > 0), 1.0 / np.where(u > 0, u, 1.0), np.inf)
            for e, (outer, width) in extents.items():
                inside = (r >= INNER) & (r <= outer)
                hit[e] |= inside
                x = np.clip((outer - r) / width, 0.0, 1.0)
                trans[e] *= np.where(r >= INNER, 1.0 - x * x * (3 - 2 * x), 1.0)
        for e in extents:
            total[f"{e} sharp"] += float((hit[e] * w_alpha[None, a:a + chunk]).sum())
            total[f"{e} smooth"] += float(((1 - trans[e]) * w_alpha[None, a:a + chunk]).sum())
    norm = total.pop("weight")
    return {k: v / norm if k != "unresolved_at_12pi" else v / norm / n for k, v in total.items()} | {"quadrature_weight_sum": norm}


def table(sizes=(512, 1024, 2048)):
    OUT.mkdir(parents=True, exist_ok=True)
    for n in sizes:
        rows, began = {}, time.perf_counter()
        for R in (300.0, 150.0, 60.0, 14.0):
            rows[f"{R:g}"] = cover(R, n)
            print(n, R, {k: round(v, 6) for k, v in rows[f"{R:g}"].items()}, flush=True)
        rec = {"grid": f"{n} x {n} (alpha x psi), midpoints", "phi_step": "pi/512", "inclination_deg": 68.0, "inner_r": INNER, "extents_and_taper_widths": EXTENTS,
               "rows": rows, "seconds": time.perf_counter() - began}
        (OUT / f"cover-{n}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")


if __name__ == "__main__":
    if sys.argv[1] == "table":
        table(tuple(int(v) for v in sys.argv[2:]) or (512, 1024, 2048))
