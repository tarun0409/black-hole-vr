"""RING-01/02 experiments R2 and R3: boundary-aware reference integrals over observer pixels.

The quantity is what every renderer configuration approximates: the mean over an output pixel (in the patch's
pixel coordinates, the observer-plane measure of tools/lens03_disk.DiskScene) of the radiance of infinitely
thin rays, as the renderer defines it for one ray (black_hole.frag): disk crossings k = 1, 2, ... at orbit
angles phi_1(psi) + (k - 1) pi composited front to back (coverage 1 on 6 <= r <= 16.2 r_g, the soft outer ramp
1 - smoothstep(16.2, 18, r), early exit below transmission 0.001), the rest-frame emission at the crossing's
disk point (tools/ring02_emission.py), the frequency factor optional, and the sky behind escaping rays.
Geometry is the float64 closed form of tools/ring02_orbit.py; nothing here uses the renderer's geodesics.

Integration. The orbit of a ray depends on its launch angle alpha only; psi selects the crossing angles. The
pixel is integrated as an outer Gauss-Legendre rule across the patch's y axis (approximately psi) and, on each
line, an inner integral along x (approximately alpha) split at every geometric event:
  R2  the line's breakpoints are the roots, for every crossing k, of r_k(x) = 6, 16.2 and 18 r_g (inner edge,
      start and end of the outer ramp) and the critical point x_c (escape against capture), found on a grid
      graded geometrically towards x_c (13 decades) and refined by bisection to machine precision. Between
      breakpoints the visibility of every crossing is fixed, so each sub-interval has a known list of
      contributing terms (each crossing on the disk up to the first opaque one, then the sky if the ray
      escapes and nothing opaque intervenes), and no emitting interval can be missed by sampling.
  R3  each term is integrated in the strong-deflection coordinate t = log|x - x_c| (dx = (x - x_c) dt, exact),
      on which every crossing radius is a smooth function, with composite 3-point Gauss-Legendre panels placed
      so that each spans at most a fixed change of that term's disk radius (half a texel of the disk field for
      textured sources, 0.25 r_g for smooth ones). The integrand is evaluated exactly at every node; the
      change of variable only places the nodes, it adds no magnification factor.
Accuracy is measured, not assumed: each setting is repeated with its tolerances tightened (tools/ring02_uncertainty.py).

Use: from ring02_reference import Reference; ref = Reference(scene, emission, state, patch); ref.pixel(i, j, ...)
"""
from math import pi

import numpy as np

import ring02_orbit as orb
from lens02_footprint import frame
from lens03_disk import PITCH

LUMA = np.array([0.2126, 0.7152, 0.0722])
R_IN, RAMP, R_OUT = 6.0, 16.2, 18.0
KMAX = 10
TEXEL = 2.08 * 18.0 / 4096
TEXTURED = set("BDEFGH")
G3x, G3w = np.polynomial.legendre.leggauss(3)
G4x, G4w = np.polynomial.legendre.leggauss(4)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def coverage(r):
    return np.where(r >= R_IN, 1.0 - smoothstep(RAMP, R_OUT, r), 0.0)


def shifted(light, g):
    gg = np.minimum(g, 4.0)
    shift = np.clip(np.log2(np.maximum(gg, 0.01)), -2.0, 2.0)
    tint = np.exp2(np.array([-0.65, -0.15, 0.65])[None, :] * shift[:, None])
    return light * tint * (gg ** 3)[:, None]


class Patch:
    """A LENS-01/03 patch: pixel (i, j) covers x in [i - P/2, i - P/2 + 1], y in [j - P/2, ...] at the 8K pitch."""

    def __init__(self, alpha, psi, pixels=32):
        self.alpha, self.psi, self.pixels = float(alpha), float(psi), pixels
        self.d0, self.ea, self.ep = frame(np.array(alpha), np.array(psi))

    def angles(self, x, y):
        v = self.d0 + PITCH * (np.asarray(x)[..., None] * self.ea + np.asarray(y)[..., None] * self.ep)
        v = v / np.linalg.norm(v, axis=-1, keepdims=True)
        return np.arctan2(np.hypot(v[..., 0], v[..., 1]), v[..., 2]), np.arctan2(v[..., 1], v[..., 0])


