"""SKY-01: a fictional galaxy seen from inside its disk, as a stellar population model (CPU, numpy).

The sky is generated from one model rather than painted:
  - stellar populations (types with absolute magnitude M_V, spread, effective temperature and local space density),
  - their spatial distribution (exponential thin disk with type-dependent scale heights, thick disk, halo, bulge),
  - interstellar dust (exponential dust layer times a 3D log-normal clumpy field), which extinguishes and reddens.
Stars brighter than a catalogue limit V_lim are drawn individually (Poisson counts per voxel of a spherical
direction x distance grid, deterministic for a seed); everything fainter is integrated analytically over the same
voxels into the unresolved diffuse radiance map. The two parts are disjoint by construction (no double counting).

The galaxy is fictional and only Milky-Way-like in its structural parameters (textbook-scale values for a disk
galaxy and the solar neighbourhood's luminosity function); it is not the Milky Way and the observer has no real
location. Photometry: magnitudes are V-like on a Vega-like scale; colours are blackbody spectra at the type's
effective temperature, reddened by a power-law extinction curve, converted to linear sRGB with the CIE 1931 fit
already used for the disk (cosmic_engine.flow). Fluxes are relative: one presentation constant maps them to scene
radiance (documented in docs/PHYSICS.md).

Coordinates: galactic, observer at the origin, x toward the galactic centre, z toward the galactic north pole.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math

import numpy as np

KPC = 1000.0


@dataclass(frozen=True)
class StarType:
    name: str
    mv: float          # mean absolute V magnitude
    sigma: float       # spread of M_V (Gaussian)
    teff: float        # effective temperature (K)
    log_teff_sigma: float
    density: float     # local space density (stars per pc^3) in the thin disk at the observer
    h_z: float         # thin-disk scale height (pc)
    thick: float       # local thick-disk density as a fraction of the thin disk's
    halo: float        # local halo density as a fraction of the thin disk's
    bulge: float       # relative weight in the bulge population (old populations only)


# Approximate solar-neighbourhood values (luminosity-function scale; see docs/SKY-01-01.md section 2).
TYPES = (
    StarType("O", -4.6, 0.7, 36000, 0.05, 1.0e-7, 50, 0.0, 0.0, 0.0),
    StarType("B early", -1.6, 0.8, 19000, 0.06, 1.0e-5, 60, 0.0, 0.0, 0.0),
    StarType("B late", 0.0, 0.6, 12500, 0.04, 7.0e-5, 80, 0.0, 0.0, 0.0),
    StarType("A", 1.6, 0.5, 8800, 0.03, 7.0e-4, 120, 0.0, 0.0, 0.0),
    StarType("F", 3.3, 0.6, 6700, 0.02, 2.2e-3, 220, 0.10, 0.004, 0.10),
    StarType("G", 4.8, 0.6, 5750, 0.02, 4.5e-3, 300, 0.12, 0.005, 0.25),
    StarType("K dwarf", 6.8, 1.0, 4500, 0.03, 9.0e-3, 300, 0.12, 0.005, 0.35),
    StarType("M dwarf", 12.0, 2.0, 3300, 0.03, 4.5e-2, 320, 0.12, 0.005, 1.0),
    StarType("G/K giant", 0.7, 0.8, 4700, 0.03, 1.8e-4, 300, 0.12, 0.005, 0.012),
    StarType("M giant", -0.8, 0.8, 3600, 0.03, 7.0e-6, 300, 0.12, 0.005, 0.002),
    StarType("supergiant", -5.0, 1.2, 8000, 0.25, 2.0e-7, 60, 0.0, 0.0, 0.0),
    StarType("white dwarf", 12.5, 1.0, 12000, 0.10, 4.0e-3, 300, 0.12, 0.005, 0.0),
)


@dataclass(frozen=True)
class Galaxy:
    r0: float = 8.0 * KPC            # observer's galactocentric radius (pc)
    z0: float = 20.0                 # observer's height above the plane (pc)
    h_r: float = 2.6 * KPC           # thin-disk scale length
    thick_h_z: float = 900.0
    thick_h_r: float = 3.6 * KPC
    halo_q: float = 0.7              # halo flattening; density ~ (r_core^2 + r'^2)^-1.5
    halo_core: float = 1.0 * KPC
    bulge_scale: float = 600.0       # bulge: exp(-m/scale), m the ellipsoidal radius
    bulge_q: float = 0.5
    bulge_density: float = 25.0      # bulge density at its centre relative to the local thin-disk density
    disk_hole: float = 2.5 * KPC     # the inner disk thins out (exp(-hole/R)) where the bulge takes over
    dust_av_per_kpc: float = 0.9     # V extinction per kpc in the plane at the observer
    dust_h_z: float = 110.0
    dust_h_r: float = 3.3 * KPC
    dust_clump_sigma: float = 1.1    # log-normal clumping of the dust (ln-density standard deviation)
    dust_clump_scale: float = 60.0   # pc: correlation length of the clumps
    dust_box: float = 6.0 * KPC      # extent of the clumpy dust field around the observer (cube side)
    dust_cell: float = 24.0          # pc
    extinction_slope: float = 1.3    # A_lambda / A_V = (lambda / 551 nm)^-slope (optical power-law approximation)


def normal_cdf(x):
    """Standard normal CDF (Abramowitz & Stegun 7.1.26 erf, |error| < 1.5e-7)."""
    z = np.asarray(x, np.float64) / math.sqrt(2.0)
    t = 1.0 / (1.0 + 0.3275911 * np.abs(z))
    y = 1.0 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * np.exp(-z * z)
    return 0.5 * (1.0 + np.sign(z) * y)


class DustField:
    """Dust density relative to the dust layer's value at the observer (dimensionless), deterministic per seed."""

    def __init__(self, galaxy: Galaxy, seed: int):
        self.g = galaxy
        n = int(round(galaxy.dust_box / galaxy.dust_cell))
        n += n % 2
        rng = np.random.default_rng(np.random.SeedSequence([seed, 0xD057]))
        white = rng.standard_normal((n, n, n)).astype(np.float32)
        k = np.fft.fftfreq(n, d=galaxy.dust_cell)
        kx, ky, kz = np.meshgrid(k, k, np.fft.rfftfreq(n, d=galaxy.dust_cell), indexing="ij")
        kk = np.sqrt(kx * kx + ky * ky + kz * kz)
        k0 = 1.0 / (2 * np.pi * galaxy.dust_clump_scale)
        # Kolmogorov-like spectrum above the clump scale, flattened below it; amplitude spectrum = sqrt(P).
        amp = (1.0 + (kk / k0) ** 2) ** (-11.0 / 12.0)
        amp[0, 0, 0] = 0.0
        g = np.fft.irfftn(np.fft.rfftn(white) * amp, s=white.shape).astype(np.float32)
        g /= g.std()
        s = galaxy.dust_clump_sigma
        self.clumps = np.exp(s * g - 0.5 * s * s).astype(np.float32)   # mean 1
        self.n = n
        self.half = 0.5 * n * galaxy.dust_cell

    def clump(self, x, y, z):
        """Trilinear lookup of the clump factor at observer-centred positions (pc); 1 outside the box."""
        c = self.g.dust_cell
        u = (np.stack([x, y, z], -1) + self.half) / c - 0.5
        inside = np.all((u >= 0) & (u <= self.n - 1.001), axis=-1)
        u = np.clip(u, 0, self.n - 1.001)
        i = np.floor(u).astype(np.int32)
        f = (u - i).astype(np.float32)
        out = np.zeros(u.shape[:-1], np.float32)
        for dx in (0, 1):
            for dy in (0, 1):
                for dz in (0, 1):
                    w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                    out += w * self.clumps[i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz]
        # Fade the clumps out toward the box edge (beyond it the dust is the smooth layer).
        r = np.sqrt(x * x + y * y + z * z)
        fade = np.clip((0.5 * self.g.dust_box - r) / (0.15 * self.g.dust_box), 0, 1)
        return np.where(inside, 1 + fade * (out - 1), 1.0)


