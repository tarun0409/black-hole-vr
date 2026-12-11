"""SKY-01: GPU assets of the population-model sky (shaders/sky_catalogue.glsl), built from cosmic_engine.sky_model.

build() returns SkyAssets (numpy): star records sorted into equi-angular cube cells, the cell table, the unresolved
light and the resolved stars' mean radiance as GL-convention cube maps, the extended sources, and the presentation
scale. The model catalogue is cached (renders/cache/sky/, not tracked) by a key of every parameter.
SkyAssets.upload() creates the textures on a moderngl context; bind() binds them at SKY_UNIT .. SKY_UNIT + 4 and
sets the uniforms. Texture units: 0-3 field and blackbody, 4-12 the D09 field records and index, 13-14 the
RING-01/03 orbit table, 15 the LENS-01/03 flags, 16-20 the sky.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from pathlib import Path

import numpy as np

from . import sky_model as SM

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "renders" / "cache" / "sky"
SKY_UNIT = 16
MODELS = ("s0", "sky01", "sky01-geo", "sky02", "sky02-geo", "sky02g", "sky02g-geo")
SCALE_MEAN_LUMINANCE = 0.00264     # S0's all-sky mean luminance (SKY-01/01 audit): exposure parity with S0
LUMA = np.array([0.2126, 0.7152, 0.0722])


@dataclass(frozen=True)
class SkySettings:
    seed: int = 7
    v_lim: float = 11.0
    cell_n: int = 256
    diffuse_face: int = 1024
    mean_face: int = 512
    centre_angle_deg: float = 40.0       # galactic centre from the black hole's direction, within the plane
    sources: tuple = ()                   # extended sources (dicts), see default_sources()
    galaxy: SM.Galaxy = SM.Galaxy()
    # SKY-01/02: 1 is SKY-01/01's generator (coarse-voxel selection, per-star line of sight, separate fine unresolved
    # grid; a star pushed beyond the limit is dropped); 2 is sky_model.generate_v2 + split (one grid, one threshold,
    # exact transfer of every candidate fainter than v_lim into the unresolved map).
    accounting: int = 1
    v_cand: float = 12.5
    # SKY-01/02 extended sources: 1 is SKY-01/01's smooth disk + bulge (default_sources); 2 the structured galaxies
    # (galaxy_sources_v2: physical size, distance, inclination, Freeman-law surface brightness, arms, dust, knots).
    galaxy_model: int = 1
    gal_inclination_deg: float = 70.0
    gal_scale_kpc: float = 3.2
    gal_distance_kpc: float = 400.0
    gal_offset_deg: float = 18.0          # from the black hole's direction, toward the south galactic pole
    gal_side: float = 1.0                 # +1 toward the south galactic pole (SKY-01/01's side), -1 toward the north
    # SKY-01/02 hybrid stellar integration: the bright_n most luminous stars are also indexed in a coarse cube
    # (bright_cells per face) and evaluated explicitly where the cell probes give out; the mean map then holds the
    # other stars only. 0 keeps SKY-01/01's mean-only fallback.
    bright_n: int = 0
    bright_cells: int = 32
    # SKY-01/02 presentation: the artistic sky-to-disk radiance ratio (SKY_GAIN shaders). Not an observer exposure and
    # not part of the population; 1 is the S0 mean-luminance parity. Not in the cache key.
    sky_gain: float = 1.0
    # SKY-01/03 experiment P1: radiative significance threshold epsilon for the hybrid walk (SKY_SIGNIFICANCE shaders);
    # 0 disables (the exact hybrid). Not in the cache key.
    significance: float = 0.0
    # LIGHT-01/01 experiment: spectral transport (SKY_SPECTRAL shaders): records pack T_eff and A_V, and the population
    # tables are built. Not in the cache key (the catalogue is the same).
    spectral: bool = False
    # LIGHT-01/02: the source spectra of a spectral sky: "blackbody" (LIGHT-01/01) or "atmosphere" (stellar atmospheres by
    # luminosity class, temperature floors, linear coefficient maps: cosmic_engine/spectral_sky.py). Not in the cache key.
    source_spectra: str = "blackbody"

    def key(self) -> str:
        data = dict(seed=self.seed, v_lim=self.v_lim, galaxy=asdict(self.galaxy),
                    types=[asdict(t) for t in SM.TYPES], grid=(256, 512, 160, 512, 1024), version=1)
        if self.accounting != 1:                       # (the SKY-01/01 key is unchanged)
            data.update(accounting=self.accounting, v_cand=self.v_cand, grid=(512, 1024, 160))
        return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()[:16]


def galactic_frame(centre_angle_deg: float = 40.0) -> np.ndarray:
    """Columns: galactic x (toward the centre), y, z (north) in world coordinates. The galactic north pole is S0's
    band normal; the centre lies in the plane centre_angle_deg from the black hole's direction (-z)."""
    north = np.array([0.28, 0.92, 0.18]); north /= np.linalg.norm(north)
    bh = np.array([0.0, 0.0, -1.0])
    c = bh - (bh @ north) * north; c /= np.linalg.norm(c)
    side = np.cross(north, c)
    a = np.radians(centre_angle_deg)
    centre = np.cos(a) * c + np.sin(a) * side
    return np.stack([centre, np.cross(north, centre), north], 1)


