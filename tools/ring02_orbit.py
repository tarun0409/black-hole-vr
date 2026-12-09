"""RING-01/02: closed-form Schwarzschild orbits for the higher-order reference integrals (float64, numpy only).

In the orbital plane the inverse radius u = 1/r of a light ray obeys (du/dphi)^2 = P(u) = 2u^3 - u^2 + a with
a = 1/b^2 = (E/L)^2 (G = c = M = 1, so the horizon is u = 1/2 and the photon sphere u = 1/3). P is a cubic, so
u(phi) is a Jacobi elliptic function of phi (Darwin 1959; Gralla and Lupsasca 2020 for the Kerr generalisation):

  a < 1/27 (scattered, b > b_c): three real roots u1 < 0 < u2 <= 1/3 <= u3;
      u(phi) = u1 + (u2 - u1) sn^2(z0 + s w phi | m), w = sqrt((u3 - u1)/2), m = (u2 - u1)/(u3 - u1)
  a > 1/27 (plunging or escaping without a turning point): one real root u1 and a complex pair beta +- i gamma;
      u(phi) = u1 + A (1 - cn(W)) / (1 + cn(W)), W = W0 + s sqrt(2A) phi, A^2 = (beta - u1)^2 + gamma^2,
      m = (A + beta - u1) / (2A)
with s the sign of du/dphi at the observer (s = +1: the past-directed ray moves inward). Near the critical curve
both moduli approach 1; the complementary modulus m1 = 1 - m is computed without cancellation from
Delta = a - 1/27, itself evaluated by a difference formula about the critical angle, and the elliptic functions
below take m1 directly (Carlson's R_F by duplication for F(phi|m) and K(m), the AGM / descending Landen
transformation for sn and cn: Abramowitz and Stegun 16.4, 17.6; Carlson 1995).

The observer and conventions are those of the renderer (black_hole.frag, schwarzschild.glsl) and of the
independent quadrature reference tools/lens01_reference.py, against which this module is validated
(python tools/ring02_orbit.py): a radially falling observer at radius r (Painleve-Gullstrand, outward radial
+z), photon direction d in the observer's frame, cos(alpha) = d.z, E = 1 + sqrt(2/r) cos(alpha) (photon energy
in the observer frame 1), L = r sin(alpha), du/dphi(0) = -(sqrt(2/r) + cos(alpha)) / (r sin(alpha)); the orbital
plane is spanned by the radial axis and tangent t = (cos psi, sin psi, 0); disk-plane crossings at
phi_k = phi_1(psi) + (k - 1) pi.
"""
from math import pi, sqrt

import numpy as np

import lens01_reference as ref

SQ27 = sqrt(27.0)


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
    c = ref.critical_cosine(r, True)
    return float(np.arctan2(sqrt(max(1.0 - c * c, 0.0)), c))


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


def first_crossing(psi, normal):
    """phi_1 for orbital planes psi (the renderer's rule, black_hole.frag)."""
    plane_x = normal[2]
    plane_y = normal[0] * np.cos(psi) + normal[1] * np.sin(psi)
    phi1 = np.mod(np.arctan2(-plane_x, plane_y), pi)
    return np.where(phi1 < 1e-5, phi1 + pi, phi1)


def validate():
    """Compare radii at disk crossings with the quadrature reference (tools/lens01_reference.py)."""
    rng = np.random.default_rng(1)
    normal = disk_normal()
    worst = {}
    for r in (60.0, 14.0, 5.0, 3.05, 2.0, 1.0, 0.75):
        ac = critical_alpha(r)
        deltas = np.concatenate([-np.geomspace(1e-9, 0.3, 9), np.geomspace(1e-9, 0.3, 9)])
        alphas = np.clip(ac + deltas, 1e-3, pi - 1e-3)
        psis = rng.uniform(0, 2 * pi, alphas.size)
        orb = Orbits(r, alphas, ac)
        phi1 = first_crossing(psis, normal)
        k = np.arange(6)
        phis = phi1[:, None] + pi * k[None, :]
        u = orb.u_at(phis)
        errs = []
        for i, alpha in enumerate(alphas):
            path = ref.trace(r, np.cos(alpha), np.sin(alpha), True)
            kind = {"escape": 0, "capture": 1, "excluded": 2}.get(path.kind, -1)
            total = path.angle() if path.kind in ("escape", "capture") else 0.0
            if kind != orb.kind[i] and not (orb.kind[i] == 3 and path.kind == "capture"):
                errs.append(("kind", path.kind, int(orb.kind[i]), float(deltas[i])))
                continue
            if orb.kind[i] in (0, 1):
                errs.append(("phi_end", abs(total - orb.phi_end[i]) / max(total, 1.0)))
            for j in k:
                if phis[i, j] < min(total, orb.phi_end[i]) - 1e-6:
                    rq = path.radius_at(phis[i, j])
                    if rq is not None and rq < 40:
                        errs.append(("radius", abs(1.0 / u[i, j] - rq) / rq, int(j + 1), float(deltas[i])))
        num = [e for e in errs if e[0] in ("radius", "phi_end")]
        worst[r] = dict(radius_rel_max=max([e[1] for e in num if e[0] == "radius"], default=0.0),
                        phi_end_rel_max=max([e[1] for e in num if e[0] == "phi_end"], default=0.0),
                        kind_mismatch=[e for e in errs if e[0] == "kind"], compared=len(num))
        print(r, worst[r], flush=True)
    return worst


if __name__ == "__main__":
    validate()
