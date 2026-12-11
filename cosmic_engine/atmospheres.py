"""LIGHT-01/02: stellar-atmosphere source spectra (CPU), an alternative to the blackbody in cosmic_engine.spectral.

The library stores ln(F_lambda / (pi B_lambda(T_eff))) at the ATLAS9 wavelengths (90 nm - 10.5 um) for three luminosity
classes on a temperature grid (tools/data/atmospheres/library.npz, built by tools/light02_atmospheres.py from the
Castelli & Kurucz 2004 ATLAS9 solar grid, and the PHOENIX solar grid below 3,500 K). Interpolating that ratio, linearly
in ln T, keeps the Planck dependence exact. Outside the library's temperatures the end spectrum's ratio is held.
Class 0 dwarf, 1 giant, 2 supergiant (surface gravity follows temperature along each sequence, LOGG).
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from . import spectral as S

LIBRARY = Path(__file__).resolve().parents[1] / "tools" / "data" / "atmospheres" / "library.npz"
CLASSES = ("dwarf", "giant", "supergiant")
# log g along each sequence (cgs): textbook-scale values, linear in log T between nodes.
LOGG = {"dwarf": ((2000, 5.0), (3500, 4.9), (4500, 4.6), (5800, 4.4), (8000, 4.2), (12000, 4.1), (50000, 4.0)),
        "giant": ((2000, 0.0), (3300, 0.5), (3700, 1.2), (4700, 2.5), (5500, 2.8), (9000, 3.5), (50000, 4.0)),
        "supergiant": ((2000, 0.0), (3500, 0.0), (5000, 1.0), (8000, 1.5), (12000, 2.0), (20000, 2.7), (50000, 4.5))}
# sky_model.TYPES order: which class each population belongs to (white dwarfs: no class in these grids; they use the
# dwarf table at its highest gravity, an approximation for 0.01% of the light).
TYPE_CLASS = np.array([0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 0])

# Physical temperature floors per class (K). The frozen catalogue draws log T from unbounded Gaussians (0.25 dex for the
# supergiants), so a few "supergiants" are cooler than 2,000 K; normalised at V such a star would carry an enormous
# infrared luminosity (14 stars held 72% of the resolved light at g = 2). Red supergiants reach about 3,400 K, the latest
# giants about 3,200 K. The catalogue's own values are not changed: only the temperature used for the spectrum.
T_FLOOR = np.array([2000.0, 3200.0, 3400.0])


def spectral_teff(cls, teff):
    return np.maximum(teff, T_FLOOR[cls])


def temperature_nodes(star_type, cls):
    """Equal-probability nodes of a population type's log-normal temperature spread, floored (temperatures, weight)."""
    from statistics import NormalDist
    n = 33 if star_type.log_teff_sigma > 0.04 else 9
    z = np.array([NormalDist().inv_cdf((i + 0.5) / n) for i in range(n)])
    return spectral_teff(np.full(n, cls), star_type.teff * 10.0 ** (star_type.log_teff_sigma * z)), 1.0 / n


def logg_of(cls: str, t):
    n = np.array(LOGG[cls], float)
    return np.interp(np.log(t), np.log(n[:, 0]), n[:, 1])


@lru_cache(maxsize=1)
def library():
    z = np.load(LIBRARY)
    return z["wavelength_nm"].astype(float), z["teff"].astype(float), z["ln_ratio"].astype(float)     # (C, T, W)


def ln_ratio(cls, t, lam_nm):
    """ln(F / pi B) for class indices cls and temperatures t (shape S) at emitted wavelengths lam_nm (S + (n,))."""
    wl, teff, lr = library()
    cls, t = np.broadcast_arrays(np.asarray(cls), np.asarray(t, float))
    f = np.clip(np.interp(np.log(t), np.log(teff), np.arange(teff.size)), 0, teff.size - 1 - 1e-9)
    i = f.astype(int)
    ft = (f - i)[..., None]
    x = np.clip(np.interp(np.log(lam_nm), np.log(wl), np.arange(wl.size)), 0, wl.size - 1 - 1e-9)
    j = x.astype(int)
    fw = x - j
    c, i = cls[..., None], i[..., None]
    at = lambda a, b: lr[c, a, b]
    return ((1 - ft) * ((1 - fw) * at(i, j) + fw * at(i, j + 1)) + ft * ((1 - fw) * at(i + 1, j) + fw * at(i + 1, j + 1)))


def source_xyz(cls, t, a_v, g, law="ccm", lam=None, normalise="y0"):
    """As spectral.source_xyz for an atmosphere: g^5 F(g lam) T_ext(g lam), per unit rest Y of the unreddened source."""
    lam = S.grid() if lam is None else lam
    cls, t, a_v, g = np.broadcast_arrays(np.asarray(cls), *(np.asarray(v, float) for v in (t, a_v, g)))
    em = g[..., None] * lam
    spec = S.planck_lam(lam, (g * t)[..., None]) * np.exp(ln_ratio(cls, t, em)) * S.transmission(em, a_v[..., None], law)
    out = S.xyz(lam, spec)
    if normalise == "y0":
        rest = S.planck_lam(lam, t[..., None]) * np.exp(ln_ratio(cls, t, np.broadcast_to(lam, t.shape + lam.shape)))
        out = out / S.xyz(lam, rest)[..., 1:2]
    return out