class SkyModel:
    """Stellar density, dust and photometry of the fictional galaxy, seen from the observer."""

    def __init__(self, galaxy: Galaxy = Galaxy(), types=TYPES, seed: int = 7, clumpy_dust: bool = True):
        self.g = galaxy
        self.types = types
        self.seed = seed
        self.dust = DustField(galaxy, seed) if clumpy_dust else None

    # --- structure -------------------------------------------------------------------------------------------
    def _positions(self, d, s):
        """Galactocentric cylindrical R, height Z and spherical radius for observer-centred direction d, distance s."""
        x = s * d[..., 0] - self.g.r0
        y = s * d[..., 1]
        z = s * d[..., 2] + self.g.z0
        return np.sqrt(x * x + y * y), z, x, y

    def density(self, t: StarType, d, s):
        """Number density of type t (stars per pc^3) at distance s along direction d."""
        g = self.g
        R, Z, x, y = self._positions(d, s)
        hole = np.exp(-g.disk_hole / np.maximum(R, 1.0)) / math.exp(-g.disk_hole / g.r0)
        thin = np.exp(-(R - g.r0) / g.h_r - (np.abs(Z) - g.z0) / t.h_z) * hole
        out = thin
        if t.thick:
            out = out + t.thick * np.exp(-(R - g.r0) / g.thick_h_r - (np.abs(Z) - g.z0) / g.thick_h_z) * hole
        if t.halo:
            r2 = R * R + (Z / g.halo_q) ** 2
            out = out + t.halo * ((g.halo_core ** 2 + g.r0 ** 2) / (g.halo_core ** 2 + r2)) ** 1.5
        if t.bulge:
            m = np.sqrt(R * R + (Z / g.bulge_q) ** 2)
            out = out + t.bulge * g.bulge_density * np.exp(-m / g.bulge_scale)
        return t.density * out

    def dust_density(self, d, s):
        """V extinction per pc."""
        g = self.g
        R, Z, _, _ = self._positions(d, s)
        smooth = np.exp(-(R - g.r0) / g.dust_h_r - (np.abs(Z) - g.z0) / g.dust_h_z)
        if self.dust is not None:
            smooth = smooth * self.dust.clump(s * d[..., 0], s * d[..., 1], s * d[..., 2])
        return g.dust_av_per_kpc / KPC * smooth

    # --- photometry ------------------------------------------------------------------------------------------
    def colour_table(self, teff_grid, av_grid):
        """Linear sRGB of a reddened blackbody, normalised so that its luminance (Y) is the unreddened V flux
        times 10^(-0.4 A_V): shape (len(teff), len(av), 3)."""
        from .flow import cie_xyz_matching
        wl = np.arange(360.0, 831.0, 2.0)
        m = wl * 1e-9
        to_rgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
        cmf = cie_xyz_matching(wl)
        t = np.asarray(teff_grid, np.float64)[:, None]
        planck = 1.0 / (m[None] ** 5 * np.expm1(np.minimum(1.438776877e-2 / (m[None] * t), 700)))
        y0 = planck @ cmf[:, 1]
        out = np.zeros((len(teff_grid), len(av_grid), 3))
        for j, av in enumerate(av_grid):
            ext = 10 ** (-0.4 * av * (wl / 551.0) ** (-self.g.extinction_slope))
            xyz = (planck * ext[None]) @ cmf
            out[:, j] = (xyz / y0[:, None]) @ to_rgb.T
        return np.maximum(out, 0.0)


