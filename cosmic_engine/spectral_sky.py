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
G_NODES = np.geomspace(*G_RANGE, 320)                                   # basis nodes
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
    return _cached("type-basis-v2", build)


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


def linear_basis(weights, basis, k=12, extra=None, iterations=40):
    """The k basis functions that best span a set of mixtures (rows of weights over the basis components) and extra
    spectra (n, g, 3), in relative error over the film's g: columns are scaled per g between the mean and the faintest
    spectrum, and rows are re-weighted toward the worst. Returns b (k, g, 3) and the projection P (components, k):
    a = weights @ P."""
    rng = np.random.default_rng(0)
    ng = G_NODES.size
    comp = basis.reshape(-1, ng * 3)
    i = rng.choice(len(weights), min(6000, len(weights)), replace=False)
    m = weights[i].astype(float) @ comp
    if extra is not None:
        m = np.concatenate([m, extra.reshape(-1, ng * 3)])
    g1 = int(np.abs(np.log(G_NODES)).argmin())
    m = m / m[:, g1 * 3 + 1][:, None]
    ly = np.log(m.reshape(-1, ng, 3)[..., 1])
    scale = np.exp(0.5 * (ly.mean(0) + ly.min(0))).repeat(3)
    z, y = m / scale, np.exp(ly)
    film = (G_NODES > 0.36) & (G_NODES < 8.7)
    w, best = np.ones(len(z)), (np.inf, None)
    for _ in range(iterations):
        v = np.linalg.svd(z * w[:, None], full_matrices=False)[2][:k]
        e = np.abs((z @ v.T @ v - z).reshape(-1, ng, 3)[..., 1] * scale[1::3] / y)[:, film].max(1)
        q = float(np.percentile(e, 99.5))
        if q < best[0]:
            best = (q, v)
        w *= np.clip(e / np.median(e), 0.2, 8.0) ** 0.35
        w /= w.mean()
    v = best[1]
    return (v * scale).reshape(k, ng, 3), (comp / scale) @ v.T


# ------------------------------------------------------------------------------------------ the source table
T_RANGE, A_MAX = (2000.0, 60000.0), 8.0
N_A, N_G = 33, 256
# Uneven temperature nodes: cool-star spectra change steeply between 3,200 and 3,800 K, and the class floors and the model
# grids' own temperatures there must fall on nodes. Records store the column coordinate, not the temperature.
T_NODES = np.concatenate([np.geomspace(T_RANGE[0], 3200, 8)[:-1], np.linspace(3200, 3800, 25)[:-1], np.geomspace(3800, T_RANGE[1], 65)])
N_T = T_NODES.size
COMPOSITES = ("disk", "young", "bulge")          # extra table columns: the galaxies' composite populations
COMPOSITE_TARGET = dict(disk=5200.0, young=11000.0, bulge=4300.0)     # the accepted rest-frame colours (K)


def source_nodes():
    return T_NODES, np.linspace(0, A_MAX, N_A), np.geomspace(*G_RANGE, N_G)


def composite(name):
    """A galaxy component as a population: weights (rest Y), classes and temperatures. Old stars (the model's bulge mix)
    plus young stars (O, B, A and supergiants at their solar-neighbourhood densities), in the proportion whose rest
    chromaticity is closest to the accepted component's blackbody colour."""
    from .sky_model import TYPES
    parts = []
    for j, t in enumerate(TYPES):
        cls = int(AT.TYPE_CLASS[j])
        lum = 10 ** (-0.4 * t.mv) * math.exp(0.5 * (0.4 * math.log(10) * t.sigma) ** 2)
        young = t.name in ("O", "B early", "B late", "A", "supergiant")
        T, p = AT.temperature_nodes(t, cls)
        parts += [(0.0 if young else t.bulge * lum * p, t.density * lum * p if young else 0.0, cls, x) for x in T]
    q = np.array(parts)
    c, T = q[:, 2].astype(int), q[:, 3]
    x = AT.source_xyz(c, T, 0.0, 1.0)
    old, new = q[:, 0] / q[:, 0].sum(), q[:, 1] / q[:, 1].sum()
    f = np.linspace(0, 1, 401)
    mix = np.outer(1 - f, old @ x) + np.outer(f, new @ x)
    i = int(S.delta_uv(mix, S.source_xyz(COMPOSITE_TARGET[name], 0.0, 1.0)[None]).argmin())
    w = (1 - f[i]) * old + f[i] * new
    keep = w > 0
    return w[keep], c[keep], T[keep], float(f[i])


