"""SCIENCE-01/13 spectral distributed transfer V on selected rays (an independent NumPy integrator; analysis only).

Built on the independent reference tools/science10_reference.ray (orbit, kinematics, path element, windows; unchanged and imported) with the
/12 anchored blending (tools/science12_reference). Along the ray, at each sample with cylindrical radius r and height z:
  tau_es (vertical, from the table), column m = tau_es/kappa_es, fractional column mu = tau_es/tau0(r);
  T and rho of the structure at (r, mu) and the depth-dependent source S_nu(r, mu) from tools/science13_source (log interpolation in r, mu and
  emitted wavelength); the emitted frequency nu_em = nu_obs/g at the local redshift g;
  total extinction (kappa_ff(nu_em) + kappa_es) rho; the electron part of the path optical depth dt_es = k d/(g L u^2) is the reference's, and
  dt_nu = dt_es (1 + kappa_ff(nu_em)/kappa_es);
  dI_obs(nu_obs) = g^3 S_nu(nu_em) e^-tau_nu,before (1 - e^-dt_nu), summed over the path; the observer-frame CIE Y as in the source bands.
The source S is that of independent plane-parallel local slabs (isotropic in the fluid frame): an approximation to multidimensional
scattering. The old prescribed V (Y(g T)(1 + 2.06 tau_es)/norm with electron extinction) is integrated the same way as a control.
  slab CASE r u   the flat-slab limit: straight path through the plane-parallel slab at radius r and angle u against the emergent table.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science06_reference as SR  # noqa: E402
import science08_reference as S8  # noqa: E402
import science10_reference as R10  # noqa: E402
import science10_structure as ST  # noqa: E402
import science12_reference as R12  # noqa: E402
import science13_atmos as A  # noqa: E402
import science13_source as SO  # noqa: E402

LAM_OBS = np.arange(362.5, 830.0, 15.0)
SRC = ROOT / "renders/refinements/SCIENCE-01/13/source"


class Source:
    def __init__(self, case):
        z = np.load(SRC / f"{case}.npz")
        self.r = z["main_r"]
        self.lam = z["lam_em"]
        self.mu = z["mu_s"]
        self.lnS = z["main_lnS"]                       # (R, F, M)
        self.T = z["main_T"]                           # (R, M)
        self.rho = z["main_rho"]
        self.I = z["main_I"]                           # (R, F, U)
        self.u = z["u"]
        lam, c, SP = SO.cmf()
        self.ybar = np.interp(LAM_OBS, lam, c[:, 1])
        self.k = SO.convention_constant()

    def _br(self, r):
        lr = np.log(np.clip(r, self.r[0], self.r[-1]))
        L = np.log(self.r)
        i = np.clip(np.searchsorted(L, lr) - 1, 0, len(L) - 2)
        return i, (lr - L[i]) / (L[i + 1] - L[i])

    def struct(self, r, mu):
        i, f = self._br(r)
        lm = np.log(np.clip(mu, self.mu[0], 1.0))
        Lm = np.log(self.mu)
        j = np.clip(np.searchsorted(Lm, lm) - 1, 0, len(Lm) - 2)
        fm = (lm - Lm[j]) / (Lm[j + 1] - Lm[j])
        out = []
        for arr in (np.log(self.T), np.log(np.maximum(self.rho, 1e-300))):
            v = 0.0
            for di, wi in ((0, 1 - f), (1, f)):
                for dj, wj in ((0, 1 - fm), (1, fm)):
                    v = v + wi * wj * arr[i + di, j + dj]
            out.append(np.exp(v))
        return out

    def S(self, r, mu, lam_em):
        """S_nu at (r, mu) (samples) and emitted wavelengths lam_em (samples, L)."""
        i, f = self._br(r)
        lm = np.log(np.clip(mu, self.mu[0], 1.0))
        Lm = np.log(self.mu)
        j = np.clip(np.searchsorted(Lm, lm) - 1, 0, len(Lm) - 2)
        fm = (lm - Lm[j]) / (Lm[j + 1] - Lm[j])
        ll = np.log(np.clip(lam_em, self.lam[0], self.lam[-1]))
        Ll = np.log(self.lam)
        k = np.clip(np.searchsorted(Ll, ll) - 1, 0, len(Ll) - 2)
        fl = (ll - Ll[k]) / (Ll[k + 1] - Ll[k])
        v = 0.0
        for di, wi in ((0, 1 - f), (1, f)):
            for dj, wj in ((0, 1 - fm), (1, fm)):
                for dk, wk in ((0, 1 - fl), (1, fl)):
                    v = v + (wi * wj)[:, None] * wk * self.lnS[(i + di)[:, None], k + dk, (j + dj)[:, None]]
        out = np.exp(v)
        return np.where((lam_em < self.lam[0]) | (lam_em > self.lam[-1]), 0.0, out)

    def Y(self, Inu_obs):
        """CIE Y (Light convention) of observer-frame I_nu on LAM_OBS (..., L)."""
        Ilam = Inu_obs * A.C_L / (LAM_OBS * 1e-9) ** 2
        return self.k * (Ilam * self.ybar).sum(-1) * (LAM_OBS[1] - LAM_OBS[0])


def ray(src, model_dat, vprof, R, alpha, psi, samples=32768, window=0.32, limb=2.06, rin=6.0, rout=200.0):
    R12.install()
    vt = R12.anchored(ST.read_table(vprof), model_dat)
    model, var = R10.setup(model_dat, 2.0)
    light = SR.Light()
    norm = 1 + 2 * limb / 3
    nrm = SR.frame(alpha, psi)
    root = math.atan2(nrm[0], -nrm[1])
    E, L, h, us, ws = SR.orbit(R, alpha)
    end = (us.size - 1) * h
    out = {"V_old": 0.0, "V_new": 0.0, "depth_es": 0.0}
    if E <= 0:
        return out
    rr, HH, ee = model["rho"], model["H"], model["es"]
    cut = vt["cut"]
    nuo = A.C_L / (LAM_OBS * 1e-9)
    tau_es, tau_nu, mid = 0.0, np.zeros(LAM_OBS.size), root
    Iobs = np.zeros(LAM_OBS.size)
    while mid - window < end:
        lo, hi = max(0.0, mid - window), min(end, mid + window)
        if hi > lo and tau_es < 30:
            d = (hi - lo) / samples
            p = lo + (np.arange(samples) + 0.5) * d
            u, w = SR.hermite(us, ws, h, p)
            cz = nrm[0] * np.cos(p) + nrm[1] * np.sin(p)
            stt = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
            rho = stt / np.where(u > 0, u, np.nan)
            z = np.abs(cz) / np.where(u > 0, u, np.nan)
            ok = (u > 0) & (rho >= max(rin, rr[0])) & (rho <= rout)
            if ok.any():
                i = np.flatnonzero(ok)
                ro, zz = rho[i], z[i]
                Hh, col = np.interp(ro, rr, HH), np.interp(ro, rr, ee)
                s = zz / Hh
                gg, kk = R12.shapes(vt, ro, s)
                tv, k = col * gg, col * kk / Hh
                live = s <= cut
                k, tv = np.where(live, k, 0.0), np.where(live, tv, 0.0)
                om = var.omega(ro, zz, u[i], model)
                g, _, _ = S8.kinematics(p[i], u[i], w[i], E, L, nrm, om)
                dt = k * d / (g * L * u[i] ** 2)
                # old: electron extinction, prescribed source
                before = tau_es + np.cumsum(dt) - dt
                out["V_old"] += float((light.Y(ro, g) * (1 + limb * tv) / norm * np.exp(-before) * -np.expm1(-dt)).sum())
                # new: spectral source and total extinction at the emitted frequency
                mu = np.maximum(tv / np.maximum(col, 1e-300), 1e-14)
                T, rh = src.struct(ro, mu)
                lam_em = LAM_OBS[None, :] * g[:, None]
                ka = A.kappa_ff(A.C_L / (lam_em * 1e-9), rh[:, None], T[:, None])
                dtn = dt[:, None] * (1 + ka / A.KAPPA_ES)
                bn = tau_nu[None, :] + np.cumsum(dtn, axis=0) - dtn
                Snu = src.S(ro, mu, lam_em)
                Iobs += (g[:, None] ** 3 * Snu * np.exp(-bn) * -np.expm1(-dtn)).sum(0)
                tau_nu = tau_nu + dtn.sum(0)
                tau_es += float(dt.sum())
                if tau_es > 30 and tau_nu.min() > 30:
                    break
        mid += math.pi
    out["V_new"] = float(src.Y(Iobs))
    out["depth_es"] = tau_es
    out["depth_nu_min"] = float(tau_nu.min())
    return out


def slab(case, r, u, n=20000):
    """Flat-slab limit: a straight path at angle u through the plane-parallel slab at radius r (both halves, no redshift) using the same
    interpolated S and extinction as ray(); returns the integrated I_nu(u) on LAM_OBS against the emergent table (log-interpolated)."""
    src = Source(case)
    i = int(np.argmin(np.abs(src.r - r)))
    rr = src.r[i]
    mu = np.concatenate([np.geomspace(1e-12, 1, n // 2), 2 - np.geomspace(1, 1e-12, n // 2)[1:]])   # 0..2 (mirror beyond 1)
    muh = np.where(mu <= 1, mu, 2 - mu)
    lamg = np.broadcast_to(LAM_OBS, (mu.size, LAM_OBS.size))
    T, rh = src.struct(np.full(mu.size, rr), muh)
    z = np.load(SRC / f"{case}.npz")
    m0 = float(z["main_m0"][i])
    m = mu * m0
    ka = A.kappa_ff(A.C_L / (lamg * 1e-9), rh[:, None], T[:, None])
    chi = (ka + A.KAPPA_ES)
    dtau = np.diff(m)[:, None] * 0.5 * (chi[1:] + chi[:-1]) / u
    tau = np.concatenate([np.zeros((1, LAM_OBS.size)), np.cumsum(dtau, axis=0)])
    Sv = src.S(np.full(mu.size, rr), muh, lamg)
    I = (0.5 * (Sv[1:] * np.exp(-tau[1:]) + Sv[:-1] * np.exp(-tau[:-1])) * dtau).sum(0)
    lnI = np.log(np.maximum(src.I[i], 1e-300))                                    # (F, U)
    ju = int(np.argmin(np.abs(src.u - u)))
    tab = np.exp(np.interp(np.log(LAM_OBS), np.log(src.lam), lnI[:, ju]))
    return {"r": float(rr), "u": float(src.u[ju]), "max_rel": float(np.max(np.abs(I / tab - 1))), "I": I.tolist(), "table": tab.tolist()}


if __name__ == "__main__":
    if sys.argv[1] == "slab":
        print(slab(sys.argv[2], float(sys.argv[3]), float(sys.argv[4])))
