"""JOURNEY-01/01 (experimental, disk_extent > 0): the extended disk's outer material, in nested radial domains.

The accepted 6-18 r_g field and its filtered thermal material (disk_material.py) are kept unchanged as the inner domain. Beyond
them, up to three nested domains cover the disk out to disk_extent:

    D1 16-54 r_g, D2 48-162 r_g, D3 144-486 r_g       (each a factor of about 3.4 in radius, overlapping its neighbour)

Each is the same procedural generator (the field's settings, its own seed) on its own disk-plane texture of side
disk_domain_size spanning 2.08 times its outer radius, as the inner field spans 2.08 x 18 r_g. The D09 morphology draws its
filaments at a scale proportional to the local radius (scale r/10 in flow_morphology_indexed.glsl), so the domains continue the
inner disk's statistics rather than stretching its texture; the pattern speed keeps the inner reference (1.4 (6/r)^1.5 per unit
of material time: FLOW_OMEGA_REF 6). Each domain has its own filtered thermal material, normalised to the Page-Thorne ring flux
by its own radial mean-flux cubic, so blending two domains across their overlap (in ln r, on the filtered radiance responses,
which are linear in radiance) preserves the mean flux.

Scene side (black_hole.frag, DISK_DOMAINS): the domains' response maps on units 13-15 (26-30 belong to the spectral sky; a
sampler of another type sharing a unit makes every draw fail, so bind() refuses any configuration where that would happen); coverage out to disk_extent with the
outer-edge ramp of disk_outer_edge ("taper": the accepted 1.8 r_g ramp; "sharp": none beyond the pixel footprint); beyond
18 r_g the effective temperature comes from a 128-sample Page-Thorne table in ln r (the accepted 64-sample table on 6-19 r_g
clamps beyond 19 r_g and stays in use inside 18 r_g). Everything here is compiled only with disk_extent > 0.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

DOMAINS = ((16.0, 54.0), (48.0, 162.0), (144.0, 486.0))
UNITS = (13, 14, 15)    # free in the line-emission disk modes (13-14 serve only xgt orbit tables, 15 two-pass flags)
INNER = (6.0, 18.0)
TABLE = 128
# JOURNEY-01/02 "cool" basis (tools/journey02_nodes.py): per-domain response nodes (K) and the constant of s = 1 / (1 + T / T_s).
# D1 never falls below the accepted nodes' range; D2 and D3 trade the accepted 16,000 K coverage for observed T to 1,500 K.
HOT = 1.0e8
COOL_BASIS = (((3500.0, 6000.0, 16000.0, HOT), 3000.0), ((2200.0, 3500.0, 14000.0, HOT), 2000.0), ((1500.0, 2500.0, 6000.0, HOT), 1500.0))
COOL_T_MIN = 450.0                # end of the extended slope tables (the accepted table ends at 1,200 K)
COOL_SLOPE = (1.0, 60.0)


def cool_slope_tables():
    """(slope over a uniform axis in 1/T to 1/450 K, 1/T over a uniform axis in the slope 1 to 60), TABLE samples each. In the
    Wien limit the slope is linear in 1/T, so 128 linear segments suffice (tests/test_journey02.py)."""
    from .disk_material import slope
    fine = np.linspace(0, 1 / 400.0, 8192)
    b = np.maximum.accumulate(np.maximum(slope(1 / np.maximum(fine, 1e-9)), 1.0))
    return (np.interp(np.linspace(0, 1 / COOL_T_MIN, TABLE), fine, b).astype(np.float32),
            np.interp(np.linspace(*COOL_SLOPE, TABLE), b, fine).astype(np.float32))


def values(text, cast=float):
    return [cast(v) for v in str(text or "").split(",") if v.strip()]


def scaled_morphology(settings, factor):
    """Overrides that multiply every filament length of the r/10 law by `factor` (row height, cell size, width, half-length and the
    population domains), leaving angles, lifetimes, populations and filling factor unchanged."""
    p = settings.filaments
    out = []
    for level in (0, 1):
        out += [("rows", level, 0, p["rows"][level][0] * factor), ("rows", level, 1, float(round(p["rows"][level][1] / factor))),
                ("shape", level, 0, p["shape"][level][0] * factor), ("shape", level, 1, p["shape"][level][1] * factor)]
    if "domain" in p:
        out.append(("domain", 0, p["domain"][0] * factor))
    return tuple(settings.morph) + tuple(out)


def domains_for(extent: float, smooth=()):
    """The domains needed for an extended disk (each clipped to the extent). smooth: the fade to the mean response; an extent past
    the last domain is allowed once the material has faded inside it."""
    if extent <= INNER[1]:
        raise ValueError("disk_extent must exceed the inner disk's 18 r_g")
    if extent > DOMAINS[-1][1] and not (smooth and smooth[1] <= DOMAINS[-1][1]):
        raise ValueError(f"disk_extent beyond {DOMAINS[-1][1]} r_g needs another domain")
    return [(a, b) for a, b in DOMAINS if a < extent]     # never clipped: every candidate radius sees the same outer material


def outer_profile(extent: float):
    """T(r) / T_max on TABLE samples uniform in ln r over [18, extent], normalised as spectral_gpu.temperature_profile (by the
    maximum of its 64-sample table on 6-19 r_g), so the two tables agree at 18 r_g."""
    from .spectral_gpu import page_thorne_flux, temperature_profile
    r = np.exp(np.linspace(math.log(INNER[1]), math.log(extent), TABLE))
    ref = np.linspace(6.0, 19.0, 64)
    t_max = np.maximum(page_thorne_flux(ref), 0).max() ** 0.25
    return (np.maximum(page_thorne_flux(r), 0) ** 0.25 / t_max).astype(np.float32), r


def joins(radii, fraction=1.0):
    """(start, end) radii of the transitions between consecutive outer domains: the overlap, narrowed about its centre in ln r."""
    out = []
    for (_, b), (a, _) in zip(radii, radii[1:]):
        centre, half = 0.5 * math.log(a * b), 0.5 * fraction * math.log(b / a)
        out.append((math.exp(centre - half), math.exp(centre + half)) if fraction != 1.0 else (a, b))
    return out


def outer_smooth(argv):
    """(start, end) radii of the fade to the mean response (JOURNEY-01/03), or () when off."""
    v = values(getattr(argv, "disk_outer_smooth", ""))
    if v and (len(v) != 2 or not DOMAINS[-1][0] <= v[0] < v[1] or getattr(argv, "disk_domain_basis", "accepted") != "cool" or argv.disk_extent <= DOMAINS[-1][0]):
        raise ValueError("disk_outer_smooth is 'start,end' inside the last domain, with disk_domain_basis=cool")
    return tuple(v)


def scene_defines(argv) -> str:
    """Defines and uniforms prepended to the scene shader (before lens_disk.glsl uses them)."""
    smooth = outer_smooth(argv)
    n = len(domains_for(argv.disk_extent, smooth))
    ramp = "disk_ext_ramp"
    return ("#define DISK_DOMAINS\n" f"#define DISK_DOMAIN_COUNT {n}\n"
            "uniform float disk_ext_outer;\nuniform float disk_ext_ramp;\n"
            f"#define DISK_OUTER_RAMP {ramp}\n#define DISK_COVER_OUTER disk_ext_outer\n"
            + ("#define DISK_DOMAIN_COOL\n" if getattr(argv, "disk_domain_basis", "accepted") == "cool" else "")
            + ("#define DISK_OUTER_SMOOTH\n" if smooth else ""))


def crop_domain(field, material, side: int, support: float) -> None:
    """JOURNEY-01/04: keep only the central side x side texels of a calibrated domain. The generator's coordinate of texel centre
    (i + 1/2) / n - 1/2 times the extent is unchanged bit for bit when n and the extent shrink by the same power of two, so the
    field, its records, calibration, normalisation and texel stay those of the full texture; a mip cell of the crop is a mip cell
    of the full texture while the cells divide the margin. Only filtering that reaches past the crop's edge differs (the crop
    clamps there, the full texture has more material)."""
    n = field.settings.size
    if side >= n or side & (side - 1) or side < 256:
        raise ValueError(f"disk_domain_crop needs a power of two from 256 to below the domain's size {n}")
    extent = field.texel * side
    if 0.5 * extent < 1.2 * support:
        raise ValueError(f"disk_domain_crop: {side} texels reach {0.5 * extent:.0f} r_g; the disk needs {support:.0f} r_g and a filter margin")
    context = field.context
    for owner, name, components in ((field, "texture", field.components), (material, "map", 4)):
        old = getattr(owner, name)
        new = context.texture((side, side), components, dtype="f2")
        new.repeat_x = new.repeat_y = False
        new.filter, new.anisotropy = old.filter, old.anisotropy
        owner.framebuffer.release()
        old.release()
        setattr(owner, name, new)
        owner.framebuffer = context.framebuffer(color_attachments=[new])
        owner.time = None
    field.settings, field.extent = replace(field.settings, size=side), extent
    field._set("flow_side", float(side))
    field._set("flow_extent", extent)
    material.uniforms.update(side=float(side), extent=extent)


class DiskDomains:
    def __init__(self, context, vertex_shader, inner_flow, argv):
        from .disk_material import DiskMaterial
        from .flow import FlowField
        self.extent = float(argv.disk_extent)
        self.edge = argv.disk_outer_edge
        self.smooth = outer_smooth(argv)
        self.ramp = float(getattr(argv, "disk_outer_ramp", 0.0)) or (1.8 if self.edge == "taper" else 1e-3)
        self.fields, self.materials = [], []
        sizes = values(getattr(argv, "disk_domain_sizes", ""), int)
        scales, limits = values(getattr(argv, "disk_domain_scales", "")), values(getattr(argv, "disk_domain_limits", ""))
        self.blend = float(getattr(argv, "disk_domain_blend", 1.0))
        if not 0 < self.blend <= 1:
            raise ValueError("disk_domain_blend is a fraction of the overlap, 0 < f <= 1")
        self.cool = getattr(argv, "disk_domain_basis", "accepted") == "cool"
        prefilter = float(getattr(argv, "disk_domain_prefilter", 0.0) or 0.0)
        for k, (a, b) in enumerate(domains_for(self.extent, self.smooth)):
            size = sizes[k] if k < len(sizes) else int(argv.disk_domain_size)
            settings = replace(inner_flow.settings, size=size, seed=inner_flow.settings.seed + 1009 * (k + 1))
            if k < len(scales) and scales[k] != 1.0:
                settings = replace(settings, morph=scaled_morphology(settings, scales[k]))
            field = FlowField(context, vertex_shader, settings, a, b, omega_reference=6.0, prefilter=prefilter or None)
            field.texture.anisotropy = inner_flow.texture.anisotropy
            material = DiskMaterial(context, vertex_shader, field, argv.disk_spectral, argv.disk_t_peak, argv.disk_flux_power,
                                    limits[k] if k < len(limits) else argv.disk_flux_limit, argv.disk_fcol,
                                    **({"nodes": COOL_BASIS[k][0]} if self.cool else {}))
            material.map.anisotropy = inner_flow.texture.anisotropy
            self.fields.append(field)
            self.materials.append(material)
        for k, side in enumerate(values(getattr(argv, "disk_domain_crop", ""), int)):
            if side:
                if self.smooth or k >= len(self.fields):
                    raise ValueError("disk_domain_crop: an unknown domain, or combined with disk_outer_smooth")
                crop_domain(self.fields[k], self.materials[k], side, min(self.extent, self.fields[k].radii[1]))
        self.profile, self.profile_r = outer_profile(self.extent)
        self.slopes = cool_slope_tables() if self.cool else None
        self.time = None
        self.times = None               # SCIENCE-01/01: per-domain slices (disk_delay.py); None: every domain at the inner field's time
        self.checked = False
        self.outer_mean = self._ring_mean() if self.smooth else None

    def _ring_mean(self):
        """The last domain's response averaged over 200-486 r_g at material time 0 (a fixed time, so that every process and segment uses
        the same numbers). The map's corners lie outside the annulus: its smallest mip level is not this mean."""
        self.update(0.0)
        field, texture = self.fields[-1], self.materials[-1].map
        n = texture.size[0]
        data = np.frombuffer(texture.read(alignment=1), np.float16).reshape(n, n, 4).astype(np.float64)
        x = ((np.arange(n) + 0.5) / n - 0.5) * field.extent
        r = np.hypot(x[None], x[:, None])
        on = (r > 200.0) & (r < field.radii[1])
        weight = 1.0 / r[on] ** 2                          # equal weight per ln r: each ring counts alike
        return tuple(float(v) for v in (data[on] * weight[:, None]).sum(0) / weight.sum())

    def update(self, time: float) -> None:
        times = self.times or (time,) * len(self.fields)
        if self.time == (self.times or time):
            return
        for field, material, t in zip(self.fields, self.materials, times):
            field.update(t, tiles=4)
            material.update(field)
        self.time = self.times or time

    def bind(self, program) -> None:
        settings = {"disk_ext_outer": self.extent, "disk_ext_ramp": self.ramp,
                  "disk_ext_lnr": (math.log(INNER[1]), math.log(self.extent)), "disk_ext_tprof": [float(v) for v in self.profile]}
        for k, (field, material) in enumerate(zip(self.fields, self.materials)):
            material.map.use(location=UNITS[k])
            settings.update({f"disk_dom_map{k}": UNITS[k], f"disk_dom_extent{k}": field.extent, f"disk_dom_texel{k}": field.texel,
                           f"disk_dom_radii{k}": tuple(map(float, field.radii))})
            if self.cool:
                nodes, scale = COOL_BASIS[k]
                settings.update({f"disk_dom_nodes{k}": tuple(1 / (1 + t / scale) for t in nodes), f"disk_dom_tscale{k}": scale})
        if self.smooth:
            settings["disk_outer_smooth"] = tuple(math.log(v) for v in self.smooth)
            settings["disk_outer_mean"] = self.outer_mean
        if self.blend != 1.0 and not self.cool:
            raise ValueError("disk_domain_blend needs disk_domain_basis=cool")
        if self.cool:
            for k, join in enumerate(joins([f.radii for f in self.fields], self.blend)):
                settings[f"disk_dom_join{k}"] = tuple(map(float, join))
            settings.update(disk_ext_slope=[float(v) for v in self.slopes[0]], disk_ext_inverse=[float(v) for v in self.slopes[1]],
                            disk_ext_axes=(1 / COOL_T_MIN, *COOL_SLOPE))
        for name, value in settings.items():
            if name in program:
                program[name].value = value
        if not self.checked:
            self.check_units(program)
            self.checked = True

    @staticmethod
    def check_units(program) -> None:
        """No other active sampler may use the domains' units."""
        samplers = (0x8B5E, 0x8DD2, 0x8DCA, 0x8B60, 0x8DCF, 0x8DC1, 0x8DD7, 0x9108, 0x8DD4, 0x8DC5)
        for name in program:
            member = program[name]
            if name.startswith("disk_dom_map") or not hasattr(member, "gl_type") or member.gl_type not in samplers:
                continue
            if member.value in UNITS:
                raise RuntimeError(f"sampler {name} shares texture unit {member.value} with the extended disk's domains")

    def nbytes(self) -> int:
        """Texture memory of the domains (field and response maps with mip chains; index textures excluded)."""
        total = 0
        for field, material in zip(self.fields, self.materials):
            n = field.settings.size
            total += int(n * n * (field.components * 2 + 4 * 2) * 4 / 3)
        return total

    def release(self) -> None:
        for material in self.materials:
            material.release()
        for field in self.fields:
            field.release()
        self.fields, self.materials = [], []