def direction_grid(n_lat, n_lon):
    """Equirectangular cell centres in galactic (l, b): unit vectors (n_lat, n_lon, 3) and solid angles (n_lat,)."""
    b = (0.5 - (np.arange(n_lat) + 0.5) / n_lat) * np.pi
    l = (np.arange(n_lon) + 0.5) / n_lon * 2 * np.pi
    bb, ll = np.meshgrid(b, l, indexing="ij")
    d = np.stack([np.cos(bb) * np.cos(ll), np.cos(bb) * np.sin(ll), np.sin(bb)], -1)
    edges = (0.5 - np.arange(n_lat + 1) / n_lat) * np.pi
    omega = (np.sin(edges[:-1]) - np.sin(edges[1:])) * (2 * np.pi / n_lon)
    return d, omega


@dataclass
class Catalogue:
    direction: np.ndarray      # (N, 3) float64 unit vectors, galactic frame
    v: np.ndarray              # apparent V (with extinction)
    mv: np.ndarray             # absolute V
    distance: np.ndarray       # pc
    teff: np.ndarray           # K
    av: np.ndarray             # V extinction to the star
    kind: np.ndarray           # index into the type table
    rgb: np.ndarray            # (N, 3) linear sRGB flux, luminance = 10^(-0.4 V)