# --- cube-map geometry (identical to sky_catalogue.glsl and the GL cube-map convention) ----------------------
def cube_face_coords(d):
    """GL face index and (sc, tc, ma) for unit vectors d (N, 3)."""
    a = np.abs(d)
    face = np.where((a[:, 0] >= a[:, 1]) & (a[:, 0] >= a[:, 2]), np.where(d[:, 0] > 0, 0, 1),
                    np.where(a[:, 1] >= a[:, 2], np.where(d[:, 1] > 0, 2, 3), np.where(d[:, 2] > 0, 4, 5)))
    sc = np.select([face == 0, face == 1, face == 2, face == 3, face == 4], [-d[:, 2], d[:, 2], d[:, 0], d[:, 0], d[:, 0]], -d[:, 0])
    tc = np.select([face == 0, face == 1, face == 2, face == 3, face == 4], [-d[:, 1], -d[:, 1], d[:, 2], -d[:, 2], -d[:, 1]], -d[:, 1])
    ma = np.select([face < 2, face < 4], [a[:, 0], a[:, 1]], a[:, 2])
    return face, sc, tc, ma


def star_cells(d, n):
    face, sc, tc, ma = cube_face_coords(d)
    u = np.arctan(sc / ma) * (4 / np.pi); v = np.arctan(tc / ma) * (4 / np.pi)
    i = np.clip(np.floor((u * 0.5 + 0.5) * n), 0, n - 1).astype(np.int64)
    j = np.clip(np.floor((v * 0.5 + 0.5) * n), 0, n - 1).astype(np.int64)
    return face * n * n + j * n + i                          # row-major in the (n, 6n) table: row face*n + j


def cube_directions(size):
    """Unit vectors at the texel centres of a GL cube map (6, size, size, 3), rows t = 0 .. 1 (first row t = 0)."""
    s = (np.arange(size) + 0.5) / size * 2 - 1
    sc, tc = np.meshgrid(s, s, indexing="xy")                # tc varies along rows
    one = np.ones_like(sc)
    faces = [np.stack([one, -tc, -sc], -1), np.stack([-one, -tc, sc], -1), np.stack([sc, one, tc], -1),
             np.stack([sc, -one, -tc], -1), np.stack([sc, -tc, one], -1), np.stack([-sc, -tc, -one], -1)]
    out = np.stack(faces)
    return out / np.linalg.norm(out, axis=-1, keepdims=True)


def cube_texel_solid_angle(size):
    s = np.arange(size + 1) / size * 2 - 1
    x, y = np.meshgrid(s, s, indexing="xy")
    f = np.arctan2(x * y, np.sqrt(x * x + y * y + 1))
    return (f[1:, 1:] - f[:-1, 1:] - f[1:, :-1] + f[:-1, :-1])     # (size, size), same on every face


def default_sources(frame, local_sky=None):
    """Extended sources (S5): a neighbouring spiral galaxy seen at about 70 degrees inclination (disk scale length
    0.45 deg, visible over about 3 deg) with a small dwarf companion. Placed 18 degrees from the black hole's
    direction toward the south galactic pole (galactic latitude about -28 deg, clear of the dusty plane, where real
    background galaxies are hidden), so the hole lenses it during the approach. Surface brightness is set relative to
    the local sky background (local_sky, luminance): disk centre 2.5x, bulge at its effective radius 6x."""
    bh = np.array([0.0, 0.0, -1.0])
    north = frame[:, 2]
    south = -north - (-north @ bh) * bh; south /= np.linalg.norm(south)
    a = np.radians(18.0)
    centre = np.cos(a) * bh + np.sin(a) * south
    major = np.cross(centre, north); major /= np.linalg.norm(major)
    rot = np.radians(35)
    minor = np.cross(centre, major)
    major = np.cos(rot) * major + np.sin(rot) * minor
    off = np.cross(centre, major)
    c2 = np.cos(np.radians(2.4)) * centre + np.sin(np.radians(2.4)) * off
    c2 /= np.linalg.norm(c2)
    m2 = np.cross(c2, north); m2 /= np.linalg.norm(m2)
    sky = 0.0008 if local_sky is None else float(local_sky)
    disk = np.array([0.93, 0.97, 1.08]); bulge = np.array([1.12, 0.98, 0.80])     # luminance 1 (Rec.709 weights)
    disk /= disk @ LUMA; bulge /= bulge @ LUMA
    return (
        dict(name="neighbour spiral", centre=centre, major=major, disk_scale_deg=0.45, axis_ratio=0.34,
             bulge_re_deg=0.09, disk_sb=tuple(2.5 * sky * disk), bulge_sb=tuple(6.0 * sky * bulge)),
        dict(name="dwarf companion", centre=c2, major=m2, disk_scale_deg=0.08, axis_ratio=0.75,
             bulge_re_deg=0.03, disk_sb=tuple(0.8 * sky * disk), bulge_sb=tuple(0.8 * sky * bulge)),
    )


