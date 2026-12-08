"""LENS-01/02 converged lens-map reference (float64, CPU).

Spherical symmetry reduces the Schwarzschild observer-to-source map to one function per observer
state: a ray leaving the observer at polar angle alpha from the outward radial direction, with
azimuth psi about that axis, arrives from the source direction S = cos(Phi) r + sin(Phi) t(psi),
where Phi(alpha) is the total orbital angle swept to infinity and the azimuth is unchanged.

LensMap tabulates Phi on the escaping branch 0 < alpha < alpha_c in x = ln(alpha_c - alpha), where the
map is smooth (Phi ~ -x + C near the critical curve), from the LENS-01/01 quadrature reference
(lens01_reference.trace, tolerance 2e-12). Derivatives come from centred differences of that
reference with a step 1e-4 of the distance to the nearest singularity. Interpolation is cubic Hermite
in x. Images of point sources are found by inverting the monotone map (Muller and Frauendiener's
forward approach, valid because of the symmetry).

Observer-to-source Jacobian in the symmetric frames (e_alpha, n) -> (E_Phi, n):
    diag(dPhi/dalpha, sin(Phi) / sin(alpha))      (source footprint of an image element)
Its inverse gives image magnification: mu = |sin(alpha) / (sin(Phi) dPhi/dalpha)|.
"""
from functools import lru_cache
from math import acos, cos, log, pi, sin

import numpy as np

from lens01_reference import critical_cosine, trace


def critical_angle(r, falling):
    return acos(critical_cosine(r, falling))


def phi(r, alpha, falling):
    path = trace(r, cos(alpha), sin(alpha), falling)
    if path.kind != "escape":
        raise ValueError(f"alpha={alpha} at r={r} is {path.kind}")
    return path.angle()


def dphi(r, alpha, falling):
    """dPhi/dalpha by centred differences of the quadrature reference."""
    edge = critical_angle(r, falling)
    h = 1e-4 * min(edge - alpha, alpha, 1.0)
    return (phi(r, alpha + h, falling) - phi(r, alpha - h, falling)) / (2 * h)


class LensMap:
    def __init__(self, r, falling, points=900, lo=1e-11):
        self.r, self.falling = r, falling
        self.edge = critical_angle(r, falling)
        hi = self.edge * (1 - 1e-7)
        self.x = np.linspace(log(lo), log(hi), points)
        delta = np.exp(self.x)
        alpha = self.edge - delta
        self.phi = np.array([phi(r, a, falling) for a in alpha])
        self.dphi = np.array([dphi(r, a, falling) for a in alpha])
        self.dx = -self.dphi * delta            # dPhi/dx with x = ln(alpha_c - alpha)
        if np.any(np.diff(self.phi) > 0):
            raise RuntimeError("Phi is not monotone in alpha")

    def _locate(self, x):
        i = np.clip(np.searchsorted(self.x, x) - 1, 0, len(self.x) - 2)
        h = self.x[i + 1] - self.x[i]
        return i, h, (x - self.x[i]) / h

    def __call__(self, alpha):
        """Phi(alpha); NaN outside the escaping branch."""
        alpha = np.asarray(alpha, float)
        delta = self.edge - alpha
        ok = (delta > np.exp(self.x[0])) & (alpha > 0)
        x = np.log(np.where(ok, delta, 1.0))
        i, h, t = self._locate(x)
        h00, h10, h01, h11 = 2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2
        value = h00*self.phi[i] + h10*h*self.dx[i] + h01*self.phi[i+1] + h11*h*self.dx[i+1]
        value = np.where(alpha <= 0, 0.0, value)
        return np.where(ok | (alpha <= 0), value, np.nan)

    def derivative(self, alpha):
        alpha = np.asarray(alpha, float)
        delta = self.edge - alpha
        x = np.log(np.clip(delta, np.exp(self.x[0]), None))
        i, h, t = self._locate(x)
        d00, d10, d01, d11 = 6*t**2 - 6*t, 3*t**2 - 4*t + 1, -6*t**2 + 6*t, 3*t**2 - 2*t
        dx = (d00*self.phi[i] + d10*h*self.dx[i] + d01*self.phi[i+1] + d11*h*self.dx[i+1]) / h
        return -dx / delta

    def inverse(self, target):
        """alpha with Phi(alpha) = target (array), by Newton iteration on x = ln(alpha_c - alpha)."""
        target = np.asarray(target, float)
        x = np.interp(target, self.phi[::-1], self.x[::-1])
        for _ in range(6):
            alpha = self.edge - np.exp(x)
            slope = -self.derivative(alpha) * np.exp(x)
            x = np.clip(x - (self(alpha) - target) / slope, self.x[0], self.x[-1])
        return self.edge - np.exp(x)

    def images(self, theta, orders=4):
        """Image polar angles, side (+1 same azimuth, -1 opposite) and magnifications of a point source
        at polar angle theta from the outward radial direction: Phi = theta + 2 pi n or 2 pi - theta + 2 pi n."""
        out = []
        for n in range(orders):
            for side, target in ((1, theta + 2*pi*n), (-1, 2*pi - theta + 2*pi*n)):
                if target <= self.phi[-1] or target > self.phi[0]:
                    continue
                lo, hi = 0.0, self.edge * (1 - 1e-12)
                for _ in range(200):
                    mid = 0.5 * (lo + hi)
                    if self(mid) < target:
                        lo = mid
                    else:
                        hi = mid
                    if hi - lo < 1e-15:
                        break
                a = 0.5 * (lo + hi)
                mu = abs(sin(a) / (sin(theta) * self.derivative(a)))
                out.append(dict(order=n, side=side, alpha=a, mu=float(mu)))
        return sorted(out, key=lambda item: item["alpha"])


@lru_cache(maxsize=None)
def lens_map(r, falling=True, points=900):
    return LensMap(r, falling, points)


def validate(r, falling, samples=40, seed=7):
    """Interpolation error of the table against the quadrature at random escaping angles."""
    m = lens_map(r, falling)
    rng = np.random.default_rng(seed)
    x = rng.uniform(m.x[0] + 1, m.x[-1], samples)
    alpha = m.edge - np.exp(x)
    exact = np.array([phi(r, a, falling) for a in alpha])
    deriv = np.array([dphi(r, a, falling) for a in alpha])
    return dict(r=r, falling=falling, edge_deg=float(np.degrees(m.edge)),
                phi_max_error_rad=float(np.max(np.abs(m(alpha) - exact))),
                dphi_max_relative_error=float(np.max(np.abs(m.derivative(alpha) / deriv - 1))))