def generate(model: SkyModel, v_lim: float = 11.0, n_lat: int = 256, n_lon: int = 512, n_shell: int = 160,
             s_min: float = 1.0, s_max: float = 30.0 * KPC, diffuse_shape=(512, 1024), progress=None):
    """Resolved catalogue (V <= v_lim) and the unresolved radiance map (V > v_lim), from the same voxels.

    Returns (catalogue, diffuse, extras): diffuse is (H, W, 3) linear sRGB radiance per steradian on the
    equirectangular galactic grid of diffuse_shape, in the catalogue's flux units (luminance 10^(-0.4 V) per star);
    extras holds the dust column map and the counts per type."""
    rng = np.random.default_rng(np.random.SeedSequence([model.seed, 0x57A2]))
    teff_grid = np.geomspace(2500, 50000, 96)
    av_grid = np.linspace(0, 12, 97)
    table = model.colour_table(teff_grid, av_grid)

    def rgb_of(teff, av):
        it = np.clip(np.interp(np.log(teff), np.log(teff_grid), np.arange(teff_grid.size)), 0, teff_grid.size - 1.001)
        ia = np.clip(av / av_grid[-1] * (av_grid.size - 1), 0, av_grid.size - 1.001)
        i0, a0 = it.astype(int), ia.astype(int)
        fi, fa = (it - i0)[..., None], (ia - a0)[..., None]
        return ((1 - fi) * ((1 - fa) * table[i0, a0] + fa * table[i0, a0 + 1])
                + fi * ((1 - fa) * table[i0 + 1, a0] + fa * table[i0 + 1, a0 + 1]))

    shells = np.geomspace(s_min, s_max, n_shell + 1)
    s_mid = np.sqrt(shells[:-1] * shells[1:])
    ds = np.diff(shells)

    # Resolved stars: voxels on the coarse grid.
    d, omega = direction_grid(n_lat, n_lon)
    cols = []
    counts = {t.name: 0 for t in model.types}
    for row in range(n_lat):
        dr = d[row][:, None, :]                                    # (n_lon, 1, 3)
        dust = model.dust_density(dr, s_mid[None, :])               # (n_lon, n_shell)
        a_cum = np.cumsum(dust * ds[None, :], axis=1) - 0.5 * dust * ds[None, :]
        vol = omega[row] * s_mid ** 2 * ds                           # (n_shell,)
        mu = 5 * np.log10(s_mid / 10.0)
        for ti, t in enumerate(model.types):
            # Fraction of the type brighter than the limit at each voxel.
            m_lim = v_lim - mu[None, :] - a_cum
            frac = normal_cdf((m_lim - t.mv) / t.sigma)
            lam = model.density(t, dr, s_mid[None, :]) * vol[None, :] * frac
            n = rng.poisson(lam)
            if not n.any():
                continue
            il, ish = np.nonzero(n)
            reps = n[il, ish]
            il, ish = np.repeat(il, reps), np.repeat(ish, reps)
            k = il.size
            # Position uniform in the voxel (solid angle and r^2 dr), magnitude from the truncated Gaussian.
            b_edges = (0.5 - np.array([row, row + 1]) / n_lat) * np.pi
            sb = rng.uniform(np.sin(b_edges[1]), np.sin(b_edges[0]), k)
            lon = (il + rng.uniform(0, 1, k)) / n_lon * 2 * np.pi
            cb = np.sqrt(1 - sb * sb)
            direction = np.stack([cb * np.cos(lon), cb * np.sin(lon), sb], 1)
            r3 = rng.uniform(shells[ish] ** 3, shells[ish + 1] ** 3)
            dist = np.cbrt(r3)
            # A_V along the star's own line of sight to its own distance (not the voxel's): the dust's fine
            # structure then shows in the stars, not the sampling grid. Counts use the voxel's mean A_V; a star
            # that the exact column pushes beyond the limit is dropped (its light is in neither part: the
            # unresolved integral uses the same voxel selection, so the boundary error is second order).
            dens = model.dust_density(direction[:, None, :], s_mid[None, :])
            cum = np.cumsum(dens * ds[None, :], axis=1)
            before = np.where(ish > 0, cum[np.arange(k), np.maximum(ish - 1, 0)], 0.0)
            av = before + dens[np.arange(k), ish] * (dist - shells[ish])
            mlim = v_lim - 5 * np.log10(dist / 10.0) - a_cum[il, ish]
            p = rng.uniform(0, 1, k) * normal_cdf((mlim - t.mv) / t.sigma)
            mv = t.mv + t.sigma * _normal_ppf(np.clip(p, 1e-12, 1 - 1e-12))
            teff = t.teff * np.exp(t.log_teff_sigma * math.log(10) * rng.standard_normal(k))
            v = mv + 5 * np.log10(dist / 10.0) + av
            keep = v <= v_lim
            cols.append((direction[keep], v[keep], mv[keep], dist[keep], teff[keep], av[keep], np.full(int(keep.sum()), ti)))
            counts[t.name] += int(keep.sum())
        if progress and row % 32 == 0:
            progress(f"stars row {row}/{n_lat}: {sum(counts.values())}")
    direction, v, mv, dist, teff, av, kind = (np.concatenate([c[i] for c in cols]) for i in range(7))
    flux = 10 ** (-0.4 * v)
    rgb = rgb_of(teff, av) * (10 ** (-0.4 * (mv + 5 * np.log10(dist / 10.0))))[:, None]
    cat = Catalogue(direction, v, mv, dist, teff, av, kind, rgb)

    # Unresolved light and the dust column on the fine grid.
    h, w = diffuse_shape
    d, omega = direction_grid(h, w)
    diffuse = np.zeros((h, w, 3))
    column = np.zeros((h, w))
    ln10 = math.log(10)
    for row in range(h):
        dr = d[row][:, None, :]
        dust = model.dust_density(dr, s_mid[None, :])
        a_cum = np.cumsum(dust * ds[None, :], axis=1) - 0.5 * dust * ds[None, :]
        column[row] = (dust * ds[None, :]).sum(1)
        vol = s_mid ** 2 * ds                                        # per steradian
        mu = 5 * np.log10(s_mid / 10.0)
        acc = np.zeros((w, 3))
        for t in model.types:
            m_lim = v_lim - mu[None, :] - a_cum                       # stars with M_V > m_lim are unresolved
            c = 0.4 * ln10 * t.sigma
            # E[10^(-0.4 M) ; M > m_lim] for M ~ N(mv, sigma)
            tail = 1 - normal_cdf((m_lim - t.mv + c * t.sigma) / t.sigma)
            lum = 10 ** (-0.4 * t.mv) * math.exp(0.5 * c * c) * tail
            per = model.density(t, dr, s_mid[None, :]) * vol[None, :] * lum * 10 ** (-0.4 * mu)[None, :]
            col = rgb_of(np.full(a_cum.shape, t.teff), a_cum)         # reddened colour, luminance 10^(-0.4 A)
            acc += (per[..., None] * col).sum(1)
        diffuse[row] = acc
        if progress and row % 64 == 0:
            progress(f"diffuse row {row}/{h}")
    return cat, diffuse, dict(dust_column_av=column, counts=counts)


