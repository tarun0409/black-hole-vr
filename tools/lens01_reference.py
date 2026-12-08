"""Schwarzschild finite-observer reference by conserved-quantity quadrature (float64).
Angles increase along a past-directed ray from the outward radial basis towards its tangent.
No shader code, integration stepper, or SciPy dependency.
"""
from dataclasses import dataclass
from functools import lru_cache
from math import pi, sqrt

import numpy as np


def critical_cosine(r, falling):
    static_factor = (3 - r) * sqrt((r + 6) / r**3)
    if not falling:
        if r <= 2:
            raise ValueError("Static observers require r > 2")
        return static_factor
    k2 = 27 / r**2
    v = sqrt(2 / r)
    return (static_factor - k2 * v) / (1 + k2 * v**2)


def momentum(r, c, s, falling):
    """Construct past k in ingoing PG (T,r,phi), lower the index with g."""
    v = sqrt(2 / r)
    metric = np.array([[v*v-1, v, 0], [v, 1, 0], [0, 0, r*r]])
    if falling:
        observer, radial = np.array([1., -v, 0]), np.array([0., 1, 0])
    else:
        lapse = sqrt(1 - 2/r)
        observer, radial = np.array([1/lapse, 0, 0]), np.array([v/lapse, lapse, 0])
    k = -observer + c*radial + np.array([0, 0, s/r])
    cov = metric @ k
    return cov[0], cov[2], k[1], float(k @ cov), float(observer @ cov)


@lru_cache
def rule(n):
    x, w = np.polynomial.legendre.leggauss(n)
    theta = (x+1)*(pi/4)
    return np.sin(theta)**2, np.sin(2*theta)*w*(pi/4)


@dataclass
class Path:
    kind: str
    segments: list
    inverse_b2: float
    turn: float | None = None
    tol: float = 2e-12
    critical_delta: float = 0.

    def integral(self, a, b):
        lo, hi = sorted((a, b))
        if lo == hi:
            return 0.
        if lo < 1/3 < hi:
            return self.integral(lo, 1/3) + self.integral(1/3, hi)
        def gauss(left, right, n):
            z, w = rule(n)
            # Evaluate differences from a turning endpoint directly; subtracting
            # two near-equal inverse radii would destroy the endpoint accuracy.
            span = right-left
            u = left + span*z
            if self.turn is None:
                centered = (left-1/3) + span*z
                if right == 1/3:
                    centered = -span*z[::-1]
                q = self.critical_delta + centered**2*(2*u+1/3)
            else:
                d = (left-self.turn) + span*z
                if right == self.turn:
                    d = -span*z[::-1]
                root = self.turn
                q = d*(2*root*(3*root-1) + (6*root-1)*d + 2*d*d)
            if self.turn is None and self.inverse_b2 > 0.1:
                q = self.inverse_b2-u*u*(1-2*u)
            return float(span * np.dot(w, 1/np.sqrt(q)))
        def adapt(left, right, depth):
            high = gauss(left,right,32)
            if depth == 0 or abs(high-gauss(left,right,16)) < self.tol*(1+abs(high)):
                return high
            mid = (left+right)/2
            return adapt(left, mid, depth-1) + adapt(mid, right, depth-1)
        return adapt(lo, hi, 38)

    def angle(self):
        return sum(self.integral(a,b) for a,b in self.segments)

    def radius_at(self, angle):
        for a,b in self.segments:
            span = self.integral(a,b)
            if angle > span:
                angle -= span
                continue
            near, far = a,b
            for _ in range(45):
                mid = (near+far)/2
                if self.integral(a,mid) < angle:
                    near = mid
                else:
                    far = mid
            return 1/((near+far)/2)
        return None


def trace(r, c, s, falling):
    energy, angular, dr, _, _ = momentum(r,c,s,falling)
    if energy <= 0:
        return Path("excluded", [], 0)
    if angular == 0:
        return Path("escape" if c > 0 else "capture", [], 0)
    u = 1/r
    a = (energy/angular)**2
    delta = (dr/angular)**2 - (u-1/3)**2*(2*u+1/3)
    outward = dr > 0 or (dr == 0 and u < 1/3)
    root = None
    # Find the two allowed components of the radial potential. Only the
    # turning point in the observer's component can lie on this trajectory.
    if delta < 0:
        outer = u < 1/3
        low, high = (0., 1/3) if outer else (1/3, 0.5)
        for _ in range(64):
            mid = (low+high)/2
            q = delta+(mid-1/3)**2*(2*mid+1/3)
            if a < .01:
                q = a-mid**2*(1-2*mid)
            if (q > 0) == outer:
                low = mid
            else:
                high = mid
        root = (low+high)/2
        if abs(dr) < 1e-14:
            root = u
        if (outer and not outward) or (not outer and outward):
            end = 0 if outer else .5
            return Path("escape" if outer else "capture", [(u,root),(root,end)], a, root)
    if delta == 0 and (u==1/3 or (outward == (u>1/3))):
        return Path("critical", [], a)
    end = 0 if outward else .5
    return Path("escape" if outward else "capture", [(u,end)], a, root, critical_delta=delta)
