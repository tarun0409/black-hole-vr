"""SCIENCE-01/10: the force check and a minimal grey hydrostatic vertical structure for the scenario-B disk.

Inputs
  scenario B (tools/journey01_disk.py): M = 1e9 Msun, L = 0.03 L_Edd, Schwarzschild, zero torque at 6 r_g; the Page-Thorne flux per face F0
  (tools/light02_scenario.pt_closed) in the orbiting gas's frame; constants, kappa_es = 0.034 m^2/kg and mu = 0.62 from light02_scenario.
  The /09 baseline model table (tools/data/science06/model.dat): per row the cylindrical radius r (r_g), the one-zone H (r_g) and the one-sided
  electron-scattering depth tau0 = kappa_es Sigma/2. Sigma is the two-sided surface density; m0 = Sigma/2 = tau0/kappa_es.

Meaning of H. In the one-zone code (light02_scenario.vertical) H is defined by (1/2) Sigma Omega^2 H = P_gas + P_rad at the midplane, i.e. the
weight of a half column whose mean height is H. The /06-/09 transfer reused it as the RMS height of a Gaussian, whose mean |z| is u H
(u = sqrt(2/pi)). Here H is kept only as a comparison scale: x = z/H.

Force check (section 1 of the brief), per annulus, SI, vertical acceleration Q z with Q = GM/r^3, column m measured down from the surface:
  W       = u m0 Q H                      weight of the Gaussian half column
  dP_rad  = kappa F0 m0/(2 c)              integrated radiation force for F(m) = F0 (1 - m/m0) (constant heating per mass)
  P_g0    = u m0 k_B T0/(H mu m_p)         midplane gas pressure of the Gaussian, T0^4 = 3 F0 (tau0/2 + 2/3)/(4 sigma)
  deficit = 1 - (P_g0 + dP_rad)/W
The grey Eddington closure identifies gas and radiation temperatures: sigma T(m)^4 = (3/4) F0 (kappa int_0^m F/F0 dm' + 2/3).

Vertical model (section 2). Dimensionless zeta = z/H, mu = m/m0 (mu = 0 at the top, 1 at the midplane), P = P_gas/(m0 Q H):
  dP/dmu    = zeta - Gamma f(mu)            gravity minus radiation force; Gamma = kappa F0/(c Q H), f = F/F0
  dzeta/dmu = -eps(mu)/P                    eps = k_B T(mu)/(mu_mol m_p Q H^2): ideal gas, rho = P_gas mu_mol m_p/(k_B T)
with zeta(1) = 0 (reflection symmetry; f(1) = 0 makes dP/dmu = 0 there) and P -> 0 at the top. Solved in s = ln mu by RK4 from a top column
mu_t = tau_top/tau0, where the layer above is the exact isothermal hydrostatic tail for constant f (a Gaussian in zeta - Gamma f(mu_t) of
variance eps_t); the top height zeta_t is found by bisection on zeta(1) = 0. Radiation pressure enters once, through the force term; the
total-pressure form d(P_gas + P_rad)/dm = Q z is the same equation. No height is prescribed and negative pressure is never clipped: a shot
whose pressure reaches zero before the midplane counts as too low, and a row with no bracketing shot is reported unsupported.
Second method: shooting from the midplane in zeta on the central pressure (solve_z). Heating laws: f = 1 - mu (baseline), 1 - mu^2.
Gravity: Newtonian Q, or the vertical tidal acceleration of a circular geodesic in Schwarzschild in the comoving frame,
Q_rel = Q r/(r - 3) (r in r_g; the boosted electric part of the Riemann tensor, gamma^2 (1 + 2 v^2) M/r^3 with v^2 = 1/(r - 2)).
Run: python tools/science10_vertical.py OUT_DIR   (force check, solutions at the seven radii, all rows, the profile table)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import light02_scenario as LS  # noqa: E402

MODEL = ROOT / "tools" / "data" / "science06" / "model.dat"
M_SUN, LAMBDA = 1e9, 0.03
KAPPA, MU_MOL = LS.KAPPA_ES, LS.MU
U = math.sqrt(2 / math.pi)
RADII = (8.0, 10.0, 14.0, 16.0, 20.0, 30.0, 40.0)


# ---------------------------------------------------------------- inputs
def scenario():
    m = M_SUN * LS.MSUN
    rg = LS.G * m / LS.C ** 2
    l_edd = 4 * math.pi * LS.G * m * LS.MP * LS.C / LS.SIGMA_T
    eta = 1 - LS.energy(6.0)
    mdot = LAMBDA * l_edd / (eta * LS.C ** 2)
    return dict(M_kg=m, rg_m=rg, L_edd_W=l_edd, L_W=LAMBDA * l_edd, eta=float(eta), Mdot_kg_s=mdot)


def model_rows(path=MODEL):
    """The model table's rows: r (r_g), H (r_g), tau0, Gaussian face (r_g), tau_ff0."""
    with open(path) as f:
        n = int(f.readline().split()[0])
        a = np.array([[float(x) for x in f.readline().split()] for _ in range(n)])
    return a


