"""SCIENCE-01/16: the /15 coupled atmosphere (tools/science15_compton) with an ionisation balance and bound-free absorption on frequency cells that end at the
continuum edges. Fixed /12 density columns, heating per mass, boundary conditions and conservative Compton exchange as in /15.

What is new against /15:
  - the opacity comes from tools/science16_ion (models A, B, C, D, N); populations are solved again at every opacity evaluation, also for the temperature
    derivatives in the Newton matrix;
  - electron scattering kappa_es(rho, T) follows the free electrons. The same value enters the extinction and angular redistribution, the Compton exchange, the gas
    energy equation and the radiative acceleration;
  - frequency cells: every edge is a cell face, the step is uniform between edges. Photon number in cell i is y_i^3 h_i n_i with its own width h_i:
        K_i = (P_{i+1/2} - P_{i-1/2})/(y_i^3 h_i),  P_{i+1/2} = th* (y_i y_{i+1})^2 [n_{i+1}(1 + n_i) + b (n_{i+1} - n_i)],  b = 1/(exp((y_{i+1} - y_i)/t) - 1).
    The /15 detailed balance is kept (P = 0 for any Bose-Einstein spectrum at the gas temperature, whatever the step), photons telescope, and with weights
    nu_i h_i the same sum cools the gas: sum_i y_i^4 h_i K_i = -sum (y_{i+1} - y_i) P_{i+1/2}. With equal steps every formula is /15's.
Equations: mu dI/dm = (ka + ks) I - ka B - ks J - ks bn K[n];  q = 4 pi int ka (B - J) dnu + 4 pi int ks bn K dnu, bn = 2 h nu^3/c^2, ks = kappa_es(m).
"""
from __future__ import annotations

import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science15_compton as C15  # noqa: E402
import science16_ion as I  # noqa: E402

A = I.A
KB, H_PL, C_L, SB, KES, MC2 = A.KB, A.H_PL, A.C_L, A.SB, A.KAPPA_ES, C15.MC2


def exchange(n, y, h, t, ths, derivs=False, frozen=False):
    """K[n] per scattering on cells of centre y and logarithmic width h (tools/science15_compton.exchange for unequal cells)."""
    dy, y4 = np.diff(y), (y[1:] * y[:-1]) ** 2
    t = np.asarray(t)[..., None]
    dx = dy / t
    b = C15.bose_b(dx)
    a, c = n[..., :-1], n[..., 1:]
    P = ths * y4 * (c * (1 + a) + b * (c - a))
    vol = y ** 3 * h
    Pp = np.pad(P, [(0, 0)] * (n.ndim - 1) + [(1, 1)])
    K = (Pp[..., 1:] - Pp[..., :-1]) / vol
    if not derivs:
        return K, P
    da, dc = ths * y4 * (-b if frozen else c - b), ths * y4 * (1 + a + b)
    dt = ths * y4 * (c - a) * b * (1 + b) * dx / t
    L, D, U, DT = (np.zeros_like(n) for _ in range(4))
    L[..., 1:] = -da / vol[1:]
    U[..., :-1] = dc / vol[:-1]
    D[..., :-1] += da / vol[:-1]
    D[..., 1:] -= dc / vol[1:]
    DT[..., :-1] += dt / vol[:-1]
    DT[..., 1:] -= dt / vol[1:]
    return K, P, L, D, U, DT


