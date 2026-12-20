"""SCIENCE-01/11: the extra vertical force that the old extended atmospheres would need, and forward grey hydrostatic solutions with a
prescribed additional force fraction.

Variables and inputs are those of SCIENCE-01/10 (tools/science10_vertical.py): scenario B, the one-sided column m0, the flux F0 per face,
Newtonian Q, heating F/F0 = 1 - mu, the grey temperature, mu = m/m0 measured down from the top, x = zeta = z/H, Gamma = kappa F0/(c Q H),
eps = k_B T/(mu_mol m_p Q H^2), p_g = P_g/(m0 Q H) = eps * (rho H/m0).

Inversion (section 1). For a prescribed profile (the /06-/09 Gaussian with RMS H, and the /08 p = 1.5 and 3 shapes with the same column and
RMS height) the extra acceleration needed for exact balance, in Q H units, per unit column:
    a_req(mu) = x - Gamma (1 - mu) - dp_g/dmu,     dp_g/dmu = eps p x^(p-1)/aH^p + k deps/dmu   (k = rho H/m0 of the profile)
    p_x(mu)   = int_0^mu a_req dmu'                (the extra pressure, relative to the top, that would exert it)
For the Gaussian (p = 2, aH = sqrt 2): k = h = sqrt(2/pi) exp(-x^2/2), mu = erfc(x/sqrt 2), dp_g/dmu = x eps + h deps/dmu.
deps/dmu = eps tau0 (1 - mu) / (4 (tau0 (mu - mu^2/2) + 2/3)) from sigma T^4 = (3/4) F0 (tau0 phi + 2/3). At the midplane p_x(1) is the
/10 support deficit times the weight (p_x(1)/u for the Gaussian). This is the force a prescribed profile needs under one closure, not a
measured magnetic force.

Forward model (section 2). An added vertical acceleration a_extra = f(mu) Q z with 0 <= f < 1 (radiation still counted once):
    dp_g/dmu = [1 - f(mu)] x - Gamma (1 - mu),     dx/dmu = -eps/p_g
with x(1) = 0 (midplane symmetry), p_g > 0 and the same flux, m0 and closure. Above the top column mu_t the layer is the isothermal
hydrostatic tail for constant f_t = f(mu_t): a Gaussian in x centred on Gamma (1 - mu_t)/(1 - f_t) with variance eps_t/(1 - f_t). For
constant f the vertical equations equal the /10 equations with Q replaced by (1 - f) Q (Gamma and eps scale by 1/(1 - f); p_g by 1 - f).
The extra pressure p_x = int f x dmu is integrated independently and the total balance d(p_g + p_x)/dmu = x - Gamma (1 - mu) checked.
Support laws: f(mu) = w(r) [f_body + (f_skin - f_body)/(1 + (mu/mu_t)^q)], mu_t = tau_t/tau0, with a radial weight w(r) for selective
support (smootherstep transitions); or a tabulated f(ln mu) (the manufactured check).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science10_vertical as V  # noqa: E402

U = V.U


def subset(a, idx):
    idx = np.atleast_1d(np.asarray(idx))
    return {k: (v[idx] if isinstance(v, np.ndarray) else v) for k, v in a.items()}


# ---------------------------------------------------------------- inversion of prescribed profiles
def profile_shape(p):
    s = 1 / p
    aH = math.sqrt(math.gamma(s) / math.gamma(3 * s))
    return s, aH


def profile_at(p, x):
    """Column above x (mu) and density k = rho H/m0 for the p-profile with unit RMS height."""
    s, aH = profile_shape(p)
    x = np.asarray(x, float)
    k = p / (aH * math.gamma(s)) * np.exp(-(x / aH) ** p)
    if p == 2:
        mu = np.array([math.erfc(v / math.sqrt(2)) for v in np.atleast_1d(x)])
    else:
        mu = np.array([V.gammaQ(s, (v / aH) ** p) for v in np.atleast_1d(x)])
    return mu.reshape(x.shape), k


def x_of_mu(p, mu):
    """Height of column mu (bisection)."""
    s, aH = profile_shape(p)
    out = []
    for m in np.atleast_1d(mu):
        lo, hi = 0.0, 40.0
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            q = math.erfc(mid / math.sqrt(2)) if p == 2 else V.gammaQ(s, (mid / aH) ** p)
            lo, hi = (mid, hi) if q > m else (lo, mid)
        out.append(0.5 * (lo + hi))
    return np.array(out)


def deps_dmu(eps, tau0, mu):
    return eps * tau0 * (1 - mu) / (4 * (tau0 * (mu - mu * mu / 2) + 2 / 3))


def required(a1, p, x):
    """a_req, its parts and dp_g/dmu at heights x for annulus a1 (scalar dict) under the baseline closure (analytic)."""
    s, aH = profile_shape(p)
    mu, k = profile_at(p, x)
    eps = V.eps_of(a1, mu)
    gam = float(V.gamma_of(a1))
    dpg = eps * p * np.asarray(x) ** (p - 1) / aH ** p + k * deps_dmu(eps, a1["tau0"], mu)
    areq = np.asarray(x) - gam * (1 - mu) - dpg
    return dict(x=np.asarray(x), mu=mu, k=k, eps=eps, p_g=k * eps, dpg_dmu=dpg, a_req=areq, gamma=gam)


def inversion(a1, p, n=400001, taus=(10.0, 1.0, 0.1, 0.01)):
    """Required extra acceleration and pressure for profile p at annulus a1: analytic a_req, a numerical check by differencing p_g, the
    integrated extra pressure p_x(mu), and values at the given depths and at the midplane."""
    tau0 = float(a1["tau0"])
    s, aH = profile_shape(p)
    xmax = float(x_of_mu(p, [1e-14 / max(tau0, 1)])[0])
    x = np.linspace(0, xmax, n)
    R = required(a1, p, x)
    mu = R["mu"]
    order = np.argsort(mu)
    mu_s, a_s, pg_s, x_s = mu[order], R["a_req"][order], R["p_g"][order], x[order]
    # numerical: a_req from differencing p_g against mu (independent of the analytic derivative)
    dpg_num = np.gradient(pg_s, mu_s)
    a_num = x_s - R["gamma"] * (1 - mu_s) - dpg_num
    px = np.concatenate([[0.0], np.cumsum(0.5 * (a_s[1:] + a_s[:-1]) * np.diff(mu_s))])
    weight = np.concatenate([[0.0], np.cumsum(0.5 * (x_s[1:] + x_s[:-1]) * np.diff(mu_s))])          # int_0^mu x dmu
    rows = {}
    for t in taus:
        m = t / tau0
        xt = float(x_of_mu(p, [m])[0])
        r1 = required(a1, p, np.array([xt]))
        j = int(np.searchsorted(mu_s, m))
        j = min(max(j, 2), len(mu_s) - 3)
        an = float(np.interp(m, mu_s[j - 2:j + 3], a_num[j - 2:j + 3]))
        pxt = float(np.interp(m, mu_s, px))
        rows[f"{t:g}"] = {"x": xt, "a_req": float(r1["a_req"][0]), "a_req_over_x": float(r1["a_req"][0] / xt), "a_req_numerical": an,
                          "f_equivalent": float(r1["a_req"][0] / xt), "p_x": pxt, "p_g": float(r1["p_g"][0]),
                          "p_x_over_p_g": pxt / float(r1["p_g"][0]), "p_x_over_weight_above": pxt / float(np.interp(m, mu_s, weight))}
    # midplane: absolute acceleration and the limit of a_req/x where finite
    xs = np.array([1e-4, 1e-3, 1e-2])
    rm = required(a1, p, xs)
    mid = {"a_req_at_x": dict(zip(["1e-4", "1e-3", "1e-2"], rm["a_req"].tolist())), "a_req_over_x_at_x": dict(zip(["1e-4", "1e-3", "1e-2"], (rm["a_req"] / xs).tolist())),
           "p_x_total": float(px[-1]), "weight_total": float(weight[-1]), "p_x_total_over_weight": float(px[-1] / weight[-1]),
           "p_g_mid": float(pg_s[-1])}
    if p == 2:
        e0 = float(V.eps_of(a1, 1.0))
        k0 = math.sqrt(2 / math.pi)
        mid["a_req_over_x_limit"] = 1 - e0 - R["gamma"] * k0 - k0 * k0 * e0 * tau0 / (4 * (tau0 / 2 + 2 / 3))
    sel = (mu_s > 1e-8) & (mu_s < 1 - 1e-6)
    rel = np.abs(a_num[sel] - a_s[sel]) / np.maximum(np.abs(a_s[sel]), 1e-3)
    # the column that carries the extra force: where p_x reaches half and 90% of its midplane value (positive totals)
    share = {}
    if px[-1] > 0:
        for frac in (0.1, 0.5, 0.9):
            j = int(np.searchsorted(px, frac * px[-1]))
            j = min(j, len(mu_s) - 1)
            share[f"{frac:g}"] = {"mu": float(mu_s[j]), "tau": float(mu_s[j] * tau0), "x": float(x_s[j])}
    neg = float(np.diff(mu_s)[(a_s[1:] + a_s[:-1]) < 0].sum())
    f_eq = np.where(x_s > 1e-6, a_s / np.maximum(x_s, 1e-300), np.nan)
    return dict(p=p, tau0=tau0, gamma=R["gamma"], depths=rows, midplane=mid, force_share_columns=share, negative_force_column=neg,
                max_rel_analytic_vs_numerical=float(np.nanmax(rel)), f_equivalent_max=float(np.nanmax(f_eq)),
                f_equivalent_min=float(np.nanmin(f_eq)),
                arrays=dict(mu=mu_s, x=x_s, a_req=a_s, p_x=px, p_g=pg_s, weight=weight))


# ---------------------------------------------------------------- support laws
def smoother(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def radial_weight(r, inner=None, outer=None):
    """1 by default; inner=(R1, W): support only inside R1, falling to 0 over W r_g; outer=(R1, W): support only outside R1, rising over W."""
    r = np.asarray(r, float)
    w = np.ones_like(r)
    if inner:
        w = w * (1 - smoother((r - inner[0]) / inner[1]))
    if outer:
        w = w * smoother((r - outer[0]) / outer[1])
    return w


class Support:
    """f(mu) per annulus (arrays over annuli): w (f_body + (f_skin - f_body)/(1 + (mu/mu_t)^q)) or a tabulated single-annulus f(ln mu)."""

    def __init__(self, nann, f_body=0.0, f_skin=None, tau_t=None, tau0=None, q=2.0, w=None, table=None):
        b = np.broadcast_to(np.asarray(f_body, float), (nann,)).copy()
        s = b.copy() if f_skin is None else np.broadcast_to(np.asarray(f_skin, float), (nann,)).copy()
        self.w = np.ones(nann) if w is None else np.broadcast_to(np.asarray(w, float), (nann,)).copy()
        self.b, self.s, self.q = b, s, float(q)
        self.mut = np.ones(nann) if tau_t is None else np.asarray(tau_t, float) / np.asarray(tau0, float)
        self.table = table
        if table is None and (np.any(self.w * np.maximum(b, s) >= 1) or np.any(b < 0) or np.any(s < 0)):
            raise ValueError("support fraction must lie in [0, 1)")

    def __call__(self, mu):
        mu = np.asarray(mu, float)
        if self.table is not None:
            lm, fv = self.table
            return np.interp(np.log(np.maximum(mu, 1e-300)), lm, fv)
        return self.w * (self.b + (self.s - self.b) / (1 + (mu / self.mut) ** self.q))

    def fmax(self):
        if self.table is not None:
            return np.full(len(self.w), float(np.max(self.table[1])))
        return self.w * np.maximum(self.b, self.s)

    def describe(self):
        return {"f_body": self.b.tolist(), "f_skin": self.s.tolist(), "mu_t": self.mut.tolist(), "q": self.q, "w": self.w.tolist(),
                "tabulated": self.table is not None}


def tail_pressure_f(mu_t, zt, gam_f, eps_t, ft):
    """Pressure at mu_t of the isothermal tail with the extra force f_t: centre gam_f/(1 - f_t), variance eps_t/(1 - f_t)."""
    e2 = eps_t / (1 - ft)
    y = (zt - gam_f / (1 - ft)) / np.sqrt(2 * e2)
    return mu_t * np.sqrt(2 * eps_t * (1 - ft)) / (math.sqrt(math.pi) * V.erfcx(y))


# ---------------------------------------------------------------- the forward solver
def solve_f(a, sup, kind="linear", gravity="newton", tau_top=1e-10, n=6000, iters=70):
    """Vertical structure with the added force fraction sup(mu) for every annulus in a. Same method as V.solve (RK4 in ln mu from the top,
    bisection on the top height for x(1) = 0)."""
    nann = len(a["r"])
    f, _ = V.heating(kind)
    gam = V.gamma_of(a, gravity)

    def epsf(mu):
        return V.eps_of(a, np.asarray(mu, float), kind, gravity)
    mu_t = np.minimum(tau_top / a["tau0"], 1e-6)
    s = np.linspace(0.0, 1.0, n + 1)
    L = -np.log(mu_t)
    ft = sup(mu_t)

    def shoot(zt, keep=False):
        z = zt.copy()
        P = tail_pressure_f(mu_t, z, gam * f(mu_t), epsf(mu_t), ft)
        bad = np.zeros(nann, bool)
        Z, PP = ([z.copy()], [P.copy()]) if keep else (None, None)

        def rhs(t, zv, Pv):
            muv = np.exp(-L * (1 - t))
            Ps = np.where(Pv > 0, Pv, np.nan)
            return L * (-muv * epsf(muv) / Ps), L * (muv * ((1 - sup(muv)) * zv - gam * f(muv)))
        for k in range(n):
            t0, h = s[k], s[k + 1] - s[k]
            a1, b1 = rhs(t0, z, P)
            a2, b2 = rhs(t0 + h / 2, z + h / 2 * a1, P + h / 2 * b1)
            a3, b3 = rhs(t0 + h / 2, z + h / 2 * a2, P + h / 2 * b2)
            a4, b4 = rhs(t0 + h, z + h * a3, P + h * b3)
            z = z + h / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
            P = P + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
            nanv = ~np.isfinite(z) | ~np.isfinite(P) | (P <= 0)
            bad |= nanv | (z < -1e-12)
            z = np.where(nanv, -1.0, z)
            P = np.where(nanv, 1e-300, P)
            if keep:
                Z.append(z.copy()), PP.append(P.copy())
        return (z, bad, np.array(Z), np.array(PP)) if keep else (z, bad)
    e_s = epsf(mu_t)
    fm = sup.fmax()
    lo = np.zeros(nann)
    hi = np.maximum(gam, 0) / (1 - fm) + 40 * np.sqrt(e_s / (1 - fm)) + 2.0
    zh, bh = shoot(hi)
    unsupported = bh | (zh < 0)
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        zm, bm = shoot(mid)
        high = (~bm) & (zm > 0)
        lo = np.where(high, lo, mid)
        hi = np.where(high, mid, hi)
    zt = 0.5 * (lo + hi)
    z1, b1, Z, PP = shoot(hi, keep=True)
    mu = np.exp(-L[None, :] * (1 - s[:, None]))
    eps = epsf(mu)
    rho = PP / eps
    T = V.temperature(a, mu, kind)
    F = sup(mu)
    # the extra pressure, integrated independently (trapezoid in mu, plus the tail above mu_t at constant f_t)
    tail_x = ft * mu_t * Z[0]
    px = tail_x[None, :] + np.concatenate([np.zeros((1, nann)), np.cumsum(0.5 * (F[1:] * Z[1:] + F[:-1] * Z[:-1]) * np.diff(mu, axis=0), axis=0)])
    return dict(rows=np.arange(nann), mu=mu, zeta=Z, P=PP, rho=rho, eps=eps, T=T, F=F, p_x=px, zeta_top=zt, zeta_mid=z1, bracket=hi - lo,
                failed=b1, unsupported=unsupported, gamma=gam, mu_top=mu_t, f_top=ft, kind=kind, gravity=gravity, radiation=True)


def balance(sol, j):
    """Residuals of the returned arrays at annulus j: the gas equation, the height equation and the total balance with the extra
    pressure, plus the exact integral identity over [mu_t, 1]."""
    mu, z, P, F, px = sol["mu"][:, j], sol["zeta"][:, j], sol["P"][:, j], sol["F"][:, j], sol["p_x"][:, j]
    gam = sol["gamma"][j]
    f, _ = V.heating(sol["kind"])
    dP = np.gradient(P, mu)
    dpx = np.gradient(px, mu)
    dz = np.gradient(z, mu)
    sel = (mu > 1e-6) & (mu < 1 - 1e-6)
    gas = dP - ((1 - F) * z - gam * f(mu))
    tot = dP + dpx - (z - gam * f(mu))
    hgt = dz + sol["eps"][:, j] / P
    wt = np.trapezoid(z, mu)
    rad = gam * np.trapezoid(f(mu), mu)
    ident = (P[-1] - P[0]) + (px[-1] - px[0]) - (wt - rad)
    return {"max_gas_residual": float(np.max(np.abs(gas[sel]))), "max_total_residual": float(np.max(np.abs(tot[sel]))),
            "max_height_rel": float(np.max(np.abs(hgt[sel] / dz[sel]))), "identity_residual": float(ident),
            "identity_rel": float(ident / wt), "P_mid": float(P[-1]), "p_x_mid": float(px[-1]), "weight": float(wt),
            "extra_share_of_weight": float(px[-1] / wt), "radiation_share": float(rad / wt), "gas_share": float((P[-1] - P[0]) / wt)}


def derived_f(sol, a, rg_per_H=None):
    """V.derived plus the support quantities: f at tau = 1, the extra pressure at tau = 1 and the midplane, the columns that carry
    10/50/90% of the extra pressure, the aspect ratios, the conditioning and validity flags."""
    D = V.derived(sol, a)
    for j, d in enumerate(D):
        mu, z, F, px, P = sol["mu"][:, j], sol["zeta"][:, j], sol["F"][:, j], sol["p_x"][:, j], sol["P"][:, j]
        tau0 = a["tau0"][j]
        m1 = 1 / tau0
        d["f_at_tau1"] = float(np.interp(math.log(m1), np.log(mu), F)) if m1 < 1 else None
        d["p_x_at_tau1"] = float(np.interp(math.log(m1), np.log(mu), px)) if m1 < 1 else None
        d["p_g_at_tau1"] = float(np.interp(math.log(m1), np.log(mu), P)) if m1 < 1 else None
        d["p_x_mid"] = float(px[-1])
        d["P_mid"] = float(P[-1])
        sh = {}
        if px[-1] > 0:
            for frac in (0.1, 0.5, 0.9):
                k = int(np.searchsorted(px, frac * px[-1]))
                k = min(k, len(mu) - 1)
                sh[f"{frac:g}"] = {"mu": float(mu[k]), "tau": float(mu[k] * tau0), "zeta": float(z[k])}
        d["extra_force_columns"] = sh
        B = balance(sol, j)
        d["balance"] = B
        h1 = d["heights_over_H"]["1"]
        d["aspect_tau1"] = (h1 * a["H_rg"][j] / a["r"][j]) if h1 is not None else None
        d["aspect_top"] = float(sol["zeta_top"][j] * a["H_rg"][j] / a["r"][j])
        d["bracket"] = float(sol["bracket"][j])
        d["f_top"] = float(sol["f_top"][j])
        d["one_minus_f_min"] = float(1 - np.max(F))
        geo = d["aspect_tau1"] is not None and d["aspect_tau1"] > 0.1
        miss = abs(d["zeta_mid_residual"]) > 1e-3                      # the shot did not reach the midplane: no root, only a discontinuity
        d["valid"] = bool(not d["failed"] and not d["unsupported"] and not geo and not miss and np.all(P > 0))
        d["flags"] = [k for k, v in (("failed", d["failed"]), ("unsupported", d["unsupported"]), ("aspect_tau1>0.1", geo),
                                     ("midplane_residual>1e-3", miss)) if v]
    return D


def emission_weights(a):
    """Thin-disk luminosity weight of each row (F0 r dr, trapezoid in r over the rows), normalised."""
    r = np.asarray(a["r"])
    dr = np.gradient(r)
    w = a["F0"] * r * dr
    return w / w.sum()


# ---------------------------------------------------------------- relaxation (the decisive solver)
def _rhs_bvp(mu, x, q, epsv, Fv, gam, fh):
    """Right-hand sides in s = ln mu for x and q = ln p_g, and the partial derivatives needed by Newton."""
    e = np.exp(-q)
    Fx = -mu * epsv * e
    G = mu * (1 - Fv) * e
    Fq = (mu * ((1 - Fv) * x - gam * fh)) * e
    return Fx, Fq, G


def solve_bvp(a, sup, kind="linear", gravity="newton", tau_top=1e-10, n=6000, guess=None, lam_steps=None, tol=1e-11, maxit=60, verbose=False,
              sup0=None):
    """The vertical two-point problem by relaxation: trapezoid discretisation in s = ln mu (uniform from ln mu_t to 0, n intervals) of
    dx/ds = -mu eps/p_g and d ln p_g/ds = mu [(1 - f) x - Gamma (1 - mu)]/p_g, the top condition p_g(mu_t) = the isothermal tail pressure with
    the extra force (tail_pressure_f) and x(1) = 0; Newton with a Henyey elimination sweep (delta q_i = A_i delta x_i + B_i from the top),
    damped by halving on the residual norm. Shooting (solve_f) amplifies the growing mode of the slab by about exp(Gamma/sqrt((1 - f) eps));
    relaxation imposes both boundary conditions and does not. Continuation from the guess (default: the f = 0 shooting solution) in the
    support amplitude lam f(mu), lam over lam_steps; with sup0 (the support of the guess) the homotopy is f0 + lam (f - f0)."""
    nann = len(a["r"])
    fheat, _ = V.heating(kind)
    gam = V.gamma_of(a, gravity)
    mu_t = np.minimum(tau_top / a["tau0"], 1e-6)
    t = np.linspace(0.0, 1.0, n + 1)
    s = np.log(mu_t)[None, :] * (1 - t[:, None])
    mu = np.exp(s)
    h = (-np.log(mu_t))[None, :] / n * np.ones((n, 1))
    epsv = V.eps_of(a, mu, kind, gravity)
    fh = fheat(mu)
    Ffull = sup(mu)
    F0 = sup0(mu) if sup0 is not None else np.zeros_like(Ffull)
    if guess is None:
        g0 = V.solve(a, kind=kind, gravity=gravity, n=n, iters=70, tau_top=tau_top)
        x, q = g0["zeta"].copy(), np.log(g0["P"])
    else:
        x, q = guess[0].copy(), guess[1].copy()
    eps_t = epsv[0]
    lam_list = lam_steps if lam_steps is not None else [1.0]
    hist = []

    def residual(x, q, Fv):
        Fx, Fq, G = _rhs_bvp(mu, x, q, epsv, Fv, gam, fh)
        Rx = x[1:] - x[:-1] - 0.5 * h * (Fx[1:] + Fx[:-1])
        Rq = q[1:] - q[:-1] - 0.5 * h * (Fq[1:] + Fq[:-1])
        ft = Fv[0]
        R0 = q[0] - np.log(tail_pressure_f(mu_t, x[0], gam * fh[0], eps_t, ft))
        RN = x[-1]
        return Rx, Rq, R0, RN, (Fx, Fq, G)

    def norm(Rx, Rq, R0, RN):
        return np.maximum(np.maximum(np.max(np.abs(Rx), axis=0), np.max(np.abs(Rq), axis=0)), np.maximum(np.abs(R0), np.abs(RN)))
    ok = np.zeros(nann, bool)
    for lam in lam_list:
        Fv = F0 + lam * (Ffull - F0)
        for it in range(maxit):
            Rx, Rq, R0, RN, (Fx, Fq, G) = residual(x, q, Fv)
            r_now = norm(Rx, Rq, R0, RN)
            # top condition derivative d ln P_tail/dx0 by a central difference
            d = 1e-6
            ft = Fv[0]
            gp = (np.log(tail_pressure_f(mu_t, x[0] + d, gam * fh[0], eps_t, ft)) - np.log(tail_pressure_f(mu_t, x[0] - d, gam * fh[0], eps_t, ft))) / (2 * d)
            A = np.empty((n + 1, nann))
            B = np.empty((n + 1, nann))
            A[0], B[0] = gp, -R0
            Cx = np.empty((n, nann)); Cb = np.empty((n, nann)); Cq = np.empty((n, nann)); Cr = np.empty((n, nann))
            hh = 0.5 * h
            a11 = -1.0                                         # interval Jacobian: d/dx_i, d/dq_i (a), d/dx_i+1, d/dq_i+1 (b)
            a12 = hh * Fx[:-1]
            b11 = 1.0
            b12 = hh * Fx[1:]
            a21 = -hh * G[:-1]
            a22 = -1.0 + hh * Fq[:-1]
            b21 = -hh * G[1:]
            b22 = 1.0 + hh * Fq[1:]
            for i in range(n):
                c1 = a11 + a12[i] * A[i]
                c2 = a21[i] + a22[i] * A[i]
                r1 = -Rx[i] - a12[i] * B[i]
                r2 = -Rq[i] - a22[i] * B[i]
                den = c2 * b12[i] - c1 * b22[i]
                A[i + 1] = -(c2 * b11 - c1 * b21[i]) / den
                B[i + 1] = (c2 * r1 - c1 * r2) / den
                use1 = np.abs(c1) >= np.abs(c2)
                cc = np.where(use1, c1, c2)
                Cx[i] = np.where(use1, b11, b21[i]) / cc
                Cq[i] = np.where(use1, b12[i], b22[i]) / cc
                Cr[i] = np.where(use1, r1, r2) / cc
            dx = np.empty((n + 1, nann))
            dq = np.empty((n + 1, nann))
            dx[n] = -x[-1]
            dq[n] = A[n] * dx[n] + B[n]
            for i in range(n - 1, -1, -1):
                dx[i] = Cr[i] - Cx[i] * dx[i + 1] - Cq[i] * dq[i + 1]
                dq[i] = A[i] * dx[i] + B[i]
            step = np.ones(nann)
            for _ in range(30):
                xn = x + step * dx
                qn = q + step * dq
                Rn = residual(xn, qn, Fv)
                rn = norm(*Rn[:4])
                good = np.isfinite(rn) & ((rn < r_now) | (r_now < tol))
                if good.all():
                    break
                step = np.where(good, step, step / 2)
            x = np.where(np.isfinite(xn), xn, x)
            q = np.where(np.isfinite(qn), qn, q)
            dmax = np.max(np.abs(step * dx), axis=0)
            hist.append((lam, it, float(np.max(rn)), float(np.max(dmax))))
            if verbose:
                print("bvp lam %.3f it %d res %.2e dmax %.2e" % hist[-1], flush=True)
            ok = (rn < tol) | ((dmax < 1e-12) & (rn < 1e-8))
            if ok.all():
                break
    P = np.exp(q)
    rho = P / epsv
    T = V.temperature(a, mu, kind)
    F = Ffull
    ft = F[0]
    tail_x = ft * mu_t * x[0]
    px = tail_x[None, :] + np.concatenate([np.zeros((1, nann)), np.cumsum(0.5 * (F[1:] * x[1:] + F[:-1] * x[:-1]) * np.diff(mu, axis=0), axis=0)])
    Rx, Rq, R0, RN, _ = residual(x, q, F)
    return dict(rows=np.arange(nann), mu=mu, zeta=x, P=P, rho=rho, eps=epsv, T=T, F=F, p_x=px, zeta_top=x[0], zeta_mid=x[-1],
                bracket=np.zeros(nann), failed=~ok, unsupported=np.zeros(nann, bool), gamma=gam, mu_top=mu_t, f_top=ft, kind=kind,
                gravity=gravity, radiation=True, residual=norm(Rx, Rq, R0, RN), newton=hist, method="relaxation")
