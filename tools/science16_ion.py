"""SCIENCE-01/16: local thermodynamic equilibrium of a hydrogen and helium gas, and its continuum opacities.

Composition X = 0.70, Y = 0.30 by mass, as /12-/15: N_H = 0.70 rho/m_p, N_He = 0.075 rho/m_p, no metals. All number densities in cm^-3, opacities in m^2/kg.

Populations. H I/II and He I/II/III by Saha with charge neutrality and number conservation at given (rho, T). Bound levels carry the occupation
probability w_n of Hummer & Mihalas (1988, ApJ 331, 794) in the fitted form of Hubeny, Hummer & Lanz (1994, A&A 282, 151) as printed in the TLUSTY
Reference Manual (arXiv:1706.01935, eqs. 107-108):
    w = f/(1 + f), f = 0.1402 (x + 4 Z_r a^3) beta^3/(1 + 0.1285 x beta^1.5), x = (1 + a)^3.15, a = 0.09 n_e^(1/6) T^(-1/2),
    beta = 8.59e14 Z^3 n_e^(-2/3) k_n n^-4,   k_n = 1 (n <= 3), (16/3) n/(n + 1)^2 (n > 3),
times the neutral excluded-volume factor exp[-(4 pi/3) N_HI a0^3 (n^2/Z + 1)^3] (Hummer & Mihalas eq. 4.69), which keeps the sums finite where electrons vanish.
Partition functions are then finite sums; NMAX levels are carried explicitly and the truncation is tested.
    H I     E_n = chi_H (1 - 1/n^2), g = 2 n^2            He II   the same with Z = 2
    He I    1 1S, 2 3S, 2 1S, 2 3P, 2 1P at their measured energies (NIST), g = 1, 3, 1, 9, 3; n >= 3 hydrogenic with unit core charge, g = 4 n^2

Opacities (true absorption; the stimulated factor 1 - exp(-h nu/kT) appears once; the LTE inverse is kappa B by Kirchhoff's law):
    electron scattering  kappa_es = 0.034 m^2/kg x n_e/n_e(fully ionised)  = n_e sigma_T/rho in the normalisation of /12-/15 (0.57% above CODATA)
    free-free            3.7e8 T^-1/2 n_e (n_HII + n_HeII + 4 n_HeIII) nu^-3, Gaunt factor 1, as /13-/15
    H I, He II bound-free  sigma_n = 2.815e29 Z^4 g_n(nu)/(n^5 nu^3) cm^2; g_1 exact, g_n (n >= 2) the asymptotic expansion of Menzel & Pekeris (Seaton 1960)
    He I bound-free      1 1S and the n = 2 terms: Opacity Project fits (Seaton & Fernley) as coded in SYNSPEC (function HEPHOT); n >= 3 hydrogenic, checked against the fits
    H-                   bound-free and free-free of John (1988, A&A 193, 189); an estimate and a control, not part of the main sequence
Models: A fully ionised, free-free (as /15); B ionisation balance, free-free; C = B + H I bound-free; D = C + He I and He II bound-free; N = D + H-.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science13_atmos as A  # noqa: E402

KB, H_PL, C_L, MP, KES = A.KB, A.H_PL, A.C_L, A.MP, A.KAPPA_ES
EV, ME, A0 = 1.602176634e-19, 9.1093837015e-31, 5.29177210903e-9          # J, kg, Bohr radius in cm
SIGMA_T = 6.6524587321e-29                                                  # m^2
RYD_INF = 3.2898419602508e15                                                # Hz
NU_H = RYD_INF / (1 + ME / MP)                                              # hydrogen threshold frequency (13.5983 eV)
NU_HE2 = 4 * RYD_INF / (1 + ME / (4 * MP))
CHI_H, CHI_HE1, CHI_HE2 = H_PL * NU_H / KB, 24.58738880 * EV / KB, H_PL * NU_HE2 / KB       # K
X_H, N_HE = 0.70, 0.075                                                     # atoms per proton mass
NE_FULL, Z2_FULL, NTOT_FULL = X_H + 2 * N_HE, X_H + 4 * N_HE, 2 * X_H + 3 * N_HE            # 0.85, 1.00, 1.625
KES_CODATA = NE_FULL * SIGMA_T / MP                                         # 0.033809 m^2/kg
NMAX = 60
MODELS = ("A", "B", "C", "D")
N_EDGE = 16                                                                 # hydrogen edges aligned with cell faces

# He I below n = 3: term, g, energy above the ground state (K), ionisation frequency (Hz), Opacity Project fit (FL0, XFITM, A, B, COEF 1-4)
_FIT = {"1 1S": (1, 0.0, (2.521e-01, 3.262e-01, 6.95319e-01, -1.29000e+00, 8.734e-01, -1.545e+00, -1.093e+00, 5.918e-01)),
        "2 3S": (3, 19.81961, (-4.555e-01, 7.228e-01, 9.01802e-01, -1.85905e+00, 7.377e-01, -9.327e-01, -1.466e+00, 6.891e-01)),
        "2 1S": (1, 20.61577, (-5.381e-01, 6.135e-01, 1.13101e+00, -2.15771e+00, 9.771e-01, -1.567e+00, -4.739e-01, -1.302e-01)),
        "2 3P": (9, 20.96409, (-5.749e-01, 9.302e-01, 1.16294e+00, -2.95758e+00, 1.204e+00, -2.809e+00, -3.094e-01, 1.100e-01)),
        "2 1P": (3, 21.21802, (-6.065e-01, 7.360e-01, 1.79027e+00, -4.47251e+00, 1.129e+00, -3.149e+00, -1.910e-01, -5.244e-01))}
HE1 = [(k, g, e * EV / KB, (24.58738880 - e) * EV / H_PL, fit) for k, (g, e, fit) in _FIT.items()]
HE1_G = np.array([x[1] for x in HE1], float)
HE1_E = np.array([x[2] for x in HE1])
JOHN_BF = (152.519, 49.534, -118.858, 92.536, -34.194, 4.982)               # John 1988, lambda_0 = 1.6419 um, 1e-18 cm^2 per H- ion
CHI_HM = 0.754204 * EV / KB
JOHN_FF_S = np.array([[518.1021, 473.2636, -482.2089, 115.5291, 0, 0], [-734.8666, 1443.4137, -737.1616, 169.6374, 0, 0], [1021.1775, -1977.3395, 1096.8827, -245.6490, 0, 0],
                      [-479.0721, 922.3575, -521.1341, 114.2430, 0, 0], [93.1373, -178.9275, 101.7963, -21.9972, 0, 0], [-6.4285, 12.3600, -7.0571, 1.5097, 0, 0]])
JOHN_FF_L = np.array([[0, 2483.3460, -3449.8890, 2200.0400, -696.2710, 88.2830], [0, 285.8270, -1158.3820, 2427.7190, -1841.4000, 444.5170], [0, -2054.2910, 8746.5230, -13651.1050, 8624.9700, -1863.8640],
                      [0, 2827.7760, -11485.6320, 16755.5240, -10051.5300, 2095.2880], [0, -1341.5370, 5303.6090, -7510.4940, 4400.0670, -901.7880], [0, 208.9520, -812.9390, 1132.7380, -655.0200, 132.9850]])


# ---------------------------------------------------------------- occupation probabilities and partition functions
def k_n(n):
    n = np.asarray(n, float)
    return np.where(n <= 3, 1.0, 16 / 3 * n / (n + 1) ** 2)


def occupation(n, ne, T, Z=1.0, n_neutral=0.0, Z_r=1.0):
    """w_n (.., N) at electron density ne (cm^-3, ..) and temperature T (..); n may be non-integer. Z: core charge of the radiating level (H I and He I 1,
    He II 2). Z_r: charge of the radiating atom or ion (0 for a neutral), taken as in the manual's f."""
    n = np.asarray(n, float)
    ne, T = np.asarray(ne, float)[..., None], np.asarray(T, float)[..., None]
    a = 0.09 * np.maximum(ne, 1e-300) ** (1 / 6) / np.sqrt(T)
    x = (1 + a) ** 3.15
    b = 8.59e14 * Z ** 3 * np.maximum(ne, 1e-300) ** (-2 / 3) * k_n(n) / n ** 4
    b = np.minimum(b, 1e12)
    f = 0.1402 * (x + 4 * Z_r * a ** 3) * b ** 3 / (1 + 0.1285 * x * b ** 1.5)
    v = 4 * math.pi / 3 * np.asarray(n_neutral, float)[..., None] * (A0 * (n ** 2 / Z + 1)) ** 3
    return f / (1 + f) * np.exp(-np.minimum(v, 700.0))