def annuli(r, H_rg, tau0, sc=None):
    """SI quantities per annulus (arrays)."""
    sc = sc or scenario()
    r, H_rg, tau0 = map(np.asarray, (r, H_rg, tau0))
    rg = sc["rg_m"]
    F0 = LS.pt_closed(r) * sc["Mdot_kg_s"] * LS.C ** 2 / rg ** 2
    Q = LS.G * sc["M_kg"] / (r * rg) ** 3
    H = H_rg * rg
    m0 = tau0 / KAPPA
    return dict(r=r, H_rg=H_rg, tau0=tau0, F0=F0, Q=Q, Q_rel=Q * r / (r - 3), H=H, m0=m0, Sigma=2 * m0, T_eff=(F0 / LS.SB) ** 0.25)


def nearest_rows(rows, targets=RADII):
    return [int(np.argmin(np.abs(rows[:, 0] - t))) for t in targets]


# ---------------------------------------------------------------- closure
def heating(kind):
    if kind == "linear":
        return (lambda x: 1 - x), (lambda x: x - x * x / 2)
    if kind == "quadratic":
        return (lambda x: 1 - x * x), (lambda x: x - x ** 3 / 3)
    raise ValueError(kind)


def temperature(a, mu, kind="linear"):
    """Grey Eddington closure: sigma T^4 = (3/4) F0 (tau0 phi(mu) + 2/3), phi = int_0^mu f."""
    _, phi = heating(kind)
    return (0.75 * a["F0"] / LS.SB * (a["tau0"] * phi(mu) + 2 / 3)) ** 0.25


def eps_of(a, mu, kind="linear", gravity="newton", isothermal=None):
    q = a["Q_rel"] if gravity == "rel" else a["Q"]
    t = isothermal if isothermal is not None else temperature(a, mu, kind)
    return LS.KB * t / (MU_MOL * LS.MP * q * a["H"] ** 2)


def gamma_of(a, gravity="newton"):
    q = a["Q_rel"] if gravity == "rel" else a["Q"]
    return KAPPA * a["F0"] / (LS.C * q * a["H"])


# ---------------------------------------------------------------- force check
def force_check(a, n=200001):
    """Analytic and numerical support deficit of the Gaussian (RMS H, column m0) under the closure (arrays over annuli)."""
    T0 = (3 * a["F0"] * (a["tau0"] / 2 + 2 / 3) / (4 * LS.SB)) ** 0.25
    W = U * a["m0"] * a["Q"] * a["H"]
    dPrad = KAPPA * a["F0"] * a["m0"] / (2 * LS.C)
    Pg0 = U * a["m0"] * LS.KB * T0 / (a["H"] * MU_MOL * LS.MP)
    out = dict(T0=T0, W=W, dP_rad=dPrad, P_g0=Pg0, deficit=1 - (Pg0 + dPrad) / W, Pg0_over_W=Pg0 / W, dPrad_over_W=dPrad / W)
    # independent numerics: quadrature in height for the weight, in column for the radiation force, the closure integral for T0
    x = np.linspace(0, 12, n)                                        # z/H
    dens = U * np.exp(-0.5 * x * x)                                  # rho H/m0
    Wn, Rn, Tn = [], [], []
    for i in range(len(a["r"])):
        W_i = np.trapezoid(a["Q"][i] * x * a["H"][i] * dens * a["m0"][i], x)
        mu = np.linspace(0, 1, n)
        R_i = np.trapezoid(KAPPA * a["F0"][i] * (1 - mu) / LS.C * a["m0"][i], mu)
        phi1 = np.trapezoid(1 - mu, mu)
        T_i = (0.75 * a["F0"][i] / LS.SB * (a["tau0"][i] * phi1 + 2 / 3)) ** 0.25
        Wn.append(W_i), Rn.append(R_i), Tn.append(T_i)
    Wn, Rn, Tn = map(np.array, (Wn, Rn, Tn))
    Pgn = U * a["m0"] * LS.KB * Tn / (a["H"] * MU_MOL * LS.MP)
    out.update(W_num=Wn, dP_rad_num=Rn, P_g0_num=Pgn, deficit_num=1 - (Pgn + Rn) / Wn)
    return out


