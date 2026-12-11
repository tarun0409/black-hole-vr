"""LIGHT-01/01: compact spectral tables for the GPU, built from the float64 reference (cosmic_engine.spectral).

Every table stores (ln Y, x, y): luminance in the log (smooth in log T, A and log g, and positive) and CIE 1931
chromaticity (bounded). The shader reconstructs XYZ and converts it to linear sRGB; components may be negative (out of
the sRGB gamut) and are kept through accumulation (gamut mapping is the display's business).

  source table      (T, A_V, g) -> observed XYZ of a reddened blackbody per unit rest-frame luminance:
                    source_xyz(T, A, g) / Y(T, A, 1). A star (or galaxy component) of rest luminance L renders as
                    L * table(T, A, g): the source normalisation is fixed in the source frame and only the transport
                    changes it. Extinction is applied in the emitted frame (CCM89/O'Donnell, R_V = 3.1).
  population tables per world direction (equirectangular) and g: the exact shifted mixture of the unresolved stellar
                    population (all twelve types, their temperature spreads and every distance shell's extinction),
                    divided by its rest luminance. The diffuse map's own rest luminance (full resolution) multiplies it.
                    A second table holds the resolved stars of the mean map (V <= v_lim, outside the explicit set).
  blackbody table   T -> absolute luminance (cd m^-2) and chromaticity of a blackbody surface (the disk models).
  disk profile      the Page-Thorne (Novikov-Thorne, Schwarzschild) flux profile with zero torque at r = 6, as T / T_max.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from . import spectral as S

CACHE = Path(__file__).resolve().parents[1] / "renders" / "cache" / "spectral"

# Domains (the film's measured ranges with margin; LIGHT-01/01 section 7): sky g 0.38-8.22, disk g 0.39-6.48.
G_RANGE = (0.25, 12.0)
T_RANGE = (2000.0, 60000.0)
A_RANGE = (0.0, 8.0)
SOURCE_SHAPE = (64, 33, 256)         # T, A, g (LIGHT-01/01: p99 0.38%, max 1.2% in Y over the film domain)
POP_SHAPE = (256, 128, 64)           # lon, lat, g (LIGHT-01/01: g interpolation max 1.1% in Y)
BB_RANGE = (300.0, 3.0e8)
BB_SAMPLES = 2048
LN_Y_FLOOR = -80.0


def _encode(xyz):
    y = np.maximum(xyz[..., 1], 1e-300)
    s = np.sum(xyz, -1)
    s = np.where(s > 0, s, 1.0)
    out = np.stack([np.maximum(np.log(y), LN_Y_FLOOR), xyz[..., 0] / s, xyz[..., 1] / s], -1)
    out[..., 1:] = np.where((xyz[..., 1] > 0)[..., None], out[..., 1:], 1.0 / 3.0)
    return out


def decode(table):
    """(ln Y, x, y) -> XYZ (the shader's reconstruction, for validation)."""
    ln_y, x, y = table[..., 0], table[..., 1], table[..., 2]
    Y = np.exp(ln_y)
    return np.stack([x / y * Y, Y, (1 - x - y) / y * Y], -1)


def nodes(lo, hi, n, log=True):
    return np.geomspace(lo, hi, n) if log else np.linspace(lo, hi, n)


def source_table(shape=SOURCE_SHAPE):
    nt, na, ng = shape
    t = nodes(*T_RANGE, nt)
    a = nodes(*A_RANGE, na, log=False)
    g = nodes(*G_RANGE, ng)
    T, A, Gg = np.meshgrid(t, a, g, indexing="ij")
    rest = S.source_xyz(T[:, :, :1], A[:, :, :1], 1.0)[..., 1]
    out = np.zeros(shape + (3,))
    for k in range(ng):
        out[:, :, k] = S.source_xyz(T[:, :, k], A[:, :, k], Gg[:, :, k]) / rest[:, :, 0, None]
    return _encode(out).astype(np.float32), (t, a, g)


def source_axes(shape=SOURCE_SHAPE):
    return nodes(*T_RANGE, shape[0]), nodes(*A_RANGE, shape[1], log=False), nodes(*G_RANGE, shape[2])


def cached_source(shape=SOURCE_SHAPE):
    return cached("source-%dx%dx%d-v1" % shape, lambda: source_table(shape)[0])


def blackbody_table(n=BB_SAMPLES):
    t = nodes(*BB_RANGE, n)
    lam = S.grid(1.0)
    xyz = S.xyz(lam, S.planck_lam(lam, t[:, None])) * S.KM        # Y in cd m^-2
    return _encode(xyz).astype(np.float32), t


# --------------------------------------------------------------------------------------- the disk's flux profile
def page_thorne_flux(r, r_in=6.0):
    """Novikov-Thorne / Page-Thorne flux F(r) for Schwarzschild (M = 1, Mdot = 1), zero torque at r_in:
    F = -Mdot / (4 pi sqrt(-g)) * Omega_r / (E - Omega L)^2 * int_{r_in}^{r} (E - Omega L) L_r dr, sqrt(-g) = r
    (equatorial plane). E, L, Omega of circular geodesics; computed by quadrature."""
    r = np.atleast_1d(np.asarray(r, np.float64))

    def E(x): return (1 - 2 / x) / np.sqrt(1 - 3 / x)
    def L(x): return np.sqrt(x) / np.sqrt(1 - 3 / x)
    def Om(x): return x ** -1.5
    out = np.zeros_like(r)
    for i, ri in enumerate(r):
        if ri <= r_in:
            continue
        x = np.linspace(r_in, ri, 4001)
        # dL/dr for L = sqrt(r) / sqrt(1 - 3/r) = r / sqrt(r - 3): (r - 6) / (2 (r - 3)^1.5)
        lr = (x - 6) / (2 * (x - 3) ** 1.5)
        integ = np.trapezoid((E(x) - Om(x) * L(x)) * lr, x)
        om_r = -1.5 * ri ** -2.5
        out[i] = -1 / (4 * np.pi * ri) * om_r / (E(ri) - Om(ri) * L(ri)) ** 2 * integ
    return out


def newtonian_flux(r, r_in=6.0):
    """The legacy profile (black_hole.frag): r^-3 (1 - sqrt(r_in / r)), up to a constant."""
    r = np.asarray(r, np.float64)
    return np.where(r > r_in, r ** -3 * (1 - np.sqrt(r_in / r)), 0.0)


def temperature_profile(n=64, r_lo=6.0, r_hi=19.0, model="page-thorne"):
    """T(r) / T_max on n samples over [r_lo, r_hi] (T proportional to F^(1/4))."""
    r = np.linspace(r_lo, r_hi, n)
    f = page_thorne_flux(r) if model == "page-thorne" else newtonian_flux(r)
    t = np.maximum(f, 0) ** 0.25
    return (t / t.max()).astype(np.float32), r


# --------------------------------------------------------------------------------------- population tables
@dataclass
class Grids:
    t: np.ndarray
    a: np.ndarray
    g: np.ndarray


def population_grids(n_t=48, a_max=60.0, n_a=241, n_g=POP_SHAPE[2]):
    return Grids(nodes(*T_RANGE, n_t), np.linspace(0, a_max, n_a), nodes(*G_RANGE, n_g))


def mixture_basis(grids: Grids):
    """S[t, a, g, xyz]: source_xyz on the population grids (unreddened-Y normalisation, the weights' units)."""
    out = np.zeros((grids.t.size, grids.a.size, grids.g.size, 3))
    T, A = np.meshgrid(grids.t, grids.a, indexing="ij")
    for k, g in enumerate(grids.g):
        out[:, :, k] = S.source_xyz(T, A, g)
    return out


def _bin_weights(values, axis_nodes, log=False):
    """Linear interpolation weights of values onto nodes: (index0, w0, index1, w1)."""
    v = np.log(values) if log else values
    n = np.log(axis_nodes) if log else axis_nodes
    f = np.clip(np.interp(v, n, np.arange(n.size)), 0, n.size - 1 - 1e-9)
    i0 = f.astype(int)
    w1 = f - i0
    return i0, 1 - w1, i0 + 1, w1


def equirect_directions(w, h):
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
    lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    lo, la = np.meshgrid(lon, lat)
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)   # world frame