class Levels:
    """Level data for NMAX hydrogenic levels; reused by every call."""

    def __init__(self, nmax=NMAX, w_model="hhl"):
        self.nmax, self.w_model = nmax, w_model
        self.n = np.arange(1, nmax + 1, dtype=float)
        self.EH, self.EHe2 = CHI_H * (1 - 1 / self.n ** 2), CHI_HE2 * (1 - 1 / self.n ** 2)
        self.nh = np.arange(3, nmax + 1, dtype=float)                       # He I hydrogenic levels
        self.EHe1 = np.concatenate([HE1_E, CHI_HE1 - CHI_H / self.nh ** 2])
        self.gHe1 = np.concatenate([HE1_G, 4 * self.nh ** 2])

    def weights(self, ne, T, nn):
        """Boltzmann-weighted occupied statistical weights relative to each ground state: H I, He I, He II (.., levels)."""
        if self.w_model == "ground":                                        # the reviewer's screen: ground states only
            z = lambda k: np.concatenate([np.ones(np.shape(T) + (1,)), np.zeros(np.shape(T) + (k - 1,))], -1)
            return 2 * z(self.n.size), z(self.EHe1.size), 2 * z(self.n.size)
        if self.w_model == "cut":                                           # sharp cut-off at nmax, no occupation probability
            wH = wH2 = np.ones(np.shape(T) + (self.n.size,))
        else:
            wH = occupation(self.n, ne, T, 1.0, nn, 1.0)
            wH2 = occupation(self.n, ne, T, 2.0, nn, 1.0)
        t = np.asarray(T, float)[..., None]
        ex = lambda e: np.exp(-np.minimum(e / t, 700.0))
        gH = 2 * self.n ** 2 * wH * ex(self.EH)
        gH2 = 2 * self.n ** 2 * wH2 * ex(self.EHe2)
        w1 = np.concatenate([wH[..., :1], np.repeat(wH[..., 1:2], 4, -1), wH[..., 2:]], -1)
        return gH, self.gHe1 * w1 * ex(self.EHe1), gH2


