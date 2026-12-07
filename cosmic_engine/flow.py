"""DISK-01/05 experimental disk field (non-default).

The iteration 04 F tracer is generated once per frame into a square disk-plane
texture with a full mip chain. The black hole shader samples it at every lensed
disk crossing, in disk coordinates measured in gravitational radii. The tracer
is a procedural structure field. Each emission mapping states how it is turned
into emitted light; none treats it as a measured plasma density.
"""

from dataclasses import dataclass
from importlib.resources import files
import random

import moderngl
import numpy as np


# Lifetime of each structure epoch in local orbital periods. 0 is exact rotation (B).
FLOW_FIELDS = {"B": 0.0, "F-short": 0.32, "F-0.40": 0.40, "F-0.48": 0.48, "F": 0.64, "F-long": 1.28,
               "F2": 1.0, "F2-fine": 1.0}
# F2 (flow_multiscale.glsl): the lifetime above is that of its largest scale.
F2_INTERMITTENCY = 0.45
FLOW_MAPPINGS = ("A", "B", "C", "D")
# Parameters per mapping: log-density width, flux exponent, temperature exponent, fine-scale gain.
MAPPING_DEFAULTS = {
    "A": (0.0, 1.0, 0.0, 0.0),
    "B": (0.6, 1.0, 0.0, 0.0),
    "C": (0.6, 1.0, 0.25, 0.0),
    "D": (0.45, 1.0, 0.0, 1.2),
}
# Mean of the legacy texture modulation plasma * filament over the annulus,
# measured from the legacy formula (see docs/DISK-01-05.md). Mean-matching keeps
# the average disk brightness of every mapping equal to the accepted disk.
LEGACY_MODULATION_MEAN = 0.3934
TRACER_MEAN, TRACER_SD = 0.5, 0.19
LOW_PASS_LEVEL = 4  # mip level of the fixed-scale low-pass used by mapping D
EDGE_MARGIN = 0.7   # r_g evaluated beyond each disk edge


@dataclass(frozen=True)
class FlowSettings:
    field: str = "F"
    mapping: str = "A"
    size: int = 2048
    seed: int = 42
    lod_bias: float = 0.0
    sigma: float | None = None
    flux_exponent: float | None = None
    temperature_exponent: float | None = None
    detail_gain: float | None = None
    palette: str = "legacy"
    ablation: str | None = None
    # P4 only: assumed effective temperature at the flux peak. The renderer's
    # temperature is relative (peak 1); this sets the absolute scale for colour.
    blackbody_peak_k: float = 1.0e7

    @property
    def lifetime(self) -> float:
        return FLOW_FIELDS[self.field]

    @property
    def parameters(self) -> tuple[float, float, float, float]:
        defaults = MAPPING_DEFAULTS[self.mapping]
        overrides = (self.sigma, self.flux_exponent, self.temperature_exponent, self.detail_gain)
        return tuple(d if o is None else o for d, o in zip(defaults, overrides, strict=True))


def flow_key(seed: int) -> tuple[float, float, float]:
    """Same seed mapping as the iteration 03/04 tools."""
    rng = random.Random(seed)
    return tuple(rng.uniform(-30, 30) for _ in range(3))


def mapping_modulation(level0: np.ndarray, low: np.ndarray, mapping: str, parameters) -> np.ndarray:
    """NumPy mirror of the shader's un-normalized emission modulation, for calibration."""
    sigma, flux_exponent, _, detail_gain = parameters
    z = (level0 - TRACER_MEAN) / TRACER_SD
    if mapping == "A":
        return level0 / TRACER_MEAN
    if mapping in ("B", "C"):
        return np.exp(sigma * flux_exponent * z)
    z_low = (low - TRACER_MEAN) / TRACER_SD
    z_high = (level0 - low) / TRACER_SD
    return np.exp(sigma * (z_low + detail_gain * z_high))


PALETTES = ("legacy", "neutral", "warm", "amber", "blackbody")
BLACKBODY_LOG10_RANGE = (3.0, 8.0)  # lookup table covers 1e3 K to 1e8 K
BLACKBODY_SAMPLES = 128


def _cie_lobe(wavelength, centre, low_width, high_width):
    width = np.where(wavelength < centre, low_width, high_width)
    return np.exp(-0.5 * ((wavelength - centre) / width) ** 2)


