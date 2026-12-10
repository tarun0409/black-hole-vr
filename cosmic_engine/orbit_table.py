"""RING-01/03: high-precision orbit tables for near-critical escaping rays (experimental, LENS_ORBIT_TABLE).

The closed-form Schwarzschild orbit (Jacobi elliptic functions of the cubic (du/dphi)^2 = 2u^3 - u^2 + 1/b^2, the
complementary modulus from 1/b^2 - 1/27 without cancellation; validated in RING-01/02 against quadrature and RK4,
tools/ring02_orbit.py being the independent reference copy) is tabulated per observer state in float64 and stored
as float32 for the GPU:
    columns l = ln(delta), delta = alpha_c - alpha the critical distance on the escaping side (uniform in l)
    rows    two blocks: y = phi for phi < phi_end / 2 (the incoming leg, where u depends on phi alone), then
            y = phi + l, the orbit angle sheared by the strong-deflection shift (the departing leg)
    texels  (u, du/dphi, du/dl, d^2u/dl^2); the footprint needs w = du/dalpha = -du/dl / delta and
            v = d^2u/dalpha^2 = (d^2u/dl^2 - du/dl) / delta^2
and a 1D table phi_end(l), the orbit angle at escape: a crossing at phi exists only for phi < phi_end.
Scope: escaping rays only (where crossings 2 and higher meet the 6-18 r_g disk); every other ray keeps RK4.
"""
from math import pi, sqrt
import time

import numpy as np

SQ27 = sqrt(27.0)
TABLE = dict(n_l=256, n_p=1024, n_s=1024, delta_min=1e-12, delta_max=0.05)


# --------------------------------------------------------------------------------------------- elliptic functions
def carlson_rf(x, y, z):
    """Carlson's symmetric integral R_F(x, y, z) by duplication (x, y, z >= 0, at most one zero), vectorised.
    Iterates until the arguments agree to 1e-3, where the fifth-order series is exact to ~1e-18."""
    x, y, z = (np.array(v, dtype=float) for v in np.broadcast_arrays(x, y, z))
    for _ in range(60):
        a = (x + y + z) / 3.0
        if a.size == 0 or np.max(np.abs(np.stack((x, y, z)) - a) / a) < 1e-3:
            break
        sx, sy, sz = np.sqrt(x), np.sqrt(y), np.sqrt(z)
        lam = sx * (sy + sz) + sy * sz
        x, y, z = 0.25 * (x + lam), 0.25 * (y + lam), 0.25 * (z + lam)
    a = (x + y + z) / 3.0
    X, Y = 1.0 - x / a, 1.0 - y / a
    Z = -(X + Y)
    e2, e3 = X * Y - Z * Z, X * Y * Z
    return (1.0 - e2 / 10.0 + e3 / 14.0 + e2 * e2 / 24.0 - 3.0 * e2 * e3 / 44.0) / np.sqrt(a)


def ellip_k(m1):
    """Complete integral K(m) from the complementary parameter m1 = 1 - m."""
    return carlson_rf(0.0, m1, 1.0)


def ellip_f(phi, m1):
    """Incomplete integral F(phi | m), 0 <= phi <= pi, from m1 = 1 - m."""
    phi = np.asarray(phi, float)
    folded = phi > 0.5 * pi
    p = np.where(folded, pi - phi, phi)
    s, c = np.sin(p), np.cos(p)
    f = s * carlson_rf(c * c, c * c + m1 * s * s, 1.0)
    return np.where(folded, 2.0 * ellip_k(m1) - f, f)


def jacobi_sn_cn(u, m1):
    """sn(u | m), cn(u | m) from m1 = 1 - m by the arithmetic-geometric mean (A&S 16.4.14), iterated until
    c_n / a_n < 1e-17 for every argument."""
    u = np.asarray(u, float)
    m1 = np.broadcast_to(np.asarray(m1, float), u.shape)
    a = np.ones_like(u)
    b = np.sqrt(m1)
    a_s, c_s = [a], [np.sqrt(np.maximum(1.0 - m1, 0.0))]
    for _ in range(40):
        a, b, c = 0.5 * (a + b), np.sqrt(a * b), 0.5 * (a - b)
        a_s.append(a)
        c_s.append(c)
        if u.size == 0 or np.max(c / a) < 1e-17:
            break
    steps = len(a_s) - 1
    phi = (2.0 ** steps) * a * u
    for i in range(steps, 0, -1):
        phi = 0.5 * (phi + np.arcsin(np.clip(c_s[i] / a_s[i] * np.sin(phi), -1.0, 1.0)))
    return np.sin(phi), np.cos(phi)


# ------------------------------------------------------------------------------------------------------- observer
def disk_normal(inclination_deg=68.0, roll_deg=8.0):
    inc, roll = np.radians([inclination_deg, roll_deg])
    return np.array([np.sin(roll) * np.sin(inc), np.cos(roll) * np.sin(inc), np.cos(inc)])