def diffuse_weights(model, d_gal, v_lim=11.0, grids: Grids | None = None, n_shell=160, s_max=30000.0, spread_nodes=3):
    """Unreddened-luminance weights of the unresolved population (stars fainter than v_lim) on the (T, A) grid for
    galactic directions d_gal (n, 3): (n, n_t, n_a). The same model functions and shells as sky_model.generate_v2's
    analytic faint integral (its Gaussian magnitude tail, per-shell extinction)."""
    from .sky_model import normal_cdf
    grids = grids or population_grids()
    shells = np.geomspace(1.0, s_max, n_shell + 1)
    s_mid = np.sqrt(shells[:-1] * shells[1:])
    ds = np.diff(shells)
    vol = s_mid ** 2 * ds
    mu = 5 * np.log10(s_mid / 10.0)
    xs, ws = np.polynomial.hermite_e.hermegauss(spread_nodes)
    ws = ws / ws.sum()
    out = np.zeros((d_gal.shape[0], grids.t.size, grids.a.size))
    dr = d_gal[:, None, :]
    dust = model.dust_density(dr, s_mid[None, :])
    a_edge = np.concatenate([np.zeros((d_gal.shape[0], 1)), np.cumsum(dust * ds[None, :], 1)], 1)
    a_mid = 0.5 * (a_edge[:, :-1] + a_edge[:, 1:])
    ia0, wa0, ia1, wa1 = _bin_weights(np.minimum(a_mid, grids.a[-1]), grids.a)
    rows = np.arange(d_gal.shape[0])[:, None].repeat(n_shell, 1)
    for t in model.types:
        dens = model.density(t, dr, s_mid[None, :]) * vol[None, :]
        c = 0.4 * math.log(10) * t.sigma
        mean_l = 10 ** (-0.4 * t.mv) * math.exp(0.5 * c * c)
        m_cut = v_lim - mu[None, :] - a_mid
        frac = 1 - normal_cdf((m_cut - t.mv + c * t.sigma) / t.sigma)
        lum = dens * mean_l * 10 ** (-0.4 * mu)[None, :] * frac
        for x, w in zip(xs, ws):
            teff = t.teff * math.exp(t.log_teff_sigma * math.log(10) * x)
            it0, wt0, it1, wt1 = _bin_weights(np.array([teff]), grids.t, log=True)
            for it, wt in ((it0[0], wt0[0]), (it1[0], wt1[0])):
                if wt <= 0:
                    continue
                for ia, wa in ((ia0, wa0), (ia1, wa1)):
                    np.add.at(out, (rows, np.full_like(rows, it), ia), lum * w * wt * wa)
    return out