LEVELS = Levels()


def saha(T, U0, U1, chi):
    """n_{j+1} n_e/n_j (cm^-3)."""
    lam3 = 1e-6 * (2 * math.pi * ME * KB * np.asarray(T, float) / H_PL ** 2) ** 1.5
    return 2 * lam3 * U1 / U0 * np.exp(-np.minimum(chi / T, 690.0))


def _charge(NH, NHe, SH, S1, S2, iters=80):
    """ln n_e from n_e = n_HII + n_HeII + 2 n_HeIII at fixed Saha products. ln(right side) - ln n_e falls monotonically with ln n_e (slope between -3 and -1), so
    the root is unique; Newton, kept inside a shrinking bracket."""
    hi = np.log(NH + 2 * NHe)
    lo = np.full_like(hi, -690.0)
    q = 0.5 * (SH + np.sqrt(SH * SH + 4 * SH * NH))
    l = np.clip(np.log(np.maximum(SH * NH / np.maximum(q, 1e-300), 1e-299)), lo, hi)
    for _ in range(iters):
        e = np.exp(l)
        h, r1, r2 = SH / e, S1 / e, S2 / e                                  # stage ratios: no products of small numbers
        d = 1 + r1 + r1 * r2
        a, b = NH * h / (1 + h), NHe * (r1 + 2 * r1 * r2) / d
        r = a + b
        g = np.log(np.maximum(r, 1e-300)) - l
        lo, hi = np.where(g > 0, l, lo), np.where(g > 0, hi, l)
        da = -a / (1 + h)
        db = NHe * (-(r1 + 4 * r1 * r2) / d + (r1 + 2 * r1 * r2) / d * ((r1 + 2 * r1 * r2) / d))
        n = l - g / ((da + db) / np.maximum(r, 1e-300) - 1)
        n = np.where((n > lo) & (n < hi), n, 0.5 * (lo + hi))
        if np.max(np.abs(n - l)) < 1e-12:
            l = n
            break
        l = n
    return l