def source_table():
    """(3 N_T + 3, N_A, N_G, 3) of (ln Y, x, y) per unit rest luminance: the classes' temperature columns side by side,
    then the composites."""
    from .spectral_gpu import _encode

    def build():
        t, a, g = source_nodes()
        out = np.zeros((3 * N_T + 3, N_A, N_G, 3))
        A, Gm = np.meshgrid(a, g, indexing="ij")
        for c in range(3):
            for i, T1 in enumerate(AT.spectral_teff(np.full(N_T, c), t)):
                out[c * N_T + i] = AT.source_xyz(c, T1, A, Gm, LAW, S.grid(2.0))
        for j, n in enumerate(COMPOSITES):
            w, c, T, _ = composite(n)
            for k in range(len(w)):
                out[3 * N_T + j] += w[k] * AT.source_xyz(int(c[k]), T[k], A, Gm, LAW, S.grid(2.0))
        lg = np.log(g)
        ly = np.log(out[..., 1])
        i = int(np.searchsorted(lg, 0.0)) - 1
        f = -lg[i] / (lg[i + 1] - lg[i])
        rest = np.exp((1 - f) * ly[:, :, i] + f * ly[:, :, i + 1])       # Y = 1 at g = 1 as the GPU interpolates it
        return _encode(out / rest[:, :, None, None]).astype(np.float32)
    return _cached(f"source-v3-{N_T}x{N_A}x{N_G}", build)


def lookup(cls, teff, av, g, table=None):
    """The GPU's trilinear lookup (CPU emulation): observed XYZ per unit rest luminance. cls >= 3: composites."""
    from .spectral_gpu import decode
    table = source_table() if table is None else table
    t, a, gn = source_nodes()
    cls, teff, av, g = np.broadcast_arrays(cls, teff, av, g)
    ft = np.clip(np.interp(np.log(teff), np.log(t), np.arange(N_T)), 0, N_T - 1 - 1e-9)
    comp = cls >= 3
    col = np.where(comp, 3 * N_T + cls - 3, cls * N_T + ft.astype(int))
    wt = np.where(comp, 0.0, ft - ft.astype(int))
    fa = np.clip(av / A_MAX * (N_A - 1), 0, N_A - 1 - 1e-9)
    fg = np.clip(np.interp(np.log(g), np.log(gn), np.arange(N_G)), 0, N_G - 1 - 1e-9)
    ia, ig = fa.astype(int), fg.astype(int)
    wa, wg = fa - ia, fg - ig
    out = 0.0
    for i, w1 in ((0, 1 - wt), (1, wt)):
        for j, w2 in ((0, 1 - wa), (1, wa)):
            for k, w3 in ((0, 1 - wg), (1, wg)):
                out = out + (w1 * w2 * w3)[..., None] * table[np.minimum(col + i, 3 * N_T + 2), ia + j, ig + k]
    return decode(out)


def pack(cls, teff, av):
    """Record code: q_A (10 bits over 8 mag) * 2^14 + class (2 bits) * 2^12 + q_T (12 bits over the temperature columns,
    linear in ln T between nodes): an exact integer in float32."""
    col = np.interp(np.log(AT.spectral_teff(cls, teff)), np.log(T_NODES), np.arange(N_T))
    qt = np.round(col / (N_T - 1) * 4095).astype(np.int64)
    qa = np.round(np.clip(av, 0, A_MAX) / A_MAX * 1023).astype(np.int64)
    return (qa * 16384 + np.asarray(cls, np.int64) * 4096 + qt).astype(np.float32)