def _interp_source(table, axes, teff, av, g):
    """Trilinear interpolation of the source table (as the GPU does) at (teff, av, g) arrays -> XYZ."""
    t, a, gg = axes
    idx, frac = [], []
    for ax, v, lg in ((t, teff, True), (a, av, False), (gg, g, True)):
        x = np.log(v) if lg else v
        n = np.log(ax) if lg else ax
        f = np.clip(np.interp(x, n, np.arange(n.size)), 0, n.size - 1 - 1e-9)
        i0 = f.astype(int)
        idx.append(i0)
        frac.append(f - i0)
    out = 0.0
    for da in (0, 1):
        for db in (0, 1):
            for dc in (0, 1):
                w = (frac[0] if da else 1 - frac[0]) * (frac[1] if db else 1 - frac[1]) * (frac[2] if dc else 1 - frac[2])
                out = out + w[..., None] * table[idx[0] + da, idx[1] + db, idx[2] + dc]
    return decode(out)


def mean_population(d_world, lum, teff, av, source, axes, shape=POP_SHAPE, smooth=1, chunk=50000):
    """The mean map's population table from its stars (rest luminance lum, T, A per star): per equirectangular texel
    the summed observed XYZ at each g node (stars interpolated through the source table) over the summed rest
    luminance; neighbouring texels pooled (smooth = radius in texels)."""
    w, h, n_g = shape
    g_nodes = nodes(*G_RANGE, n_g)
    lon = np.arctan2(d_world[:, 0], -d_world[:, 2])
    lat = np.arcsin(np.clip(d_world[:, 1], -1, 1))
    j = np.clip(((lon / (2 * np.pi) + 0.5) * w).astype(int), 0, w - 1)
    i = np.clip(((0.5 - lat / np.pi) * h).astype(int), 0, h - 1)
    acc = np.zeros((h * w, n_g, 3))
    rest = np.zeros(h * w)
    cell = i * w + j
    np.add.at(rest, cell, lum)
    tt = np.clip(teff, *T_RANGE)
    aa = np.clip(av, *A_RANGE)
    for s0 in range(0, lum.size, chunk):
        sl = slice(s0, s0 + chunk)
        for k, g in enumerate(g_nodes):
            xyz = _interp_source(source, axes, tt[sl], aa[sl], np.full(tt[sl].size, g)) * lum[sl, None]
            np.add.at(acc[:, k, :], cell[sl], xyz)
    acc = acc.reshape(h, w, n_g, 3)
    rest = rest.reshape(h, w)
    if smooth:
        a2, r2 = np.zeros_like(acc), np.zeros_like(rest)
        for di in range(-smooth, smooth + 1):
            for dj in range(-smooth, smooth + 1):
                a2 += np.roll(np.roll(acc, dj, 1), di, 0)
                r2 += np.roll(np.roll(rest, dj, 1), di, 0)
        acc, rest = a2, r2
    out = _encode(acc / np.where(rest > 0, rest, 1.0)[..., None, None])
    out[rest <= 0] = np.array([0.0, 1 / 3, 1 / 3])
    return out.astype(np.float32)


