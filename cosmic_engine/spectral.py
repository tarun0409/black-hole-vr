"""LIGHT-01: independent float64 spectral reference (CPU, numpy).

This module is the reference the GPU representation is validated against. It is deliberately simple and direct:
dense wavelength quadrature, no lookup tables.

Conventions
  * Wavelength in nm unless a name says otherwise; frequency in Hz; temperature in K.
  * Specific intensity per unit frequency I_nu (W m^-2 sr^-1 Hz^-1) and per unit wavelength I_lam
    (W m^-2 sr^-1 nm^-1). They are different densities: I_lam = I_nu * c / lambda^2.
  * Frequency ratio g = nu_obs / nu_em = (p . u_obs) / (p . u_em) (the same sign convention for both dot products).
  * Vacuum transport conserves I_nu / nu^3 along a ray, so
        I_nu,obs(nu)   = g^3 I_nu,em(nu / g)
        I_lam,obs(lam) = g^5 I_lam,em(g lam)          (lam_em = g lam_obs; d nu / d lam brings g^2 more)
        I_obs (bolometric) = g^4 I_em.
    For a blackbody, g^3 B_nu(nu / g; T) = B_nu(nu; g T) exactly: the shifted Planck spectrum IS the Planck spectrum
    at g T, with no further factor.
  * Colour: CIE 1931 2-degree colour-matching functions (the official 1 nm table, tools/data/cie), X = int I_lam xbar,
    and so on, over 360-830 nm. Luminance (cd m^-2) = 683.002 * Y with I_lam in W m^-2 sr^-1 nm^-1.
  * Display primaries: linear sRGB / Rec. 709 with the D65 white point (IEC 61966-2-1 matrix). No chromatic
    adaptation: an equal-energy XYZ is not mapped to white. Negative components (out of gamut) are kept here; gamut
    mapping is a separate, explicit step.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

H = 6.62607015e-34          # J s
C = 299792458.0             # m / s
K_B = 1.380649e-23          # J / K
SIGMA_SB = 5.670374419e-8   # W m^-2 K^-4
KM = 683.002                # lm / W (photopic maximum luminous efficacy used with the CIE 1931 ybar)
C2 = H * C / K_B            # m K (second radiation constant, 1.438776877e-2)

# IEC 61966-2-1 (sRGB) XYZ -> linear RGB, D65.
XYZ_TO_SRGB = np.array([[3.2406, -1.5372, -0.4986],
                        [-0.9689, 1.8758, 0.0415],
                        [0.0557, -0.2040, 1.0570]])
SRGB_TO_XYZ = np.linalg.inv(XYZ_TO_SRGB)
D65_XY = (0.3127, 0.3290)

CIE_TABLE = Path(__file__).resolve().parents[1] / "tools" / "data" / "cie" / "CIE_xyz_1931_2deg.csv"


# --------------------------------------------------------------------------------------------- Planck spectra
def planck_nu(nu, t):
    """B_nu(nu, T) in W m^-2 sr^-1 Hz^-1 (broadcasting)."""
    nu = np.asarray(nu, np.float64)
    t = np.asarray(t, np.float64)
    x = np.minimum(H * nu / (K_B * t), 700.0)
    return 2.0 * H * nu ** 3 / C ** 2 / np.expm1(x)


def planck_lam(lam_nm, t):
    """B_lambda(lambda, T) in W m^-2 sr^-1 nm^-1 (broadcasting)."""
    m = np.asarray(lam_nm, np.float64) * 1e-9
    t = np.asarray(t, np.float64)
    x = np.minimum(C2 / (m * t), 700.0)
    return 2.0 * H * C ** 2 / m ** 5 / np.expm1(x) * 1e-9


def bolometric_blackbody(t):
    """Integrated radiance sigma T^4 / pi (W m^-2 sr^-1)."""
    return SIGMA_SB * np.asarray(t, np.float64) ** 4 / np.pi


# --------------------------------------------------------------------------------------------- transport
def shift_nu(spectrum_nu, g):
    """Observed I_nu(nu) for an emitted I_nu callable: g^3 I_em(nu / g)."""
    return lambda nu: g ** 3 * spectrum_nu(np.asarray(nu, np.float64) / g)


def shift_lam(spectrum_lam, g):
    """Observed I_lam(lam) for an emitted I_lam callable: g^5 I_em(g lam)."""
    return lambda lam: g ** 5 * spectrum_lam(g * np.asarray(lam, np.float64))


# --------------------------------------------------------------------------------------------- colour matching
@lru_cache(maxsize=1)
def cie1931_table():
    """(wavelength nm (471,), cmf (471, 3)) from the official CIE 1 nm table."""
    data = np.loadtxt(CIE_TABLE, delimiter=",")
    return data[:, 0].copy(), data[:, 1:4].copy()


def cmf(lam_nm, kind: str = "cie1931"):
    """Colour-matching functions at the given wavelengths: 'cie1931' (tabulated, linearly interpolated, zero
    outside 360-830 nm) or 'fit' (the Wyman-Sloan-Shirley multi-lobe fit used by the legacy code)."""
    lam = np.asarray(lam_nm, np.float64)
    if kind == "fit":
        from .flow import cie_xyz_matching
        return cie_xyz_matching(lam)
    wl, table = cie1931_table()
    return np.stack([np.interp(lam, wl, table[:, i], left=0.0, right=0.0) for i in range(3)], -1)


def grid(step_nm: float = 1.0, lo: float = 360.0, hi: float = 830.0):
    return np.arange(lo, hi + 0.5 * step_nm, step_nm)


def _weights(lam):
    """Trapezoid weights for a wavelength grid (nm)."""
    w = np.zeros_like(lam)
    d = np.diff(lam)
    w[:-1] += 0.5 * d
    w[1:] += 0.5 * d
    return w


def xyz(lam_nm, spectrum_lam, kind: str = "cie1931"):
    """Tristimulus values of spectra I_lam sampled on lam_nm (last axis): (..., 3). Units: those of I_lam * nm."""
    lam = np.asarray(lam_nm, np.float64)
    m = cmf(lam, kind) * _weights(lam)[:, None]
    return np.asarray(spectrum_lam, np.float64) @ m


def chromaticity(xyz_values):
    s = np.sum(xyz_values, -1, keepdims=True)
    return (xyz_values / np.where(s == 0, 1.0, s))[..., :2]


def to_srgb(xyz_values):
    return np.asarray(xyz_values) @ XYZ_TO_SRGB.T


def srgb_luminance(rgb):
    return np.asarray(rgb) @ SRGB_TO_XYZ[1]


# --------------------------------------------------------------------------------------------- extinction
def extinction_powerlaw(lam_nm, slope: float = 1.3):
    """Legacy SKY-01 law: A_lambda / A_V = (lambda / 551 nm)^-slope."""
    return (np.asarray(lam_nm, np.float64) / 551.0) ** (-slope)


def extinction_ccm(lam_nm, r_v: float = 3.1):
    """A_lambda / A_V: Cardelli, Clayton & Mathis (1989, ApJ 345, 245) with the O'Donnell (1994,
    ApJ 422, 158) optical coefficients. Valid for 0.3 <= x <= 10 um^-1 (100 nm - 3.33 um). Outside: the IR power law
    a, b ~ x^1.61 is continued to longer wavelengths (an extrapolation: real curves flatten and carry the 9.7 um
    silicate feature, but A_lambda / A_V < 0.03 there); shorter than 100 nm the 100 nm value is held (the far-UV
    beyond the Lyman limit is in any case absorbed by neutral hydrogen, which this model does not include)."""
    x = 1000.0 / np.asarray(lam_nm, np.float64)          # um^-1
    x = np.minimum(x, 10.0)
    a = np.zeros_like(x)
    b = np.zeros_like(x)
    ir = x < 1.1
    a[ir] = 0.574 * x[ir] ** 1.61
    b[ir] = -0.527 * x[ir] ** 1.61
    op = (x >= 1.1) & (x < 3.3)
    y = x[op] - 1.82
    a[op] = 1 + y * (0.104 + y * (-0.609 + y * (0.701 + y * (1.137 + y * (-1.718 + y * (-0.827 + y * (1.647 - 0.505 * y)))))))
    b[op] = y * (1.952 + y * (2.908 + y * (-3.989 + y * (-7.985 + y * (11.102 + y * (5.491 + y * (-10.805 + 3.347 * y)))))))
    uv = (x >= 3.3) & (x < 8.0)
    xu = x[uv]
    fa = np.where(xu >= 5.9, -0.04473 * (xu - 5.9) ** 2 - 0.009779 * (xu - 5.9) ** 3, 0.0)
    fb = np.where(xu >= 5.9, 0.2130 * (xu - 5.9) ** 2 + 0.1207 * (xu - 5.9) ** 3, 0.0)
    a[uv] = 1.752 - 0.316 * xu - 0.104 / ((xu - 4.67) ** 2 + 0.341) + fa
    b[uv] = -3.090 + 1.825 * xu + 1.206 / ((xu - 4.62) ** 2 + 0.263) + fb
    fuv = x >= 8.0
    xf = x[fuv] - 8.0
    a[fuv] = -1.073 - 0.628 * xf + 0.137 * xf ** 2 - 0.070 * xf ** 3
    b[fuv] = 13.670 + 4.257 * xf - 0.420 * xf ** 2 + 0.374 * xf ** 3
    return a + b / r_v


def extinction_g21_ir(lam_nm):
    """Gordon et al. 2021 (ApJ 916, 33), diffuse Milky Way average, 1-40 um: A/A_V = 0.366 l^-1.48 plus the 10 and 20 um
    silicate features (modified Drude profiles with an asymmetric width), l in um."""
    l = np.asarray(lam_nm, np.float64) / 1000.0

    def drude(s, x0, g0, a):
        g = 2 * g0 / (1 + np.exp(a * (l - x0)))
        return s * (g / x0) ** 2 / ((l / x0 - x0 / l) ** 2 + (g / x0) ** 2)
    return 0.366 * l ** -1.48 + drude(0.06893, 9.865, 2.507, -0.232) + drude(0.02684, 19.973, 16.989, -0.273)


def extinction_i05_ir(lam_nm):
    """Indebetouw et al. 2005 (ApJ 619, 931), dense Galactic-plane sightlines, 1.25-7.75 um (held beyond):
    log A/A_K = 0.61 - 2.22 log l + 1.21 (log l)^2, on CCM's A_K / A_V at 2.164 um."""
    x = np.log10(np.clip(np.asarray(lam_nm, np.float64) / 1000.0, 1.25, 7.75))
    return 10 ** (0.61 - 2.22 * x + 1.21 * x * x) * float(extinction_ccm(np.array([2164.0]))[0])


