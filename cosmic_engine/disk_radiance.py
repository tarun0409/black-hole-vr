"""LIGHT-01/02: the thermal disk's material filtered as radiance (opt-in, disk_radiance_filter).

The temperature carries D09's modulation m as a local flux, T = T_0 x^(1/4), x = m^p / <m^p>. Visible light is a nonlinear
function of x, so averaging m over a pixel and converting afterwards gives the wrong brightness: for D5 8-17% too much where
the field is minified. Instead each field texel stores its own visible response at four reference temperatures,

    f_k(x) = Y(T_k x^(1/4)) / Y(T_k),        T_k = 5,500, 9,000, 30,000 K and the hot limit,

and the hardware filters those. Each f_k is radiance, so its average over any footprint (anisotropic ones included) is exact.
At the observed temperature g T_0 the response is interpolated between the four in ln f, along s(T) = 1 / (1 + T / 6,000 K),
which saturates as the response does in the Rayleigh-Jeans limit (p99 error 3.7% for g T_0 >= 5,000 K on D09's
distribution, for single texels and for averages alike). The colour is that of the blackbody with the same brightness: exact
for one texel, an approximation for a mixture of temperatures.
"""
from __future__ import annotations

import math
from importlib.resources import files

import numpy as np

from . import spectral as S

NODES = (5500.0, 9000.0, 30000.0, 1.0e8)
T_SCALE = 6000.0
X_RANGE = (1.0e-4, 400.0)
X_SAMPLES = 2048
INVERSE_RANGE = (1000.0, 1.0e8)       # K
INVERSE_SAMPLES = 4096
MAP_UNIT, INVERSE_UNIT = 3, 31
FLOOR = 6.0e-8                        # the smallest half float


def modulation(split, flow):
    """D09's mean-one modulation m (mapping E) from the split field's two channels."""
    from .flow import TRACER_MEAN, TRACER_SD
    sigma, exponent, _, share = flow.settings.parameters
    return (1 - share) * np.exp(sigma * exponent * (split[..., 0] - TRACER_MEAN) / TRACER_SD) / flow.split_norm[0] \
        + share * np.maximum(split[..., 1], 0) / flow.split_norm[1]


def luminance(t):
    """Blackbody surface luminance, cd m^-2."""
    t = np.asarray(t, np.float64)
    lam = S.grid(1.0)
    return S.xyz(lam, S.planck_lam(lam, t.reshape(-1, 1)))[:, 1].reshape(t.shape) * S.KM


def responses(x):
    """f_k(x): (len(x), 4)."""
    x = np.asarray(x, np.float64)
    return np.stack([luminance(t * x ** 0.25) / luminance(np.array([t])) for t in NODES], -1)


def interpolate(f, t):
    """Y(average) / Y(t) at temperature t from (averaged) responses f (..., 4): the reference for the shader."""
    s = lambda v: 1 / (1 + np.asarray(v, np.float64) / T_SCALE)
    n = [float(s(v)) for v in NODES]
    w = [np.prod([(s(t) - n[j]) / (n[i] - n[j]) for j in range(4) if j != i], axis=0) for i in range(4)]
    return np.exp(sum(w[i] * np.log(np.maximum(f[..., i], FLOOR)) for i in range(4)))


def inverse_table():
    """ln T over a uniform ln Y axis, and the axis' ends."""
    t = np.exp(np.linspace(*np.log(INVERSE_RANGE), 20001))
    ly = np.log(luminance(t))
    return np.interp(np.linspace(ly[0], ly[-1], INVERSE_SAMPLES), ly, np.log(t)), (float(ly[0]), float(ly[-1]))


def full_detail_norm(flow, power, times=(0.0, 60.0, 180.0)):
    """1 / <m^p> over the annulus at full detail, averaged over several times."""
    keep, mask, total = flow.time, flow.annulus_mask(), 0.0
    for t in times:
        flow.update(t, force=True)
        total += float((np.maximum(modulation(flow.read_split(0)[mask], flow).astype(np.float64), 1e-6) ** power).mean()) / len(times)
    if keep is not None:
        flow.update(keep, force=True)
    return 1 / total


class DiskRadiance:
    """The four filtered maps (RGBA16F, mip-mapped, the field's size) and the inverse-luminance table."""

    def __init__(self, context, vertex_shader, flow, power):
        import moderngl
        if not flow.split or flow.blackbody is not None:
            raise ValueError("disk_radiance_filter needs the split field (mapping E) without the blackbody palette")
        self.context, self.power, self.time = context, float(power), None
        self.norm = full_detail_norm(flow, power)
        x = np.exp(np.linspace(*np.log(X_RANGE), X_SAMPLES))
        self.lut = context.texture((X_SAMPLES, 1), 4, np.ascontiguousarray(responses(x), np.float32).tobytes(), dtype="f4")
        inverse, self.ln_y = inverse_table()
        self.inverse = context.texture((INVERSE_SAMPLES, 1), 1, np.ascontiguousarray(inverse, np.float32).tobytes(), dtype="f4")
        for t in (self.lut, self.inverse):
            t.filter = (moderngl.LINEAR, moderngl.LINEAR)
            t.repeat_x = t.repeat_y = False
        n = flow.settings.size
        self.map = context.texture((n, n), 4, dtype="f2")
        self.map.filter, self.map.anisotropy = flow.texture.filter, flow.texture.anisotropy
        self.map.repeat_x = self.map.repeat_y = False
        self.framebuffer = context.framebuffer(color_attachments=[self.map])
        source = files("cosmic_engine").joinpath("shaders/disk_radiance.frag").read_text(encoding="utf-8")
        self.program = context.program(vertex_shader=vertex_shader, fragment_shader=source)
        self.quad = context.vertex_array(self.program, [])

    def update(self, flow):
        """Recompute the maps when the field changed (the field's unit 2 and unit 3 are bound again by the caller)."""
        import moderngl
        from .flow import TRACER_MEAN, TRACER_SD
        if flow.time is not None and flow.time == self.time:
            return
        previous = self.context.fbo
        flow.texture.use(location=2)
        self.lut.use(location=MAP_UNIT)
        sigma, exponent, _, share = flow.settings.parameters
        for name, value in dict(field=2, response_lut=MAP_UNIT, tracer_stats=(TRACER_MEAN, TRACER_SD), split_norm=tuple(flow.split_norm),
                                sigma=sigma * exponent, share=share, power=self.power, norm=self.norm,
                                ln_x=tuple(float(v) for v in np.log(X_RANGE))).items():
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
        for name, value in dict(disk_radiance_map=MAP_UNIT, disk_radiance_inverse=INVERSE_UNIT, disk_radiance_ln_y=self.ln_y,
                                disk_radiance_nodes=tuple(1 / (1 + t / T_SCALE) for t in NODES), disk_radiance_t=T_SCALE).items():
            if name in program:
                program[name].value = value

    @property
    def nbytes(self):
        return int(self.map.size[0] ** 2 * 8 * 4 / 3) + 16 * X_SAMPLES + 4 * INVERSE_SAMPLES

    def release(self):
        for r in (self.framebuffer, self.map, self.lut, self.inverse, self.quad, self.program):
            r.release()
