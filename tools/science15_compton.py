"""SCIENCE-01/15 the disk atmosphere with thermal Compton redistribution: coupled transfer and gas energy on fixed /12 density columns.

Physics retained from /14: one-sided Page-Thorne flux F0, density and height of the column, fully ionised H/He free-free opacity (Gaunt 1, stimulated
emission), vacuum top, symmetric midplane, LTE thermal emission. Added: angle-averaged thermal Compton exchange in the local fluid frame, in the
diffusion (Kompaneets) limit k T << m_e c^2 and h nu << m_e c^2, as an isotropic correction; the angular part stays coherent isotropic scattering.

Variables: y = h nu/(k T_eff), th* = k T_eff/(m_e c^2), t = T/T_eff, n = c^2 J/(2 h nu^3). Change of n per scattering
    K[n] = y^-2 d_y { y^4 [ th* t d_y n + th* n (1 + n) ] }.
Transfer:  dI/dm-form  mu dI/dm = (kappa_a + kappa_es) I - kappa_a B - kappa_es J - lam kappa_es (2 h nu^3/c^2) K[n]   (m downward, mu outward).
Gas:       q = 4 pi int kappa_a (B - J) dnu + C,   C = + lam 4 pi int kappa_es (2 h nu^3/c^2) K dnu  (C > 0: the gas cools, the radiation gains).

Discrete exchange (conservative, common logarithmic y grid of step h, cell volume dy_i = y_i h): K_i = (P_{i+1/2} - P_{i-1/2})/(y_i^3 h),
    P_{i+1/2} = th* y_{i+1/2}^4 [ n_{i+1}(1 + n_i) + b (n_{i+1} - n_i) ],   b = 1/(exp((y_{i+1} - y_i)/t) - 1),   P = 0 at both ends.
This is the detailed-balance (Bose) form of the Chang-Cooper/Scharfetter-Gummel flux: P vanishes identically for n = 1/(exp(y/t + eta) - 1),
photons sum_i y_i^2 dy_i K_i telescope to 0, and with frequency weights nu_i h the same sum gives the gas cooling, so energy balances in rounding.
Discrete transfer: finite volumes in m with Feautrier u, faces dtau = mean(chi) dm. Integrated over angle with the variable Eddington factors of the
same discrete solution it is exact, so F(0) = sum_d q_d dm_d identically at convergence.
Solver: Newton on (J_nu at every depth and frequency, T at every depth) with fixed Eddington factors (block-tridiagonal, dense frequency blocks),
factors refreshed from the angle-resolved solution after each step. Far from the solution the temperature step is limited per layer (|d ln T| <= 0.7)
and the radiation is re-solved at the new temperature with the stimulated factor frozen, a linear problem with a positive solution. A state is
accepted only after full joint Newton steps with no negative photon number; nothing is clipped in it.
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402
import science14_balance as BL  # noqa: E402

KB, H_PL, C_L, SB, KES = A.KB, A.H_PL, A.C_L, A.SB, A.KAPPA_ES
MC2 = 9.1093837015e-31 * C_L ** 2


# ---------------------------------------------------------------- the exchange operator
def bose_b(dx):
    """1/(exp(dx) - 1)."""
    return 1.0 / np.expm1(np.minimum(dx, 700.0))


def exchange(n, y, t, ths, derivs=False, frozen=False):
    """K[n] (.., F) on the log grid y at temperatures t = T/T_eff (..), and optionally its derivatives (lower, diagonal, upper, d/dt). With
    frozen the stimulated factor 1 + n_i is held: K is linear in n with non-negative off-diagonal weights (a positive solution)."""
    h = math.log(y[1] / y[0])
    dy, y4 = np.diff(y), (y[1:] * y[:-1]) ** 2
    dx = dy / np.asarray(t)[..., None]
    b = bose_b(dx)
    a, c = n[..., :-1], n[..., 1:]
    P = ths * y4 * (c * (1 + a) + b * (c - a))
    vol = y ** 3 * h
    pad = [(0, 0)] * (n.ndim - 1) + [(1, 1)]
    Pp = np.pad(P, pad)
    K = (Pp[..., 1:] - Pp[..., :-1]) / vol
    if not derivs:
        return K, P
    da, dc = ths * y4 * (-b if frozen else c - b), ths * y4 * (1 + a + b)                       # dP/dn_i, dP/dn_{i+1}
    dt = ths * y4 * (c - a) * b * (1 + b) * dx / np.asarray(t)[..., None]     # dP/dt
    L = np.zeros_like(n)
    D, U, DT = np.zeros_like(n), np.zeros_like(n), np.zeros_like(n)
    L[..., 1:] = -da / vol[1:]
    U[..., :-1] = dc / vol[:-1]
    D[..., :-1] += da / vol[:-1]
    D[..., 1:] -= dc / vol[1:]
    DT[..., :-1] += dt / vol[:-1]
    DT[..., 1:] -= dt / vol[1:]
    return K, P, L, D, U, DT


# ---------------------------------------------------------------- grids
def depth_grid(st, per_decade=14, dense=28, dlnrho=0.12, mid=36, tau_top=1e-10):
    """Column nodes: log-spaced in m (denser over tau_es 1e-3 to 300), refined where ln rho changes by more than dlnrho, linear near the midplane."""
    m0, lm = st["m0"], np.log(st["m"])
    lr = np.log(st["rho"])
    a, b = math.log10(max(tau_top / KES, st["m"][0])), math.log10(m0)
    p = [np.linspace(a, b, int((b - a) * per_decade) + 2)]
    lo, hi = max(a, math.log10(1e-3 / KES)), min(b, math.log10(300 / KES))
    if hi > lo:
        p.append(np.linspace(lo, hi, int((hi - lo) * dense) + 2))
    g = np.unique(np.concatenate([np.concatenate(p) * math.log(10), np.log(np.linspace(0.25, 1, mid) * m0)]))
    g = g[(g >= lm[0] - 1e-12) & (g <= lm[-1] + 1e-12)]
    g = g[np.concatenate([[True], np.diff(g) > 0.15 * math.log(10) / dense])]
    g[-1] = lm[-1]
    for _ in range(12):
        r = np.interp(g, lm, lr)
        k = np.maximum(1, np.ceil(np.abs(np.diff(r)) / dlnrho)).astype(int)
        if k.max() == 1:
            break
        g = np.unique(np.concatenate([np.linspace(g[i], g[i + 1], min(k[i], 4) + 1) for i in range(k.size)]))
    f = lambda v: np.exp(np.interp(g, lm, np.log(np.maximum(v, 1e-300))))
    return dict(m=np.exp(g), rho=np.exp(np.interp(g, lm, lr)), T=f(st["T"]), z=np.interp(g, lm, st["z"]))


def tenuous(st, w0, J4):
    """k (T - T_C)/(m_e c^2) needed for Compton cooling alone to balance q = w0 q0 in a field 4 pi J_bol = J4 (W/m^2)."""
    return w0 * st["F0"] / (J4 * 4 * st["tau0"])


# ---------------------------------------------------------------- transfer by angle for a given source
def formal(chi_dtau, chidm, S, mu, w):
    """Feautrier u (D, F, nmu) for the finite-volume scheme at a given source; returns J, f = K/J, h = H(0)/J(0), the face fluxes and u."""
    D, F = S.shape
    M = mu.size
    a = mu[None, None, :] ** 2 / chi_dtau[..., None]                          # faces (D-1, F, M)
    dg = chidm[..., None] * np.ones(M)
    dg[:-1] += a
    dg[1:] += a
    dg[0] += mu
    r = (chidm * S)[..., None] * np.ones(M)
    cp = np.empty((D, F, M))
    up = np.empty((D, F, M))
    den = dg[0]
    cp[0], up[0] = a[0] / den if D > 1 else 0, r[0] / den
    for d in range(1, D):
        den = dg[d] - a[d - 1] * cp[d - 1]
        if d < D - 1:
            cp[d] = a[d] / den
        up[d] = (r[d] + a[d - 1] * up[d - 1]) / den
    u = up
    for d in range(D - 2, -1, -1):
        u[d] += cp[d] * u[d + 1]
    J = (u * w).sum(-1)
    with np.errstate(divide="ignore", invalid="ignore"):
        f = np.where(J > 0, (u * w * mu ** 2).sum(-1) / np.where(J > 0, J, 1), 1 / 3)
        h = np.where(J[0] > 0, (u[0] * w * mu).sum(-1) / np.where(J[0] > 0, J[0], 1), 0.5)
    H = (w * a * (u[1:] - u[:-1])).sum(-1)
    return J, f, h, H, u


# ---------------------------------------------------------------- the coupled problem
class Column:
    """One annulus: fixed density, a depth grid, a frequency grid and a heating law."""

    def __init__(self, st, w_heat, grid=None, y_lo=1e-3, y_hi=500.0, dlny=0.08, nmu=8):
        g = grid or depth_grid(st)
        self.st, self.m, self.rho, self.T12, self.z = st, g["m"], g["rho"], g["T"], g["z"]
        self.Teff, self.F0, self.m0 = st["Teff"], st["F0"], st["m0"]
        self.y = y_lo * np.exp(np.arange(int(math.ceil(math.log(y_hi / y_lo) / dlny)) + 1) * dlny)
        self.nu = self.y * KB * self.Teff / H_PL
        self.wn = self.nu * dlny
        self.ths = KB * self.Teff / MC2
        self.bn = 2 * H_PL * self.nu ** 3 / C_L ** 2
        x, w = np.polynomial.legendre.leggauss(nmu)
        self.mu, self.w = 0.5 * (x + 1), 0.5 * w
        m = self.m
        fa = np.concatenate([[m[0]], 0.5 * (m[1:] + m[:-1]), [m[-1]]])
        self.dm, self.dmf = np.diff(fa), np.diff(m)
        self.set_heating(w_heat)

    def set_heating(self, w_heat):
        """w_heat: weight per unit mass at the structure's own points or a function of (mu, rho); normalised so that sum q dm = F0 exactly."""
        w = w_heat(self.m / self.m0, self.rho)
        self.q = w * self.F0 / (w * self.dm).sum()

    def opacity(self, T):
        x = H_PL * self.nu[None, :] / (KB * T[:, None])
        ka = A.kappa_ff(self.nu[None, :], self.rho[:, None], T[:, None])
        em = np.exp(-np.minimum(x, 700))
        dka = ka * (-0.5 - x * em / -np.expm1(-x)) / T[:, None]
        kB = ka * self.bn / np.expm1(np.minimum(x, 700))                     # kappa_a B
        kB = np.where(x > 690, 0.0, kB)
        return ka, dka, kB, kB * (-0.5 + x) / T[:, None]                     # ka B ~ T^-1/2 e^-x

    def rates(self, J, T, lam):
        ka, _, kB, _ = self.opacity(T)
        K, P = exchange(J / self.bn, self.y, T / self.Teff, self.ths)
        s = 4 * math.pi * self.wn
        return {"ff_em": (kB * s).sum(1), "ff_abs": (ka * J * s).sum(1), "compton": lam * KES * (self.bn * K * s).sum(1), "K": K, "ka": ka, "kB": kB}

    def compton_analytic(self, J, T):
        """kappa_es/(m_e c^2) int 4 pi J [4 k T - h nu (1 + n)] dnu (the /14 moment; boundary terms neglected), its cooling and heating parts, T_C."""
        s = 4 * math.pi * self.wn
        cool = 4 * KB * T * (J * s).sum(1)
        heat = (J * s * H_PL * self.nu * (1 + J / self.bn)).sum(1)
        return KES / MC2 * (cool - heat), KES / MC2 * cool, KES / MC2 * heat, heat / (4 * KB * (J * s).sum(1))

    def source(self, J, T, lam):
        ka, _, kB, _ = self.opacity(T)
        chi = ka + KES
        X = self.bn * exchange(J / self.bn, self.y, T / self.Teff, self.ths)[0]
        return chi, (kB + KES * J + lam * KES * X) / chi

    def coherent(self, T, J=None, iters=60, tol=1e-10):
        """J of the coherent problem (lam = 0) at fixed T by variable-Eddington iteration."""
        ka, _, kB, _ = self.opacity(T)
        chi = ka + KES
        dt = 0.5 * (chi[1:] + chi[:-1]) * self.dmf[:, None]
        f, h = np.full(ka.shape, 1 / 3), np.full(self.nu.size, 0.5)
        J = np.zeros_like(ka)
        for _ in range(iters):
            Jn = self._tri(f, h, dt, self.dm[:, None] * ka, self.dm[:, None] * kB)
            S = (kB + KES * Jn) / chi
            J1, f, h, _, _ = formal(dt, chi * self.dm[:, None], S, self.mu, self.w)
            d = np.max(np.abs(Jn / np.maximum(J, 1e-300) - 1)[:, self.y < 40])
            J = Jn
            if d < tol:
                break
        return J

    @staticmethod
    def _tri(f, h, dt, dg, r):
        D = r.shape[0]
        lo, up = f[:-1] / dt, f[1:] / dt                                       # coefficients of J_d (own) and J_{d+1} at face d+1/2
        diag = dg.copy()
        diag[:-1] += lo
        diag[1:] += up
        diag[0] += h
        cp, x = np.empty_like(r), np.empty_like(r)
        cp[0], x[0] = up[0] / diag[0], r[0] / diag[0]
        for d in range(1, D):
            den = diag[d] - lo[d - 1] * cp[d - 1]
            if d < D - 1:
                cp[d] = up[d] / den
            x[d] = (r[d] + lo[d - 1] * x[d - 1]) / den
        for d in range(D - 2, -1, -1):
            x[d] += cp[d] * x[d + 1]
        return x

    def local_balance(self, J, T, lam, only=None):
        """T of every layer from q = 4 pi int kappa_a (B - J) + C at fixed J: the net cooling rises monotonically with T, so the root is unique
        (bisection in ln T, 1 K to 1e11 K; a layer without a root there would show as an end point)."""
        lo, hi = np.zeros(T.size), np.full(T.size, math.log(1e11))
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            r = self.rates(J, np.exp(mid), lam)
            up = r["ff_em"] - r["ff_abs"] + r["compton"] < self.q
            lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
        Tn = np.exp(0.5 * (lo + hi))
        return Tn if only is None else np.where(only, Tn, T)

    def newton_step(self, J, T, lam, f, h, fix_T=False):
        """One linearised step for (J, T); returns dJ, dT. fix_T: radiation only, with the stimulated factor frozen (positive J)."""
        D, F = J.shape
        ka, dka, kB, dkB = self.opacity(T)
        chi, dm = ka + KES, self.dm[:, None]
        dt = 0.5 * (chi[1:] + chi[:-1]) * self.dmf[:, None]
        n = J / self.bn
        K, _, L, Dg, U, DT = exchange(n, self.y, T / self.Teff, self.ths, True, frozen=fix_T)
        X, XT = self.bn * K, self.bn * DT / self.Teff
        fJ = f * J
        G = (fJ[1:] - fJ[:-1]) / dt                                           # face fluxes H
        dGdT = -G / dt * 0.5 * self.dmf[:, None]                               # x dka/dT of either neighbour
        # residual R = dm [ka J - kB - lam kes X] - (H_{+} - H_{-})
        R = dm * (ka * J - kB - lam * KES * X)
        R[:-1] -= G
        R[1:] += G
        R[0] += h * J[0]
        sc = 4 * math.pi * self.wn
        RE = (sc * (kB - ka * J + lam * KES * X)).sum(1) - self.q
        Js = np.maximum(np.maximum(J.max(0), (kB / chi).max(0)), 1e-280)        # column scale: the field or the thermal source, whichever is larger
        rs = 1 / (dm * chi * Js)                                               # row scale
        es = 1 / np.maximum((sc * kB).sum(1) + self.q + KES * 4 * KB * T / MC2 * (sc * J).sum(1), 1e-300)
        G_, g_ = np.zeros((D, F + 1, F + 1)), np.zeros((D, F + 1))
        idx = np.arange(F)
        for d in range(D):
            M = np.zeros((F + 1, F + 1))
            dgl = dm[d] * (ka[d] - lam * KES * Dg[d])
            tcol = dm[d] * (dka[d] * J[d] - dkB[d] - lam * KES * XT[d])
            if d < D - 1:
                dgl = dgl + f[d] / dt[d]
                tcol = tcol - dGdT[d] * dka[d]
            if d > 0:
                dgl = dgl + f[d] / dt[d - 1]
                tcol = tcol + dGdT[d - 1] * dka[d]
            if d == 0:
                dgl = dgl + h
            M[idx, idx] = dgl * Js * rs[d]
            cc = lam * KES * dm[d]
            M[idx[1:], idx[:-1]] = -cc * L[d, 1:] * self.bn[1:] / self.bn[:-1] * Js[:-1] * rs[d, 1:]
            M[idx[:-1], idx[1:]] = -cc * U[d, :-1] * self.bn[:-1] / self.bn[1:] * Js[1:] * rs[d, :-1]
            M[:F, F] = tcol * T[d] * rs[d]
            # energy row
            e = -ka[d].copy() * sc
            xk = lam * KES * sc * self.bn                                     # weight of K_i
            eK = xk * Dg[d]
            eK[:-1] += xk[1:] * L[d, 1:]
            eK[1:] += xk[:-1] * U[d, :-1]
            e = e + eK / self.bn
            M[F, :F] = e * Js * es[d]
            M[F, F] = (sc * (dkB[d] - dka[d] * J[d]) + lam * KES * sc * XT[d]).sum() * T[d] * es[d]
            rhs = np.zeros((F + 1, F + 2))
            rhs[:F, F + 1] = -R[d] * rs[d]
            rhs[F, F + 1] = -RE[d] * es[d]
            if d < D - 1:
                rhs[idx, idx] = f[d + 1] / dt[d] * Js * rs[d]
                rhs[:F, F] = dGdT[d] * dka[d + 1] * T[d + 1] * rs[d]
            if d > 0:
                al, at = f[d - 1] / dt[d - 1] * Js * rs[d], -dGdT[d - 1] * dka[d - 1] * T[d - 1] * rs[d]
                Gp, gp = G_[d - 1], g_[d - 1]
                M[:F] -= al[:, None] * Gp[:F] + np.outer(at, Gp[F])
                rhs[:F, F + 1] += al * gp[:F] + at * gp[F]
            if fix_T:
                M[F, :F], M[F, F], rhs[F, F + 1] = 0, 1, 0
            sol = np.linalg.solve(M, rhs)
            G_[d], g_[d] = sol[:, :F + 1], sol[:, F + 1]
        x = g_
        for d in range(D - 2, -1, -1):
            x[d] += G_[d] @ x[d + 1]
        return x[:, :F] * Js, x[:, F] * T

    def eddington(self, J, T, lam):
        chi, S = self.source(J, T, lam)
        dt = 0.5 * (chi[1:] + chi[:-1]) * self.dmf[:, None]
        return formal(dt, chi * self.dm[:, None], S, self.mu, self.w)

    def radiation(self, J, T, lam, steps=1):
        """J at fixed T: positive linear solves (frozen stimulated factor) with refreshed Eddington factors."""
        for _ in range(steps):
            _, f, h, _, _ = self.eddington(J, T, lam)
            dJ, _ = self.newton_step(J, T, lam, f, h, fix_T=True)
            J = np.maximum(J + dJ, 1e-300)
        return J

    def solve(self, T0, lam=1.0, J0=None, iters=60, tol=1e-9, verbose=False, start="balance"):
        """Newton from T0. start 'balance' first puts the layers above thermal depth 1 at their local balance in the field at T0."""
        t0 = time.time()
        T = np.asarray(T0, float).copy()
        J = self.coherent(T) if J0 is None else J0.copy()
        if start == "balance":
            r = self.rates(J, T, lam)
            kP = r["ff_em"] / (4 * SB * T ** 4)
            thin = A.cumulative(np.sqrt(3 * kP * (kP + KES)), self.m) < 1
            T = self.local_balance(J, T, lam, thin)
        if J0 is None:
            J = self.radiation(J, T, lam, 2)
        hist, dlnT, joint, neg = [], 1.0, False, 0
        for it in range(iters + 1):
            Jf, f, h, Hf, _ = self.eddington(J, T, lam)
            r = self.rates(J, T, lam)
            net = r["ff_em"] - r["ff_abs"] + r["compton"]
            sig = J * self.wn
            e = {"it": it, "int_abs": float((np.abs(net - self.q) * self.dm).sum() / self.F0),
                 "Fs": float(4 * math.pi * (self.wn * h * Jf[0]).sum() / self.F0),
                 "J_resid": float(np.max(np.abs(Jf - J) * self.wn / sig.sum(1)[:, None])), "Tmin": float(T.min()), "Tmax": float(T.max()),
                 "dlnT": dlnT, "joint": joint, "negatives": neg}
            hist.append(e)
            if verbose:
                print("   ", {k: (float("%.3g" % v) if isinstance(v, float) else v) for k, v in e.items()}, flush=True)
            if it and joint and dlnT < tol and not neg and e["J_resid"] < 1e-6 or it == iters or not np.isfinite(e["int_abs"]):
                break
            dJ, dT = self.newton_step(J, T, lam, f, h)
            dl = dT / T
            dlnT, neg = float(np.max(np.abs(dl))), int((J + dJ <= 0).sum())
            joint = dlnT < 0.2 and not neg
            if joint:                                                             # full Newton step for both
                J, T = J + dJ, T + dT
            else:                                                                 # limited per layer, then the radiation at the new T
                T = T * np.exp(np.clip(np.where(dl > -0.5, np.log1p(np.maximum(dl, -0.5)), -0.7), -0.7, 0.7))
                J = self.radiation(J, T, lam)
        self.J, self.T, self.lam, self.hist = J, T, lam, hist
        self.converged = bool(joint and dlnT < tol and not neg and hist[-1]["J_resid"] < 1e-6)
        self.seconds = time.time() - t0
        return self