@dataclass
class SkyAssets:
    settings: SkySettings
    pos: np.ndarray            # (rows, width, 4) float32
    rgb: np.ndarray
    cells: np.ndarray          # (6n, n, 2) uint32
    diffuse: np.ndarray        # (6, D, D, 3) float32
    mean: np.ndarray           # (6, M, M, 3) float32
    sources: tuple
    scale: float
    stats: dict = field(default_factory=dict)
    textures: dict = field(default_factory=dict)
    psf: float = 0.0           # presentation PSF sigma, radians (0: pixel integration only)
    solo: int = -1             # diagnostic: render only this record
    force_mean: bool = False   # diagnostic: the resolved mean everywhere
    gain: float = 1.0          # SKY-01/02 artistic sky-to-disk ratio (SKY_GAIN shaders only)
    bright_mean: np.ndarray | None = None   # SKY-01/03 P1: (6, M, M, 3) mean radiance of the explicit set
    bright_max: np.ndarray | None = None    # SKY-01/03 P1: (192, 63) R32F atlas, max luminance flux per cube texel, 6 levels
    significance: float = 0.0               # SKY-01/03 P1: epsilon (SKY_SIGNIFICANCE shaders only)
    spectral: dict | None = None            # LIGHT-01/01: source and population tables, galaxy spectral uniforms

    def upload(self, ctx):
        import moderngl
        h, w, _ = self.pos.shape
        t = self.textures
        t["pos"] = ctx.texture((w, h), 4, self.pos.tobytes(), dtype="f4")
        t["rgb"] = ctx.texture((w, h), 4, self.rgb.tobytes(), dtype="f4")
        n = self.settings.cell_n
        t["cells"] = ctx.texture((n, 6 * n), 2, self.cells.tobytes(), dtype="u4")
        for k in ("pos", "rgb", "cells"):
            t[k].filter = (moderngl.NEAREST, moderngl.NEAREST)
        for name, data in (("diffuse", self.diffuse), ("mean", self.mean)) + ((("mean_bright", self.bright_mean),) if self.bright_mean is not None else ()):
            size = data.shape[1]
            rgba = np.concatenate([data, np.zeros(data.shape[:-1] + (1,), np.float32)], -1).astype("f2")
            cube = ctx.texture_cube((size, size), 4, rgba.tobytes(), dtype="f2")
            cube.build_mipmaps()
            cube.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
            t[name] = cube
        ctx.enable_direct(0x884F)                 # GL_TEXTURE_CUBE_MAP_SEAMLESS
        if getattr(self, "bright", None) is not None:
            bp, br, bc = self.bright
            t["bright_pos"] = ctx.texture((bp.shape[1], bp.shape[0]), 4, bp.tobytes(), dtype="f4")
            t["bright_rgb"] = ctx.texture((br.shape[1], br.shape[0]), 4, br.tobytes(), dtype="f4")
            t["bright_cells"] = ctx.texture((bc.shape[1], bc.shape[0]), 2, bc.tobytes(), dtype="u4")
            for k in ("bright_pos", "bright_rgb", "bright_cells"):
                t[k].filter = (moderngl.NEAREST, moderngl.NEAREST)
        if self.spectral is not None and "basis_mean" in self.spectral:
            from .spectral_sky import SkyTextures
            t["spectral"] = SkyTextures(ctx, self.spectral)
        elif self.spectral is not None:
            from .spectral_gpu import SpectralTextures
            t["spectral"] = SpectralTextures(ctx, self.spectral["source"], self.spectral["diffuse"], self.spectral["mean"])
        if self.bright_max is not None:
            bm = np.ascontiguousarray(self.bright_max, np.float32)
            t["bright_max"] = ctx.texture((bm.shape[1], bm.shape[0]), 1, bm.tobytes(), dtype="f4")
            t["bright_max"].filter = (moderngl.NEAREST, moderngl.NEAREST)
        return self

    def bind(self, program):
        t = self.textures
        for k, unit in (("pos", 0), ("rgb", 1), ("cells", 2), ("diffuse", 3), ("mean", 4)):
            t[k].use(location=SKY_UNIT + unit)
        if "bright_pos" in t:
            for k, unit in (("bright_pos", 5), ("bright_rgb", 6), ("bright_cells", 7)):
                t[k].use(location=SKY_UNIT + unit)
            for k, v in dict(sky_bright_pos=SKY_UNIT + 5, sky_bright_rgb=SKY_UNIT + 6, sky_bright_cells=SKY_UNIT + 7,
                             sky_bright_n=self.settings.bright_cells, sky_bright_width=self.bright[0].shape[1]).items():
                if k in program:
                    program[k].value = v
        if "mean_bright" in t:
            t["mean_bright"].use(location=SKY_UNIT + 8)
            t["bright_max"].use(location=SKY_UNIT + 9)
            for k, v in dict(sky_mean_bright=SKY_UNIT + 8, sky_bright_max=SKY_UNIT + 9, sky_sig_eps=float(self.significance)).items():
                if k in program:
                    program[k].value = v
        values = dict(sky_star_pos=SKY_UNIT, sky_star_rgb=SKY_UNIT + 1, sky_cells=SKY_UNIT + 2, sky_diffuse=SKY_UNIT + 3,
                      sky_mean=SKY_UNIT + 4, sky_cell_n=self.settings.cell_n, sky_rec_width=self.pos.shape[1],
                      sky_mean_texel=float(np.pi / 2 / self.mean.shape[1]), sky_psf=self.psf, sky_sources=len(self.sources),
                      sky_solo=self.solo, sky_force_mean=self.force_mean, sky_gain=float(self.gain))
        for k, v in values.items():
            if k in program:
                program[k].value = v
        if "spectral" in t:
            t["spectral"].bind(program)
            if "sky_gal_spec" in program:
                gal = list(self.spectral["galaxy"][:4])
                program["sky_gal_spec"].value = gal + [(5800.0, 5800.0, 5800.0, 0.0)] * (4 - len(gal))
        if self.sources and self.sources[0].get("model") == 2:
            if "sky_gal" in program:
                program["sky_gal"].value = pack_galaxies(self.sources)
            return
        # Uniform arrays are written whole (moderngl exposes them by their bare names), padded to 4.
        src = list(self.sources[:4])
        arrays = {"sky_src_centre": [tuple(map(float, s["centre"])) for s in src],
                  "sky_src_major": [tuple(map(float, s["major"])) for s in src],
                  "sky_src_shape": [(float(np.radians(s["disk_scale_deg"])), float(s["axis_ratio"]),
                                     float(np.radians(s["bulge_re_deg"])), 0.0) for s in src],
                  "sky_src_rgb": [tuple(map(float, s["disk_sb"])) for s in src],
                  "sky_src_bulge_rgb": [tuple(map(float, s["bulge_sb"])) for s in src]}
        pad = {"sky_src_shape": (1.0, 1.0, 1.0, 0.0)}
        for k, v in arrays.items():
            if k in program:
                fill = pad.get(k, (0.0, 0.0, 1.0) if k in ("sky_src_centre", "sky_src_major") else (0.0, 0.0, 0.0))
                program[k].value = v + [fill] * (4 - len(v))

    def release(self):
        for tex in self.textures.values():
            tex.release()
        self.textures.clear()

    def nbytes_spectral(self):
        return self.textures["spectral"].nbytes() if "spectral" in self.textures else {}