def unpack(code):
    c = np.asarray(code).astype(np.int64)
    t = np.exp(np.interp((c & 4095) / 4095 * (N_T - 1), np.arange(N_T), np.log(T_NODES)))
    return (c >> 12) & 3, t, (c >> 14) / 1023 * A_MAX


# ------------------------------------------------------------------------------------------ coefficient maps
K = 12
FACE = 512


def star_spectra(cls, teff, av):
    """(n, g nodes, 3) observed XYZ per unit rest luminance, from the source table (as the GPU evaluates stars)."""
    cls, teff, av = np.broadcast_arrays(np.atleast_1d(cls), np.atleast_1d(teff), np.atleast_1d(av))
    return lookup(cls[:, None], teff[:, None], av[:, None], G_NODES[None, :])


def star_coefficients(cls, teff, av, projector):
    """Basis coefficients per unit rest luminance, interpolated from a (class, T, A) grid of projected spectra."""
    t, a = T_NODES, np.linspace(0, A_MAX, 41)
    grid = np.zeros((3, t.size, a.size, projector.shape[1]))
    for c in range(3):
        for i, T1 in enumerate(t):
            grid[c, i] = star_spectra(np.full(a.size, c), np.full(a.size, max(T1, AT.T_FLOOR[c])), a).reshape(a.size, -1) @ projector
    ft = np.clip(np.interp(np.log(AT.spectral_teff(cls, teff)), np.log(t), np.arange(t.size)), 0, t.size - 1 - 1e-9)
    fa = np.clip(av / A_MAX * (a.size - 1), 0, a.size - 1 - 1e-9)
    i, j = ft.astype(int), fa.astype(int)
    u, v = (ft - i)[:, None], (fa - j)[:, None]
    return (1 - u) * ((1 - v) * grid[cls, i, j] + v * grid[cls, i, j + 1]) + u * ((1 - v) * grid[cls, i + 1, j] + v * grid[cls, i + 1, j + 1])