def cie_xyz_matching(wavelength_nm: np.ndarray) -> np.ndarray:
    """CIE 1931 2-degree colour matching functions, multi-lobe analytic fit.

    Wyman, Sloan & Shirley (2013), Simple Analytic Approximations to the CIE XYZ
    Color Matching Functions, JCGT 2(2). Accuracy is checked against the Planckian
    locus in tests/test_flow06.py."""
    w = np.asarray(wavelength_nm, dtype=np.float64)
    x = 1.056 * _cie_lobe(w, 599.8, 37.9, 31.0) + 0.362 * _cie_lobe(w, 442.0, 16.0, 26.7) \
        - 0.065 * _cie_lobe(w, 501.1, 20.4, 26.2)
    y = 0.821 * _cie_lobe(w, 568.8, 46.9, 40.5) + 0.286 * _cie_lobe(w, 530.9, 16.3, 31.1)
    z = 1.217 * _cie_lobe(w, 437.0, 11.8, 36.0) + 0.681 * _cie_lobe(w, 459.0, 26.0, 13.8)
    return np.stack([x, y, z], axis=-1)


def blackbody_xyz(temperature_k) -> np.ndarray:
    """Tristimulus XYZ of a blackbody, normalized to Y = 1, for each temperature."""
    wavelength = np.arange(360.0, 831.0, 1.0)
    metres = wavelength * 1e-9
    t = np.atleast_1d(np.asarray(temperature_k, dtype=np.float64))[:, None]
    # Planck's law; constant factors cancel in the normalization.
    exponent = np.minimum(1.438776877e-2 / (metres[None, :] * t), 700.0)
    radiance = 1.0 / (metres[None, :] ** 5 * np.expm1(exponent))
    xyz = radiance @ cie_xyz_matching(wavelength)
    return xyz / xyz[:, 1:2]


def blackbody_rgb(temperature_k) -> np.ndarray:
    """Linear sRGB (D65) chromaticity of a blackbody at Y = 1, out-of-gamut channels clipped at 0."""
    to_rgb = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])
    return np.maximum(blackbody_xyz(temperature_k) @ to_rgb.T, 0.0)


def flow_defines(settings: FlowSettings) -> tuple[str, ...]:
    if settings.field == "F2-fine":
        return ("FLOW_F2", "F2_FINE_WEIGHT")
    if settings.field != "F2":
        return ()
    if settings.ablation is None:
        return ("FLOW_F2",)
    if settings.ablation not in ("single", "lifetime", "amplitude", "offset", "intermittency", "saturation"):
        raise ValueError(f"Unknown F2 ablation {settings.ablation}")
    return ("FLOW_F2", "F2_REMOVE_" + settings.ablation.upper())


def flow_sources(settings: FlowSettings, main: str | None = None) -> tuple[str, ...]:
    """Shader files for the field, in dependency order (universe.glsl supplies noise)."""
    names = ("universe.glsl", "flow_field.glsl") + (("flow_multiscale.glsl",) if "FLOW_F2" in flow_defines(settings) else ())
    return names + ((main,) if main else ())