class EquiPatch:
    """A crop of the offline renderer's equirectangular frame (yaw 0, pitch 0: camera forward -z, right +x, up +y;
    universe.glsl scene_ray): pixel (i, j) of the crop is frame column c0 + i and row-from-bottom r0 + j, and covers
    x in [i - P/2, i - P/2 + 1], y in [j - P/2, j - P/2 + 1] of the crop's pixel coordinates."""

    def __init__(self, width, height, c0, r0, pixels=32):
        self.width, self.height, self.c0, self.r0, self.pixels = width, height, c0, r0, pixels

    def angles(self, x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        lon = ((self.c0 + self.pixels / 2 + x) / self.width - 0.5) * 2 * pi
        lat = ((self.r0 + self.pixels / 2 + y) / self.height - 0.5) * pi
        d = np.stack((np.sin(lon) * np.cos(lat), np.sin(lat), -np.cos(lon) * np.cos(lat)), -1)
        return np.arctan2(np.hypot(d[..., 0], d[..., 1]), d[..., 2]), np.arctan2(d[..., 1], d[..., 0])


class Reference:
    """Geometry of the reference integrals for one observer state and patch (no GPU: safe in worker processes)."""

    def __init__(self, observer_radius, patch, normal=None):
        self.patch = patch
        self.r = float(observer_radius)
        self.alpha_c = orb.critical_alpha(self.r)
        self.normal = orb.disk_normal() if normal is None else normal
        self.axes = orb.disk_axes(self.normal)
        self.evaluations = 0

    # ---------------------------------------------------------------------------------------- per-ray model
    def geometry(self, alpha, psi, kmax=KMAX):
        o = orb.Orbits(self.r, alpha, self.alpha_c)
        phis = orb.first_crossing(psi, self.normal)[..., None] + pi * np.arange(kmax)
        u = o.u_at(phis)
        valid = (phis < o.phi_end[..., None]) & (o.kind[..., None] <= 1)
        far = np.where(o.kind[..., None] == 0, np.inf, 2.0)
        r = np.where(valid & (u > 0), 1.0 / np.where(u > 0, u, 1.0), np.where(valid, np.inf, far))
        return o, phis, r

    def records(self, alpha, psi, term):
        """Source-independent node data for one term (all nodes share it): term k >= 1 a disk crossing, 0 the sky.
        Disk: weight T_(k-1) c_k, disk point (n, 2), radius, frequency ratio g. Sky: weight T [escaped], g = 1/E."""
        alpha, psi = np.asarray(alpha).ravel(), np.asarray(psi).ravel()
        n = alpha.size
        self.evaluations += n
        kmax = term if term > 0 else KMAX
        o, phis, r = self.geometry(alpha, psi, kmax)
        c = coverage(r)
        t = np.ones(n)
        stopped = np.zeros(n, bool)
        before = np.ones(n)
        for j in range(kmax):
            if j == term - 1:
                before = np.where(stopped, 0.0, t)
            hit = (c[:, j] > 0) & ~stopped
            t = np.where(hit, t * (1.0 - c[:, j]), t)
            stopped |= hit & (t < 0.001)
        if term == 0:
            return dict(weight=np.where(stopped | (o.kind != 0), 0.0, t), g=1.0 / o.energy)
        k = term - 1
        ph, rk = phis[:, k], r[:, k]
        weight = before * c[:, k]
        tangent = np.stack((np.cos(psi), np.sin(psi), np.zeros_like(psi)), -1)
        radial = np.array([0.0, 0.0, 1.0])
        outward = np.cos(ph)[:, None] * radial + np.sin(ph)[:, None] * tangent
        point = np.where(np.isfinite(rk), rk, 0.0)[:, None] * outward
        ex, ey = self.axes
        ray_tangent = np.cos(ph)[:, None] * tangent - np.sin(ph)[:, None] * radial
        vel = np.cross(self.normal, outward)
        vel /= np.linalg.norm(vel, axis=-1, keepdims=True)
        rs = np.where(weight > 0, rk, 10.0)
        speed = 1.0 / np.sqrt(rs - 2.0)
        gamma = 1.0 / np.sqrt(1.0 - speed * speed)
        ef = gamma * (o.energy / np.sqrt(1.0 - 2.0 / rs) + speed * o.angular / rs * (ray_tangent * vel).sum(-1))
        return dict(weight=weight, point=np.stack((point @ ex, point @ ey), -1), radius=rs, g=1.0 / np.maximum(ef, 1e-6))

    def radiance(self, emission, state, source, alpha, psi, term, freq=False, sky=0.0):
        """Thin-ray radiance contributions of one term (n, 3), for tests and single-pixel use."""
        rec = self.records(alpha, psi, term)
        if term == 0:
            light = np.full((rec["weight"].size, 3), float(sky))
            return rec["weight"][:, None] * (shifted(light, rec["g"]) if freq else light)
        e = np.zeros((rec["weight"].size, 3))
        live = rec["weight"] > 0
        if live.any():
            e[live] = emission(state, source, rec["point"][live], rec["radius"][live])
            if freq:
                e[live] = shifted(e[live], rec["g"][live])
        return rec["weight"][:, None] * e

    # ------------------------------------------------------------------------------------------ one line
    def critical_x(self, y):
        """x where alpha = alpha_c on each line y (nan when outside the searched range)."""
        y = np.asarray(y, float)
        lo, hi = np.full(y.shape, -60.0), np.full(y.shape, 60.0)
        alo = self.patch.angles(lo, y)[0] - self.alpha_c
        ok = alo * (self.patch.angles(hi, y)[0] - self.alpha_c) < 0
        for _ in range(64):
            mid = 0.5 * (lo + hi)
            am = self.patch.angles(mid, y)[0] - self.alpha_c
            left = am * alo > 0
            lo, hi, alo = np.where(left, mid, lo), np.where(left, hi, mid), np.where(left, am, alo)
        return np.where(ok, 0.5 * (lo + hi), np.nan)

    def grid(self, x0, xc, per_decade):
        pts = [np.linspace(x0, x0 + 1.0, 65)]
        if np.isfinite(xc):
            off = 10.0 ** np.arange(-12.0, 1.7, 1.0 / per_decade)
            pts += [xc - off, xc + off]
        g = np.concatenate(pts)
        return np.unique(g[(g >= x0) & (g <= x0 + 1.0)])

    def breakpoints(self, x0, y, xc, per_decade):
        xs = self.grid(x0, xc, per_decade)
        a, p = self.patch.angles(xs, np.full_like(xs, y))
        r = self.geometry(a, p)[2]
        found = [x0, x0 + 1.0]
        if np.isfinite(xc) and x0 < xc < x0 + 1.0:
            found.append(xc)
        brackets = []
        for level in (R_IN, RAMP, R_OUT):
            f = r - level
            s = np.sign(f)
            change = (s[:-1] * s[1:] < 0)
            ii, kk = np.nonzero(change)
            for i, k in zip(ii, kk):
                lo, hi = xs[i], xs[i + 1]
                if np.isfinite(xc) and lo < xc < hi:
                    continue
                brackets.append((lo, hi, k, level, f[i, k]))
        if brackets:
            lo = np.array([b[0] for b in brackets])
            hi = np.array([b[1] for b in brackets])
            k = np.array([b[2] for b in brackets])
            level = np.array([b[3] for b in brackets])
            flo = np.array([b[4] for b in brackets])
            yy = np.full_like(lo, y)
            for _ in range(44):
                mid = 0.5 * (lo + hi)
                a, p = self.patch.angles(mid, yy)
                fm = self.geometry(a, p, int(k.max()) + 1)[2][np.arange(mid.size), k] - level
                left = fm * flo > 0
                lo, hi, flo = np.where(left, mid, lo), np.where(left, hi, mid), np.where(left, fm, flo)
            found += list(0.5 * (lo + hi))
        return np.unique(np.array(found)), xs

    def line_nodes(self, x0, y, xc, per_decade, dr_scale, sky_panels, textured=True):
        """Quadrature nodes (x, weight, term) of the inner integral over x in [x0, x0 + 1] at y."""
        bps, _ = self.breakpoints(x0, y, xc, per_decade)
        xs, ws, terms = [], [], []
        dr_max = (0.5 * TEXEL if textured else 0.25) * dr_scale
        for xa, xb in zip(bps[:-1], bps[1:]):
            if xb - xa <= 0:
                continue
            has_c = np.isfinite(xc) and not (xa < xc < xb)
            if has_c:
                sigma = 1.0 if xa >= xc else -1.0
                ta, tb = np.log(max(abs(xa - xc), 1e-300)), np.log(max(abs(xb - xc), 1e-300))
                ta, tb = min(ta, tb), max(ta, tb)
                ta = max(ta, np.log(1e-13))           # the measure below |x - xc| = 1e-13 px is neglected
                to_x = lambda t: xc + sigma * np.exp(t)
                jac = lambda t: np.exp(t)
            else:
                ta, tb = xa, xb
                to_x = lambda t: t
                jac = lambda t: np.ones_like(t)
            if tb <= ta:
                continue
            fine = np.linspace(ta, tb, 129)
            xf = to_x(fine)
            a, p = self.patch.angles(xf, np.full_like(xf, y))
            o, _, r = self.geometry(a, p)
            mid = len(fine) // 2
            state = np.where((r[mid] >= R_IN) & (r[mid] < R_OUT), np.where(r[mid] <= RAMP, 1, 2), 0)
            contributing = []
            for k in range(KMAX):
                if state[k]:
                    contributing.append(k + 1)
                    if state[k] == 1:
                        break
            else:
                if o.kind[mid] == 0:
                    contributing.append(0)
            for term in contributing:
                if term > 0:
                    variation = np.abs(np.diff(r[:, term - 1]))
                    variation = np.where(np.isfinite(variation), variation, 0.0)
                    # Importance: a term occupying a width w of the pixel contributes at most ~w of its value, so
                    # its panels may grow as 1 / sqrt(w) for the same absolute error (Gauss error ~ h^2 at kinks).
                    importance = min(1.0, np.sqrt(abs(xb - xa) / 0.05))
                    n_pan = int(max(4, np.ceil(variation.sum() / dr_max * importance)))
                    cum = np.concatenate(([0.0], np.cumsum(variation)))
                    edges = np.interp(np.linspace(0.0, cum[-1], n_pan + 1), cum, fine) if cum[-1] > 0 else np.linspace(ta, tb, n_pan + 1)
                    edges = np.maximum.accumulate(edges)
                else:
                    ramp = [k for k in range(KMAX) if state[k] == 2]
                    n_pan = sky_panels
                    for k in ramp:
                        v = np.abs(np.diff(r[:, k]))
                        n_pan = max(n_pan, int(np.ceil(np.where(np.isfinite(v), v, 0).sum() / 0.05)))
                    edges = np.linspace(ta, tb, n_pan + 1)
                h = np.diff(edges)
                nodes = (edges[:-1, None] + 0.5 * h[:, None] * (G3x[None, :] + 1.0)).ravel()
                weights = (0.5 * h[:, None] * G3w[None, :]).ravel() * jac(nodes)
                xs.append(to_x(nodes))
                ws.append(weights)
                terms.append(np.full(nodes.size, term))
        if not xs:
            return np.zeros(0), np.zeros(0), np.zeros(0, int)
        return np.concatenate(xs), np.concatenate(ws), np.concatenate(terms)

    # ----------------------------------------------------------------------------------------- one pixel
    def pixel_nodes(self, i, j, y_panels=4, per_decade=40, dr_scale=2.0, sky_panels=8, textured=True):
        """Quadrature nodes of pixel (i, j): x, y, weight (pixel area 1), term."""
        half = self.patch.pixels / 2
        x0, y0 = i - half, j - half
        edges = np.linspace(y0, y0 + 1.0, y_panels + 1)
        h = np.diff(edges)
        ys = (edges[:-1, None] + 0.5 * h[:, None] * (G4x[None, :] + 1.0)).ravel()
        wy = (0.5 * h[:, None] * G4w[None, :]).ravel()
        xcs = self.critical_x(ys)
        out = [[], [], [], []]
        for y, w, xc in zip(ys, wy, xcs):
            x, wx, t = self.line_nodes(x0, y, xc, per_decade, dr_scale, sky_panels, textured)
            for lst, v in zip(out, (x, np.full_like(x, y), wx * w, t)):
                lst.append(v)
        return tuple(np.concatenate(v) for v in out)

    def pixel(self, emission, state, source, i, j, freq=False, sky=0.0, **kw):
        """Pixel mean (3,) and per-term means {term: (3,)} for one source (tests and single pixels)."""
        x, y, w, t = self.pixel_nodes(i, j, textured=source in TEXTURED, **kw)
        a, p = self.patch.angles(x, y)
        per = {}
        for k in np.unique(t):
            sel = t == k
            per[int(k)] = (self.radiance(emission, state, source, a[sel], p[sel], int(k), freq, sky) * w[sel, None]).sum(0)
        return sum(per.values()) if per else np.zeros(3), per, int(x.size)