def extinction(lam_nm, law: str = "ccm"):
    """ccm (LIGHT-01/01: CCM/O'Donnell, its infrared power law extrapolated beyond 3.33 um); g21 and i05: the same below
    1.8 um, blending over 1.8-2.4 um (where all three agree) into the measured infrared laws; power: the SKY-01 law."""
    if law == "power":
        return extinction_powerlaw(lam_nm)
    k = extinction_ccm(lam_nm)
    if law == "ccm":
        return k
    w = np.clip((np.asarray(lam_nm, np.float64) - 1800.0) / 600.0, 0.0, 1.0)
    return (1 - w) * k + w * (extinction_g21_ir(lam_nm) if law == "g21" else extinction_i05_ir(lam_nm))


def transmission(lam_nm, a_v, law: str = "ccm"):
    """10^(-0.4 A_V k(lambda)), broadcasting a_v (..., 1) against lam (n,)."""
    return 10.0 ** (-0.4 * np.asarray(a_v, np.float64) * extinction(lam_nm, law))


# --------------------------------------------------------------------------------------------- distant sources
def source_xyz(t, a_v, g, law: str = "ccm", lam=None, kind: str = "cie1931", normalise: str = "y0"):
    """Observed XYZ of a reddened blackbody source at frequency ratio g, per unit source flux.

    The source spectrum is B_lam(T) * T_ext(lambda) in its own (emitted) frame, with the extinction applied at the
    emitted wavelength (dust in the source's galaxy, before lensing). Observed: g^5 B_lam(g lam; T) T_ext(g lam)
    = B_lam(lam; g T) * T_ext(g lam). Normalisation (fixed in the source frame, independent of g):
      'y0'   divide by Y of the unreddened blackbody at g = 1 (the legacy catalogue normalisation: V ~ Y), so at g = 1
             and A_V = 0 the result has Y = 1;
      'none' absolute radiance of a blackbody surface (W m^-2 sr^-1 integrated against the CMFs, nm units).
    Broadcasting: t, a_v, g arrays of a common shape S; result S + (3,)."""
    lam = grid() if lam is None else lam
    t, a_v, g = np.broadcast_arrays(*(np.asarray(v, np.float64) for v in (t, a_v, g)))
    tt, aa, gg = t[..., None], a_v[..., None], g[..., None]
    spec = planck_lam(lam, gg * tt) * transmission(gg * lam, aa, law)
    out = xyz(lam, spec, kind)
    if normalise == "y0":
        y0 = xyz(lam, planck_lam(lam, tt), kind)[..., 1]
        out = out / y0[..., None]
    return out