def _normal_ppf(p):
    """Inverse standard normal CDF (Acklam-type rational approximation, no refinement step; measured absolute
    error up to about 1.3e-5 in x, i.e. under 3e-5 mag for the magnitude spreads used here)."""
    a = (-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, 1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00)
    b = (-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, 6.680131188771972e+01, -1.328068155288572e+01)
    c = (-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, -2.549671324363594e+00, 4.374664141464968e+00, 2.938163982698783e+00)
    dd = (7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, 3.754408661907416e+00)
    p = np.asarray(p, np.float64)
    q = np.where(p < 0.5, p, 1 - p)
    out = np.empty_like(p)
    low = q < 0.02425
    r = np.sqrt(-2 * np.log(np.where(low, q, 0.5)))
    tail = (((((c[0] * r + c[1]) * r + c[2]) * r + c[3]) * r + c[4]) * r + c[5]) / ((((dd[0] * r + dd[1]) * r + dd[2]) * r + dd[3]) * r + 1)
    qq = q - 0.5
    rr = qq * qq
    mid = (((((a[0] * rr + a[1]) * rr + a[2]) * rr + a[3]) * rr + a[4]) * rr + a[5]) * qq / (((((b[0] * rr + b[1]) * rr + b[2]) * rr + b[3]) * rr + b[4]) * rr + 1)
    out = np.where(low, tail, mid)
    # tail is for the lower tail; mid is symmetric in q - 0.5
    return np.where(p < 0.5, out, -out)