def model_catalogue(settings: SkySettings, progress=None):
    """The population model's catalogue and unresolved map (galactic frame), cached by the settings' key."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"model-{settings.key()}.npz"
    if not path.exists() and settings.accounting == 2:
        model = SM.SkyModel(settings.galaxy, seed=settings.seed)
        cand_path = CACHE / f"candidates-{settings.key()}.npz"
        cand, faint, extra = SM.generate_v2(model, v_cand=settings.v_cand, progress=progress)
        np.savez_compressed(cand_path, **{k: getattr(cand, k) for k in ("direction", "v", "mv", "distance", "teff", "av", "kind", "rgb", "pixel")},
                            faint=faint, expected=extra["expected"], omega=extra["omega"], dust_column_av=extra["dust_column_av"])
        keep, unresolved = SM.split(cand, faint, extra["omega"], settings.v_lim)
        np.savez_compressed(path, direction=cand.direction[keep], v=cand.v[keep], mv=cand.mv[keep], distance=cand.distance[keep],
                            teff=cand.teff[keep], av=cand.av[keep], kind=cand.kind[keep], rgb=cand.rgb[keep], diffuse=unresolved,
                            dust_column_av=extra["dust_column_av"])
    if not path.exists():
        model = SM.SkyModel(settings.galaxy, seed=settings.seed)
        cat, diffuse, extra = SM.generate(model, v_lim=settings.v_lim, n_lat=256, n_lon=512, diffuse_shape=(512, 1024),
                                          progress=progress)
        np.savez_compressed(path, direction=cat.direction, v=cat.v, mv=cat.mv, distance=cat.distance, teff=cat.teff,
                            av=cat.av, kind=cat.kind, rgb=cat.rgb, diffuse=diffuse, dust_column_av=extra["dust_column_av"])
    return dict(np.load(path))


def _resample_equirect_to_cube(eq, size, frame):
    """Bilinear lookup of a galactic equirectangular map (H, W, C) at the texel centres of a world cube map."""
    d = cube_directions(size).reshape(-1, 3) @ frame        # galactic components
    hd, wd, _ = eq.shape
    b = np.arcsin(np.clip(d[:, 2], -1, 1)); l = np.arctan2(d[:, 1], d[:, 0]) % (2 * np.pi)
    u = l / (2 * np.pi) * wd - 0.5; v = (0.5 - b / np.pi) * hd - 0.5
    u0 = np.floor(u).astype(int); v0 = np.floor(v).astype(int); fu = (u - u0)[:, None]; fv = (v - v0)[:, None]
    v0c, v1c = np.clip(v0, 0, hd - 1), np.clip(v0 + 1, 0, hd - 1)
    u0w, u1w = u0 % wd, (u0 + 1) % wd
    out = (1 - fv) * ((1 - fu) * eq[v0c, u0w] + fu * eq[v0c, u1w]) + fv * ((1 - fu) * eq[v1c, u0w] + fu * eq[v1c, u1w])
    return out.reshape(6, size, size, eq.shape[-1])


def build(settings: SkySettings = SkySettings(), progress=None, with_sources: bool = True) -> SkyAssets:
    m = model_catalogue(settings, progress)
    frame = galactic_frame(settings.centre_angle_deg)
    d = m["direction"] @ frame.T                              # world frame
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    rgb = m["rgb"]
    diffuse_eq = m["diffuse"]
    # Presentation scale: the sky's all-sky mean luminance equals S0's.
    hd = diffuse_eq.shape[0]
    lat = (0.5 - (np.arange(hd) + 0.5) / hd) * np.pi
    sa = (np.cos(lat) * (2 * np.pi / diffuse_eq.shape[1]) * (np.pi / hd))[:, None]
    total = float(((diffuse_eq @ LUMA) * sa).sum() + (rgb @ LUMA).sum())
    scale = SCALE_MEAN_LUMINANCE * 4 * np.pi / total
    rgb = rgb * scale
    lum = rgb @ LUMA
    # Records sorted by cell.
    n = settings.cell_n
    cell = star_cells(d, n)
    order = np.argsort(cell, kind="stable")
    cell, d, rgb, lum, teff = cell[order], d[order], rgb[order], lum[order], m["teff"][order]
    av = m["av"][order]
    if settings.spectral:
        # LIGHT-01/01: the record's fourth channel carries T_eff and A_V packed (spectral_gpu.pack_t_a); the legacy
        # reddened RGB stays (unused by SKY_SPECTRAL shaders), so the record layout and size are unchanged.
        # LIGHT-01/02 (atmosphere): luminosity class, temperature column and A_V (spectral_sky.pack).
        if settings.source_spectra == "atmosphere":
            from .spectral_sky import AT, pack
            packed = pack(AT.TYPE_CLASS[m["kind"][order]], teff, av)
        else:
            from .spectral_gpu import pack_t_a
            packed = pack_t_a(teff, av)
    counts = np.bincount(cell, minlength=6 * n * n)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    cells = np.stack([starts, counts], -1).astype(np.uint32).reshape(6 * n, n, 2)
    width = 4096
    rows = -(-d.shape[0] // width)
    pos = np.zeros((rows * width, 4), np.float32); pos[: d.shape[0], :3] = d; pos[: d.shape[0], 3] = lum
    rec = np.zeros((rows * width, 4), np.float32); rec[: d.shape[0], :3] = rgb
    rec[: d.shape[0], 3] = packed if settings.spectral else teff
    # Cube maps.
    diffuse = (_resample_equirect_to_cube(diffuse_eq, settings.diffuse_face, frame) * scale).astype(np.float32)
    msize = settings.mean_face
    bright = _bright_set(lum, settings.bright_n)
    face, sc, tc, ma = cube_face_coords(d[~bright])
    i = np.clip(((sc / ma) * 0.5 + 0.5) * msize, 0, msize - 1).astype(int)
    j = np.clip(((tc / ma) * 0.5 + 0.5) * msize, 0, msize - 1).astype(int)
    mean = np.zeros((6, msize, msize, 3))
    for c in range(3):
        np.add.at(mean[:, :, :, c], (face, j, i), rgb[~bright][:, c])
    mean /= cube_texel_solid_angle(msize)[None, :, :, None]
    bright_index = _bright_index(d[bright], rgb[bright], (packed if settings.spectral else teff)[bright],
                                 settings.bright_cells) if settings.bright_n else None
    # Local sky background (luminance) at the spiral's position: unresolved light plus the resolved mean.
    probe = default_sources(frame)[0]["centre"]
    f, sc_, tc_, ma_ = cube_face_coords(probe[None, :])
    di = np.clip(((sc_ / ma_) * 0.5 + 0.5) * settings.diffuse_face, 0, settings.diffuse_face - 1).astype(int)
    dj = np.clip(((tc_ / ma_) * 0.5 + 0.5) * settings.diffuse_face, 0, settings.diffuse_face - 1).astype(int)
    local = float(diffuse[f[0], dj[0], di[0]] @ LUMA) + float(mean.reshape(6, msize, msize, 3).mean((1, 2))[f[0]] @ LUMA)
    sources = tuple(default_sources(frame, local)) if with_sources else ()
    if with_sources and settings.galaxy_model == 2:
        sources = tuple(galaxy_sources_v2(settings, frame, scale, m["dust_column_av"]))
    stats = dict(stars=int(d.shape[0]), cells=6 * n * n, max_per_cell=int(counts.max()),
                 mean_per_cell=float(counts.mean()), p99_per_cell=float(np.percentile(counts, 99)),
                 scale=scale, key=settings.key(),
                 bytes=int(pos.nbytes + rec.nbytes + cells.nbytes + diffuse.size * 2 * 4 // 3 + mean.size * 2 * 4 // 3))
    assets = SkyAssets(settings, pos.reshape(rows, width, 4), rec.reshape(rows, width, 4), cells, diffuse,
                       mean.astype(np.float32), sources, scale, stats)
    assets.bright = bright_index
    assets.gain = settings.sky_gain
    if settings.spectral and settings.source_spectra == "atmosphere":
        from . import spectral_sky as Q
        explicit = np.zeros(order.size, bool)
        explicit[order[bright]] = True
        assets.spectral = dict(Q.build_maps(settings, CACHE / f"model-{settings.key()}.npz", CACHE / f"candidates-{settings.key()}.npz", frame, scale,
                                            explicit, progress=lambda m: print("spectral:", m, flush=True)), source=Q.source_table(),
                               galaxy=[(0.0, 1.0, 2.0, float(s.get("foreground_av", 0.0))) for s in sources])
    elif settings.spectral:
        assets.spectral = _spectral_tables(settings, frame, d[~bright], lum[~bright], teff[~bright], av[~bright], sources)
    if settings.bright_n and settings.significance > 0:
        assets.bright_mean, assets.bright_max = _significance_maps(d[bright], rgb[bright], msize)
        assets.significance = settings.significance
    return assets


def _spectral_tables(settings, frame, d, lum, teff, av, sources):
    """LIGHT-01/01: the source table, the diffuse and mean population tables (mean: the stars of the mean map, i.e.
    the resolved stars outside the explicit set, at their rest luminance in scene units) and the galaxies' spectral
    parameters."""
    from . import spectral_gpu as SG
    source = SG.cached_source()
    diffuse, mean = SG.build_population_tables(settings, d, lum, teff, av, frame, progress=lambda m: print(m, flush=True))
    galaxy = []
    for src in sources:
        sp = src.get("spectral", {})
        galaxy.append((float(sp.get("disk_teff", 5200.0)), float(sp.get("young_teff", 11000.0)), float(sp.get("bulge_teff", 4300.0)),
                       float(src.get("foreground_av", 0.0))))
    return dict(source=source, diffuse=diffuse, mean=mean, galaxy=galaxy)


def _significance_maps(d, rgb, msize):
    """SKY-01/03 P1: the explicit set's own mean map (binned exactly as the faint mean map, so faint + bright mean is the
    all-star mean) and an atlas of the maximum luminance flux per GL cube texel at 32, 16, 8, 4, 2, 1 texels per face
    edge (level L at columns 64 - (64 >> L), rows face * 32 + j)."""
    face, sc, tc, ma = cube_face_coords(d)
    i = np.clip(((sc / ma) * 0.5 + 0.5) * msize, 0, msize - 1).astype(int)
    j = np.clip(((tc / ma) * 0.5 + 0.5) * msize, 0, msize - 1).astype(int)
    mean = np.zeros((6, msize, msize, 3))
    for c in range(3):
        np.add.at(mean[:, :, :, c], (face, j, i), rgb[:, c])
    mean /= cube_texel_solid_angle(msize)[None, :, :, None]
    lum = rgb @ LUMA
    atlas = np.zeros((6 * 32, 63), np.float32)
    for level in range(6):
        n = 32 >> level
        off = 64 - (64 >> level)
        ii = np.clip(((sc / ma) * 0.5 + 0.5) * n, 0, n - 1).astype(int)
        jj = np.clip(((tc / ma) * 0.5 + 0.5) * n, 0, n - 1).astype(int)
        np.maximum.at(atlas, (face * 32 + jj, off + ii), lum.astype(np.float32))
    return mean.astype(np.float32), atlas


def assets_from_stars(d, rgb, teff=None, settings: SkySettings = SkySettings(), diffuse=None, sources=()) -> SkyAssets:
    """SKY-01/02 diagnostics: GPU assets for an explicit star list (world directions d (N, 3), linear-sRGB flux rgb
    (N, 3) in scene units), packed exactly as build() packs the catalogue (same cube cells, records and mean map).
    diffuse: optional (6, D, D, 3) cube map (zero by default). No presentation scale is applied."""
    d = np.asarray(d, np.float64)
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    rgb = np.asarray(rgb, np.float64)
    teff = np.full(d.shape[0], 5800.0) if teff is None else np.asarray(teff, np.float64)
    n = settings.cell_n
    cell = star_cells(d, n)
    order = np.argsort(cell, kind="stable")
    cell, d, rgb, teff = cell[order], d[order], rgb[order], teff[order]
    lum = rgb @ LUMA
    counts = np.bincount(cell, minlength=6 * n * n)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    cells = np.stack([starts, counts], -1).astype(np.uint32).reshape(6 * n, n, 2)
    width = 4096
    rows = max(1, -(-d.shape[0] // width))
    pos = np.zeros((rows * width, 4), np.float32); pos[: d.shape[0], :3] = d; pos[: d.shape[0], 3] = lum
    rec = np.zeros((rows * width, 4), np.float32); rec[: d.shape[0], :3] = rgb; rec[: d.shape[0], 3] = teff
    if diffuse is None:
        diffuse = np.zeros((6, 16, 16, 3), np.float32)
    msize = settings.mean_face
    face, sc, tc, ma = cube_face_coords(d)
    i = np.clip(((sc / ma) * 0.5 + 0.5) * msize, 0, msize - 1).astype(int)
    j = np.clip(((tc / ma) * 0.5 + 0.5) * msize, 0, msize - 1).astype(int)
    bright = _bright_set(lum, settings.bright_n)
    mean = np.zeros((6, msize, msize, 3))
    for c in range(3):
        np.add.at(mean[:, :, :, c], (face[~bright], j[~bright], i[~bright]), rgb[~bright][:, c])
    mean /= cube_texel_solid_angle(msize)[None, :, :, None]
    stats = dict(stars=int(d.shape[0]), order=order.tolist() if d.shape[0] < 100 else None)
    assets = SkyAssets(settings, pos.reshape(rows, width, 4), rec.reshape(rows, width, 4), cells, np.asarray(diffuse, np.float32),
                       mean.astype(np.float32), tuple(sources), 1.0, stats)
    assets.bright = _bright_index(d[bright], rgb[bright], teff[bright], settings.bright_cells) if settings.bright_n else None
    return assets


# Named skies (the sky_model option). sky01 is the accepted SKY-01/01 control and must not change; candidates are added
# as new names. "-geo" variants share the assets (frequency factors off in the shader).
SKY_PRESETS = {
    "sky01": SkySettings(),
    "sky02": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0),   # SKY-01/02 candidate
    # The same sky presented with the recommended developmental sky-to-disk ratio (+1.5 EV on the sky only).
    "sky02g": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0, sky_gain=2.83),
    # SKY-01/03 experiment P1: sky02g with the radiative significance criterion (shaders SKY_SIGNIFICANCE).
    "sky02p": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0, sky_gain=2.83,
                          significance=0.1),
    # LIGHT-01/01 experiments: sky02 and sky02g with spectral transport (shaders SKY_SPECTRAL).
    "sky02s": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0, spectral=True),
    "sky02gs": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0, sky_gain=2.83,
                           spectral=True),
    # LIGHT-01/02: the same skies with stellar atmospheres and linear population maps (shaders SPEC_ATMOSPHERE).
    "sky02a": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0, spectral=True,
                          source_spectra="atmosphere"),
    "sky02ga": SkySettings(accounting=2, galaxy_model=2, gal_inclination_deg=55.0, bright_n=4096, gal_side=-1.0, gal_offset_deg=35.0, sky_gain=2.83,
                           spectral=True, source_spectra="atmosphere"),
}


def preset(name: str) -> SkySettings:
    return SKY_PRESETS[name.replace("-geo", "")]


ARCSEC2_PER_SR = (180 / np.pi * 3600) ** 2          # 4.2545e10


def surface_radiance(mu_v, rgb_unit, scale, a_v=0.0, teff=None):
    """Radiance (scene units) of a surface brightness mu_v (V mag/arcsec^2) in the catalogue's photometric units
    (a star's flux has luminance 10^(-0.4 V)), times the presentation scale; rgb_unit has luminance 1; foreground
    extinction A_V of our galaxy (luminance factor 10^(-0.4 A_V), reddening by the model's extinction law)."""
    lum = 10 ** (-0.4 * mu_v) * ARCSEC2_PER_SR * scale
    rgb = np.asarray(rgb_unit, float) * lum
    if a_v > 0 and teff is not None:
        m = SM.SkyModel(seed=0, clumpy_dust=False)
        t = m.colour_table(np.array([teff]), np.array([0.0, a_v]))[0]
        rgb = rgb * (t[1] / np.maximum(t[0], 1e-30))
    return rgb


def chroma(teff):
    from .flow import blackbody_rgb
    c = blackbody_rgb(np.array([float(teff)]))[0]
    return c / (c @ LUMA)


def galaxy_sources_v2(settings, frame, scale, dust_column_galactic):
    """SKY-01/02 structured galaxies. A neighbouring spiral (disk scale length gal_scale_kpc at gal_distance_kpc, inclined
    gal_inclination_deg; Freeman-law central disk surface brightness mu_0 = 21.0 V mag/arcsec^2 (21.65 B, B - V = 0.6);
    bulge R_e = 0.35 r_d with mu_e = 20.5; two log-spiral arms with 14 deg pitch at 2 r_d) and a dwarf companion
    (scale 0.25 r_d, mu_0 = 22.8, irregular, no arms). Foreground extinction from the model's dust column toward each."""
    bh = np.array([0.0, 0.0, -1.0])
    north = frame[:, 2]
    south = -north - (-north @ bh) * bh; south /= np.linalg.norm(south)
    a = np.radians(settings.gal_offset_deg)
    centre = np.cos(a) * bh + np.sin(a) * settings.gal_side * south
    major = np.cross(centre, north); major /= np.linalg.norm(major)
    rot = np.radians(35)
    minor = np.cross(centre, major)
    major = np.cos(rot) * major + np.sin(rot) * minor
    def column(direction):
        g = direction @ frame
        b = np.arcsin(np.clip(g[2], -1, 1)); l = np.arctan2(g[1], g[0]) % (2 * np.pi)
        h, w = dust_column_galactic.shape
        return float(dust_column_galactic[min(h - 1, int((0.5 - b / np.pi) * h)), min(w - 1, int(l / (2 * np.pi) * w))])
    out = []
    specs = [("neighbour spiral", centre, major, settings.gal_inclination_deg, settings.gal_scale_kpc, settings.gal_distance_kpc,
              21.0, 20.5, 0.35, 0.75, (np.radians(14.0), np.radians(4.0), 2.0, 0.4), (0.9, 0.38, 0.9, 0.10), 0.10, 0.65, 5.0, 17.0)]
    off = np.cross(centre, major)
    c2 = np.cos(np.radians(2.4)) * centre + np.sin(np.radians(2.4)) * off; c2 /= np.linalg.norm(c2)
    m2 = np.cross(c2, north); m2 /= np.linalg.norm(m2)
    specs.append(("dwarf companion", c2, m2, 50.0, 0.25 * settings.gal_scale_kpc, settings.gal_distance_kpc,
                  22.8, 24.5, 0.5, 0.8, (np.radians(25.0), 0.0, 1.0, 0.0), (0.0, 1.0, 0.0, 0.18), 0.25, 0.4, 2.5, 29.0))
    for (name, c, mj, inc, rd_kpc, dist, mu0, mue, re_frac, qb, arms, armp, grain, young_frac, knot, seed) in specs:
        rd = rd_kpc / dist                                     # radians
        ci = np.cos(np.radians(inc))
        q = np.sqrt(ci * ci + (0.12 * np.sin(np.radians(inc))) ** 2)     # intrinsic thickness 0.12
        av = column(c)
        # Freeman's mu_0 is face-on; a transparent inclined disk is brighter by the path length 1/q (total light is
        # independent of inclination), and the dust lanes' line-of-sight optical depth grows by 1/q (capped at 4).
        disk = surface_radiance(mu0, chroma(5200.0), scale, av, 5200.0) / q
        young = surface_radiance(mu0, chroma(11000.0), scale, av, 11000.0) * young_frac / q
        armp = (armp[0], armp[1], min(armp[2] / q, 4.0), armp[3])
        bulge = surface_radiance(mue, chroma(4300.0), scale, av, 4300.0)
        out.append(dict(model=2, name=name, centre=c, major=mj, inclination_deg=inc, scale_length_kpc=rd_kpc, distance_kpc=dist,
                        scale_length_deg=float(np.degrees(rd)), axis_ratio=float(q), bulge_re_deg=float(np.degrees(re_frac * rd)),
                        bulge_axis_ratio=qb, mu0_v=mu0, mue_v=mue, foreground_av=av, arms=arms, arm_params=armp, grain=grain,
                        knot_factor=knot, seed=seed, disk_rgb=disk, young_rgb=young, bulge_rgb=bulge,
                        spectral=dict(disk_teff=5200.0, young_teff=11000.0, bulge_teff=4300.0, knots="H II emission (approximated as the young colour)"),
                        max_radius_rad=float(8.0 * rd)))
    return out


def pack_galaxies(sources):
    rows = []
    for s in list(sources)[:4]:
        rd = np.radians(s["scale_length_deg"])
        rows += [(*map(float, s["centre"]), float(np.cos(s["max_radius_rad"]))),
                 (*map(float, s["major"]), float(s["axis_ratio"])),
                 (float(rd), float(np.radians(s["bulge_re_deg"])), float(s["bulge_axis_ratio"]), float(s["seed"])),
                 tuple(map(float, s["arms"])),
                 tuple(map(float, s["arm_params"])),
                 (*map(float, s["disk_rgb"]), float(s["grain"])),
                 (*map(float, s["young_rgb"]), float(s["knot_factor"])),
                 (*map(float, s["bulge_rgb"]), 1.0)]
    rows += [(0.0, 0.0, 1.0, 2.0)] * (32 - len(rows))     # unused: cos(max radius) 2 > 1 rejects every direction
    return rows


def _bright_set(lum, n):
    """Boolean mask of the n most luminous stars (deterministic: ties broken by index)."""
    mask = np.zeros(lum.shape[0], bool)
    if n > 0:
        mask[np.argsort(-lum, kind="stable")[:min(n, lum.shape[0])]] = True
    return mask


def _bright_index(d, rgb, teff, nb):
    """The bright set sorted by coarse equi-angular cell: records (rows, 4096, 4) x 2 and the (6 nb, nb, 2) cell table."""
    cell = star_cells(d, nb)
    order = np.argsort(cell, kind="stable")
    cell, d, rgb, teff = cell[order], d[order], rgb[order], teff[order]
    counts = np.bincount(cell, minlength=6 * nb * nb)
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    cells = np.stack([starts, counts], -1).astype(np.uint32).reshape(6 * nb, nb, 2)
    width = 4096
    rows = max(1, -(-d.shape[0] // width))
    pos = np.zeros((rows * width, 4), np.float32); pos[: d.shape[0], :3] = d; pos[: d.shape[0], 3] = rgb @ LUMA
    rec = np.zeros((rows * width, 4), np.float32); rec[: d.shape[0], :3] = rgb; rec[: d.shape[0], 3] = teff
    return pos.reshape(rows, width, 4), rec.reshape(rows, width, 4), cells