class Column(C15.Column):
    """One annulus. model: see tools/science16_ion. edges=False: the /15 frequency grid (equal steps from y_lo)."""

    def __init__(self, st, w_heat, model="C", grid=None, y_lo=1e-2, y_hi=500.0, dlny=0.08, nmu=8, edges=True, tails=(0.05, 40.0), n_edge=I.N_EDGE, lv=None, pseudo=False, gaunt=True, es_norm=1.0):
        g = grid or C15.depth_grid(st)
        self.st, self.model = st, model
        self.m, self.rho, self.T12, self.z = g["m"], g["rho"], g["T"], g["z"]
        self.Teff, self.F0, self.m0 = st["Teff"], st["F0"], st["m0"]
        self.ths, k = KB * self.Teff / MC2, KB * self.Teff / H_PL
        if edges:
            self.faces, self.nu, self.h, self.edge = I.frequency_cells(y_lo * k, y_hi * k, dlny, n_edge, tails=tails and (tails[0] * k, tails[1] * k))
            self.y = self.nu / k
        else:
            self.y = y_lo * np.exp(np.arange(int(math.ceil(math.log(y_hi / y_lo) / dlny)) + 1) * dlny)
            self.nu, self.h, self.edge = self.y * k, np.full(self.y.size, math.log(self.y[1] / self.y[0])), np.array([])
            self.faces = np.append(self.nu * math.exp(-0.5 * dlny), self.nu[-1] * math.exp(0.5 * dlny))
            self.h[:] = dlny
        self.wn = self.nu * self.h
        self.bn = 2 * H_PL * self.nu ** 3 / C_L ** 2
        x, w = np.polynomial.legendre.leggauss(nmu)
        self.mu, self.w = 0.5 * (x + 1), 0.5 * w
        m = self.m
        fa = np.concatenate([[m[0]], 0.5 * (m[1:] + m[:-1]), [m[-1]]])
        self.dm, self.dmf = np.diff(fa), np.diff(m)
        self.cont = I.Continuum(self.nu, lv, pseudo, gaunt)
        self.es_norm = es_norm                                              # 1: the /12-/15 normalisation; KES_CODATA/KES: CODATA cross-section
        self.scale = "q"
        self.set_heating(w_heat)

    # ------------------------------------------------------------ local quantities
    def gas(self, T):
        """ka (D, F), kB (D, F), ks (D)."""
        ka, kB, ks, _, _ = self.cont.opacity(self.rho, T, self.model)
        return ka, kB, ks * self.es_norm

    def exch(self, J, T, **k):
        return exchange(J / self.bn, self.y, self.h, T / self.Teff, self.ths, **k)

    def rates(self, J, T, lam=1.0, parts=False):
        ka, kB, ks = self.gas(T)
        K, _ = self.exch(J, T)
        s = 4 * math.pi * self.wn
        return {"em": (kB * s).sum(1), "abs": (ka * J * s).sum(1), "compton": lam * ks * (self.bn * K * s).sum(1), "K": K, "ka": ka, "kB": kB, "ks": ks}

    def compton_analytic(self, J, T, ks):
        s = 4 * math.pi * self.wn
        cool = 4 * KB * T * (J * s).sum(1)
        heat = (J * s * H_PL * self.nu * (1 + J / self.bn)).sum(1)
        return ks / MC2 * cool, ks / MC2 * heat, heat / (4 * KB * (J * s).sum(1))

    def source(self, J, T, lam=1.0):
        ka, kB, ks = self.gas(T)
        ks = ks[:, None]
        chi = ka + ks
        return chi, (kB + ks * J + lam * ks * self.bn * self.exch(J, T)[0]) / chi

    def coherent(self, T, iters=60, tol=1e-10):
        ka, kB, ks = self.gas(T)
        chi = ka + ks[:, None]
        dt = 0.5 * (chi[1:] + chi[:-1]) * self.dmf[:, None]
        f, h = np.full(ka.shape, 1 / 3), np.full(self.nu.size, 0.5)
        J = np.zeros_like(ka)
        for _ in range(iters):
            Jn = self._tri(f, h, dt, self.dm[:, None] * ka, self.dm[:, None] * kB)
            J1, f, h, _, _ = C15.formal(dt, chi * self.dm[:, None], (kB + ks[:, None] * Jn) / chi, self.mu, self.w)
            d = np.max(np.abs(Jn / np.maximum(J, 1e-300) - 1)[:, self.y < 40])
            J = Jn
            if d < tol:
                break
        return J

    def eddington(self, J, T, lam=1.0):
        chi, S = self.source(J, T, lam)
        dt = 0.5 * (chi[1:] + chi[:-1]) * self.dmf[:, None]
        return C15.formal(dt, chi * self.dm[:, None], S, self.mu, self.w)

    def local_net(self, J, T, lam=1.0):
        r = self.rates(J, T, lam)
        return r["em"] - r["abs"] + r["compton"]

    def local_balance(self, J, T, lam=1.0, only=None):
        lo, hi = np.full(T.size, math.log(200.0)), np.full(T.size, math.log(1e11))
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            up = self.local_net(J, np.exp(mid), lam) < self.q
            lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
        Tn = np.exp(0.5 * (lo + hi))
        return Tn if only is None else np.where(only, Tn, T)

    # ------------------------------------------------------------ the linearised problem
    def system(self, J, T, lam, f, h, fix_T=False):
        """Residuals and all coefficients of the linearised equations at (J, T)."""
        ka, dka, kB, dkB, ks, dks, _ = self.cont.derivatives(self.rho, T, self.model)
        ks, dks = ks * self.es_norm, dks * self.es_norm
        chi, dchi, dm = ka + ks[:, None], dka + dks[:, None], self.dm[:, None]
        dt = 0.5 * (chi[1:] + chi[:-1]) * self.dmf[:, None]
        K, _, L, Dg, U, DT = self.exch(J, T, derivs=True, frozen=fix_T)
        X, XT = self.bn * K, self.bn * DT / self.Teff
        fJ = f * J
        G = (fJ[1:] - fJ[:-1]) / dt
        dGdT = -G / dt * 0.5 * self.dmf[:, None]                            # x dchi/dT of either neighbour
        R = dm * (ka * J - kB - lam * ks[:, None] * X)
        R[:-1] -= G
        R[1:] += G
        R[0] += h * J[0]
        sc = 4 * math.pi * self.wn
        RE = (sc * (kB - ka * J + lam * ks[:, None] * X)).sum(1) - self.q
        return dict(ka=ka, dka=dka, kB=kB, dkB=dkB, ks=ks, dks=dks, chi=chi, dchi=dchi, dt=dt, L=L, Dg=Dg, U=U, X=X, XT=XT, dGdT=dGdT, R=R, RE=RE, sc=sc, f=f, h=h, lam=lam)

    def block(self, q, J, d):
        """Diagonal block pieces at depth d: (dR/dJ (F, F), dR/dT (F), dRE/dJ (F), dRE/dT)."""
        F = self.nu.size
        ks, lam, dm, sc, bn = q["ks"][d], q["lam"], self.dm[d], q["sc"], self.bn
        idx = np.arange(F)
        dg = dm * (q["ka"][d] - lam * ks * q["Dg"][d])
        tc = dm * (q["dka"][d] * J[d] - q["dkB"][d] - lam * (ks * q["XT"][d] + q["dks"][d] * q["X"][d]))
        if d < J.shape[0] - 1:
            dg = dg + q["f"][d] / q["dt"][d]
            tc = tc - q["dGdT"][d] * q["dchi"][d]
        if d > 0:
            dg = dg + q["f"][d] / q["dt"][d - 1]
            tc = tc + q["dGdT"][d - 1] * q["dchi"][d]
        if d == 0:
            dg = dg + q["h"]
        M = np.zeros((F, F))
        M[idx, idx] = dg
        cc = lam * ks * dm
        M[idx[1:], idx[:-1]] = -cc * q["L"][d, 1:] * bn[1:] / bn[:-1]
        M[idx[:-1], idx[1:]] = -cc * q["U"][d, :-1] * bn[:-1] / bn[1:]
        xk = lam * ks * sc * bn
        eK = xk * q["Dg"][d]
        eK[:-1] += xk[1:] * q["L"][d, 1:]
        eK[1:] += xk[:-1] * q["U"][d, :-1]
        eT = (sc * (q["dkB"][d] - q["dka"][d] * J[d]) + lam * sc * (ks * q["XT"][d] + q["dks"][d] * q["X"][d])).sum()
        return M, tc, -q["ka"][d] * sc + eK / bn, eT

    def newton_step(self, J, T, lam, f, h, fix_T=False, drag=None, guard=None):
        """dJ, dT of one linearised step. fix_T: radiation only with the stimulated factor frozen (positive J). drag > 0: implicit pseudo-time step, the energy
        equation of each layer with drag x (its gross rate) x d ln T added on the cooling side: the layer moves as it would in time (sign of its own imbalance)."""
        D, F = J.shape
        drag = np.zeros(D) if drag is None else drag
        q = self.system(J, T, lam, f, h, fix_T)
        self.steep = np.clip((q["sc"] * q["dkB"]).sum(1) * T / np.maximum((q["sc"] * q["kB"]).sum(1), 1e-300), 1.0, 200.0)      # d ln(emission)/d ln T
        dt, dGdT, dchi, sc = q["dt"], q["dGdT"], q["dchi"], q["sc"]
        Js = np.maximum(np.maximum(J.max(0), (q["kB"] / q["chi"]).max(0)), 1e-280)
        rs = 1 / (self.dm[:, None] * q["chi"] * Js)
        es = 1 / np.maximum((sc * q["kB"]).sum(1) + self.q + q["ks"] * 4 * KB * T / MC2 * (sc * J).sum(1), 1e-300)
        self.gross = 1 / es
        idx = np.arange(F)
        if self.scale == "q":                                                 # drag in units of the supplied heating (plus the present imbalance), a common time step
            drag = drag * (self.q + np.abs(q["RE"])) * es
        if fix_T:
            Gs, gs = np.zeros((D, F, F)), np.zeros((D, F))
            for d in range(D):
                M, _, _, _ = self.block(q, J, d)
                M = M * Js[None, :] * rs[d][:, None]
                rhs = np.zeros((F, F + 1))
                rhs[:, F] = -q["R"][d] * rs[d]
                if d < D - 1:
                    rhs[idx, idx] = f[d + 1] / dt[d] * Js * rs[d]
                if d > 0:
                    al = f[d - 1] / dt[d - 1] * Js * rs[d]
                    M -= al[:, None] * Gs[d - 1]
                    rhs[:, F] += al * gs[d - 1]
                s = np.linalg.solve(M, rhs)
                Gs[d], gs[d] = s[:, :F], s[:, F]
            for d in range(D - 2, -1, -1):
                gs[d] += Gs[d] @ gs[d + 1]
            return gs * Js, np.zeros(D)
        G_, g_ = np.zeros((D, F + 1, F + 1)), np.zeros((D, F + 1))
        self.slope, floor = np.zeros(D), 0.02 * self.q * es                   # slope: d(net cooling)/d ln T of a layer over its gross rate, its photons and the layers above eliminated
        for d in range(D):
            B, tc, eJ, eT = self.block(q, J, d)
            M = B * Js[None, :] * rs[d][:, None]
            c = tc * T[d] * rs[d]
            rhs = np.zeros((F, F + 3))                                      # columns: J(d+1), T(d+1), constant, T(d)
            rhs[:, F + 1] = -q["R"][d] * rs[d]
            if d < D - 1:
                rhs[idx, idx] = f[d + 1] / dt[d] * Js * rs[d]
                rhs[:, F] = dGdT[d] * dchi[d + 1] * T[d + 1] * rs[d]
            if d > 0:
                al, at = f[d - 1] / dt[d - 1] * Js * rs[d], -dGdT[d - 1] * dchi[d - 1] * T[d - 1] * rs[d]
                Gp, gp = G_[d - 1], g_[d - 1]
                M -= al[:, None] * Gp[:F, :F] + np.outer(at, Gp[F, :F])
                c = c - (al * Gp[:F, F] + at * Gp[F, F])
                rhs[:, F + 1] += al * gp[:F] + at * gp[F]
            rhs[:, F + 2] = c
            sol = np.linalg.solve(M, rhs)
            eJ = eJ * Js * es[d]
            piv = eT * T[d] * es[d] - eJ @ sol[:, F + 2]
            self.slope[d] = piv
            if guard is not None and piv < floor[d]:                        # modified pivot: |pivot| instead of a step away from balance
                piv = max(-piv, floor[d])
            piv += drag[d]
            t = -(eJ @ sol[:, :F + 2]) / piv
            t[F + 1] += -q["RE"][d] * es[d] / piv
            G_[d, F], g_[d, F] = t[:F + 1], t[F + 1]
            G_[d, :F] = sol[:, :F + 1] - np.outer(sol[:, F + 2], t[:F + 1])
            g_[d, :F] = sol[:, F + 1] - sol[:, F + 2] * t[F + 1]
        for d in range(D - 2, -1, -1):
            g_[d] += G_[d] @ g_[d + 1]
        return g_[:, :F] * Js, g_[:, F] * T

    def solve(self, T0, lam=1.0, J0=None, iters=90, tol=3e-8, verbose=False, start="none", limit=0.5, drag=0.1, patience=1.0):
        """Pseudo-transient continuation, then Newton. With bound-free cooling the losses of thin gas fall with temperature between about 2.5e4 and 4e5 K, so a
        layer can have two stable balances with an unstable one between; plain Newton stalls at the fold or lands on the unstable root. The implicit
        pseudo-time step (drag, its own for every layer) follows the energy equation in time, so it settles on stable states, and the state reached depends on the start only where more than one is
        stable. The drag falls to exactly zero before a state can be accepted: acceptance is /15's (full joint Newton steps, positive photon numbers)."""
        t0 = time.time()
        T = np.asarray(T0, float).copy()
        J = self.coherent(T) if J0 is None else J0.copy()
        if start == "balance":
            r = self.rates(J, T, lam)
            kP = r["em"] / (4 * SB * T ** 4)
            T = self.local_balance(J, T, lam, A.cumulative(np.sqrt(3 * kP * (kP + r["ks"])), self.m) < 1)
        if J0 is None:
            J = self.radiation(J, T, lam, 2)
        hist, dlnT, joint, neg, drag = [], 1.0, False, 0, np.full(T.size, float(drag))
        guard, cap, last, near = True, np.full(T.size, limit), np.zeros(T.size), 0
        for it in range(iters + 1):
            Jf, f, h, _, _ = self.eddington(J, T, lam)
            net = self.local_net(J, T, lam)
            sig = J * self.wn
            e = {"it": it, "int_abs": float((np.abs(net - self.q) * self.dm).sum() / self.F0), "Fs": float(4 * math.pi * (self.wn * h * Jf[0]).sum() / self.F0),
                 "J_resid": float(np.max(np.abs(Jf - J) * self.wn / sig.sum(1)[:, None])), "Tmin": float(T.min()), "Tmax": float(T.max()), "dlnT": dlnT, "joint": joint, "negatives": neg,
                 "drag": float(drag.max()), "dragged": int((drag > 0).sum())}
            hist.append(e)
            if verbose:
                print("   ", {k: (float("%.3g" % v) if isinstance(v, float) else v) for k, v in e.items()}, flush=True)
            near = near + 1 if it and dlnT < 1e-6 else 0                      # rounding in the far Wien tail can keep d ln T near 1e-7 (accepted() asks for 1e-6)
            if it and accepted(hist) and (dlnT < tol and e["J_resid"] < 1e-6 or near >= 4) or it == iters or not np.isfinite(e["int_abs"]):
                break
            dJ, dT = self.newton_step(J, T, lam, f, h, drag=drag, guard=guard)
            n = self.steep
            dl = dT / T
            dlnT, neg = float(np.max(np.abs(dl))), int((J + dJ <= 0).sum())
            if not np.isfinite(dlnT):
                break
            turn = dl * last < 0                                              # a layer that turns back gets half the step: no two-step cycles at a fold
            cap, last = np.where(turn, 0.5 * cap, np.minimum(1.4 * cap, limit)), dl
            full = float(np.max(np.abs(dl) * np.minimum(n, 5))) < 0.3 and not neg
            joint = full and not drag.any() and (guard is None or not (self.slope < 0.02 * self.q / self.gross).any())
            if full:
                J, T = J + dJ, T + dT
            else:                                                             # upward steps in ln(emission), which is close to linear where ln T is not
                up = np.log1p(np.maximum(dl, 0) * n) / n
                dn = np.maximum(np.where(dl > -0.5, np.log1p(np.maximum(dl, -0.5)), -0.7), -3.0 / n)
                T = np.maximum(T * np.exp(np.clip(np.where(dl > 0, up, dn), -cap, cap)), 300.0)
                J = self.radiation(J, T, lam)
            big = np.abs(dl) * np.minimum(n, 5)
            if verbose and big.max() > 1:
                k = np.argsort(-big)[:5]
                print("      ", [(int(i), "%.2g" % (KES * self.m[i]), round(T[i]), "%.2g" % dl[i], "%.2g" % self.slope[i], "%.2g" % drag[i]) for i in sorted(k)], int((big > 1).sum()), int((self.slope < 0).sum()), flush=True)
            if patience and big.max() > patience:
                drag = np.where(big > 3, np.clip(3 * drag, 0.03, 30.0), np.where(big > 1, np.maximum(drag, 0.01), 0.3 * drag))
            else:
                drag = np.where(big < 0.3, 0.1 * drag, 0.4 * drag)
            drag = np.where(drag < 1e-3, 0.0, drag)
            guard = None if big.max() < 0.02 and not drag.any() else True
        self.J, self.T, self.lam, self.hist = J, T, lam, hist
        self.converged = accepted(hist)
        self.seconds = time.time() - t0
        return self

    # ------------------------------------------------------------ stability
    def response(self):
        """d(net cooling per mass at depth i)/d ln T(j) with the radiation in quasi-static balance (matrix (D, D)), and its local part at fixed radiation."""
        J, T, lam = self.J, self.T, self.lam
        D, F = J.shape
        _, f, h, _, _ = self.eddington(J, T, lam)
        q = self.system(J, T, lam, f, h)
        dt, dGdT, dchi = q["dt"], q["dGdT"], q["dchi"]
        Js = np.maximum(J.max(0), 1e-280)
        rs = 1 / (self.dm[:, None] * q["chi"] * Js)
        idx = np.arange(F)
        G, g = np.zeros((D, F, F)), np.zeros((D, F, D))
        E, loc = np.zeros((D, F)), np.zeros(D)
        for d in range(D):
            B, tc, eJ, eT = self.block(q, J, d)
            E[d], loc[d] = eJ * Js, eT * T[d]
            M = B * Js[None, :] * rs[d][:, None]
            rhs = np.zeros((F, F + D))
            rhs[:, F + d] -= tc * T[d] * rs[d]
            if d < D - 1:
                rhs[idx, idx] = f[d + 1] / dt[d] * Js * rs[d]
                rhs[:, F + d + 1] += dGdT[d] * dchi[d + 1] * T[d + 1] * rs[d]
            if d > 0:
                al = f[d - 1] / dt[d - 1] * Js * rs[d]
                rhs[:, F + d - 1] -= dGdT[d - 1] * dchi[d - 1] * T[d - 1] * rs[d]
                M -= al[:, None] * G[d - 1]
                rhs[:, F:] += al[:, None] * g[d - 1]
            s = np.linalg.solve(M, rhs)
            G[d], g[d] = s[:, :F], s[:, F:]
        for d in range(D - 2, -1, -1):
            g[d] += G[d] @ g[d + 1]
        R = np.einsum("df,dfj->dj", E, g)
        R[np.arange(D), np.arange(D)] += loc
        return R, loc

    def heat_capacity(self, T, d=1e-3):
        """d u/d ln T per mass at fixed density (J/kg): translation, ionisation and the ionisation energies."""
        def u(t):
            p = I.full(self.rho, t) if self.model == "A" else I.populations(self.rho, t, self.cont.lv)
            n = p["ne"] + p["HI"] + p["HII"] + p["HeI"] + p["HeII"] + p["HeIII"]
            return KB * (1.5 * t * n + I.CHI_H * p["HII"] + I.CHI_HE1 * p["HeII"] + (I.CHI_HE1 + I.CHI_HE2) * p["HeIII"]) * 1e6 / self.rho
        return (u(T * (1 + d)) - u(T * (1 - d))) / (2 * d)


