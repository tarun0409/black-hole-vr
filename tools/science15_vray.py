"""SCIENCE-01/15 converged V along a curved ray, for the prescribed source and any number of tabulated spectral sources on one path.

/13-/14 (tools/science13_vray.ray) used a uniform midpoint rule in orbit phase (16,384 steps per window). In dense columns one step spans many
electron depths, and the prescribed source, linear in depth, is then taken too deep: V_old exceeded the cached tracer by up to 24% on single
none-C1 rays and 1.6% in the state total, falling 16-fold per 4-fold refinement (second order). Here the path is refined until every step that
can contribute has optical depth <= DT (total extinction, at each observed wavelength still lit) and |d ln k| <= DLK; same geometry, tables and
kinematics. Beyond tau_es = 40 nothing contributes (e^-40).

  ray(srcs, model_dat, vprof, R, alpha, psi)   -> {"V_old", "V_new": [per source], "steps", "depth_es"}
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science14_film as F14  # noqa: E402

VR = F14.cache_ray_setup()
LAM = VR.LAM_OBS
WINDOW, LIMB, TAU_END = 0.32, 2.06, 40.0


class Source(VR.Source):
    """A table set read for the curved ray. Two choices differ from /13-/14 (VR.Source), which interpolated ln S, ln T and ln rho between radii at equal
    column fraction:
      - the source is taken relative to the local Planck function, S = B(T_eff(r)) exp(interp ln[S/B(T_eff)]): ln S itself is steep in radius and wavelength;
      - both neighbouring radii are read at the ray's own electron depth tau_v, not at equal m/m0 (columns differ between radii, strongly at the inner edge).
    The old way returned the prescribed source 0.3-0.7% too dim; E is free of this because the film multiplies exact prescribed light by a table ratio.
    control=True tabulates the prescribed source itself (no true absorption): its V must equal the prescribed ray integral."""

    def __init__(self, case, control=False):
        super().__init__(case)
        with np.load(VR.SRC / f"{case}.npz") as z:
            self.Teff, self.tau0 = z["main_Teff"], A.KAPPA_ES * z["main_m0"]
        self.lnB = lnplanck((A.C_L / (self.lam * 1e-9))[None, :], self.Teff[:, None])
        self.T_film = F14.FI.light()[1]
        rel = np.asarray(self.lnS, float) - self.lnB[:, :, None]                           # (R, F, M)
        if control:
            tv = self.tau0[:, None] * self.mu[None, :]
            rel = np.repeat(np.log((1 + LIMB * tv) / (1 + 2 * LIMB / 3))[:, None, :], self.lam.size, axis=1)
            self.rho = np.full_like(self.rho, 1e-300)
        self.rel, self.lnT, self.lnrho = rel, np.log(self.T), np.log(np.maximum(self.rho, 1e-300))

    def _columns(self, r, tv):
        """The bracketing radii, their weights, and in each the column index and weight at electron depth tv."""
        i, f = self._br(r)
        Lm = np.log(self.mu)
        out = []
        for d, w in ((0, 1 - f), (1, f)):
            lm = np.log(np.clip(tv / self.tau0[i + d], self.mu[0], 1.0))
            j = np.clip(np.searchsorted(Lm, lm) - 1, 0, Lm.size - 2)
            out.append((i + d, w, j, (lm - Lm[j]) / (Lm[j + 1] - Lm[j])))
        return out

    def gas(self, r, tv):
        T = rho = 0.0
        for i, w, j, f in self._columns(r, tv):
            T = T + w * ((1 - f) * self.lnT[i, j] + f * self.lnT[i, j + 1])
            rho = rho + w * ((1 - f) * self.lnrho[i, j] + f * self.lnrho[i, j + 1])
        return np.exp(T), np.exp(rho)

    def source(self, r, tv, lam_em):
        Ll = np.log(self.lam)
        ll = np.log(np.clip(lam_em, self.lam[0], self.lam[-1]))
        k = np.clip(np.searchsorted(Ll, ll) - 1, 0, Ll.size - 2)
        fl = (ll - Ll[k]) / (Ll[k + 1] - Ll[k])
        v = 0.0
        for i, w, j, f in self._columns(r, tv):
            for dj, wj in ((0, 1 - f), (1, f)):
                for dk, wk in ((0, 1 - fl), (1, fl)):
                    v = v + (w * wj)[:, None] * wk * self.rel[i[:, None], k + dk, (j + dj)[:, None]]
        return np.exp(v + lnplanck(A.C_L / (lam_em * 1e-9), self.T_film(r)[:, None]))


def lnplanck(nu, T):
    x = A.H_PL * nu / (A.KB * T)
    return np.log(2 * A.H_PL * nu ** 3 / A.C_L ** 2) - x - np.log(-np.expm1(-x))


def geometry(ctx, p):
    """k (per length), tau_v from the surface, radius, column, g and |dl| per phase at phases p (zero k outside the disk)."""
    model, var, vt, nrm, E, L, h, us, ws = ctx
    u, w = VR.SR.hermite(us, ws, h, p)
    cz = nrm[0] * np.cos(p) + nrm[1] * np.sin(p)
    st = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
    with np.errstate(divide="ignore", invalid="ignore"):
        ro, z = st / np.where(u > 0, u, np.nan), np.abs(cz) / np.where(u > 0, u, np.nan)
    rr = model["rho"]
    i = np.flatnonzero((u > 0) & (ro >= max(6.0, rr[0])) & (ro <= 200.0))
    out = {k: np.zeros(p.size) for k in ("dtdp", "tv", "ro", "col", "g")}
    out["ro"] += 10.0
    out["g"] += 1.0
    if i.size:
        r, zz = ro[i], z[i]
        Hh, col = np.interp(r, rr, model["H"]), np.interp(r, rr, model["es"])
        s = zz / Hh
        gg, kk = VR.R12.shapes(vt, r, s)
        live = s <= vt["cut"]
        om = var.omega(r, zz, u[i], model)
        g, _, _ = VR.S8.kinematics(p[i], u[i], w[i], E, L, nrm, om)
        out["dtdp"][i] = np.where(live, col * kk / Hh, 0.0) / (g * L * u[i] ** 2)
        out["tv"][i], out["ro"][i], out["col"][i], out["g"][i] = np.where(live, col * gg, 0.0), r, col, g
    return out


def refine(ctx, lo, hi, srcs, dt_max, dlk, n0, tau0):
    """Edges on [lo, hi] such that contributing steps obey the optical-depth and gradient limits."""
    e = np.linspace(lo, hi, n0 + 1)
    for _ in range(14):
        m = 0.5 * (e[1:] + e[:-1])
        G = geometry(ctx, np.concatenate([m, e]))
        km, ke = G["dtdp"][:m.size], G["dtdp"][m.size:]
        d = np.diff(e)
        kmax = np.maximum(km, np.maximum(ke[1:], ke[:-1]))
        live = km > 0
        base = km * d
        cum = lambda f: tau0 + np.concatenate([[0.0], np.cumsum(base * f)[:-1]])
        dt = kmax * d
        before = cum(1.0)
        need = np.where(before < TAU_END, dt, 0.0)
        if live.any():
            r_, g_ = G["ro"][:m.size][live], G["g"][:m.size][live]
            for s in srcs:                                                    # total extinction per wavelength, only where that wavelength is still lit
                T, rh = s.gas(r_, G["tv"][:m.size][live])
                for lam in (LAM[0], LAM[LAM.size // 2], LAM[-1]):
                    f = np.ones(m.size)
                    f[live] = 1 + A.kappa_ff(A.C_L / (lam * g_ * 1e-9), rh, T) / A.KAPPA_ES
                    need = np.maximum(need, np.where(cum(f) < TAU_END, dt * f, 0.0))
        with np.errstate(divide="ignore", invalid="ignore"):
            lk = np.abs(np.log(np.maximum(ke[1:], 1e-300) / np.maximum(ke[:-1], 1e-300)))
        want = np.maximum(need / dt_max, np.where(dt > 1e-9, np.minimum(lk, 20.0) / dlk, 0.0))
        n = np.where(before < TAU_END, np.clip(np.ceil(want), 1, 16), 1).astype(int)
        n = np.where((before + dt < 1e-12) & (dt <= 1e-9), 1, n)
        if n.max() == 1 or e.size > 400000:
            return e
        idx = np.repeat(np.arange(m.size), n)
        frac = np.arange(idx.size) - np.repeat(np.concatenate([[0], np.cumsum(n)[:-1]]), n)
        e = np.append(e[idx] + d[idx] * frac / n[idx], hi)
    return e


def ray(srcs, model_dat, vprof, R, alpha, psi, dt_max=0.1, dlk=0.4, n0=2048):
    VR.R12.install()
    vt = VR.R12.anchored(VR.ST.read_table(vprof), model_dat)
    model, var = VR.R10.setup(model_dat, 2.0)
    light = VR.SR.Light()
    nrm = VR.SR.frame(alpha, psi)
    E, L, h, us, ws = VR.SR.orbit(R, alpha)
    end = (us.size - 1) * h
    V_old, I = 0.0, [np.zeros(LAM.size) for _ in srcs]
    tau_es, tnu, steps = 0.0, [np.zeros(LAM.size) for _ in srcs], 0
    if E > 0:
        ctx = (model, var, vt, nrm, E, L, h, us, ws)
        mid = math.atan2(nrm[0], -nrm[1])
        while mid - WINDOW < end and tau_es < TAU_END:
            lo, hi = max(0.0, mid - WINDOW), min(end, mid + WINDOW)
            if hi > lo:
                e = refine(ctx, lo, hi, srcs, dt_max, dlk, n0, tau_es)
                G = geometry(ctx, 0.5 * (e[1:] + e[:-1]))
                dt = G["dtdp"] * np.diff(e)
                keep = np.flatnonzero((dt > 0) & (tau_es + np.cumsum(dt) - dt < TAU_END))
                dt, tv, ro, col, g = (x[keep] for x in (dt, G["tv"], G["ro"], G["col"], G["g"]))
                steps += keep.size
                bef = tau_es + np.cumsum(dt) - dt
                V_old += float((light.Y(ro, g) * (1 + LIMB * tv) / (1 + 2 * LIMB / 3) * np.exp(-bef) * -np.expm1(-dt)).sum())
                lam = LAM[None, :] * g[:, None]
                for k, s in enumerate(srcs):
                    T, rh = s.gas(ro, tv)
                    d = dt[:, None] * (1 + A.kappa_ff(A.C_L / (lam * 1e-9), rh[:, None], T[:, None]) / A.KAPPA_ES)
                    b = tnu[k] + np.cumsum(d, axis=0) - d
                    I[k] += (g[:, None] ** 3 * s.source(ro, tv, lam) * np.exp(-b) * -np.expm1(-d)).sum(0)
                    tnu[k] = tnu[k] + d.sum(0)
                tau_es += float(dt.sum())
            mid += math.pi
    return {"V_old": V_old, "V_new": [float(s.Y(i)) for s, i in zip(srcs, I)], "steps": steps, "depth_es": tau_es}