def disk_axes(normal):
    ex = np.cross(normal, [0.0, 1.0, 0.0])
    ex /= np.linalg.norm(ex)
    return ex, np.cross(normal, ex)


def critical_alpha(r):
    from .lens import critical_angle
    return critical_angle(r, True)


def delta_a(r, alpha, alpha_c):
    """a - 1/27 for launch angles alpha (falling observer), by a difference formula near alpha_c."""
    v = sqrt(2.0 / r)
    c, s = np.cos(alpha), np.sin(alpha)
    energy, angular = 1.0 + v * c, r * s
    d = alpha - alpha_c
    mean = 0.5 * (alpha + alpha_c)
    half = np.sin(0.5 * d)
    f_near = -2.0 * half * (SQ27 * v * np.sin(mean) + r * np.cos(mean))   # sqrt27 E - L, f(alpha_c) = 0
    f = np.where(np.abs(d) < 0.05, f_near, SQ27 * energy - angular)
    return f * (SQ27 * energy + angular) / (27.0 * angular * angular)


# ---------------------------------------------------------------------------------------------------------- orbits
class Orbits:
    """Rays from a falling observer at radius r, launch angles alpha (arrays). Attributes per ray:
    kind 0 escape, 1 capture, 2 excluded (E <= 0), 3 confined (never reaches r > 3); phi_end, the orbit angle at
    escape (u = 0) or capture (u = 1/2 moving inward); u_at(phi) for arrays of phi broadcast against the rays."""

    def __init__(self, r, alpha, alpha_c=None):
        self.r = float(r)
        alpha = np.asarray(alpha, float)
        self.alpha = alpha
        alpha_c = critical_alpha(r) if alpha_c is None else alpha_c
        v = sqrt(2.0 / r)
        c, s = np.cos(alpha), np.sin(alpha)
        self.energy = 1.0 + v * c
        self.angular = r * s
        u0 = 1.0 / r
        up0 = -(v + c) / (r * np.maximum(s, 1e-300))
        self.sign = np.where(up0 > 0, 1.0, -1.0)
        delta = delta_a(r, alpha, alpha_c)
        self.delta = delta
        shape = alpha.shape
        self.kind = np.zeros(shape, int)
        self.phi_end = np.zeros(shape)
        self.case1 = delta < 0
        # Case I: three real roots.
        eta = (2.0 / 3.0) * np.arcsin(np.sqrt(np.clip(-27.0 * delta, 0.0, 1.0)))
        ce = np.cos(eta)
        u1a = 1.0 / 6.0 - ce / 3.0
        d21 = (np.cos(pi / 3 + eta) + ce) / 3.0
        d31 = (np.cos(pi / 3 - eta) + ce) / 3.0
        d32 = np.sin(eta) / sqrt(3.0)
        u2 = u1a + d21
        m1a = d32 / d31
        omega = np.sqrt(0.5 * d31)
        c1 = self.case1
        ka, z0, zinf = (np.zeros(shape) for _ in range(3))
        if c1.any():
            ka[c1] = ellip_k(m1a[c1])
            s0 = np.clip((u0 - u1a[c1]) / d21[c1], 0.0, 1.0)
            z0[c1] = ellip_f(np.arcsin(np.sqrt(s0)), m1a[c1])
            zinf[c1] = ellip_f(np.arcsin(np.sqrt(np.clip(-u1a[c1] / d21[c1], 0.0, 1.0))), m1a[c1])
        confined = self.case1 & (u0 > u2 + 1e-15)
        phi_end_1 = np.where(self.sign > 0, (2.0 * ka - zinf - z0), (z0 - zinf)) / omega
        # Case II: one real root u1 and a complex pair.
        dpos = np.maximum(delta, 0.0)
        q = 1.0 / 108.0 + 0.5 * dpos
        disc = 0.25 * dpos * (1.0 / 108.0 + 0.25 * dpos)
        sd = np.sqrt(disc)
        cp, cm = np.cbrt(-0.5 * q + sd), np.cbrt(-0.5 * q - sd)
        u1b = 1.0 / 6.0 + cp + cm
        gamma = sqrt(3.0) * sd / (cp * cp + cp * cm + cm * cm)
        bu = 0.25 - 1.5 * u1b                       # beta - u1
        amp = np.sqrt(bu * bu + gamma * gamma)
        m1b = gamma * gamma / (2.0 * amp * (amp + bu))
        scale = np.sqrt(2.0 * amp)

        c2 = ~c1
        w0, w_escape, w_capture = (np.zeros(shape) for _ in range(3))

        def w_of(u):
            d = u - u1b[c2]
            return ellip_f(np.arccos(np.clip((amp[c2] - d) / (amp[c2] + d), -1.0, 1.0)), m1b[c2])
        if c2.any():
            w0[c2], w_escape[c2], w_capture[c2] = w_of(u0), w_of(0.0), w_of(0.5)
        phi_end_2 = np.where(self.sign > 0, np.where(u0 < 0.5, (w_capture - w0) / scale, 0.0), (w0 - w_escape) / scale)
        self.kind = np.where(self.case1, np.where(confined, 3, 0), np.where(self.sign > 0, 1, 0))
        self.kind = np.where(self.energy <= 0, 2, self.kind)
        self.phi_end = np.where(self.case1, np.where(confined, 0.0, phi_end_1), phi_end_2)
        self.phi_end = np.where(self.energy <= 0, 0.0, self.phi_end)
        self._p = dict(u1a=u1a, d21=d21, m1a=m1a, omega=omega, z0=z0, ka=ka, u1b=u1b, amp=amp, m1b=m1b, scale=scale, w0=w0)

    def u_at(self, phi):
        """Inverse radius at orbit angles phi (shape (..., n) against rays (...,)): valid where phi <= phi_end."""
        p = self._p
        phi = np.asarray(phi, float)
        extra = phi.ndim > self.alpha.ndim
        shape = np.broadcast_shapes(phi.shape, self.alpha.shape + ((1,) if extra else ()))
        phi = np.broadcast_to(phi, shape)
        ex = lambda a: np.broadcast_to(np.expand_dims(a, -1) if extra else a, shape)
        case1 = ex(self.case1)
        out = np.empty(shape)
        i1, i2 = np.nonzero(case1), np.nonzero(~case1)
        if i1[0].size:
            sn, _ = jacobi_sn_cn(ex(p["z0"])[i1] + ex(self.sign)[i1] * ex(p["omega"])[i1] * phi[i1], ex(p["m1a"])[i1])
            out[i1] = ex(p["u1a"])[i1] + ex(p["d21"])[i1] * sn * sn
        if i2[0].size:
            _, cn = jacobi_sn_cn(ex(p["w0"])[i2] + ex(self.sign)[i2] * ex(p["scale"])[i2] * phi[i2], ex(p["m1b"])[i2])
            out[i2] = ex(p["u1b"])[i2] + ex(p["amp"])[i2] * (1.0 - cn) / (1.0 + cn)
        return out

    def phase(self, phi):
        """Case I elliptic argument z(phi) relative to the periapsis K (z = K at the turning point)."""
        p = self._p
        phi = np.asarray(phi, float)
        ex = lambda a: np.expand_dims(a, -1) if phi.ndim > self.alpha.ndim else a
        return ex(p["z0"]) + ex(self.sign) * ex(p["omega"]) * phi - ex(p["ka"])