def populations(rho, T, lv=None, iters=60, tol=3e-12):
    """LTE state at (rho kg m^-3, T K), arrays of one shape. Outer iteration on the occupation probabilities, inner scalar charge balance."""
    lv = lv or LEVELS
    rho, T = np.broadcast_arrays(np.asarray(rho, float), np.asarray(T, float))
    N = rho * 1e-6 / MP
    NH, NHe = X_H * N, N_HE * N
    ne, nn = NE_FULL * N, np.zeros_like(N)
    l = np.log(ne)
    for it in range(iters):
        gH, g1, g2 = lv.weights(ne, T, nn)
        UH, U1, U2 = gH.sum(-1), g1.sum(-1), g2.sum(-1)
        SH, S1, S2 = saha(T, UH, 1.0, CHI_H), saha(T, U1, U2, CHI_HE1), saha(T, U2, 1.0, CHI_HE2)
        ln = _charge(NH, NHe, SH, S1, S2)
        d = float(np.max(np.abs(ln - l)))
        l, ne = ln, np.exp(ln)
        nHI = NH / (1 + SH / ne)
        if d < tol and np.max(np.abs(nHI - nn) / NH) < tol:
            break
        nn = nHI
    h, r1, r2 = SH / ne, S1 / ne, S2 / ne
    den = 1 + r1 + r1 * r2
    return {"ne": ne, "HI": nHI, "HII": NH * h / (1 + h), "HeI": NHe / den, "HeII": NHe * r1 / den, "HeIII": NHe * r1 * r2 / den, "N": N,
            "UH": UH, "U1": U1, "U2": U2, "gH": gH, "g1": g1, "g2": g2, "outer": it + 1}


def full(rho, T):
    """The fully ionised state of /12-/15."""
    rho, T = np.broadcast_arrays(np.asarray(rho, float), np.asarray(T, float))
    N = rho * 1e-6 / MP
    z = np.zeros_like(N)
    return {"ne": NE_FULL * N, "HI": z, "HII": X_H * N, "HeI": z, "HeII": z, "HeIII": N_HE * N, "N": N}


def particles(p):
    """Particles per unit fully ionised particle count: the gas pressure at given rho and T relative to /12-/15."""
    return (p["ne"] + p["HI"] + p["HII"] + p["HeI"] + p["HeII"] + p["HeIII"]) / (NTOT_FULL * p["N"])


# ---------------------------------------------------------------- cross-sections (cm^2)
def gaunt_bf(n, u):
    """Bound-free Gaunt factor at u = nu/nu_n - 1 >= 0. n = 1 exact (Stobbe), n >= 2 the asymptotic expansion; it is only trusted while the terms fall
    (u up to about 100 n); beyond that level n is far below the deeper levels and the factor is held at zero or above."""
    n, u = np.broadcast_arrays(np.asarray(n, float), np.asarray(u, float))
    e = np.sqrt(np.maximum(u, 1e-12))
    s = 6.30431e-18 * (1 + u) ** -4 * np.exp(4 - 4 * np.arctan(e) / e) / -np.expm1(-2 * math.pi / e)
    g1 = s / (2.815e29 / (NU_H * (1 + u)) ** 3)
    z = n * (1 + u)
    g = 1 + 0.1728 * (u - 1) / z ** (2 / 3) - 0.0496 * (u * u + 4 * u / 3 + 1) / z ** (4 / 3)
    return np.where(n == 1, g1, np.maximum(g, 0.0))


def sigma_h(n, nu, Z=1.0, nu1=None, gaunt=True, extend=False):
    """Hydrogenic cross-section of level n (levels last axis 0, frequencies axis 1) with threshold nu1/n^2."""
    n = np.atleast_1d(np.asarray(n, float))[:, None]
    nu = np.atleast_1d(np.asarray(nu, float))[None, :]
    nu1 = nu1 or NU_H * Z * Z
    u = nu * n ** 2 / nu1 - 1
    g = gaunt_bf(n, np.maximum(u, 0.0)) if gaunt else 1.0
    s = 2.815e29 * Z ** 4 * g / (n ** 5 * nu ** 3)
    return s if extend else np.where(u >= 0, s, 0.0)


def fit_he1(fit, x):
    fl0, xm, a, b, c1, c2, c3, c4 = fit
    return 1e-18 * 10 ** np.where(x < xm, c1 + x * (c2 + x * (c3 + x * c4)), a + b * x)


def sigma_he1(nu, lv=None):
    """(levels, F): the five low terms by the fits (argument measured from the actual threshold), n >= 3 hydrogenic at the hydrogen thresholds."""
    lv = lv or LEVELS
    nu = np.atleast_1d(np.asarray(nu, float))
    low = [np.where(nu >= th, fit_he1(fit, np.maximum(np.log10(nu / th), 0.0)), 0.0) for _, _, _, th, fit in HE1]
    return np.concatenate([np.array(low), sigma_h(lv.nh, nu)])


