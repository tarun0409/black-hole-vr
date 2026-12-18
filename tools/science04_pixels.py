"""SCIENCE-01/04: the float64 thin-disk reference (tools/science04_geometry.py) on the renderer's equirectangular pixels.

Pixel centre -> direction as the renderer's geometric flag (offline.py geo_prog): longitude (x / W - 0.5) 2 pi, latitude (y / H - 0.5) pi
with y counted from the bottom row, d = sin(lon) cos(lat) right + sin(lat) up + cos(lon) cos(lat) forward; at the film's camera (yaw 0,
pitch 0) right = (1, 0, 0), up = (0, 1, 0), forward = (0, 0, -1) and the outward radial direction is +z. alpha = angle(d, +z); psi = the
azimuth of d about +z from the projection of the disk normal n = (sin 8 sin 68, cos 8 sin 68, cos 68) (degrees; offline/preview).
Orbits are integrated on a fine alpha grid and each pixel takes the crossing radii of its two neighbouring alphas, interpolated (reliable
away from the critical curve, where the order of a crossing changes; such pixels are flagged as near-critical by disagreement).
pixel_reference(R, W) -> radii (K, H, W) of crossings 0..K-1 (inf where the ray has ended), top-down."""
import numpy as np

import science04_geometry as G

ROLL = np.radians(8.0)


def directions(W):
    H = W // 2
    x = (np.arange(W) + 0.5) / W
    y = (H - 1 - np.arange(H) + 0.5) / H                    # top-down rows, counted from the bottom as gl_FragCoord
    lon, lat = np.meshgrid((x - 0.5) * 2 * np.pi, (y - 0.5) * np.pi)
    d = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), -np.cos(lon) * np.cos(lat)], -1)
    alpha = np.arccos(np.clip(d[..., 2], -1, 1))
    nx, ny = np.sin(ROLL), np.cos(ROLL)                      # the normal's projection on the plane normal to the radial direction
    psi = np.arctan2(d[..., 0] * ny - d[..., 1] * nx, d[..., 0] * nx + d[..., 1] * ny)
    return alpha, psi


def pixel_reference(R, W=2048, K=4, n_alpha=16384, h=None):
    h = h or np.pi / 512
    alpha, psi = directions(W)
    grid = (np.arange(n_alpha) + 0.5) * np.pi / n_alpha
    phi0 = np.arctan2(np.cos(G.INCLINATION), -np.sin(G.INCLINATION) * np.cos(psi))
    f = alpha / np.pi * n_alpha - 0.5
    j0 = np.clip(np.floor(f).astype(int), 0, n_alpha - 2)
    t = np.clip(f - j0, 0.0, 1.0)
    out = np.full((K, *alpha.shape), np.inf)
    for a in range(0, n_alpha, 1024):
        sel = (j0 >= a) & (j0 < a + 1024) | ((j0 + 1 >= a) & (j0 + 1 < a + 1024))
        lo = max(a - 1, 0)
        al = grid[lo:a + 1025]
        U, D, end = G.orbits(R, al, h)
        rows = np.nonzero((j0 >= a) & (j0 < a + 1024))
        if not rows[0].size:
            continue
        jj = j0[rows] - lo
        for k in range(K):
            phi = phi0[rows] + k * np.pi
            rk = []
            for c in (jj, jj + 1):
                okc = phi < end[c]
                Uc, Dc = U[:, c], D[:, c]
                u = G.hermite(Uc, Dc, h, np.minimum(phi, end[c] - 1e-12))
                rk.append(np.where(okc & (u > 0), 1.0 / np.where(u > 0, u, 1.0), np.inf))
            both = np.isfinite(rk[0]) & np.isfinite(rk[1])
            out[k][rows] = np.where(both, (1 - t[rows]) * rk[0] + t[rows] * rk[1], np.where(t[rows] < 0.5, rk[0], rk[1]))
        del sel
    return out


def first_hit(radii, outer, inner=G.INNER):
    """(order, radius) of the first crossing with inner <= r <= outer; order -1 where none."""
    hit = (radii >= inner) & (radii <= outer)
    any_hit = hit.any(0)
    k = np.argmax(hit, 0)
    r = np.take_along_axis(radii, k[None], 0)[0]
    return np.where(any_hit, k, -1), np.where(any_hit, r, np.inf)
