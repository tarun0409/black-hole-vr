"""LIGHT-01/03: the consolidated thermal material, filtered as radiance (opt-in, disk_radiance_version = 2).

One representation for every thermal model. At each texel of the D09 field, with m its mean-one modulation and p the power,

    q = m^p / (1 + m^p / X)          bounded local flux (X = disk_flux_limit; 0: unbounded),
    x = q / <q>(r)                   <q>(r): a fixed radial profile (a cubic in r fitted to ring means over 32 times of the
                                     field's long-run evolution), never recomputed per frame,
    D1: emissivity x at T_0(r);   D2: T = T_0(r) x^(1/4);   D3: as D2 with I = f^-4 B(f T), f = f_col(T) local.

The bound: in a radiation-pressure disk the one-zone thickness grows with the flux, and H/r reaches 0.1 at 10 times the mean
flux for the scenarios used; hotter patches could not sit in a thin disk. Without it 1.5% of the area carries half of D5's
energy and the disk's total flux wanders by a factor of 1.9 during the film.

Filtering: as disk_radiance.py, each texel stores its visible response at four reference temperatures, f_k = Y(spectrum seen at
T_k) / Y(B(T_k)), and the hardware averages radiance. Two changes: the nodes (3,500, 6,000, 16,000 K and the hot limit) cover
the film's range, and the colour comes from the mixture's own spectral slope. Since shifting a spectrum's temperature is
shifting its frequency, d ln Y / d ln T of the filtered response measures the slope of the mixed spectrum; the colour is that
of the blackbody with the same slope (LIGHT-01/02 used equal brightness). tools/light03_mixture.py has the errors.
"""
from __future__ import annotations

import hashlib
import json
import math
from importlib.resources import files
from pathlib import Path

import numpy as np

from . import spectral as S
from .disk_radiance import FLOOR, MAP_UNIT, INVERSE_UNIT, modulation

CACHE = Path(__file__).resolve().parents[1] / "renders" / "cache" / "spectral"
NODES = (3500.0, 6000.0, 16000.0, 1.0e8)
T_SCALE = 3000.0
Q_RANGE = (1.0e-5, 1.0e4)            # of x f^4
Q_SAMPLES = 4096
INV_T_MAX = 1.0 / 1200.0             # 1/K: the slope table's axes
SLOPE_RANGE = (1.0, 22.0)
SLOPE_SAMPLES = 4096
TIMES = tuple(31.25 * k for k in range(32))
RINGS = 48