def sigma_he2(nu, lv=None):
    """He II: thresholds of even n snapped to the hydrogen thresholds they nearly coincide with (0.04% in frequency), so that one frequency edge serves both."""
    lv = lv or LEVELS
    s = sigma_h(lv.n, nu, Z=2.0, nu1=NU_HE2)
    ev = (lv.n % 2) == 0
    s[ev] = sigma_h(lv.n[ev], nu, Z=2.0, nu1=4 * NU_H)
    return s


def hminus(nu, T):
    """John (1988): (bound-free per H- ion, cm^2, without the stimulated factor; free-free per H atom and electron, cm^5, net of stimulated emission)."""
    lam = C_L / np.asarray(nu, float) * 1e6
    y = np.maximum(1 / lam - 1 / 1.6419, 0.0)
    bf = 1e-18 * lam ** 3 * y ** 1.5 * sum(c * y ** (i / 2) for i, c in enumerate(JOHN_BF))
    bf = np.where(lam < 1.6419, np.maximum(bf, 0.0), 0.0) * (lam > 0.1)
    th = 5040.0 / np.asarray(T, float)[..., None]
    L = np.array([lam ** 2, np.ones_like(lam), 1 / lam, lam ** -2, lam ** -3, lam ** -4])
    s, l_ = (sum(th ** ((i + 2) / 2) * (M[:, i] @ L) for i in range(6)) for M in (JOHN_FF_S, JOHN_FF_L))
    ff = 1e-29 * np.where(lam >= 0.3645, l_, np.where(lam >= 0.1823, s, 0.0)) * 1.380649e-16 * np.asarray(T, float)[..., None]
    return bf, np.maximum(ff, 0.0)


def hminus_ratio(T):
    """n(H-)/(n(H I ground) n_e) in cm^3."""
    lam3 = 1e-6 * (2 * math.pi * ME * KB * np.asarray(T, float) / H_PL ** 2) ** 1.5
    return np.exp(np.minimum(CHI_HM / T, 690.0)) / (4 * lam3)


