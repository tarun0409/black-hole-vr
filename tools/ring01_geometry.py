"""RING-01/01 higher-order image geometry from the independent float64 reference (tools/lens01_reference.py).

For an observer (falling along the film's trajectory, or static), an orbital plane psi and a disk radius R,
the k-th disk-plane crossing of the past-directed ray of launch angle alpha lies at orbit angle
phi_k = phi_1(psi) + (k - 1) pi (the crossing angle depends on the plane only) and radius rho_k(alpha) =
1/u(phi_k; alpha) from conserved-quantity quadrature. Roots of rho_k(alpha) = R, found on a logarithmic
grid in |alpha - alpha_c| on both sides of the critical angle and refined by bisection, give the images of
a thin ring at radius R. For each image: alpha_k, its separation delta_k = alpha_c - alpha_k from the
critical curve, d alpha / d R (angular width per unit radial width), the radial parity sign(d rho/d alpha),
and the ratios of successive orders, compared with the strong-deflection value e^-pi = 0.0432 (each extra
half-turn of the orbit plane; Darwin 1959, Bozza 2002 eq. 78 with a-bar = 1, Johnson et al. 2020 eq. 12).
The ratio is a property of the orbit near the photon sphere, so it transfers to finite-distance and moving
observers wherever alpha is a smooth function of the impact parameter near alpha_c (to first order the
aberration rescales delta and d alpha / d R by the same factor); the computation below checks that.
Run from the project venv: python tools/ring01_geometry.py
"""
import json
from math import cos, pi, sin
import sys

import numpy as np

from lens02_gpu import ROOT
from lens03_gpu import disk_normal
import lens01_reference as ref

OUT = ROOT / "renders/refinements/RING-01/01/geometry"
FALLING = (60.0, 30.0, 14.0, 5.0, 3.1, 2.0, 1.75, 1.0, 0.75)
STATIC = (60.0, 14.0, 5.0)
RADII = (6.0, 10.0, 18.0)
PSIS = (0.0, pi / 2, pi, 3 * pi / 2)
ORDERS = 5


def critical_angle(r, falling):
    c = ref.critical_cosine(r, falling)
    return float(np.arctan2(np.sqrt(max(1 - c * c, 0.0)), c))


def first_crossing(psi, normal):
    t = np.array([cos(psi), sin(psi), 0.0])
    angle = np.mod(np.arctan2(-normal[2], normal @ t), pi)
    return angle + pi if angle < 1e-5 else angle


def rho(r, falling, alpha, phi):
    path = ref.trace(r, cos(alpha), sin(alpha), falling)
    if path.kind == "excluded":
        return None
    return path.radius_at(phi)


def roots(r, falling, phi, R, alpha_c):
    """alpha where the crossing at orbit angle phi lies at radius R (both sides of alpha_c)."""
    found = []
    for side in (-1.0, 1.0):
        deltas = np.geomspace(1e-9, max(1e-6, (alpha_c if side < 0 else pi - alpha_c) - 1e-4), 70)
        alphas = alpha_c + side * deltas
        values = [rho(r, falling, a, phi) for a in alphas]
        for i in range(len(alphas) - 1):
            v0, v1 = values[i], values[i + 1]
            if v0 is None or v1 is None or (v0 - R) * (v1 - R) > 0:
                continue
            lo, hi, flo = alphas[i], alphas[i + 1], v0 - R
            for _ in range(48):
                mid = 0.5 * (lo + hi)
                vm = rho(r, falling, mid, phi)
                if vm is None:
                    break
                if (vm - R) * flo <= 0:
                    hi = mid
                else:
                    lo, flo = mid, vm - R
            a = 0.5 * (lo + hi)
            eps = max(1e-10, 1e-4 * abs(a - alpha_c))
            p, m = rho(r, falling, a + eps, phi), rho(r, falling, a - eps, phi)
            if p is None or m is None:
                continue
            slope = (p - m) / (2 * eps)                     # d rho / d alpha
            found.append(dict(alpha=a, delta=alpha_c - a, drho_dalpha=slope, dalpha_dR=1.0 / slope,
                              parity=int(np.sign(slope))))
    return found


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    normal = disk_normal()
    result = {"normal": normal.tolist(), "e_minus_pi": float(np.exp(-pi)), "states": {}}
    for falling, radii in ((True, FALLING), (False, STATIC)):
        for r in radii:
            alpha_c = critical_angle(r, falling)
            key = f"{'falling' if falling else 'static'} r {r:g}"
            entry = {"alpha_c": alpha_c, "shadow_angular_radius_deg": float(np.degrees(pi - alpha_c)), "images": {}}
            for psi in PSIS:
                phi1 = first_crossing(psi, normal)
                for R in RADII:
                    rows = []
                    for k in range(1, ORDERS + 1):
                        for image in roots(r, falling, phi1 + (k - 1) * pi, R, alpha_c):
                            image["order"] = k
                            rows.append(image)
                    entry["images"][f"psi {psi:.3f} R {R:g}"] = rows
            # Successive-order ratios on the escaping side (delta > 0), per (psi, R).
            ratios_delta, ratios_width = [], []
            for rows in entry["images"].values():
                by = {}
                for row in rows:
                    if row["delta"] > 0:
                        by.setdefault(row["order"], row)
                for k in range(1, ORDERS):
                    if k in by and k + 1 in by:
                        ratios_delta.append((k, by[k + 1]["delta"] / by[k]["delta"]))
                        ratios_width.append((k, abs(by[k + 1]["dalpha_dR"] / by[k]["dalpha_dR"])))
            entry["ratio_delta_by_order"] = {str(k): [float(v) for kk, v in ratios_delta if kk == k] for k in range(1, ORDERS)}
            entry["ratio_width_by_order"] = {str(k): [float(v) for kk, v in ratios_width if kk == k] for k in range(1, ORDERS)}
            result["states"][key] = entry
            summary = {k: (round(float(np.median(v)), 4) if v else None) for k, v in entry["ratio_width_by_order"].items()}
            print(key, f"shadow {entry['shadow_angular_radius_deg']:.3f} deg", "median width ratio k+1/k:", summary, flush=True)
            (OUT / "geometry.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
