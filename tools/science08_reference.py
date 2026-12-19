"""SCIENCE-01/08 independent single-ray reference for the vertical-structure and rotation variants.

Extends the /06 NumPy reference (tools/science06_reference.py: its RK4 orbit, Hermite dense output, 3-D static-frame kinematics, CIE Y
from cosmic_engine.spectral and uniform midpoint transfer) with methods distinct from the C++ tracer (tools/science08/atmosphere08.cpp):

  profile   tau_v(h) = tau0 F(h/a), F tabulated by cumulative trapezoid integration of the normalised density p e^(-u^p)/Gamma(1/p) on a
            fine grid (the tracer uses the incomplete gamma function); the extinction per unit proper path is tau0 p e^(-(h/a)^p)/(a Gamma(1/p)).
  faces     depth one by bisection on that table, per table row; "matched" puts depth one at the Gaussian height h1 by choosing a.
  length    h = z, or the proper length l(z) = int_0^z sqrt(rho^2/r^2 + (z'/r)^2/(1 - 2/r)) dz' by a 64-point trapezoid.
  rotation  Omega about the disk normal: 0 rho^-3/2, 1 r^-3/2, 2 rho^-3/2 (1 - 2/r)/(1 - 2/rho), 3 rho^-3/2 (1 + eta min(h/h1, 3)^2); the gas
            velocity v = Omega rho / sqrt(1 - 2/r) in the static frame; g and mu from 3-D vectors.
  split     V before the first surface sample is reported separately (volume_above).
Usage: python tools/science08_reference.py LIST.txt TRACER.csv OUT.csv P MATCHED LENGTH ROT ETA [samples]
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science06_reference as SR  # noqa: E402

OUTER = SR.OUTER


class Profile:
    def __init__(self, p):
        self.p = p
        u = np.linspace(0, 40.0, 800001)
        dens = p * np.exp(-u ** p) / math.gamma(1 / p)
        cum = np.concatenate([[0.0], np.cumsum(0.5 * (dens[1:] + dens[:-1]) * np.diff(u))])
        self.u, self.F = u, cum[-1] - cum           # F(u) = int_u^inf density
        self.F /= self.F[0]                         # unit column (trapezoid normalisation)
        self.aRMS = math.sqrt(math.gamma(1 / p) / math.gamma(3 / p))

    def tau(self, u):
        return np.interp(u, self.u, self.F, right=0.0)

    def dens(self, u):
        return self.p * np.exp(-np.asarray(u) ** self.p) / math.gamma(1 / self.p)

    def depth_one(self, tau0):
        lo, hi = 0.0, 40.0
        for _ in range(200):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if tau0 * self.tau(m) > 1 else (lo, m)
        return 0.5 * (lo + hi)


def proper(rho, z):
    t = np.linspace(0, 1, 65)
    zz = np.multiply.outer(np.asarray(z, float), t)
    rr = np.sqrt(np.asarray(rho, float)[..., None] ** 2 + zz ** 2)
    f = np.sqrt((np.asarray(rho, float)[..., None] ** 2 + zz ** 2 / (1 - 2 / rr)) / rr ** 2)
    return np.trapezoid(f, zz, axis=-1)


class Variant:
    def __init__(self, model, p=2.0, matched=False, length=0, rot=0, eta=0.0):
        self.p, self.matched, self.length, self.rot, self.eta = p, matched, length, rot, eta
        self.prof = Profile(p)
        rr, H, es, fc = model["rho"], model["H"], model["es"], model["face"]
        self.h1 = fc.copy()                          # Gaussian depth-one height (in the height variable)
        aH = np.full(rr.size, self.prof.aRMS)
        face_h = np.zeros(rr.size)
        for i in range(rr.size):
            if es[i] >= 1:
                u1 = self.prof.depth_one(es[i])
                if matched and fc[i] > 0:
                    aH[i] = fc[i] / (u1 * H[i])
                    face_h[i] = fc[i]
                else:
                    face_h[i] = u1 * aH[i] * H[i]
        if p == 2 and not matched:
            face_h = fc.copy()                       # the tabulated Gaussian face
        self.aH = aH
        if length == 1:                              # coordinate height of the proper depth-one length
            face_z = face_h.copy()
            for i in range(rr.size):
                if face_h[i] > 0:
                    lo, hi = 0.0, 2 * face_h[i]
                    for _ in range(80):
                        m = 0.5 * (lo + hi)
                        lo, hi = (m, hi) if proper(rr[i], m) < face_h[i] else (lo, m)
                    face_z[i] = 0.5 * (lo + hi)
            self.face = face_z
        else:
            self.face = face_h

    def height(self, rho, z):
        return proper(rho, z) if self.length == 1 else z

    def omega(self, rho, z, u, model):
        o = rho ** -1.5
        if self.rot == 1:
            return u ** 1.5
        if self.rot == 2:
            return o * (1 - 2 * u) / (1 - 2 / rho)
        if self.rot == 3:
            h1 = np.interp(rho, model["rho"], self.h1)
            q = np.where(h1 > 0, np.minimum(3.0, self.height(rho, z) / np.where(h1 > 0, h1, 1)), 0.0)
            return o * (1 + self.eta * q * q)
        return o


def kinematics(phi, u, w, E, L, nrm, omega, slope=None, sign=None):
    """g (and mu) for gas rotating at angular velocity omega about the disk normal (3-D vectors in the static frame)."""
    c, s = np.cos(phi), np.sin(phi)
    rhat = np.stack([c, s, np.zeros_like(c)], -1)
    that = np.stack([-s, c, np.zeros_like(c)], -1)
    lapse = np.sqrt(1 - 2 * u)
    p = (L * w / lapse)[:, None] * rhat - (L * u)[:, None] * that
    cz = rhat @ nrm
    st = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
    az = np.cross(np.broadcast_to(nrm, rhat.shape), rhat) / st[:, None]
    rho = st / u
    v = omega * rho / lapse
    if np.any(v >= 1):
        raise ValueError("spacelike flow")
    gam = 1 / np.sqrt(1 - v * v)
    g = 1 / (gam * (E / lapse - v * np.einsum("ij,ij->i", p, az)))
    if slope is None:
        return g, rho, None
    rho_hat = (rhat - cz[:, None] * nrm) / st[:, None]
    grad = sign[:, None] * nrm - slope[:, None] * rho_hat
    theta = (cz[:, None] * rhat - nrm) / st[:, None]
    n = (lapse * np.einsum("ij,ij->i", grad, rhat))[:, None] * rhat + np.einsum("ij,ij->i", grad, theta)[:, None] * theta
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return g, rho, g * np.einsum("ij,ij->i", p, n)


def ray(model, light, var, R, alpha, psi, samples=65536, window=0.32, limb=2.06, cut=None):
    norm = 1 + 2 * limb / 3
    nrm = SR.frame(alpha, psi)
    root = math.atan2(nrm[0], -nrm[1])
    E, L, h, us, ws = SR.orbit(R, alpha)
    end = (us.size - 1) * h
    out = {"plane": 0.0, "es": 0.0, "volume": 0.0, "volume_above": 0.0, "coverP": 0.0, "coverES": 0.0, "depth": 0.0, "maxTau": 0.0}
    if E <= 0:
        return out
    rr, HH, ee = model["rho"], model["H"], model["es"]
    fc = var.face
    tau, got_es, mid = 0.0, False, root
    cut = cut if cut is not None else (9.0 if (var.p == 2 and not var.matched) else 40.0)
    while mid - window < end:
        if not out["coverP"] and mid <= end:
            u, w = SR.hermite(us, ws, h, np.array([mid]))
            if 1 / 200 <= u[0] <= 1 / 6:
                rho0 = 1 / u[0]
                g, rho, mu = kinematics(np.array([mid]), u, w, E, L, nrm, np.array([rho0 ** -1.5]), np.zeros(1), np.ones(1))
                out.update(coverP=1.0, plane=float(light.Y(rho, g)[0] * (1 + limb * abs(mu[0])) / norm))
        lo, hi = max(0.0, mid - window), min(end, mid + window)
        if hi > lo and tau < 30:
            d = (hi - lo) / samples
            p = lo + (np.arange(samples) + 0.5) * d
            u, w = SR.hermite(us, ws, h, p)
            cz = nrm[0] * np.cos(p) + nrm[1] * np.sin(p)
            st = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
            rho = st / np.where(u > 0, u, np.nan)
            z = np.abs(cz) / np.where(u > 0, u, np.nan)
            ok = (u > 0) & (rho >= rr[0]) & (rho <= OUTER)
            if ok.any():
                i = np.flatnonzero(ok)
                ro, zz = rho[i], z[i]
                Hh, col, face = np.interp(ro, rr, HH), np.interp(ro, rr, ee), np.interp(ro, rr, fc)
                aH = np.interp(ro, rr, var.aH)
                hv = var.height(ro, zz)
                s = hv / Hh
                if var.p == 2 and not var.matched:
                    from math import erfc
                    tv = col * np.vectorize(erfc)(s / math.sqrt(2))
                    k = col * math.sqrt(2 / math.pi) * np.exp(-s * s / 2) / Hh
                else:
                    uu = s / aH
                    tv = col * var.prof.tau(uu)
                    k = col * var.prof.dens(uu) / (aH * Hh)
                live = s <= cut
                k, tv = np.where(live, k, 0.0), np.where(live, tv, 0.0)
                if i[0] > 0 and rho[i[0] - 1] > OUTER and tv[0] >= 1 and tau < 30:
                    tau = 40
                    break
                om = var.omega(ro, zz, u[i], model)
                g, _, _ = kinematics(p[i], u[i], w[i], E, L, nrm, om)
                dt = k * d / (g * L * u[i] ** 2)
                before = tau + np.cumsum(dt) - dt
                contrib = light.Y(ro, g) * (1 + limb * tv) / norm * np.exp(-before) * -np.expm1(-dt)
                out["maxTau"] = max(out["maxTau"], float(tv.max()))
                if not got_es:
                    inside = np.flatnonzero((zz <= face) & (face > 0))
                    if inside.size:
                        j = inside[0]
                        out["volume_above"] += float(contrib[:j].sum())
                        a = p[i[j]] - d if i[j] == 0 or j == 0 else p[i[j] - 1]
                        b = p[i[j]]
                        for _ in range(60):
                            m = 0.5 * (a + b)
                            um, _ = SR.hermite(us, ws, h, np.array([m]))
                            czm = nrm[0] * math.cos(m) + nrm[1] * math.sin(m)
                            rm = math.sqrt(1 - czm * czm) / um[0]
                            if abs(czm) / um[0] <= np.interp(rm, rr, fc) and rr[0] <= rm <= OUTER:
                                b = m
                            else:
                                a = m
                        ub, wb = SR.hermite(us, ws, h, np.array([b]))
                        czb = nrm[0] * math.cos(b) + nrm[1] * math.sin(b)
                        rb = math.sqrt(1 - czb * czb) / ub[0]
                        jj = np.clip(np.searchsorted(rr, rb) - 1, 0, rr.size - 2)
                        slope = (fc[jj + 1] - fc[jj]) / (rr[jj + 1] - rr[jj])
                        omb = var.omega(np.array([rb]), np.array([abs(czb) / ub[0]]), ub, model)
                        g, rho_b, mu = kinematics(np.array([b]), ub, wb, E, L, nrm, omb, np.array([slope]), np.array([1.0 if czb > 0 else -1.0]))
                        got_es = True
                        out.update(coverES=1.0, es=float(light.Y(rho_b, g)[0] * (1 + limb * mu[0]) / norm))
                    else:
                        out["volume_above"] += float(contrib.sum())
                out["volume"] += float(contrib.sum())
                tau += float(dt.sum())
        if got_es and tau > 30 and out["coverP"]:
            break
        mid += math.pi
    out["depth"] = tau
    return out


def compare(list_file, tracer_csv, out_csv, var_args, samples=65536):
    model, light = SR.read_model(), SR.Light()
    var = Variant(model, *var_args)
    P = np.loadtxt(list_file, ndmin=2)
    tr = np.genfromtxt(tracer_csv, delimiter=",", names=True)
    rows = []
    for (R, a, p), t in zip(P, tr):
        r = ray(model, light, var, R, a, p, samples=samples)
        rows.append([R, a, p, t["plane"], r["plane"], t["es"], r["es"], t["volume"], r["volume"], t["vbefore"], r["volume_above"], t["ce"], r["coverES"],
                     t["maxTau"], r["maxTau"], t["depth"], r["depth"]])
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["R", "alpha", "psi", "plane_cpp", "plane_ref", "es_cpp", "es_ref", "vol_cpp", "vol_ref", "above_cpp", "above_ref", "ce_cpp", "ce_ref",
                    "maxTau_cpp", "maxTau_ref", "depth_cpp", "depth_ref"])
        w.writerows(rows)
    return np.array(rows)


if __name__ == "__main__":
    a = sys.argv
    compare(a[1], a[2], a[3], (float(a[4]), bool(int(a[5])), int(a[6]), int(a[7]), float(a[8])), int(a[9]) if len(a) > 9 else 65536)