# ---------------------------------------------------------------- opacities on a frequency set
class Continuum:
    """Cross-sections tabulated once on frequencies nu; opacity(rho, T, model) for any depth points."""

    def __init__(self, nu, lv=None, pseudo=False, gaunt=True):
        self.nu, self.lv, self.pseudo = np.asarray(nu, float), lv or LEVELS, pseudo
        self.sH = sigma_h(self.lv.n, self.nu, gaunt=gaunt)
        self.s1, self.s2 = sigma_he1(self.nu, self.lv), sigma_he2(self.nu, self.lv)
        self.nu3 = self.nu ** -3
        if pseudo:                                                          # absorption from n to dissolved upper states below its threshold
            self.sext = sigma_h(self.lv.n[:6], self.nu, extend=True)
            self.nstar = 1 / np.sqrt(np.maximum(1 / self.lv.n[:6, None] ** 2 - self.nu[None, :] / NU_H, 1e-12))
            self.below = self.nu[None, :] < NU_H / self.lv.n[:6, None] ** 2

    def parts(self, rho, T, model, p=None):
        """Absorption per mass WITHOUT the stimulated factor (m^2/kg): dict of (D, F) components, plus kappa_es (D) and the populations."""
        rho, T = np.atleast_1d(np.asarray(rho, float)), np.atleast_1d(np.asarray(T, float))
        if p is None:
            p = full(rho, T) if model == "A" else populations(rho, T, self.lv)
        g = 0.1 / (rho * 1e-3)                                              # cm^-1 -> m^2/kg
        z2 = p["HII"] + p["HeII"] + 4 * p["HeIII"]
        out = {"ff": (3.7e8 * T ** -0.5 * p["ne"] * z2 * g)[:, None] * self.nu3[None, :]}
        if model in "CDN":
            nH = (p["HI"] / p["UH"])[:, None] * p["gH"]
            out["H bf"] = g[:, None] * (nH @ self.sH)
            if self.pseudo:
                k = self.sext.shape[0]
                ws = occupation(self.nstar.ravel(), p["ne"], T, 1.0, p["HI"]).reshape(T.size, k, -1)
                wn = occupation(self.lv.n[:k], p["ne"], T, 1.0, p["HI"])[:, :, None]
                out["H bf"] = out["H bf"] + g[:, None] * (nH[:, :k, None] * np.maximum(1 - ws / wn, 0) * self.below * self.sext).sum(1)
        if model in "DN":
            out["He I bf"] = g[:, None] * (((p["HeI"] / p["U1"])[:, None] * p["g1"]) @ self.s1)
            out["He II bf"] = g[:, None] * (((p["HeII"] / p["U2"])[:, None] * p["g2"]) @ self.s2)
        if model == "N":
            out |= self.negative(rho, T, p)
        return out, KES * p["ne"] / (NE_FULL * p["N"]), p

    def negative(self, rho, T, p):
        bf, ff = hminus(self.nu, T)
        n1 = p["HI"] / p["UH"] * p["gH"][:, 0]
        g = 0.1 / (rho * 1e-3)
        x = H_PL * self.nu[None, :] / (KB * T[:, None])
        return {"H- bf": (g * n1 * p["ne"] * hminus_ratio(T))[:, None] * bf[None, :], "H- ff": (g * n1 * p["ne"])[:, None] * ff / -np.expm1(-x)}

    def opacity(self, rho, T, model, p=None):
        """Net absorption kappa_a (stimulated emission included once), its emissivity kappa_a B, kappa_es."""
        q, kes, p = self.parts(rho, T, model, p)
        ku = sum(q.values())
        x = H_PL * self.nu[None, :] / (KB * np.atleast_1d(T)[:, None])
        return ku * -np.expm1(-x), ku * np.exp(-np.minimum(x, 740.0)) * 2 * H_PL * self.nu ** 3 / C_L ** 2, kes, ku, p

    def derivatives(self, rho, T, model, d=1e-4):
        """kappa_a, kappa_a B, kappa_es and their temperature derivatives at fixed density. The populations are solved again at T(1 +- d); the exponential is
        differentiated analytically, so only the smooth population factors are differenced."""
        T = np.asarray(T, float)
        ka, kB, kes, ku, p = self.opacity(rho, T, model)
        x = H_PL * self.nu[None, :] / (KB * T[:, None])
        em = np.exp(-np.minimum(x, 740.0))
        if model == "A":
            dku, dkes = -0.5 * ku / T[:, None], np.zeros_like(kes)
        else:
            qp, ep, _ = self.parts(rho, T * (1 + d), model)
            qm, em_, _ = self.parts(rho, T * (1 - d), model)
            dku = (sum(qp.values()) - sum(qm.values())) / (2 * d * T[:, None])
            dkes = (ep - em_) / (2 * d * T)
        b = 2 * H_PL * self.nu ** 3 / C_L ** 2
        return ka, dku * -np.expm1(-x) - ku * em * x / T[:, None], kB, b * em * (dku + ku * x / T[:, None]), kes, dkes, p


# ---------------------------------------------------------------- edges and grids
def edges(n_edge=N_EDGE, helium=True):
    """Threshold frequencies aligned with cell faces, ascending, with labels."""
    e = {f"H {n}": NU_H / n ** 2 for n in range(1, n_edge + 1)}
    if helium:
        e |= {f"He I {x[0]}": x[3] for x in HE1}
        e |= {f"He II {n}": NU_HE2 / n ** 2 for n in (1, 3, 5, 7)}
    k = sorted(e, key=e.get)
    return np.array([e[i] for i in k]), k


def frequency_cells(nu_lo, nu_hi, dln=0.08, n_edge=N_EDGE, helium=True, min_cells=2, tails=None):
    """Cell faces, centres (geometric) and logarithmic widths; every edge inside the range is a face; the step in each segment is uniform and <= dln
    (<= 2 dln below tails[0] and above tails[1])."""
    e, _ = edges(n_edge, helium)
    t = [] if tails is None else list(tails)
    e = np.sort(np.concatenate([e, t]))
    e = e[(e > nu_lo * 1.02) & (e < nu_hi / 1.02)]
    b = np.concatenate([[nu_lo], e, [nu_hi]])
    f = [np.array([nu_lo])]
    for a, c in zip(b[:-1], b[1:]):
        L = math.log(c / a)
        wide = 2 if t and (c <= t[0] * 1.0001 or a >= t[1] * 0.9999) else 1
        n = max(min_cells, int(math.ceil(L / (wide * dln) - 1e-9)))
        f.append(a * np.exp(L * np.arange(1, n + 1) / n))
        f[-1][-1] = c
    faces = np.concatenate(f)
    return faces, np.sqrt(faces[1:] * faces[:-1]), np.diff(np.log(faces)), e