def build(r, n_l=TABLE["n_l"], n_p=TABLE["n_p"], n_s=TABLE["n_s"], delta_min=TABLE["delta_min"],
          delta_max=TABLE["delta_max"], h_l=1e-3, h_phi=1e-4):
    """The orbit table of observer radius r: one float32 array (n_p + n_s, n_l, 4) - plain rows (y = phi, for
    phi < phi_end / 2, the incoming leg) then sheared rows (y = phi + l, the departing leg) - the float32
    phi_end (n_l,), the grid (l0, dl, yp0, dyp, ys0, dys) and the CPU seconds."""
    if not (np.isfinite(r) and r > 0.0):
        raise ValueError(f"Invalid observer radius {r}")
    began = time.perf_counter()
    alpha_c = critical_alpha(r)
    l = np.linspace(np.log(delta_min), np.log(delta_max), n_l)
    pe = Orbits(r, alpha_c - np.exp(l), alpha_c).phi_end
    mid = 0.5 * pe
    yp = np.linspace(0.0, float(mid.max()) + 0.25, n_p)
    ys = np.linspace(float((mid + l).min()) - 0.25, float((pe + l).max()) + 0.25, n_s)
    parts = []
    for y, shear in ((yp, False), (ys, True)):
        L, Y = np.meshgrid(l, y, indexing="ij")
        phi = Y - (L if shear else 0.0)

        def u_of(ls, ph):
            return Orbits(r, alpha_c - np.exp(ls), alpha_c).u_at(ph)
        u0, up, um = u_of(l, phi), u_of(l + h_l, phi), u_of(l - h_l, phi)
        uf, ub = u_of(l, phi + h_phi), u_of(l, phi - h_phi)
        parts.append(np.stack((u0, (uf - ub) / (2 * h_phi), (up - um) / (2 * h_l), (up - 2 * u0 + um) / h_l ** 2), -1))
    table = np.concatenate([x.transpose(1, 0, 2) for x in parts], 0)          # rows: y; columns: l
    grid = (float(l[0]), float(l[1] - l[0]), float(yp[0]), float(yp[1] - yp[0]), float(ys[0]), float(ys[1] - ys[0]))
    return table.astype(np.float32), pe.astype(np.float32), grid, time.perf_counter() - began