@dataclass
class Candidates:
    """SKY-01/02 accounting v2: every star brighter than v_cand, on the fine grid, with exact magnitudes."""
    direction: np.ndarray
    v: np.ndarray
    mv: np.ndarray
    distance: np.ndarray
    teff: np.ndarray
    av: np.ndarray
    kind: np.ndarray
    rgb: np.ndarray            # linear sRGB flux, luminance 10^(-0.4 V)
    pixel: np.ndarray          # (row, column) of the fine grid the star belongs to


def generate_v2(model: SkyModel, v_cand: float = 12.5, shape=(512, 1024), n_shell: int = 160, s_min: float = 1.0,
                s_max: float = 30.0 * KPC, progress=None):
    """Resolved/unresolved accounting with one grid and one threshold (SKY-01/02).

    On the fine direction grid (shape) x n_shell logarithmic shells:
      faint      stars with M_V > m_cand(voxel) = v_cand - mu - A_mid(voxel), integrated analytically (Gaussian tail of
                 10^(-0.4 M)) into the faint map, with each voxel's extinction and reddening;
      candidates stars with M_V <= m_cand(voxel), drawn by Poisson sampling with the same threshold, so faint + candidates
                 is complete and disjoint in expectation; each candidate's extinction is the same line of sight's,
                 interpolated to its exact distance, so its exact V can exceed v_cand slightly (it stays a candidate:
                 classification against an operating limit v_lim <= v_cand is done by split()).
      expected   the analytic total of all stars (no cut), for validation.
    Returns (Candidates, faint (H, W, 3) radiance per steradian, extras)."""
    rng = np.random.default_rng(np.random.SeedSequence([model.seed, 0x5702]))
    teff_grid = np.geomspace(2500, 50000, 96)
    av_grid = np.linspace(0, 12, 97)
    table = model.colour_table(teff_grid, av_grid)

    def rgb_of(teff, av):
        it = np.clip(np.interp(np.log(teff), np.log(teff_grid), np.arange(teff_grid.size)), 0, teff_grid.size - 1.001)
        ia = np.clip(av / av_grid[-1] * (av_grid.size - 1), 0, av_grid.size - 1.001)
        i0, a0 = it.astype(int), ia.astype(int)
        fi, fa = (it - i0)[..., None], (ia - a0)[..., None]
        return ((1 - fi) * ((1 - fa) * table[i0, a0] + fa * table[i0, a0 + 1])
                + fi * ((1 - fa) * table[i0 + 1, a0] + fa * table[i0 + 1, a0 + 1]))

    shells = np.geomspace(s_min, s_max, n_shell + 1)
    s_mid = np.sqrt(shells[:-1] * shells[1:])
    ds = np.diff(shells)
    h, w = shape
    d, omega = direction_grid(h, w)
    faint = np.zeros((h, w, 3))
    expected = np.zeros((h, w, 3))
    column = np.zeros((h, w))
    ln10 = math.log(10)
    cols = []
    for row in range(h):
        dr = d[row][:, None, :]
        dust = model.dust_density(dr, s_mid[None, :])                 # (w, n_shell)
        a_edge = np.concatenate([np.zeros((w, 1)), np.cumsum(dust * ds[None, :], axis=1)], 1)   # A at shell edges
        a_mid = 0.5 * (a_edge[:, :-1] + a_edge[:, 1:])
        column[row] = a_edge[:, -1]
        vol = s_mid ** 2 * ds                                         # per steradian
        mu = 5 * np.log10(s_mid / 10.0)
        m_cand = v_cand - mu[None, :] - a_mid
        for ti, t in enumerate(model.types):
            dens = model.density(t, dr, s_mid[None, :]) * vol[None, :]          # stars per sr per voxel
            c = 0.4 * ln10 * t.sigma
            mean_l = 10 ** (-0.4 * t.mv) * math.exp(0.5 * c * c)
            col = rgb_of(np.full(a_mid.shape, t.teff), a_mid)
            to_obs = (10 ** (-0.4 * mu))[None, :]
            tail = 1 - normal_cdf((m_cand - t.mv + c * t.sigma) / t.sigma)
            faint[row] += ((dens * mean_l * tail * to_obs)[..., None] * col).sum(1)
            expected[row] += ((dens * mean_l * to_obs)[..., None] * col).sum(1)
            lam = dens * omega[row] * normal_cdf((m_cand - t.mv) / t.sigma)
            n = rng.poisson(lam)
            if not n.any():
                continue
            il, ish = np.nonzero(n)
            reps = n[il, ish]
            il, ish = np.repeat(il, reps), np.repeat(ish, reps)
            k = il.size
            b_edges = (0.5 - np.array([row, row + 1]) / h) * np.pi
            sb = rng.uniform(np.sin(b_edges[1]), np.sin(b_edges[0]), k)
            lon = (il + rng.uniform(0, 1, k)) / w * 2 * np.pi
            cb = np.sqrt(1 - sb * sb)
            direction = np.stack([cb * np.cos(lon), cb * np.sin(lon), sb], 1)
            dist = np.cbrt(rng.uniform(shells[ish] ** 3, shells[ish + 1] ** 3))
            frac = (dist - shells[ish]) / ds[ish]
            av = a_edge[il, ish] + frac * (a_edge[il, ish + 1] - a_edge[il, ish])   # the voxel's line of sight
            # M from the type's distribution truncated at the voxel threshold (the same one the faint integral uses).
            p = rng.uniform(0, 1, k) * normal_cdf((m_cand[il, ish] - t.mv) / t.sigma)
            mv = t.mv + t.sigma * _normal_ppf(np.clip(p, 1e-12, 1 - 1e-12))
            teff = t.teff * np.exp(t.log_teff_sigma * ln10 * rng.standard_normal(k))
            v = mv + 5 * np.log10(dist / 10.0) + av
            cols.append((direction, v, mv, dist, teff, av, np.full(k, ti), np.stack([np.full(k, row), il], 1)))
        if progress and row % 64 == 0:
            progress(f"v2 row {row}/{h}: {sum(c[0].shape[0] for c in cols)} candidates")
    direction, v, mv, dist, teff, av, kind, pixel = (np.concatenate([c[i] for c in cols]) for i in range(8))
    rgb = rgb_of(teff, av) * (10 ** (-0.4 * (mv + 5 * np.log10(dist / 10.0))))[:, None]
    cand = Candidates(direction, v, mv, dist, teff, av, kind, rgb, pixel)
    return cand, faint, dict(expected=expected, dust_column_av=column, omega=omega, v_cand=v_cand)


def split(cand: Candidates, faint, omega, v_lim: float):
    """Classify candidates against an operating limit: resolved (V <= v_lim) and the unresolved map = faint + the
    candidates fainter than v_lim, added at their own pixel (radiance = flux / pixel solid angle). Exact accounting:
    every candidate's flux is in exactly one part."""
    keep = cand.v <= v_lim
    unresolved = faint.copy()
    moved = ~keep
    r, c = cand.pixel[moved, 0], cand.pixel[moved, 1]
    for ch in range(3):
        np.add.at(unresolved[:, :, ch], (r, c), cand.rgb[moved, ch] / omega[r])
    return keep, unresolved