def gammaQ(s, x):
    """Regularised upper incomplete gamma Q(s, x) (series / continued fraction), scalar."""
    if x <= 0:
        return 1.0
    gl = math.lgamma(s)
    if x < s + 1:
        ap, tot, d = s, 1 / s, 1 / s
        for _ in range(10000):
            ap += 1
            d *= x / ap
            tot += d
            if abs(d) < abs(tot) * 1e-16:
                break
        return 1 - tot * math.exp(-x + s * math.log(x) - gl)
    b, c, d = x + 1 - s, 1e300, 1 / (x + 1 - s)
    h = d
    for i in range(1, 10000):
        an = -i * (i - s)
        b += 2
        d = an * d + b
        d = d if abs(d) > 1e-300 else 1e-300
        c = b + an / c
        c = c if abs(c) > 1e-300 else 1e-300
        d = 1 / d
        h *= d * c
        if abs(d * c - 1) < 1e-16:
            break
    return math.exp(-x + s * math.log(x) - gl) * h


def residual_profile(a, i, p=2.0, n=4001, kind="linear"):
    """Force residuals of the analytic profile family (same column and RMS height H) at annulus i, against column and height.
    required(m)  = int_0^m (Q z - kappa F/c) dm'  gas pressure the force balance needs at column m (integrated)
    provided(m)  = rho(z(m)) k_B T(m)/(mu m_p)     gas pressure the profile has there under the closure
    integrated residual = (required - provided)/W; local residual = (Q z - kappa F/c - dP_g/dm)/(Q H) per unit mu.
    At the midplane the integrated residual is the support deficit."""
    s = 1 / p
    aH = math.sqrt(math.gamma(s) / math.gamma(3 * s))                   # a/H
    x = np.linspace(0, 12 / aH ** 0 * (1 if p >= 2 else 2.2), n)       # z/H, wide enough for the heavier tail
    mu = np.array([gammaQ(s, (xx / aH) ** p) for xx in x])              # column above z, in m0
    dens = p / (aH * math.gamma(s)) * np.exp(-(x / aH) ** p)           # rho H/m0
    Q, H, m0, F0 = a["Q"][i], a["H"][i], a["m0"][i], a["F0"][i]
    W = U * m0 * Q * H
    f, _ = heating(kind)
    xr, mr = x[::-1], mu[::-1]                                           # increasing mu
    integrand = Q * xr * H - KAPPA * F0 * f(mr) / LS.C
    req = np.concatenate([[0.0], np.cumsum(0.5 * (integrand[1:] + integrand[:-1]) * np.diff(mr))]) * m0
    T = temperature({k: (v[i] if isinstance(v, np.ndarray) else v) for k, v in a.items()}, mr, kind)
    prov = dens[::-1] * m0 / H * LS.KB * T / (MU_MOL * LS.MP)
    dpg = np.gradient(prov, mr * m0)
    loc = (integrand - dpg) / (Q * H)
    return dict(p=p, x=xr, mu=mr, integrated=(req - prov) / W, local=loc, required_over_W=req / W, provided_over_W=prov / W)


# ---------------------------------------------------------------- the solver
def erfcx(y):
    y = np.asarray(y, float)
    out = np.empty_like(y)
    big = y > 5
    small = ~big
    if small.any():
        out[small] = np.exp(y[small] ** 2) * np.array([math.erfc(v) for v in y[small]])
    yb = y[big]
    if big.any():
        out[big] = 1 / (yb * math.sqrt(math.pi)) * (1 - 0.5 / yb ** 2 + 0.75 / yb ** 4 - 1.875 / yb ** 6)
    return out


def tail_pressure(mu_t, zeta_t, gam_f, eps_t):
    """Pressure at the top column of the isothermal hydrostatic tail (constant force factor): P/mu = sqrt(2 eps)/(sqrt(pi) erfcx(y))."""
    y = (zeta_t - gam_f) / np.sqrt(2 * eps_t)
    return mu_t * np.sqrt(2 * eps_t) / (math.sqrt(math.pi) * erfcx(y))