def diffuse_population(model, frame, v_lim, grids: Grids, basis, shape=POP_SHAPE, chunk=1024, progress=None):
    """The unresolved population table: per texel the exact mixture's observed XYZ at each g node over its rest Y."""
    w, h, n_g = shape
    d_world = equirect_directions(w, h).reshape(-1, 3)
    d_gal = d_world @ frame                      # world = galactic @ frame.T
    T, A = np.meshgrid(grids.t, grids.a, indexing="ij")
    rest_basis = S.source_xyz(T, A, 1.0).reshape(-1, 3)[:, 1]
    flat_b = basis.reshape(-1, n_g * 3)
    out = np.zeros((d_gal.shape[0], n_g, 3), np.float32)
    for s0 in range(0, d_gal.shape[0], chunk):
        wts = diffuse_weights(model, d_gal[s0:s0 + chunk], v_lim=v_lim, grids=grids).reshape(-1, flat_b.shape[0])
        xyz = (wts @ flat_b).reshape(-1, n_g, 3)
        rest = wts @ rest_basis
        enc = _encode(xyz / np.where(rest > 0, rest, 1.0)[:, None, None])
        enc[rest <= 0] = np.array([0.0, 1 / 3, 1 / 3])
        out[s0:s0 + chunk] = enc
        if progress and (s0 // chunk) % 8 == 0:
            progress(f"spectral: diffuse {s0}/{d_gal.shape[0]}")
    return out.reshape(h, w, n_g, 3)


def build_population_tables(settings, d_world, lum, teff, av, frame, progress=print):
    """Both population tables for a sky (cached by the settings' key and the table configuration)."""
    from .sky_model import SkyModel
    key = hashlib.sha256(repr((settings.key(), POP_SHAPE, T_RANGE, A_RANGE, G_RANGE, SOURCE_SHAPE, "v2")).encode()).hexdigest()[:16]
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"population-{key}.npz"
    if path.exists():
        z = np.load(path)
        return z["diffuse"], z["mean"]
    grids = population_grids(n_g=POP_SHAPE[2])
    progress("spectral: basis")
    basis = mixture_basis(grids)
    model = SkyModel(settings.galaxy, seed=settings.seed)
    diffuse = diffuse_population(model, frame, settings.v_lim, grids, basis, progress=progress)
    progress("spectral: mean")
    mean = mean_population(d_world, lum, teff, av, cached_source(), source_axes())
    np.savez_compressed(path, diffuse=diffuse, mean=mean)
    return diffuse, mean


# --------------------------------------------------------------------------------------- packing for the records
def pack_t_a(teff, av):
    """T_eff (12 bits, log over T_RANGE) and A_V (12 bits over A_RANGE) packed into one float32 holding an exact
    integer < 2^24: q_A * 4096 + q_T. Resolution: 0.083% in T, 0.002 mag in A_V."""
    lt = (np.log(np.clip(teff, *T_RANGE)) - math.log(T_RANGE[0])) / math.log(T_RANGE[1] / T_RANGE[0])
    qt = np.round(lt * 4095).astype(np.int64)
    qa = np.round(np.clip(av, *A_RANGE) / A_RANGE[1] * 4095).astype(np.int64)
    return (qa * 4096 + qt).astype(np.float32)


def unpack_t_a(packed):
    p = np.asarray(packed).astype(np.int64)
    qt, qa = p % 4096, p // 4096
    return T_RANGE[0] * (T_RANGE[1] / T_RANGE[0]) ** (qt / 4095), qa / 4095 * A_RANGE[1]


# --------------------------------------------------------------------------------------- textures
class SpectralTextures:
    """GPU textures and uniforms of the spectral tables. Units: 26 source, 27 diffuse, 28 mean, 29 blackbody."""
    UNITS = dict(source=26, diffuse=27, mean=28, blackbody=29)

    def __init__(self, ctx, source=None, diffuse=None, mean=None, blackbody=None):
        import moderngl
        self.textures = {}

        def tex3d(arr):
            return np.ascontiguousarray(arr, np.float32)

        if source is not None:
            nt, na, ng, _ = source.shape
            data = tex3d(source).transpose(2, 1, 0, 3)        # (g, A, T, 4): T fastest
            t = ctx.texture3d((nt, na, ng), 3, np.ascontiguousarray(data).tobytes(), dtype="f4")
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = t.repeat_z = False
            self.textures["source"] = t
        for name, arr in (("diffuse", diffuse), ("mean", mean)):
            if arr is None:
                continue
            h, w, ng2, _ = arr.shape
            data = tex3d(arr).transpose(2, 0, 1, 3)           # (g, lat, lon, 4): lon fastest
            tt = ctx.texture3d((w, h, ng2), 3, np.ascontiguousarray(data).tobytes(), dtype="f4")
            tt.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tt.repeat_x = True
            tt.repeat_y = tt.repeat_z = False
            self.textures[name] = tt
        if blackbody is not None:
            b = np.ascontiguousarray(blackbody, np.float32)
            tb = ctx.texture((b.shape[0], 1), 3, b.tobytes(), dtype="f4")
            tb.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tb.repeat_x = tb.repeat_y = False
            self.textures["blackbody"] = tb

    def bind(self, program):
        names = dict(source="spec_source_lut", diffuse="spec_pop_diffuse", mean="spec_pop_mean", blackbody="spec_bb_lut")
        for k, tex in self.textures.items():
            tex.use(location=self.UNITS[k])
            if names[k] in program:
                program[names[k]].value = self.UNITS[k]
        values = dict(spec_ln_t=(math.log(T_RANGE[0]), math.log(T_RANGE[1])), spec_a_max=A_RANGE[1],
                      spec_ln_g=(math.log(G_RANGE[0]), math.log(G_RANGE[1])),
                      spec_ln_bb=(math.log(BB_RANGE[0]), math.log(BB_RANGE[1])))
        for k, v in values.items():
            if k in program:
                program[k].value = v

    def nbytes(self):
        out = {}
        for k, t in self.textures.items():
            dims = t.size if hasattr(t, "size") else (t.width, t.height)
            n = 1
            for d in dims:
                n *= d
            out[k] = n * 12
        return out

    def release(self):
        for t in self.textures.values():
            t.release()
        self.textures.clear()


def cached(name, builder):
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{name}.npy"
    if path.exists():
        return np.load(path)
    arr = builder()
    np.save(path, arr)
    return arr


# --------------------------------------------------------------------------------------- the disk models (D1-D3)
LEGACY_MODULATION_MEAN = 0.3934      # flow.py: the legacy texture modulation's mean (D0's flux normalisation)


def _smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def legacy_rest_luminance(r):
    """D0 (the accepted flow disk) rest-frame luminance at radius r for a mean field (modulation at its mean): the
    palette's emitted Y (fixed by the legacy temperature-like index) times 4 x the Newtonian flux profile."""
    x = np.asarray(r, np.float64) / 6.0
    flux = np.where(x > 1, x ** -3 * (1 - x ** -0.5), 0.0) / 0.0566528
    t = flux ** 0.25
    cool, warm, hot = np.array([0.95, 0.16, 0.025]), np.array([1.0, 0.45, 0.10]), np.array([0.91, 0.94, 1.0])
    spec = cool + _smoothstep(0.40, 0.81, t)[..., None] * (warm - cool)
    spec = spec + (_smoothstep(0.76, 1.02, t) * 0.8)[..., None] * (hot - spec)
    y = spec @ np.array([0.2126, 0.7152, 0.0722])
    return y * 4.0 * flux * LEGACY_MODULATION_MEAN


def colour_correction(t):
    """f_col(T) of Done et al. 2012 (their eqs. 1-2): 1 below 3e4 K (hydrogen neutral), (T / 3e4)^0.82 to 1e5 K, then
    (72 keV / k T)^(1/9)."""
    t = np.maximum(np.asarray(t, float), 1.0)
    hot = (8.355e8 / t) ** (1 / 9)
    return np.where(t < 3e4, 1.0, np.where(t < 1e5, np.minimum((t / 3e4) ** 0.82, hot), hot))


def disk_model_rest_luminance(r, model, t_peak, fcol=1.0):
    """D1-D3 rest-frame surface luminance (cd m^-2) at radius r for a mean field."""
    prof, rr = temperature_profile()
    t = t_peak * np.interp(r, rr, prof, left=0.0, right=0.0)
    f = (fcol if fcol > 0 else colour_correction(t)) if model == "D3" else 1.0
    lam = S.grid(1.0)
    lum = S.xyz(lam, S.planck_lam(lam, np.maximum(f * t, 1.0)[..., None]))[..., 1] * S.KM / f ** 4
    return np.where(t > 1, lum, 0.0)


def disk_scale_auto(model, t_peak, fcol=1.0, r_in=6.0, r_out=18.0):
    """The presentation constant (scene units per cd m^-2) that gives a model the same area-weighted mean rest-frame
    luminance over the annulus as D0. One constant per configuration (not per frame): the physical comparison is in
    the spectra, colours and their variation with g, which this constant does not touch."""
    r = np.linspace(r_in, r_out, 2001)
    w = r
    d0 = np.trapezoid(legacy_rest_luminance(r) * w, r)
    dk = np.trapezoid(disk_model_rest_luminance(r, model, t_peak, fcol) * w, r)
    return float(d0 / dk)


def disk_textures(ctx):
    bb = cached("blackbody-v1", lambda: blackbody_table()[0])
    return SpectralTextures(ctx, None, blackbody=bb)


def set_disk_uniforms(program, argv):
    model = argv.disk_spectral
    prof, r = temperature_profile()
    scale = argv.disk_spec_scale if argv.disk_spec_scale > 0 else disk_scale_auto(model, argv.disk_t_peak, argv.disk_fcol)
    values = dict(disk_spec_model=("D1", "D2", "D3").index(model) + 1, disk_spec_t_peak=float(argv.disk_t_peak),
                  disk_spec_fcol=float(argv.disk_fcol), disk_spec_scale=float(scale), disk_spec_tprof=[float(v) for v in prof],
                  disk_spec_r=(float(r[0]), float(r[-1])), spec_g_cap=float(getattr(argv, "spectral_g_cap", 0.0)),
                  disk_g_mode=int(getattr(argv, "disk_g_mode", 0)))
    values.update(disk_spec_power=float(getattr(argv, "disk_flux_power", 1.0)), disk_spec_limb=bool(getattr(argv, "disk_limb", False)),
                  disk_spec_norm=[1.0] * 12, disk_part_g=bool(getattr(argv, "disk_part_g", False)))
    for k, v in values.items():
        if k in program:
            program[k].value = v
    return scale


def flux_power_norm(flow, power, levels=12):
    """LIGHT-01/02: 1 / <m^p> over the annulus at each mip level of the split field (three times averaged), m the mean-one
    modulation of mapping E: with it the mean local flux equals the Page-Thorne flux at every filtering scale."""
    from .flow import TRACER_MEAN, TRACER_SD
    sigma, flux_exponent, _, share = flow.settings.parameters
    sums = np.zeros(levels)
    keep = flow.time
    for t in (0.0, 60.0, 180.0):
        flow.update(t, force=True)
        last = 1.0
        for lv in range(levels):
            if flow.settings.size >> lv >= 32:
                b = flow.read_split(lv)
                n = b.shape[0]
                c = ((np.arange(n) + 0.5) / n - 0.5) * flow.extent
                r = np.hypot(c[None], c[:, None])
                q = (r > flow.radii[0] + 0.3) & (r < flow.radii[1] - 0.5)
                m = (1 - share) * np.exp(sigma * flux_exponent * (b[..., 0][q] - TRACER_MEAN) / TRACER_SD) / flow.split_norm[0] \
                    + share * np.maximum(b[..., 1][q], 0) / flow.split_norm[1]
                last = float((m ** power).mean())
            sums[lv] += last / 3
    if keep is not None:
        flow.update(keep, force=True)
    return [float(v) for v in 1.0 / sums]