def luminance(t):
    t = np.asarray(t, np.float64)
    lam = S.grid(1.0)
    out = np.concatenate([S.xyz(lam, S.planck_lam(lam, a[:, None]))[:, 1] for a in np.array_split(t.ravel(), max(1, t.size // 2000))])
    return out.reshape(t.shape) * S.KM


def bound(q, limit):
    return q / (1 + q / limit) if limit > 0 else q


def slope(t):
    """d ln Y / d ln T of a blackbody's visible luminance."""
    h = 1e-3
    t = np.asarray(t, np.float64)
    return (np.log(luminance(t * math.exp(h))) - np.log(luminance(t * math.exp(-h)))) / (2 * h)


def slope_table():
    """(SLOPE_SAMPLES, 2): the slope over a uniform axis in 1/T, and 1/T over a uniform axis in the slope."""
    inv = np.linspace(0, INV_T_MAX, SLOPE_SAMPLES)
    b = slope(1 / np.maximum(inv, 1e-9))
    b = np.maximum.accumulate(np.maximum(b, 1.0))
    return np.stack([b, np.interp(np.linspace(*SLOPE_RANGE, SLOPE_SAMPLES), b, inv)], -1)


def reconstruct(f, t):
    """CPU reference of the shader: (Y / Y(B(t)), colour temperature) at t from (averaged) responses f (..., 4)."""
    n = 1 / (1 + np.array(NODES) / T_SCALE)
    s = 1 / (1 + t / T_SCALE)
    w = lambda u: np.array([np.prod([(u - n[j]) / (n[i] - n[j]) for j in range(4) if j != i]) for i in range(4)])
    lf, d = np.log(np.maximum(f, FLOOR)), 1e-5
    b = float(slope(np.array([t]))[0]) - s * (1 - s) * (lf @ ((w(s + d) - w(s - d)) / (2 * d)))
    tab = slope_table()
    inv = np.interp(b, np.linspace(*SLOPE_RANGE, SLOPE_SAMPLES), tab[:, 1])
    return np.exp(lf @ w(s)), 1 / np.maximum(inv, 1e-8)


def profile_centre(radii):
    """(centre, half width) of the cubic's variable s = (r - centre) / half: (12, 6) for the accepted 6-18 r_g field."""
    return 0.5 * (radii[0] + radii[1]), 0.5 * (radii[1] - radii[0])


def radial_profile(flow, power, limit):
    """Cubic coefficients (in s = (r - c) / h over the field's radii; (12, 6) for 6-18 r_g) of <q>(r), and the ring means they
    fit; cached by the field's settings."""
    parts = (flow.settings, flow.radii, flow.split_norm, power, limit, TIMES, RINGS, "v1")
    if getattr(flow, "prefilter", 0.0):              # JOURNEY-01/02: a prefiltered field has its own ring means
        parts += (("prefilter", flow.prefilter),)
    key = hashlib.sha256(repr(parts).encode()).hexdigest()[:16]
    path = CACHE / f"disk-profile-{key}.json"
    if path.exists():
        d = json.loads(path.read_text())
        return d["coefficients"], d
    n = flow.settings.size
    c = ((np.arange(n) + 0.5) / n - 0.5) * flow.extent
    r = np.hypot(c[None], c[:, None])
    edges = np.linspace(*flow.radii, RINGS + 1)
    ring = np.digitize(r, edges) - 1
    on = (ring >= 0) & (ring < RINGS)
    ring = ring[on]
    count = np.bincount(ring, minlength=RINGS)
    keep, means = flow.time, []
    for t in TIMES:
        flow.update(t, force=True)
        m = np.maximum(modulation(flow.read_split(0)[on], flow).astype(np.float64), 1e-6)
        means.append(np.bincount(ring, bound(m ** power, limit), RINGS) / count)
    if keep is not None:
        flow.update(keep, force=True)
    means = np.array(means)
    c, h = profile_centre(flow.radii)
    s = (0.5 * (edges[1:] + edges[:-1]) - c) / h
    coeff = [float(v) for v in np.polynomial.polynomial.polyfit(s, means.mean(0), 3, w=np.sqrt(count))]
    d = dict(coefficients=coeff, ring_mean=means.mean(0).tolist(), ring_sd=means.std(0).tolist(), global_by_time=(means @ count / count.sum()).tolist(), times=list(TIMES))
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(d))
    return coeff, d


class DiskMaterial:
    """The four filtered response maps (RGBA16F, mip-mapped, the field's size) and the slope table."""

    def __init__(self, context, vertex_shader, flow, model, t_peak, power, limit, fcol, nodes=NODES):
        import moderngl
        from .spectral_gpu import temperature_profile
        if not flow.split or flow.blackbody is not None:
            raise ValueError("the filtered thermal material needs the split field (mapping E) without the blackbody palette")
        self.context, self.time = context, None
        self.norm, self.statistics = radial_profile(flow, power, limit)
        q = np.exp(np.linspace(*np.log(Q_RANGE), Q_SAMPLES))
        f = np.stack([luminance(t * q ** 0.25) / luminance(np.array([t])) for t in nodes], -1)
        self.lut = context.texture((Q_SAMPLES, 1), 4, np.ascontiguousarray(np.log(np.maximum(f, 1e-37)), np.float32).tobytes(), dtype="f4")
        self.inverse = context.texture((SLOPE_SAMPLES, 1), 2, np.ascontiguousarray(slope_table(), np.float32).tobytes(), dtype="f4")
        for t in (self.lut, self.inverse):
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
        n = flow.settings.size
        self.map = context.texture((n, n), 4, dtype="f2")
        self.map.filter, self.map.anisotropy = flow.texture.filter, flow.texture.anisotropy
        self.map.repeat_x = self.map.repeat_y = False
        self.framebuffer = context.framebuffer(color_attachments=[self.map])
        source = files("cosmic_engine").joinpath("shaders/disk_material.frag").read_text(encoding="utf-8")
        if tuple(map(float, flow.radii)) != (6.0, 18.0):       # JOURNEY-01/01 outer domain: centre the radial profile on its radii
            c, h = profile_centre(flow.radii)
            source = source.replace("#version 330 core\n", f"#version 330 core\n#define DOMAIN_PROFILE vec2({c:.6f}, {h:.6f})\n", 1)
        self.program = context.program(vertex_shader=vertex_shader, fragment_shader=source)
        self.quad = context.vertex_array(self.program, [])
        prof, r = temperature_profile()
        self.uniforms = dict(model=("D1", "D2", "D3").index(model) + 1, power=float(power), limit=float(limit), fcol=float(fcol), t_peak=float(t_peak),
                             profile_r=(float(r[0]), float(r[-1])), mean_flux=tuple(self.norm), ln_q=tuple(float(v) for v in np.log(Q_RANGE)),
                             tprof=[float(v) for v in prof], radii=tuple(map(float, flow.radii)), side=float(n), extent=float(flow.extent))

    def update(self, flow):
        """Recompute the maps when the field changed (units 2 and 3 are bound again by the caller)."""
        import moderngl
        from .flow import TRACER_MEAN, TRACER_SD
        if flow.time is not None and flow.time == self.time:
            return
        previous = self.context.fbo
        flow.texture.use(location=2)
        self.lut.use(location=MAP_UNIT)
        sigma, exponent, _, share = flow.settings.parameters
        for name, value in dict(self.uniforms, field=2, response_lut=MAP_UNIT, tracer_stats=(TRACER_MEAN, TRACER_SD), split_norm=tuple(flow.split_norm),
                                sigma=sigma * exponent, share=share).items():
            if name in self.program:
                self.program[name].value = value
        self.framebuffer.use()
        self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
        self.map.build_mipmaps()
        try:
            previous.use()
        except AttributeError:
            pass
        self.time = flow.time

    def bind(self, program):
        self.map.use(location=MAP_UNIT)
        self.inverse.use(location=INVERSE_UNIT)
        for name, value in dict(disk_radiance_map=MAP_UNIT, disk_radiance_slope=INVERSE_UNIT, disk_radiance_axes=(INV_T_MAX, *SLOPE_RANGE),
                                disk_radiance_nodes=tuple(1 / (1 + t / T_SCALE) for t in NODES), disk_radiance_t=T_SCALE).items():
            if name in program:
                program[name].value = value

    def release(self):
        for r in (self.framebuffer, self.map, self.lut, self.inverse, self.quad, self.program):
            r.release()