def solve(a, kind="linear", gravity="newton", radiation=True, isothermal=None, tau_top=1e-10, n=20000, iters=80, rows=None):
    """Vertical structure for the annuli in a (or the subset rows). Returns per annulus mu grid, zeta, P, density rho H/m0, T, the top
    height, and flags."""
    idx = np.arange(len(a["r"])) if rows is None else np.asarray(rows)
    sub = {k: (v[idx] if isinstance(v, np.ndarray) else v) for k, v in a.items()}
    f, _ = heating(kind)
    gam = gamma_of(sub, gravity) if radiation else np.zeros(len(idx))

    def epsf(mu):
        mu = np.asarray(mu, float)
        if isothermal is not None:
            return eps_of(sub, mu, kind, gravity, isothermal)
        return eps_of(sub, mu, kind, gravity)
    mu_t = np.minimum(tau_top / sub["tau0"], 1e-6)
    s = np.linspace(0.0, 1.0, n + 1)                                     # mapped per annulus: s_true = ln mu_t (1 - s)
    smat = np.log(mu_t)[None, :] * (1 - s[:, None])
    # RK4 with per-annulus grids: integrate in the unit variable t with ds/dt = -ln mu_t
    L = -np.log(mu_t)

    def shoot(zt, keep=False):
        z = zt.copy()
        P = tail_pressure(mu_t, z, gam * f(mu_t), epsf(mu_t))
        bad = np.zeros(len(z), bool)
        Z, PP = ([z.copy()], [P.copy()]) if keep else (None, None)

        def rhs(t, zv, Pv):
            muv = np.exp(-L * (1 - t))
            Ps = np.where(Pv > 0, Pv, np.nan)
            return L * (-muv * epsf(muv) / Ps), L * (muv * (zv - gam * f(muv)))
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
    lo = np.zeros(len(idx))
    hi = np.maximum(gam, 0) + 40 * np.sqrt(e_s) + 2.0
    zh, bh = shoot(hi)
    unsupported = bh | (zh < 0)                                          # even a very high top cannot reach the midplane
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        zm, bm = shoot(mid)
        high = (~bm) & (zm > 0)
        lo = np.where(high, lo, mid)
        hi = np.where(high, mid, hi)
    zt = 0.5 * (lo + hi)
    z1, b1, Z, PP = shoot(hi, keep=True)
    mu = np.exp(-L[None, :] * (1 - s[:, None]))
    eps = np.array([epsf(m) for m in mu])
    rho = PP / eps
    T = temperature(sub, mu, kind) if isothermal is None else np.full_like(mu, isothermal)
    return dict(rows=idx, mu=mu, zeta=Z, P=PP, rho=rho, eps=eps, T=T, zeta_top=zt, zeta_mid=z1, bracket=hi - lo, failed=b1,
                unsupported=unsupported, gamma=gam, mu_top=mu_t, kind=kind, gravity=gravity, radiation=radiation)


def solve_z(a, i, kind="linear", gravity="newton", tau_top=1e-10, n=400000, iters=90):
    """Second method at annulus i: shoot from the midplane upward in zeta on the central pressure. Too high a pressure exhausts the
    column with pressure left over (relative to the isothermal tail relation at mu_t); too low a pressure reaches zero with column left."""
    sub = {k: (v[i] if isinstance(v, np.ndarray) else v) for k, v in a.items()}
    f, _ = heating(kind)
    gam = float(gamma_of(sub, gravity))
    mu_t = min(tau_top / sub["tau0"], 1e-6)

    def epsf(mu):
        return float(eps_of(sub, mu, kind, gravity))
    zmax = gam + 3.0

    def shoot(Pc, keep=False):
        h = zmax / n
        z, mu, P = 0.0, 1.0, Pc
        Zs, Ms, Ps = ([0.0], [1.0], [Pc]) if keep else (None, None, None)

        def rhs(zv, mv, Pv):
            e = epsf(max(mv, 0.0))
            rho = Pv / e
            return -rho, -rho * (zv - gam * f(mv))
        for _ in range(n):
            a1, b1 = rhs(z, mu, P)
            a2, b2 = rhs(z + h / 2, mu + h / 2 * a1, P + h / 2 * b1)
            a3, b3 = rhs(z + h / 2, mu + h / 2 * a2, P + h / 2 * b2)
            a4, b4 = rhs(z + h, mu + h * a3, P + h * b3)
            mu_n = mu + h / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
            P_n = P + h / 6 * (b1 + 2 * b2 + 2 * b3 + b4)
            z += h
            if P_n <= Pc * 1e-200:                                       # pressure exhausted with column left: too low
                return -1, (Zs, Ms, Ps)
            if mu_n <= mu_t:
                ref = float(tail_pressure(np.array([mu_t]), np.array([z]), gam * f(mu_t), np.array([epsf(mu_t)]))[0])
                return (1 if P_n * mu_t / max(mu_n, 1e-300) > ref else -1), (Zs, Ms, Ps)
            mu, P = mu_n, P_n
            if keep:
                Zs.append(z), Ms.append(mu), Ps.append(P)
        return -1, (Zs, Ms, Ps)                                              # column never exhausted: too low
    lo, hi = 1e-12, 10.0
    for _ in range(iters):
        mid = math.sqrt(lo * hi)
        sgn, _ = shoot(mid)
        lo, hi = (lo, mid) if sgn > 0 else (mid, hi)
    _, (Zs, Ms, Ps) = shoot(lo, keep=True)
    return dict(P_c=lo, zeta=np.array(Zs), mu=np.array(Ms), P=np.array(Ps), gamma=gam)