def source_xyz_direct(t, a_v, g, law: str = "ccm", lam=None, kind: str = "cie1931"):
    """The same quantity as source_xyz(normalise='y0') computed the long way, without the blackbody identity:
    the emitted spectrum on the emitted grid g lam, transported with g^5 (a check of the identity and the units)."""
    lam = grid() if lam is None else lam
    em = lambda l: planck_lam(l, t) * transmission(l, a_v, law)
    obs = shift_lam(em, g)(lam)
    return xyz(lam, obs, kind) / xyz(lam, planck_lam(lam, t), kind)[1]


# --------------------------------------------------------------------------------------------- the legacy control
def legacy_shift(rgb, g, cap: float = 4.0):
    """The accepted RGB approximation (black_hole.frag shifted_light): g capped at 4, per-channel tint
    2^([-0.65, -0.15, 0.65] * clamp(log2 g, -2, 2)), times g^3."""
    rgb = np.asarray(rgb, np.float64)
    g = np.minimum(np.asarray(g, np.float64), cap)
    s = np.clip(np.log2(np.maximum(g, 0.01)), -2.0, 2.0)
    tint = np.exp2(np.array([-0.65, -0.15, 0.65]) * s[..., None])
    return rgb * tint * (g ** 3)[..., None]


def legacy_colour(t, a_v, slope: float = 1.3):
    """The catalogue's linear sRGB at g = 1 (sky_model.colour_table): Planck x power-law extinction through the
    analytic CMF fit over 360-830 nm at 2 nm, normalised by the unreddened Y, negatives clipped."""
    lam = np.arange(360.0, 831.0, 2.0)
    t, a_v = np.broadcast_arrays(np.asarray(t, np.float64), np.asarray(a_v, np.float64))
    spec = planck_lam(lam, t[..., None])
    y0 = xyz(lam, spec, "fit")[..., 1]
    x = xyz(lam, spec * transmission(lam, a_v[..., None], "power"), "fit") / y0[..., None]
    # The legacy code integrates with a plain sum; trapezoid weights differ only at the two end samples.
    return np.maximum(to_srgb(x), 0.0)


def delta_xy(xyz_a, xyz_b):
    return np.linalg.norm(chromaticity(xyz_a) - chromaticity(xyz_b), axis=-1)


def delta_uv(xyz_a, xyz_b):
    """CIE 1976 u'v' distance (a more uniform chromaticity metric than xy)."""
    def uv(v):
        d = v[..., 0] + 15 * v[..., 1] + 3 * v[..., 2]
        d = np.where(d == 0, 1.0, d)
        return np.stack([4 * v[..., 0] / d, 9 * v[..., 1] / d], -1)
    return np.linalg.norm(uv(np.asarray(xyz_a)) - uv(np.asarray(xyz_b)), axis=-1)
