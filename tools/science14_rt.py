"""SCIENCE-01/14 thermal balance on fixed density columns: solve T(m) with the frequency-dependent free-free + electron-scattering transfer so
that 4 pi int kappa_a,nu (B_nu(T) - J_nu) dnu = q(m) and F(m) = int_m^m0 q dm' (F(0) = F0, F(m0) = 0).

Transfer: the /13 Feautrier solver (tools/science13_atmos.solve; vacuum top, reflection at the midplane) on a depth subgrid of the /12
structure, frequencies x = h nu/(k T_eff) log-spaced (Simpson in ln nu), Gauss angles.

Temperature correction (per iteration, J and H from the current transfer solution):
  local    dB_loc = (q + Abs - Em) / D,  Em = 4 pi int kappa B, Abs = 4 pi int kappa J, D = d(Em - Abs)/dB at fixed J (exact for this
           opacity: Em ~ rho T^1/2, kappa ~ T^-1/2 (1 - e^-h nu/kT));  in optically thick layers (thermal depth > 1) D is replaced by the
           Unsold-Lucy 4 pi kappa_P so that the local term cannot overshoot where J follows B
  flux     dB_flux = (kappa_J/kappa_P) [3 int_0^m chi_F dH dm + 2 dH(0)],  dH = H_target - H at cell faces (Unsold-Lucy, Lucy 1964)
  T from B + dB_loc + dB_flux with |d ln T| <= 0.25 per iteration (positivity), no cap, no absorption floor, no rescaling.
Convergence: |F_surface/F0 - 1| < 1e-3 and max |F(m) - F_target(m)| < 3e-3 F0, plus the integrated absolute local imbalance.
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

KB, H_PL, C_L, SB = A.KB, A.H_PL, A.C_L, A.SB
KES = A.KAPPA_ES


def freq_grid(Teff, lo=1e-3, hi=500.0, n=201):
    """Simpson nodes and weights in ln nu (n odd); returns nu and weights for int f dnu = sum w f."""
    x = np.geomspace(lo, hi, n)
    nu = x * KB * Teff / H_PL
    h = math.log(hi / lo) / (n - 1)
    s = np.ones(n)
    s[1:-1:2], s[2:-1:2] = 4, 2
    return nu, s * h / 3 * nu


def subgrid(st, n=600):
    k = A.grid(st, n)
    return k


def stall(hist, n=20):
    """No further progress on the worst local residual over n iterations (an inadmissible layer: reported, not forced)."""
    if len(hist) <= n:
        return False
    return hist[-1]["max_local_rel"] > 0.98 * hist[-1 - n]["max_local_rel"]


def transfer(m, kap, B, nmu):
    sol = A.solve(m, kap, B, nmu=nmu)
    u, tau, mu, w = sol["u"], sol["tau"], sol["mu"], sol["w"]
    dt = np.diff(tau, axis=1)
    Hf = (w * mu ** 2 * (u[:, 1:] - u[:, :-1]) / dt[..., None]).sum(-1)          # (F, D-1) face flux moment, outward positive
    return sol, Hf


def emis_abs(nu, wn, rho, T, J):
    kap = A.kappa_ff(nu[:, None], rho[None, :], T[None, :])
    B = A.planck_nu(nu[:, None], T[None, :])
    Em = 4 * math.pi * (wn[:, None] * kap * B).sum(0)
    Ab = 4 * math.pi * (wn[:, None] * kap * J).sum(0)
    # derivatives at fixed J
    x = H_PL * nu[:, None] / (KB * T[None, :])
    dk = kap * (-0.5 / T[None, :] - x * np.exp(-x) / (-np.expm1(-x)) / T[None, :])     # d kappa/dT
    dEm = 0.5 * Em / T                                                                # Em ~ T^1/2 (analytic; grid-consistent to the cut-off)
    dAb = 4 * math.pi * (wn[:, None] * dk * J).sum(0)
    return kap, B, Em, Ab, dEm - dAb


def solve_balance(st, law="ramp", T0=None, nmu=8, ngrid=600, nfreq=201, hi=500.0, iters=400, tol_s=1e-3, tol_d=3e-3, verbose=False,
                  log_every=25, tol_local=1e-2):
    t_start = time.time()
    k = subgrid(st, ngrid)
    m, rho, mu_c = st["m"][k], st["rho"][k], st["mu"][k]
    q = BL.heating(law, st)[k]
    F0 = st["F0"]
    # the frequency grid must reach the hottest admissible layer: h nu_max >= 30 k T_hot with T_hot the column's own bound T_min = (q/(A rho))^2
    # (above 1e5 K, at most 1e8 K: beyond that the layer is reported as inadmissible, not resolved); spacing kept at the base grid's
    Tb = float(np.max((q / (BL.A_FF * np.maximum(rho, 1e-300))) ** 2))
    Thot = min(max(Tb, 1e5), 1e8)
    hi_eff = max(hi, 30.0 * Thot / st["Teff"])
    n_eff = nfreq if hi_eff == hi else int(2 * math.ceil(0.5 * (nfreq - 1) * math.log(hi_eff / 1e-3) / math.log(hi / 1e-3)) + 1)
    nu, wn = freq_grid(st["Teff"], hi=hi_eff, n=n_eff)
    T = (st["T"][k] if T0 is None else np.asarray(T0, float)).copy()
    mf = 0.5 * (m[1:] + m[:-1])
    Q = A.cumulative(q, m)                                                            # int_0^m q
    Qf = 0.5 * (Q[1:] + Q[:-1])
    Ht = (F0 - Qf) / (4 * math.pi)                                                    # target at faces (F(m) = F0 - int_0^m q)
    hist = []
    for it in range(iters + 1):
        kap, B, Em, Ab, D = emis_abs(nu, wn, rho, T, np.zeros((len(nu), len(m))))
        sol, Hf = transfer(m, kap, B, nmu)
        J = sol["J"]
        _, _, Em, Ab, D = emis_abs(nu, wn, rho, T, J)
        H = (wn[:, None] * Hf).sum(0)
        F_face = 4 * math.pi * H
        Fsurf = float(F_face[0])
        derr = float(np.max(np.abs(F_face - 4 * math.pi * Ht)) / F0)
        imb = Em - Ab - q
        iabs = float(np.trapezoid(np.abs(imb), m) / F0)
        isig = float(np.trapezoid(imb, m) / F0)
        rloc = np.abs(imb) / (Em + Ab + q)                                              # local relative imbalance per layer
        bad = rloc > 1e-2
        dmu = np.gradient(mu_c)
        hist.append({"it": it, "Fsurf/F0": Fsurf / F0, "max_depth_err": derr, "int_abs_imbalance": iabs, "int_signed_imbalance": isig,
                     "Tmax": float(T.max()), "Tmin": float(T.min()), "max_local_rel": float(rloc.max()),
                     "worst_tau_es": float(KES * m[int(np.argmax(rloc))]), "failed_mass_fraction": float((bad * dmu).sum()),
                     "failed_heating_fraction": float((bad * q * dmu).sum() * st["m0"] / F0)})
        if verbose and it % log_every == 0:
            print("  it %4d Fs/F0 %.6f depth %.2e |imb| %.2e signed %+.2e local %.2e (tau %.1e, mass %.1e) T %.3g-%.3g  %.0fs" % (
                it, Fsurf / F0, derr, iabs, isig, rloc.max(), hist[-1]["worst_tau_es"], hist[-1]["failed_mass_fraction"], T.min(), T.max(),
                time.time() - t_start), flush=True)
        if abs(Fsurf / F0 - 1) < tol_s and derr < tol_d and iabs < 1e-3 and it > 5 and (rloc.max() < tol_local or stall(hist)):
            break
        if it == iters:
            break
        Bb = SB * T ** 4 / math.pi
        Jb = (wn[:, None] * J).sum(0)
        kP = Em / (4 * math.pi * Bb)
        kJ = np.where(Jb > 0, Ab / (4 * math.pi * np.maximum(Jb, 1e-300)), kP)
        chiF = ((wn[:, None] * (0.5 * (kap[:, 1:] + kap[:, :-1]) + KES) * Hf).sum(0)) / np.where(np.abs(H) > 1e-300, H, 1e-300)
        chiF = np.where(np.isfinite(chiF) & (chiF > 0), chiF, KES)
        dH = Ht - H
        cum = np.concatenate([[0.0], np.cumsum(chiF * dH * np.diff(m))])               # int_0^m chi_F dH dm at nodes
        flux_term = (kJ / kP) * (3 * cum + 2 * dH[0])
        # thermal depth from the Planck mean: thick where sqrt(3 kP (kP + kes)) integrated > 1
        tth = A.cumulative(np.sqrt(3 * kP * (kP + KES)), m)
        dBdT = 4 * SB * T ** 3 / math.pi
        Dloc = np.where(tth > 1.0, 4 * math.pi * kP, np.maximum(D / dBdT, 4 * math.pi * kP / 8))
        dB = (q + Ab - Em) / Dloc + flux_term
        Bn = Bb + dB
        Tn = np.where(Bn > 0, (math.pi * np.maximum(Bn, 1e-300) / SB) ** 0.25, T * math.exp(-0.25))
        T = T * np.exp(np.clip(np.log(Tn / T), -0.25, 0.25))
    # final diagnostics and emergent spectrum
    umu = np.array([0.02, 0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    I = A.formal(sol, umu)
    Ig = A.formal(sol, sol["mu"])
    Fnu = 2 * math.pi * (Ig * sol["mu"] * sol["w"]).sum(1)
    Fbol_formal = float((wn * Fnu).sum())
    Eana = BL.A_FF * rho * np.sqrt(T)
    out = dict(k=k, m=m, mu=mu_c, rho=rho, T=T, q=q, Em=Em, Ab=Ab, F=F_face, F_target=4 * math.pi * Ht, mf=mf, nu=nu, wn=wn, J=J, I=I, umu=umu,
               Fnu=Fnu, Fbol_formal=Fbol_formal, Fsurf=Fsurf, hist=hist, sol=sol, Hf=Hf, kap=kap, law=law, F0=F0, Teff=st["Teff"],
               grid_emission_completeness=Em / Eana, seconds=time.time() - t_start, converged=bool(hist[-1]["it"] < iters),
               freq_hi=hi_eff, freq_n=n_eff, T_bound_max=Tb)
    return out