# ---------------------------------------------------------------- derived quantities
def derived(sol, a):
    """Per solved annulus: RMS height, heights at tau = 10, 1, 0.1, 0.01, density gradient at tau = 1, high-altitude columns, the
    midplane pressure ratio, inverted (density increasing upward) column fraction and the column-weighted residual of the balance."""
    out = []
    for j, i in enumerate(sol["rows"]):
        mu, z, rho = sol["mu"][:, j], sol["zeta"][:, j], sol["rho"][:, j]
        tau0 = a["tau0"][i]
        rms = math.sqrt(np.trapezoid(z * z, mu))                         # <z^2> over the column (mu from 0 to 1)
        mean = np.trapezoid(z, mu)
        hts = {}
        for t in (10.0, 1.0, 0.1, 0.01):
            mt = t / tau0
            hts[f"{t:g}"] = float(np.interp(math.log(mt), np.log(mu), z)) if mt < 1 and mt > mu[0] else (None if mt >= 1 else float(z[0]))
        k1 = 1 / tau0
        if k1 < 1:
            jj = int(np.searchsorted(mu, k1))
            jj = min(max(jj, 1), len(mu) - 2)
            dlr = (math.log(rho[jj + 1]) - math.log(rho[jj - 1])) / (z[jj + 1] - z[jj - 1])
        else:
            dlr = None
        # arrays run from the top (index 0) to the midplane: density inverted where it falls going down by more than 1e-9 relative
        down = np.diff(rho) / (0.5 * (rho[1:] + rho[:-1]))
        inv = float(np.diff(mu)[down < -1e-9].sum())
        col = {f"above_{h:g}H": float(np.interp(h, z[::-1], mu[::-1])) if h < z[0] else 0.0 for h in (1.0, 1.5, 2.0, 3.0, 3.5)}
        out.append(dict(row=int(i), r=float(a["r"][i]), rms_over_H=rms, mean_abs_over_H=mean, top_over_H=float(sol["zeta_top"][j]),
                        heights_over_H=hts, dlnrho_dzeta_at_tau1=dlr, inverted_column_fraction=float(inv), columns_above=col,
                        gamma=float(sol["gamma"][j]), eps_mid=float(sol["eps"][-1, j]), eps_top=float(sol["eps"][0, j]),
                        P_mid=float(sol["P"][-1, j]), zeta_mid_residual=float(sol["zeta_mid"][j]), failed=bool(sol["failed"][j]),
                        unsupported=bool(sol["unsupported"][j])))
    return out


def gaussian_heights(tau0):
    """Heights (in H) of tau = 10, 1, 0.1, 0.01 for the Gaussian with RMS H, and for the p-profiles."""
    import math as m
    res = {}
    for t in (10.0, 1.0, 0.1, 0.01):
        q = t / tau0
        if q >= 1:
            res[f"{t:g}"] = None
            continue
        lo, hi = 0.0, 12.0
        for _ in range(100):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if m.erfc(mid / m.sqrt(2)) > q else (lo, mid)
        res[f"{t:g}"] = 0.5 * (lo + hi)
    return res


def write_csv(path, header, rows):
    with open(path, "w", newline="\n") as f:
        f.write(",".join(header) + "\n")
        for r in rows:
            f.write(",".join(("%.10g" % v) if isinstance(v, (float, np.floating)) else str(v) for v in r) + "\n")