class FlowField:
    def __init__(self, context: moderngl.Context, vertex_shader: str, settings: FlowSettings,
                 inner_radius: float, outer_radius: float):
        if settings.field not in FLOW_FIELDS or settings.mapping not in FLOW_MAPPINGS:
            raise ValueError("Unknown flow field or mapping")
        if not 256 <= settings.size <= 8192 or settings.size & (settings.size - 1):
            raise ValueError("Flow texture side must be a power of two between 256 and 8192")
        shaders = files("cosmic_engine").joinpath("shaders")
        defines = "".join(f"#define {name}\n" for name in flow_defines(settings))
        source = "#version 330 core\n" + defines + "\n".join(
            shaders.joinpath(name).read_text(encoding="utf-8")
            for name in flow_sources(settings, "flow_generate.frag"))
        self.context, self.settings = context, settings
        self.extent = 2.08 * outer_radius
        self.texel = self.extent / settings.size
        self.key = flow_key(settings.seed)
        self.program = context.program(vertex_shader=vertex_shader, fragment_shader=source)
        self.quad = context.vertex_array(self.program, [])
        self.texture = context.texture((settings.size, settings.size), 1, dtype="f2")
        self.texture.repeat_x = self.texture.repeat_y = False
        self.texture.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.framebuffer = context.framebuffer(color_attachments=[self.texture])
        self.radii = (inner_radius, outer_radius)
        for name, value in (("flow_side", float(settings.size)), ("flow_extent", self.extent),
                            ("flow_margin", EDGE_MARGIN), ("flow_radii", self.radii),
                            ("flow_key", self.key), ("flow_lifetime", settings.lifetime)):
            uniform = self.program.get(name, None)  # F2 compiles out F's lifetime uniform
            if uniform is not None:
                uniform.value = value
        self.time = None
        self.gain = 1.0
        if "FLOW_F2" in flow_defines(settings):
            self.program["flow_f2_lifetime"].value = settings.lifetime
            intermittency = self.program.get("flow_f2_intermittency", None)
            if intermittency is not None:
                intermittency.value = F2_INTERMITTENCY
            self.program["flow_f2_gain"].value = 1.0
            self.gain = TRACER_SD / self.annulus_sd()
            self.program["flow_f2_gain"].value = self.gain
        self.normalization = self.calibrate()
        self.blackbody = None
        if settings.palette == "blackbody":
            temperatures = np.logspace(*BLACKBODY_LOG10_RANGE, BLACKBODY_SAMPLES)
            table = blackbody_rgb(temperatures).astype("f4")
            self.blackbody = context.texture((BLACKBODY_SAMPLES, 1), 3, table.tobytes(), dtype="f4")
            self.blackbody.filter = (moderngl.LINEAR, moderngl.LINEAR)
            self.blackbody.repeat_x = self.blackbody.repeat_y = False

    def update(self, time: float, *, force: bool = False) -> None:
        """Regenerate the field and its mip chain for a disk animation time."""
        if time == self.time and not force:
            return
        previous = self.context.fbo
        self.framebuffer.use()
        self.program["flow_time"].value = time
        self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
        self.texture.build_mipmaps()
        # Restore the caller's target. A released framebuffer can remain the
        # context's current one in standalone contexts; there is nothing to restore then.
        try:
            previous.use()
        except AttributeError:
            pass
        self.time = time

    def read(self, level: int = 0) -> np.ndarray:
        """Read a mip level bottom-up (row 0 is the most negative disk y)."""
        side = max(1, self.settings.size >> level)
        data = self.texture.read(level=level, alignment=1)
        return np.frombuffer(data, np.float16).reshape(side, side).astype(np.float32)

    def annulus_mask(self) -> np.ndarray:
        centres = (np.arange(self.settings.size) + 0.5) / self.settings.size - 0.5
        radius = np.hypot(centres[None, :], centres[:, None]) * self.extent
        return (radius > self.radii[0]) & (radius < self.radii[1])

    def annulus_sd(self) -> float:
        """Standard deviation of the tracer over the annulus at time zero."""
        self.update(0.0, force=True)
        values = self.read(0)[self.annulus_mask()]
        self.time = None
        return float(values.std())

    def calibrate(self) -> float:
        """Mean emission modulation over the annulus at time zero, for mean-matching."""
        self.update(0.0, force=True)
        level0 = self.read(0)
        low = self.read(LOW_PASS_LEVEL)
        factor = 1 << LOW_PASS_LEVEL
        low = np.repeat(np.repeat(low, factor, axis=0), factor, axis=1)
        centres = (np.arange(self.settings.size) + 0.5) / self.settings.size - 0.5
        radius = np.hypot(centres[None, :], centres[:, None]) * self.extent
        annulus = (radius > self.radii[0]) & (radius < self.radii[1])
        modulation = mapping_modulation(level0, low, self.settings.mapping, self.settings.parameters)
        self.time = None
        return float(modulation[annulus].mean())

    def bind(self, program: moderngl.Program, unit: int = 2) -> None:
        """Set the sampling uniforms on the scene program and bind the texture."""
        self.texture.use(location=unit)
        uniforms = {
            "flow_field": unit, "flow_extent": self.extent, "flow_texel": self.texel,
            "flow_lod_bias": self.settings.lod_bias, "flow_mapping": FLOW_MAPPINGS.index(self.settings.mapping),
            "flow_params": self.settings.parameters, "flow_norm": LEGACY_MODULATION_MEAN / self.normalization,
            "flow_tracer_stats": (TRACER_MEAN, TRACER_SD), "flow_low_level": float(LOW_PASS_LEVEL),
            "flow_radii": self.radii, "flow_key": self.key, "flow_lifetime": self.settings.lifetime,
            "flow_time": self.time if self.time is not None else 0.0,
            "flow_f2_lifetime": self.settings.lifetime, "flow_f2_intermittency": F2_INTERMITTENCY,
            "flow_f2_gain": self.gain,
            "flow_palette": PALETTES.index(self.settings.palette),
        }
        if self.blackbody is not None:
            self.blackbody.use(location=unit + 1)
            uniforms.update({"flow_blackbody_lut": unit + 1, "flow_blackbody_peak": self.settings.blackbody_peak_k,
                             "flow_blackbody_range": BLACKBODY_LOG10_RANGE,
                             "flow_blackbody_samples": float(BLACKBODY_SAMPLES)})
        for name, value in uniforms.items():
            uniform = program.get(name, None)
            if uniform is not None:
                uniform.value = value

    def release(self) -> None:
        for resource in (self.framebuffer, self.texture, self.quad, self.program, self.blackbody):
            if resource is not None:
                resource.release()
