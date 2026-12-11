"""LIGHT-01/02: the spectral sky with stellar atmospheres and a linear population representation.

Source model: ATLAS9 / PHOENIX atmospheres (cosmic_engine.atmospheres) with luminosity classes and physical temperature
floors; CCM/O'Donnell extinction below 1.8 um and Gordon et al. (2021) beyond; source-frame normalisation as before.

Linear representation. The observed radiance of an unresolved (or mean) population is a sum over its components, so for
any direction it is a linear combination of component spectra; a few basis functions b_k(g) span them:
    L_obs(direction, g) = sum_k a_k(direction) b_k(g)      (XYZ)
The coefficient maps a_k are linear in radiance, so resampling, mip-mapping and footprint averaging act on the radiance
itself: no factor is ever averaged separately from the light it multiplies.
"""
from __future__ import annotations

import hashlib
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import atmospheres as AT
from . import spectral as S

CACHE = Path(__file__).resolve().parents[1] / "renders" / "cache" / "spectral"
LAW = "g21"
G_RANGE = (0.25, 12.0)
G_NODES = np.geomspace(*G_RANGE, 160)                                   # basis nodes
A_NODES = np.concatenate([np.linspace(0, 12, 121), np.geomspace(12.2, 80, 60)])


def _cached(name, fn):
    CACHE.mkdir(parents=True, exist_ok=True)
    src = hashlib.sha256(AT.LIBRARY.read_bytes()).hexdigest()[:10]
    p = CACHE / f"{name}-{src}-{LAW}.npy"
    if not p.exists():
        np.save(p, fn())
    return np.load(p)


def at_g(arr, g, axis=-2):
    """Interpolate an array whose g axis (second to last) is on G_NODES: log-linear for positive data, else linear."""
    f = float(np.clip(np.interp(math.log(g), np.log(G_NODES), np.arange(G_NODES.size)), 0, G_NODES.size - 1 - 1e-9))
    i, w = int(f), f - int(f)
    a, b = np.take(arr, i, axis), np.take(arr, i + 1, axis)
    if np.all(a > 0) and np.all(b > 0):
        return np.exp((1 - w) * np.log(a) + w * np.log(b))
    return (1 - w) * a + w * b


def type_basis():
    """(types, A nodes, g nodes, 3): XYZ of each population type (temperature spread integrated) per unit unreddened Y."""
    from .sky_model import TYPES

    def build():
        lam = S.grid(2.0)
        out = np.zeros((len(TYPES), A_NODES.size, G_NODES.size, 3))
        for j, t in enumerate(TYPES):
            cls = int(AT.TYPE_CLASS[j])
            T, p = AT.temperature_nodes(t, cls)
            for T1 in T:
                for k, g in enumerate(G_NODES):
                    f = S.planck_lam(lam, g * T1) * np.exp(AT.ln_ratio(cls, T1, g * lam))
                    rest = S.xyz(lam, S.planck_lam(lam, T1) * np.exp(AT.ln_ratio(cls, T1, lam)))[1]
                    out[j, :, k] += p / rest * S.xyz(lam, f * 10 ** (-0.4 * A_NODES[:, None] * S.extinction(g * lam, LAW)))
        return out
    return _cached("type-basis-v1", build)


def mixture_weights(model, d_gal, v_lim, n_shell=160, chunk=4096):
    """Unreddened-luminance weights of the unresolved stars (V > v_lim) over (type, A node): (n, types * nodes)."""
    from .sky_model import normal_cdf
    shells = np.geomspace(1.0, 30000.0, n_shell + 1)
    sm, ds = np.sqrt(shells[:-1] * shells[1:]), np.diff(shells)
    mu = 5 * np.log10(sm / 10)
    nt, na = len(model.types), A_NODES.size
    out = np.zeros((len(d_gal), nt * na), np.float32)
    for s in range(0, len(d_gal), chunk):
        d = d_gal[s:s + chunk, None, :]
        n = d.shape[0]
        dust = model.dust_density(d, sm[None])
        edge = np.concatenate([np.zeros((n, 1)), np.cumsum(dust * ds, 1)], 1)
        am = 0.5 * (edge[:, 1:] + edge[:, :-1])
        f = np.interp(np.minimum(am, A_NODES[-1]), A_NODES, np.arange(na))
        i0 = np.minimum(f.astype(int), na - 2)
        fa = f - i0
        row = np.arange(n)[:, None] * na
        for j, t in enumerate(model.types):
            c = 0.4 * math.log(10) * t.sigma
            lum = model.density(t, d, sm[None]) * sm ** 2 * ds * 10 ** (-0.4 * (t.mv + mu)) * math.exp(0.5 * c * c)
            lum = lum * (1 - normal_cdf((v_lim - mu - am - t.mv + c * t.sigma) / t.sigma))
            acc = np.bincount((row + i0).ravel(), (lum * (1 - fa)).ravel(), n * na) + np.bincount((row + i0 + 1).ravel(), (lum * fa).ravel(), n * na)
            out[s:s + n, j * na:(j + 1) * na] = acc.reshape(n, na)
    return out


def linear_basis(weights, basis, k, extra=None, iterations=6):
    """The k best linear basis functions for a set of mixtures (rows of weights over the basis components) and extra
    spectra (n, g, 3), in relative error: columns are scaled by the mean spectrum per g and rows re-weighted toward the
    worst relative errors. Returns b (k, g, 3) and the projection P (components, k): a = weights @ P."""
    rng = np.random.default_rng(0)
    ng = basis.shape[2]
    comp = basis.reshape(-1, ng * 3)
    i = rng.choice(len(weights), min(6000, len(weights)), replace=False)
    m = weights[i].astype(float) @ comp
    if extra is not None:
        m = np.concatenate([m, extra.reshape(-1, ng * 3)])
    g1 = int(np.abs(np.log(G_NODES)).argmin())
    m = m / m[:, g1 * 3 + 1][:, None]
    yg = np.exp(np.log(m.reshape(-1, ng, 3)[..., 1]).mean(0)).repeat(3)
    z = m / yg
    local = z.reshape(-1, ng, 3)[..., 1]
    w = np.ones(len(z))
    for _ in range(iterations):
        v = np.linalg.svd(z * w[:, None], full_matrices=False)[2][:k]
        e = np.abs((z @ v.T @ v - z).reshape(-1, ng, 3)[..., 1] / local).max(1)
        w *= np.clip(e / np.median(e), 0.3, 4.0) ** 0.5
        w /= w.mean()
    return (v * yg).reshape(k, ng, 3), (comp / yg) @ v.T
