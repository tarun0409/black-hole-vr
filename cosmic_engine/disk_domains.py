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


def domains_for(extent: float):
    """The domains needed for an extended disk (each clipped to the extent)."""
    if extent <= INNER[1]:
        raise ValueError("disk_extent must exceed the inner disk's 18 r_g")
    if extent > DOMAINS[-1][1]:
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


def scene_defines(argv) -> str:
    """Defines and uniforms prepended to the scene shader (before lens_disk.glsl uses them)."""
    n = len(domains_for(argv.disk_extent))
    ramp = "disk_ext_ramp"
    return ("#define DISK_DOMAINS\n" f"#define DISK_DOMAIN_COUNT {n}\n"
            "uniform float disk_ext_outer;\nuniform float disk_ext_ramp;\n"
            f"#define DISK_OUTER_RAMP {ramp}\n#define DISK_COVER_OUTER disk_ext_outer\n")


class DiskDomains:
    def __init__(self, context, vertex_shader, inner_flow, argv):
        from .disk_material import DiskMaterial
        from .flow import FlowField
        self.extent = float(argv.disk_extent)
        self.edge = argv.disk_outer_edge
        self.fields, self.materials = [], []
        sizes = [int(v) for v in str(getattr(argv, "disk_domain_sizes", "") or "").split(",") if v.strip()]
        prefilter = float(getattr(argv, "disk_domain_prefilter", 0.0) or 0.0)
        for k, (a, b) in enumerate(domains_for(self.extent)):
            size = sizes[k] if k < len(sizes) else int(argv.disk_domain_size)
            settings = replace(inner_flow.settings, size=size, seed=inner_flow.settings.seed + 1009 * (k + 1))
            field = FlowField(context, vertex_shader, settings, a, b, omega_reference=6.0, prefilter=prefilter or None)
            field.texture.anisotropy = inner_flow.texture.anisotropy
            material = DiskMaterial(context, vertex_shader, field, argv.disk_spectral, argv.disk_t_peak, argv.disk_flux_power,
                                    argv.disk_flux_limit, argv.disk_fcol)
            material.map.anisotropy = inner_flow.texture.anisotropy
            self.fields.append(field)
            self.materials.append(material)
        self.profile, self.profile_r = outer_profile(self.extent)
        self.time = None
        self.checked = False

    def update(self, time: float) -> None:
        if self.time == time:
            return
        for field, material in zip(self.fields, self.materials):
            field.update(time, tiles=4)
            material.update(field)
        self.time = time

    def bind(self, program) -> None:
        values = {"disk_ext_outer": self.extent, "disk_ext_ramp": 1.8 if self.edge == "taper" else 1e-3,
                  "disk_ext_lnr": (math.log(INNER[1]), math.log(self.extent)), "disk_ext_tprof": [float(v) for v in self.profile]}
        for k, (field, material) in enumerate(zip(self.fields, self.materials)):
            material.map.use(location=UNITS[k])
            values.update({f"disk_dom_map{k}": UNITS[k], f"disk_dom_extent{k}": field.extent, f"disk_dom_texel{k}": field.texel,
                           f"disk_dom_radii{k}": tuple(map(float, field.radii))})
        for name, value in values.items():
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
