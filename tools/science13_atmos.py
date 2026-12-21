"""SCIENCE-01/13: depths and the finite scattering atmosphere of the /12 grey hydrostatic structures.

Structures: the /12 relaxation solutions (tools/science11_structure.solve_case with the column multiplier of tools/science12_column) for
scenario B, one-sided column m0 = C tau0/kappa_es, flux F0 per face, one-zone H, kappa_es = 0.034 m^2/kg, heating F/F0 = 1 - mu and the grey
temperature sigma T^4 = (3/4) F0 (tau0 phi(mu) + 2/3). m is the downward mass column, mu = m/m0, u the outward direction cosine.

Absorption (true absorption only; never added to the grey mean):
  grey Kramers   kappa_a = 6.4e18 rho T^-3.5            SI: rho kg m^-3, kappa m^2 kg^-1 (6.4e22 rho T^-3.5 cm^2/g in cgs)
  free-free      alpha_nu = 3.7e8 T^-1/2 n_e sum(Z^2 n_i) nu^-3 (1 - exp(-h nu/kT))  cm^-1, cgs (Rybicki & Lightman 5.18b, Gaunt 1)
                 fully ionised X = 0.70, Y = 0.30: n_e = 0.85 rho/m_p, sum Z^2 n_i = rho/m_p; kappa_nu = alpha_nu/rho (cm^2/g) x 0.1 (m^2/kg)
Depths from the top: tau_es = kappa_es m; tau_a = int kappa_a dm; tau_eff,loc = int sqrt(3 kappa_a (kappa_a + kappa_es)) dm (local); and the
integrated-column estimate sqrt(3 tau_a (tau_a + tau_es)).

Transfer (per frequency, static plane-parallel half slab, coherent isotropic electron scattering, LTE thermal emission at the fixed /12
temperature and density):  d tau_nu = (kappa_a,nu + kappa_es) dm, eps_nu = kappa_a,nu/(kappa_a,nu + kappa_es),
S_nu = (1 - eps_nu) J_nu + eps_nu B_nu(T(m)). Feautrier second-order form on Gauss angles, u = (I(+u) + I(-u))/2, u^2 d2u/dtau^2 = u - S, no
incident light at the top (second-order condition), reflection symmetry at the midplane (no lower black boundary); block tridiagonal
elimination, vectorised over frequencies. The emergent intensity is the formal solution of the converged source through both halves (the
lower half by symmetry). This solves for the radiation field given the LTE emissivity; it does not solve level populations or establish
radiative equilibrium (the temperature is the /12 grey closure's).
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_vertical as V  # noqa: E402
import science11_structure as T11  # noqa: E402
import science11_support as S  # noqa: E402
import science12_column as C12  # noqa: E402

H_PL, KB, C_L, SB, MP = 6.62607015e-34, 1.380649e-23, 299792458.0, 5.670374419e-8, 1.67262192e-27
KAPPA_ES = V.KAPPA


# ---------------------------------------------------------------- structures
def structure(law, C, r=None, row=None, n=None):
    """The /12 solution for a law ('none', 'f70', 'skin70-t10', 'skin70-mu') and column multiplier C at model row `row` or at radius r
    (H, tau0 interpolated linearly as the tracer does). Returns m (kg m^-2), rho (kg m^-3), T (K), z (m), mu, and the annulus dict."""
    n = n or int(os.environ.get("SCI13_NSTRUCT", "6000"))                        # relaxation mesh (3000 validated to 2e-6 H in /11-/12)
    rows = V.model_rows()
    if row is not None:
        rr, Hh, t0 = rows[row, 0], rows[row, 1], rows[row, 2]
    else:
        j = int(np.clip(np.searchsorted(rows[:, 0], r, side="right") - 1, 0, len(rows) - 2))
        w = (r - rows[j, 0]) / (rows[j + 1, 0] - rows[j, 0])
        rr, Hh, t0 = r, rows[j, 1] + w * (rows[j + 1, 1] - rows[j, 1]), rows[j, 2] + w * (rows[j + 1, 2] - rows[j, 2])
    a = V.annuli(np.array([rr]), np.array([Hh]), np.array([t0 * C]))
    # zero-force base by relaxation from a 40-pass shooting guess (the guess only seeds Newton; the converged solution is the relaxation's)
    g0 = V.solve(a, n=n, iters=40)
    base = S.solve_bvp(a, S.Support(1, 0.0), n=n, guess=(g0["zeta"], np.log(np.maximum(g0["P"], 1e-300))), lam_steps=[1.0])
    sol = T11.solve_case(a, C12.spec_for(law, C), n=n, base=base)
    m0 = float(a["m0"][0])
    mu = sol["mu"][:, 0]
    rho = sol["rho"][:, 0] * m0 / float(a["H"][0])
    return dict(m=mu * m0, rho=rho, T=sol["T"][:, 0], z=sol["zeta"][:, 0] * float(a["H"][0]), x=sol["zeta"][:, 0], mu=mu, m0=m0, a=a,
                F0=float(a["F0"][0]), Teff=float(a["T_eff"][0]), H=float(a["H"][0]), tau0=float(a["tau0"][0]), r=float(rr),
                residual=float(sol["residual"][0]))


# ---------------------------------------------------------------- opacities
def kramers(rho, T):
    return 6.4e18 * rho * np.asarray(T, float) ** -3.5


def kappa_ff(nu, rho, T):
    """Free-free absorption per mass (m^2/kg) at frequency nu (Hz); arrays broadcast (nu along the first axis if 2-D)."""
    rc = np.asarray(rho, float) * 1e-3                       # g cm^-3
    mpg = MP * 1e3
    ne, z2 = 0.85 * rc / mpg, rc / mpg
    T = np.asarray(T, float)
    x = H_PL * np.asarray(nu, float) / (KB * T)
    alpha = 3.7e8 * T ** -0.5 * ne * z2 * np.asarray(nu, float) ** -3 * (-np.expm1(-x))
    return alpha / rc * 0.1


def planck_nu(nu, T):
    x = H_PL * np.asarray(nu, float) / (KB * np.asarray(T, float))
    return 2 * H_PL * np.asarray(nu, float) ** 3 / C_L ** 2 / np.expm1(np.minimum(x, 700.0))


def cumulative(y, m):
    return np.concatenate([[0.0], np.cumsum(0.5 * (y[1:] + y[:-1]) * np.diff(m))])


def crossing(tau, s, levels=(1.0,)):
    """Values of the arrays in s (dict) where tau (increasing) first reaches each level; None if never."""
    out = {}
    for L in levels:
        k = int(np.searchsorted(tau, L))
        if k >= len(tau):
            out[f"{L:g}"] = None
            continue
        k = max(k, 1)
        f = (L - tau[k - 1]) / (tau[k] - tau[k - 1]) if tau[k] > tau[k - 1] else 0.0
        out[f"{L:g}"] = {key: float(v[k - 1] + f * (v[k] - v[k - 1])) for key, v in s.items()}
    return out


def depths(st, lams_nm=(200.0, 365.0, 550.0, 800.0, 2000.0)):
    """Section 1 depth quantities for one structure."""
    m, rho, T = st["m"], st["rho"], st["T"]
    ka = kramers(rho, T)
    tau_es = KAPPA_ES * m
    tau_a = cumulative(ka, m)
    tau_loc = cumulative(np.sqrt(3 * ka * (ka + KAPPA_ES)), m)
    tau_int = np.sqrt(3 * tau_a * (tau_a + tau_es))
    lnrho = np.log(np.maximum(rho, 1e-300))
    grad = np.gradient(lnrho, st["x"])
    fields = {"T": T, "x": st["x"], "tau_es": tau_es, "dlnrho_dx": grad, "mu": st["mu"]}
    out = {"r": st["r"], "tau0": st["tau0"], "Teff": st["Teff"], "midplane": {"tau_a": float(tau_a[-1]), "tau_eff_local": float(tau_loc[-1]),
                                                                              "tau_eff_integrated": float(tau_int[-1]), "T": float(T[-1]),
                                                                              "rho": float(rho[-1])},
           "grey_local_unity": crossing(tau_loc, fields)["1"], "grey_integrated_unity": crossing(tau_int, fields)["1"], "ff": {}}
    for lam in lams_nm:
        nu = C_L / (lam * 1e-9)
        kf = kappa_ff(nu, rho, T)
        tl = cumulative(np.sqrt(3 * kf * (kf + KAPPA_ES)), m)
        ta = cumulative(kf, m)
        out["ff"][f"{lam:g}nm"] = {"tau_a_mid": float(ta[-1]), "tau_eff_local_mid": float(tl[-1]), "unity": crossing(tl, fields)["1"]}
    return out


# ---------------------------------------------------------------- the Feautrier solver
def grid(st, n=900):
    """Depth subgrid (top to midplane): log-spaced in m near the top and in (m0 - m) near the midplane, from the solution's own points."""
    m = st["m"]
    k = np.unique(np.concatenate([np.round(np.geomspace(1, len(m) - 1, n // 2)).astype(int) - 1,
                                  len(m) - 1 - (np.round(np.geomspace(1, len(m), n // 2)).astype(int) - 1), [0, len(m) - 1]]))
    return np.sort(k)


def nodes(nmu):
    x, w = np.polynomial.legendre.leggauss(nmu)
    return 0.5 * (x + 1), 0.5 * w


def solve(m, kap_a, B, nmu=8, eps_floor=0.0, kes=None, bottom="symmetric", Hdeep=0.0):
    """Feautrier solution for F frequencies on depth points m (top to midplane). kap_a, B: (F, D) arrays (m^2/kg, intensity units).
    bottom 'symmetric' (reflection at the midplane, the physical case) or 'diffusion' (benchmark only: du/dtau = 3 Hdeep at the last point,
    the semi-infinite diffusion condition I = J + 3 u H). kes overrides kappa_es (0: pure absorption).
    Returns dict with u (F, D, nmu), J, S, tau (F, D), eps, mu nodes and weights."""
    kap_a = np.atleast_2d(kap_a)
    B = np.atleast_2d(B)
    Fn, D = B.shape
    mu, w = nodes(nmu)
    kes = KAPPA_ES if kes is None else kes
    chi = kap_a + kes
    tau = np.concatenate([np.zeros((Fn, 1)), np.cumsum(0.5 * (chi[:, 1:] + chi[:, :-1]) * np.diff(m)[None, :], axis=1)], axis=1)
    eps = np.maximum(kap_a / chi, eps_floor)
    dt = np.diff(tau, axis=1)                                        # (F, D-1)
    I = np.eye(nmu)
    Wrow = np.broadcast_to(w, (nmu, nmu))                            # S row: J = sum w u
    # assemble A_d u_{d-1} + Bm_d u_d + C_d u_{d+1} = R_d, with scattering coupling in the diagonal block
    Ab = np.zeros((Fn, D, nmu, nmu))
    Bb = np.zeros((Fn, D, nmu, nmu))
    Cb = np.zeros((Fn, D, nmu, nmu))
    R = np.zeros((Fn, D, nmu))
    scat = (1 - eps)[:, :, None, None] * Wrow[None, None]
    src = (eps * B)[:, :, None] * np.ones(nmu)[None, None, :]
    # top: mu (u1 - u0)/dt0 = u0 + dt0/(2 mu) (u0 - S0)   (second order)
    # written out: (2 mu^2/dt^2 + 2 mu/dt + 1) u0 - 2 mu^2/dt^2 u1 = S0
    Bb[:, 0] = (2 * mu ** 2 / dt[:, 0][:, None] ** 2 + 2 * mu / dt[:, 0][:, None] + 1)[:, :, None] * I[None] - scat[:, 0]
    Cb[:, 0] = -(2 * mu ** 2 / dt[:, 0][:, None] ** 2)[:, :, None] * I[None]
    R[:, 0] = src[:, 0]
    # interior
    for d in range(1, D - 1):
        hm, hp = dt[:, d - 1], dt[:, d]
        hc = 0.5 * (hm + hp)
        am = mu[None, :] ** 2 / (hm * hc)[:, None]
        ap = mu[None, :] ** 2 / (hp * hc)[:, None]
        Ab[:, d] = -am[:, :, None] * I[None]
        Cb[:, d] = -ap[:, :, None] * I[None]
        Bb[:, d] = (am + ap + 1)[:, :, None] * I[None] - scat[:, d]
        R[:, d] = src[:, d]
    # midplane (reflection): 2 mu^2 (u_{D-1} - u_D)/h^2 = u_D - S_D  ->  -2mu^2/h^2 u_{D-1} + (2mu^2/h^2 + 1) u_D = S_D
    h = dt[:, -1]
    a2 = 2 * mu[None, :] ** 2 / h[:, None] ** 2
    Ab[:, D - 1] = -a2[:, :, None] * I[None]
    Bb[:, D - 1] = (a2 + 1)[:, :, None] * I[None] - scat[:, D - 1]
    R[:, D - 1] = src[:, D - 1]
    if bottom == "diffusion":
        R[:, D - 1] = src[:, D - 1] + 6 * mu[None, :] ** 2 * Hdeep / h[:, None]
    # block Thomas
    Gm = np.zeros((Fn, D, nmu, nmu))
    gv = np.zeros((Fn, D, nmu))
    inv = np.linalg.inv(Bb[:, 0])
    Gm[:, 0] = -inv @ Cb[:, 0]
    gv[:, 0] = (inv @ R[:, 0][..., None])[..., 0]
    for d in range(1, D):
        den = Bb[:, d] + Ab[:, d] @ Gm[:, d - 1]
        inv = np.linalg.inv(den)
        Gm[:, d] = -inv @ Cb[:, d]
        gv[:, d] = (inv @ (R[:, d] - (Ab[:, d] @ gv[:, d - 1][..., None])[..., 0])[..., None])[..., 0]
    u = np.zeros((Fn, D, nmu))
    u[:, D - 1] = gv[:, D - 1]
    for d in range(D - 2, -1, -1):
        u[:, d] = gv[:, d] + (Gm[:, d] @ u[:, d + 1][..., None])[..., 0]
    J = (u * w).sum(-1)
    Sv = (1 - eps) * J + eps * B
    return dict(u=u, J=J, S=Sv, tau=tau, eps=eps, mu=mu, w=w, B=B, m=m)


def formal(sol, umu, mirror=True):
    """Emergent intensity I(umu) (F, len(umu)) from the converged source by the exact formal integral for a piecewise-linear source in tau,
    through the half slab and its mirror image (the lower half)."""
    tau, Sv = sol["tau"], sol["S"]
    if mirror:
        tt = np.concatenate([tau, 2 * tau[:, -1:] - tau[:, -2::-1]], axis=1)          # 0 .. 2 tau_mid
        ss = np.concatenate([Sv, Sv[:, -2::-1]], axis=1)
    else:                                                                           # semi-infinite benchmarks: the half only
        tt, ss = tau, Sv
    out = np.zeros((tau.shape[0], len(umu)))
    for i, uu in enumerate(np.atleast_1d(umu)):
        x0, x1 = tt[:, :-1] / uu, tt[:, 1:] / uu
        dx = x1 - x0
        e0, e1 = np.exp(-x0), np.exp(-np.minimum(x1, 700))
        # int_x0^x1 (S0 + (S1-S0)(x-x0)/dx) e^-x dx
        with np.errstate(divide="ignore", invalid="ignore"):
            a = e0 - e1
            # exact: int (x - x0) e^-x dx over [x0, x1] = e0 - e1 (1 + dx); divided by dx
            b = np.where(dx > 1e-8, (e0 - e1 * (1 + dx)) / np.where(dx > 1e-8, dx, 1), 0.5 * dx * e0)
        out[:, i] = (ss[:, :-1] * a + (ss[:, 1:] - ss[:, :-1]) * b).sum(1)
    return out


def flux_depth(sol):
    """Net outward flux moment H(tau) = sum w mu h with h = mu du/dtau, per frequency; F = 4 pi H. u = (I(+u) + I(-u))/2 grows with depth, so
    du/dtau > 0 for an outward flux; H is positive outward."""
    u, tau, mu, w = sol["u"], sol["tau"], sol["mu"], sol["w"]
    du = np.gradient(u, axis=1) / np.gradient(tau, axis=1)[..., None]
    return (w * mu ** 2 * du).sum(-1)


# ---------------------------------------------------------------- spectra
def frequency_grid(Teff, n=96, lo=0.02, hi=40.0):
    """Frequencies x = h nu/(k Teff) log-spaced in [lo, hi] with trapezoid weights (Hz)."""
    x = np.geomspace(lo, hi, n)
    nu = x * KB * Teff / H_PL
    wts = np.gradient(nu)
    return nu, wts


def run(st, kind="ff", nu=None, nmu=8, ngrid=900, umu=None):
    """Solve the atmosphere for one structure. kind 'ff' (monochromatic free-free) or 'grey' (Kramers at every frequency)."""
    k = grid(st, ngrid)
    m, rho, T = st["m"][k], st["rho"][k], st["T"][k]
    if nu is None:
        nu, wts = frequency_grid(st["Teff"])
    else:
        nu = np.atleast_1d(nu)
        wts = np.ones_like(nu)
    B = planck_nu(nu[:, None], T[None, :])
    ka = kappa_ff(nu[:, None], rho[None, :], T[None, :]) if kind == "ff" else np.broadcast_to(kramers(rho, T), B.shape).copy()
    sol = solve(m, ka, B, nmu=nmu)
    sol.update(nu=nu, wts=wts, rho=rho, T=T, kap_a=ka, Fstruct=st["F0"], Teff=st["Teff"], m0=st["m0"], mu_col=st["mu"][k])
    if umu is not None:
        sol["I"] = formal(sol, umu)
        sol["umu"] = np.asarray(umu)
    return sol


def grey_bolometric(st, nmu=8, ngrid=900):
    """Grey (Kramers at every frequency) bolometric problem: the transfer is linear in B with a frequency-independent eps, so the frequency
    integral commutes: solve once with B = sigma T^4 / pi."""
    k = grid(st, ngrid)
    m, rho, T = st["m"][k], st["rho"][k], st["T"][k]
    B = (SB * T ** 4 / math.pi)[None, :]
    sol = solve(m, kramers(rho, T)[None, :], B, nmu=nmu)
    I = formal(sol, sol["mu"])
    Fbol = 2 * math.pi * (I[0] * sol["mu"] * sol["w"]).sum()
    return Fbol / st["F0"], sol, I


def flux_550(st, kind, nmu=8, ngrid=900, lam_nm=550.0):
    nu = C_L / (lam_nm * 1e-9)
    sol = run(st, kind=kind, nu=np.array([nu]), nmu=nmu, ngrid=ngrid)
    I = formal(sol, sol["mu"])
    F = 2 * math.pi * (I[0] * sol["mu"] * sol["w"]).sum()
    return F / (math.pi * float(planck_nu(nu, st["Teff"]))), sol, I