def accepted(hist):
    """/15's rule: the last step was a full joint Newton step without negative photon numbers, |d ln T| < 1e-6, angle-resolved field within 1e-5."""
    h = hist[-1]
    return bool(h["joint"] and not h["negatives"] and h["dlnT"] is not None and h["dlnT"] < 1e-6 and h["J_resid"] is not None and h["J_resid"] < 1e-5)


def refined_grid(col, T, lim_T=0.06, lim_o=0.25, most=800):
    """The column's own nodes with new ones where ln T changes by more than lim_T or ln(kappa_es) or the Planck-mean ln(kappa_a) by more than lim_o between nodes."""
    ka, kB, ks = col.gas(T)
    s = 4 * math.pi * col.wn
    kP = (kB * s).sum(1) / (4 * SB * T ** 4)
    jump = np.maximum(np.abs(np.diff(np.log(T))) / lim_T, np.maximum(np.abs(np.diff(np.log(np.maximum(kP, 1e-12)))), np.abs(np.diff(np.log(np.maximum(ks, 1e-9))))) / lim_o)
    vis = 0.5 * (col.m[1:] + col.m[:-1]) * KES > 1e-5
    k = np.where(vis, np.clip(np.ceil(jump), 1, 6), 1).astype(int)
    if k.max() == 1 or col.m.size + (k - 1).sum() > most:
        return None
    lm = np.log(col.m)
    g = np.concatenate([[lm[0]], *[np.linspace(lm[i], lm[i + 1], k[i] + 1)[1:] for i in range(k.size)]])
    st = col.st
    ls = np.log(st["m"])
    return dict(m=np.exp(g), rho=np.exp(np.interp(g, ls, np.log(st["rho"]))), T=np.exp(np.interp(g, ls, np.log(np.maximum(st["T"], 1e-300)))), z=np.interp(g, ls, st["z"])), g