def build_maps(settings, model_npz, candidates_npz, frame, scale, explicit, progress=print):
    """The coefficient maps in world-frame cube maps (6, FACE, FACE, K), radiance linear, and their bases.
    diffuse: the generator's faint map (its rest luminance per pixel, the analytic mixture's spectrum) plus every candidate
             fainter than v_lim, at its own pixel with its own class, temperature and extinction;
    mean:    the resolved stars outside the explicit set, binned as SKY-01/02's mean map.
    explicit: boolean over the resolved catalogue (the explicitly evaluated stars)."""
    from . import sky_catalogue as SC, sky_model as SM
    key = hashlib.sha256(repr((settings.key(), K, FACE, N_T, N_A, N_G, LAW, AT.T_FLOOR.tolist(), int(explicit.sum()), "maps-v1")).encode()).hexdigest()[:14]

    def build():
        basis = type_basis()
        model = SM.SkyModel(settings.galaxy, seed=settings.seed)
        c = np.load(candidates_npz)
        h, w = c["faint"].shape[:2]
        b, l = (0.5 - (np.arange(h) + 0.5) / h) * np.pi, (np.arange(w) + 0.5) / w * 2 * np.pi
        l, b = np.meshgrid(l, b)
        d = np.stack([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)], -1).reshape(-1, 3)
        rng = np.random.default_rng(1)
        pick = np.concatenate([rng.choice(len(d), 3000, replace=False), rng.choice(np.nonzero(np.abs(d[:, 2]) < 0.1)[0], 3000, replace=False)])
        # The faint integral stops at the candidate cutoff (v_cand); the candidates carry the rest.
        ws = mixture_weights(model, d[pick], settings.v_cand)
        m = np.load(model_npz)
        cls, keep = AT.TYPE_CLASS[m["kind"]], ~explicit
        lum = (m["rgb"] @ SC.LUMA)[keep]
        ck, tk, ak = cls[keep], m["teff"][keep], m["av"][keep]
        # Mean-map training rows: sums of stars over random sky patches of several sizes.
        sd = m["direction"][keep]
        rows = []
        order = np.argsort(sd[:, 2])
        for n in (30, 300, 3000):
            for s in rng.choice(len(sd) - n, 400):
                i = order[s:s + n]
                rows.append(i)
        progress("linear basis (diffuse)")
        bd, pd = linear_basis(ws, basis, K)
        progress("linear basis (mean)")
        tg, ag = np.concatenate([np.linspace(2000, 3800, 24), np.geomspace(3900, T_RANGE[1], 40)]), np.linspace(0, A_MAX, 17)
        cell = ck * 64 * 17 + np.clip(np.round(np.interp(np.log(AT.spectral_teff(ck, tk)), np.log(tg), np.arange(64))).astype(int), 0, 63) * 17 + np.round(ak / A_MAX * 16).astype(int)
        uc, inv = np.unique(cell, return_inverse=True)
        sp = star_spectra(uc // (64 * 17), np.maximum(tg[(uc // 17) % 64], AT.T_FLOOR[uc // (64 * 17)]), ag[uc % 17]).reshape(len(uc), G_NODES.size, 3)
        patch = np.zeros((len(rows), len(uc)), np.float32)
        for r, i in enumerate(rows):
            np.add.at(patch[r], inv[i], lum[i])
        bm, _ = linear_basis(patch, sp, K)

        def projector(bk, train):
            # Least squares of any spectrum on the basis, in the relative metric of the training spectra.
            ng = G_NODES.size
            y = train.reshape(-1, ng, 3)[..., 1]
            sc = np.exp(np.log(np.maximum(y, 1e-30) / np.maximum(y[:, [int(np.abs(np.log(G_NODES)).argmin())]], 1e-30)).mean(0)).repeat(3)
            q = bk.reshape(K, -1) / sc
            return (np.linalg.pinv(q.T) / sc).T, sc
        Pm, _ = projector(bm, patch @ sp.reshape(len(uc), -1))
        Pd, _ = projector(bd, ws[:2000] @ basis.reshape(-1, G_NODES.size * 3))
        comp = (basis.reshape(-1, G_NODES.size * 3) @ Pd).astype(np.float32)
        yc = at_g(basis, 1.0).reshape(-1, 3)[:, 1].astype(np.float32)
        a = np.zeros((h * w, K))
        fy = (c["faint"] @ SC.LUMA).reshape(-1)
        for s in range(0, len(d), 16384):
            q = mixture_weights(model, d[s:s + 16384], settings.v_cand)
            a[s:s + 16384] = (q @ comp) * (fy[s:s + 16384] / np.maximum(q @ yc, 1e-300))[:, None]
        progress("diffuse: faint integral done")
        v = c["v"]
        moved = v > settings.v_lim
        cl, ct, ca = AT.TYPE_CLASS[c["kind"][moved]], c["teff"][moved], c["av"][moved]
        px, cf = c["pixel"][moved], (c["rgb"][moved] @ SC.LUMA)
        flat = px[:, 0] * w + px[:, 1]
        fl = cf / c["omega"][px[:, 0]]
        for s in range(0, len(cl), 400000):
            e = star_coefficients(cl[s:s + 400000], ct[s:s + 400000], ca[s:s + 400000], Pd) * fl[s:s + 400000, None]
            for k in range(K):
                a[:, k] += np.bincount(flat[s:s + 400000], e[:, k], h * w)
        progress("diffuse: candidates done")
        dif = SC._resample_equirect_to_cube(a.reshape(h, w, K), FACE, frame) * scale
        e = star_coefficients(ck, tk, ak, Pm) * lum[:, None] * scale
        f, sc, tc, ma = SC.cube_face_coords(sd @ frame.T)
        i = np.clip(((sc / ma) * 0.5 + 0.5) * FACE, 0, FACE - 1).astype(int)
        j = np.clip(((tc / ma) * 0.5 + 0.5) * FACE, 0, FACE - 1).astype(int)
        t = f * FACE * FACE + j * FACE + i
        mean = np.stack([np.bincount(t, e[:, k], 6 * FACE * FACE) for k in range(K)], -1).reshape(6, FACE, FACE, K)
        mean /= SC.cube_texel_solid_angle(FACE)[None, :, :, None]
        return dict(diffuse=dif.astype(np.float32), mean=mean.astype(np.float32), basis_diffuse=bd.astype(np.float32), basis_mean=bm.astype(np.float32))
    p = CACHE / f"maps-{key}-{hashlib.sha256(AT.LIBRARY.read_bytes()).hexdigest()[:8]}.npz"
    if not p.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        np.savez(p, **build())
    z = np.load(p)
    return {k: z[k] for k in z.files}


# ------------------------------------------------------------------------------------------ textures
class SkyTextures:
    """GPU assets: the source table (unit 26), both bases (25) and the coefficient cubes, three RGBA16F each and mip-mapped
    (linear in radiance): diffuse on 19, 27, 28 and mean on 20, 24, 30. Unit 29 stays the disk's blackbody table."""
    SOURCE, BASIS = 26, 25
    DIFFUSE, MEAN = (19, 27, 28), (20, 24, 30)

    def __init__(self, ctx, data):
        import moderngl
        self.textures = {}
        tab = data["source"]
        nt, na, ng, _ = tab.shape
        t = ctx.texture3d((nt, na, ng), 3, np.ascontiguousarray(tab.transpose(2, 1, 0, 3), np.float32).tobytes(), dtype="f4")
        t.filter = (moderngl.LINEAR, moderngl.LINEAR)
        t.repeat_x = t.repeat_y = t.repeat_z = False
        self.textures["source"] = t
        # Each basis function is scaled to unit maximum coefficient so the half-float cubes use their range evenly.
        rows, self.scales = [], {}
        for name in ("diffuse", "mean"):
            a = data[name]
            k = np.abs(a).reshape(-1, K).max(0) / 1024.0
            k[k == 0] = 1.0
            self.scales[name] = k
            rows.append(data["basis_" + name] * k[:, None, None])
            for i in range(3):
                q = (a[..., 4 * i:4 * i + 4] / k[4 * i:4 * i + 4]).astype("f2")
                c = ctx.texture_cube((a.shape[1], a.shape[1]), 4, np.ascontiguousarray(q).tobytes(), dtype="f2")
                c.build_mipmaps()
                c.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
                self.textures[f"{name}{i}"] = c
        b = np.ascontiguousarray(S.to_srgb(np.concatenate(rows)), np.float32)          # (24, g, 3), linear sRGB
        self.textures["basis"] = ctx.texture((b.shape[1], b.shape[0]), 3, b.tobytes(), dtype="f4")
        self.textures["basis"].filter = (moderngl.LINEAR, moderngl.LINEAR)       # along ln g; rows are read at their centres
        self.textures["basis"].repeat_x = self.textures["basis"].repeat_y = False

    def bind(self, program):
        units = dict(source=self.SOURCE, basis=self.BASIS, **{f"diffuse{i}": u for i, u in enumerate(self.DIFFUSE)}, **{f"mean{i}": u for i, u in enumerate(self.MEAN)})
        names = dict(source="spec_source_lut", basis="sky_basis_tex", **{f"{n}{i}": f"sky_{n}_k{i}" for n in ("diffuse", "mean") for i in range(3)})
        for k, t in self.textures.items():
            t.use(location=units[k])
            if names[k] in program:
                program[names[k]].value = units[k]
        for k, v in dict(spec_a_max=A_MAX, spec_ln_g=(math.log(G_RANGE[0]), math.log(G_RANGE[1])), spec_columns=N_T).items():
            if k in program:
                program[k].value = v

    def nbytes(self):
        out = {}
        for k, t in self.textures.items():
            n = 1
            for d in t.size:
                n *= d
            out[k] = int(n * 12) if k in ("source", "basis") else int(n * 6 * 8 * 4 / 3)
        return out

    def release(self):
        for t in self.textures.values():
            t.release()
        self.textures.clear()
