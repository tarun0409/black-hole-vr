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

# DISK-01/07 morphology experiments (flow_morphology.glsl), all built on F2.
# Per filament level (0: meso or single, 1: fine): rows (row height in ln r, cells per
# ring, slots per cell, spawn probability), life (lifetime in local orbital periods,
# lifetime spread, shear variation, length log-sigma), shape (birth width and
# half-length in r_g at r = 10, both scaling with r; birth tilt and tilt spread in
# radians, trailing positive), deform (curvature, S-bend as a fraction of length,
# log-amplitude sigma, log-width sigma). mix: level 0 and level 1 standard deviations
# relative to the F2 components they replace, parent coupling (M), displacement in r_g (N).
# nest: child concentration inside level 0, (calibrated level 0 mean), cavity depth.
# detail: taper flatness (1 spindle, 3 ribbon), width modulation along the length,
# knot (brightness) contrast along the length, knots per length.
SINGLE = {"rows": (0.03, 128.0, 3.0, 0.7), "life": (0.35, 0.3, 0.0, 0.35),
          "shape": (0.03, 0.18, 0.436, 0.175), "deform": (0.0, 0.0, 0.6, 0.3), "detail": (1.0, 0.0, 0.0, 0.0)}
MESO = {"rows": (0.06, 64.0, 3.0, 0.8), "life": (0.5, 0.3, 0.0, 0.4),
        "shape": (0.07, 0.45, 0.35, 0.21), "deform": (0.25, 0.04, 0.5, 0.3), "detail": (1.0, 0.0, 0.0, 0.0)}
FINE = {"rows": (0.025, 160.0, 4.0, 0.85), "life": (0.3, 0.3, 0.0, 0.45),
        "shape": (0.018, 0.15, 0.30, 0.26), "deform": (0.3, 0.05, 0.8, 0.35), "detail": (1.0, 0.0, 0.0, 0.0)}
NESTED = {name: (MESO[name], FINE[name]) for name in MESO} | {"mix": (1.0, 1.0, 0.0, 0.0), "nest": (0.7, 0.0, 0.0, 0.0)}
FILAMENTS = {name: (SINGLE[name], FINE[name]) for name in SINGLE} | {"mix": (1.0, 0.0, 0.0, 0.0),
                                                                     "nest": (0.0, 0.0, 0.0, 0.0)}
# Ribbon-like filaments: nearly constant width with tapered tips, gentle width
# variation and brightness knots along the length.
RIBBON = (("detail", 0, 0, 3.0), ("detail", 0, 1, 0.25), ("detail", 0, 2, 0.35), ("detail", 0, 3, 2.5),
          ("detail", 1, 0, 3.0), ("detail", 1, 1, 0.3), ("detail", 1, 2, 0.45), ("detail", 1, 3, 3.0))
L3 = RIBBON + (("mix", 0, 0.7), ("mix", 1, 2.0), ("nest", 0, 0.5))
# Candidate O: F2's two largest scales, nested ribbon filaments (meso and fine), parent
# coupling (M), cavities, weak renewed displacement and per-filament shear variation (N).
O_MESO = {"rows": (0.06, 64.0, 3.0, 0.8), "life": (0.5, 0.3, 0.3, 0.4), "shape": (0.07, 0.45, 0.35, 0.21),
          "deform": (0.25, 0.04, 0.5, 0.3), "detail": (3.0, 0.35, 0.5, 2.5)}
O_FINE = {"rows": (0.018, 220.0, 4.0, 0.85), "life": (0.3, 0.3, 0.3, 0.45), "shape": (0.015, 0.25, 0.30, 0.26),
          "deform": (0.3, 0.05, 1.0, 0.35), "detail": (3.0, 0.3, 0.5, 3.0)}
O_PARAMS = {name: (O_MESO[name], O_FINE[name]) for name in O_MESO} | {"mix": (1.2, 3.5, 0.7, 0.08),
                                                                     "nest": (0.5, 0.0, 0.3, 0.0)}
# Rows and cells searched each side per level. Verified against a 5-row, 9-cell search on
# six patches: no texel differs by more than 0.0026 (1.4% of the tracer sd).
O_PARAMS["search"] = ((1, 4), (3, 5))
# name: (shader defines, base parameters, preset overrides)
MORPH_FIELDS = {
    "K-grad": (("K_GRADIENT",), None, ()), "K-ridge": (("K_RIDGE",), None, ()), "K-warp": (("K_WARP",), None, ()),
    "K-gabor": (("MORPH_FINE", "MORPH_GABOR"), FILAMENTS, ()), "L": (("MORPH_FINE",), FILAMENTS, ()),
    "L2": (("MORPH_FINE", "MORPH_TWO_LEVEL", "MORPH_CELL_SEARCH 4"), NESTED, ()),
    "L3": (("MORPH_FINE", "MORPH_TWO_LEVEL", "MORPH_CELL_SEARCH 4"), NESTED, L3),
    "L3-dense": (("MORPH_FINE", "MORPH_TWO_LEVEL", "MORPH_CELL_SEARCH 4"), NESTED,
                 L3[:-1] + (("nest", 0, 0.3), ("rows", 1, 2, 4.0), ("rows", 1, 0, 0.018), ("rows", 1, 1, 220.0))),
    "O": (("MORPH_FINE", "MORPH_TWO_LEVEL", "MORPH_CELL_SEARCH 5", "MORPH_ROW_SEARCH 2"), O_PARAMS, ()),
}
# DISK-01/08 track A: candidate O evaluated from per-timestamp filament records and a
# conservative candidate index (flow_morphology_indexed.glsl), with the unused envelope
# skipped, the displacement evaluated in a loop and the calibration path compiled into a
# separate program. The output is meant to equal O exactly (docs/DISK-01-08.md).
# O-records is A1 alone: records, but every candidate of the reference window.
FAST = ("MORPH_INDEXED", "MORPH_SKIP_ENVELOPE", "MORPH_DISPLACEMENT_LOOP", "MORPH_NO_RAW")
MORPH_FIELDS["O-fast"] = (MORPH_FIELDS["O"][0] + FAST, O_PARAMS, ())
MORPH_FIELDS["O-records"] = (MORPH_FIELDS["O"][0] + FAST + ("MORPH_INDEX_OFF",), O_PARAMS, ())
# DISK-01/08 C2: O-fast split into a broad tracer and an intermittent emissivity (flow_split.glsl),
# for emission mapping E. The broad and fine parts are O's, with O's calibration.
MORPH_FIELDS["O-E"] = (MORPH_FIELDS["O"][0] + FAST + ("MORPH_SPLIT",), O_PARAMS, ())
# DISK-01/08 track B: filament populations on O-fast (flow_morphology_indexed.glsl).
# pop, per level: share of slots with a short lifetime, that lifetime factor, orientation
# domain tilt amplitude (rad), extra short-lived slots per cell spawning in active domains.
# domain: scale (r_g at r = 10), lifetime (local orbital periods), activity threshold,
# extra-slot spawn probability at full activity.
POP_DEFAULTS = {"pop": ((0.0, 1.0, 0.0, 0.0), (0.0, 1.0, 0.0, 0.0)), "domain": (1.2, 1.0, 0.2, 0.0)}
POPULATIONS = MORPH_FIELDS["O"][0] + FAST + ("MORPH_POPULATIONS",)
MORPH_FIELDS["O-B1"] = (POPULATIONS, O_PARAMS, (("pop", 1, 0, 0.4), ("pop", 1, 1, 0.35)))
MORPH_FIELDS["O-B2"] = (POPULATIONS, O_PARAMS, (("pop", 0, 2, 0.15), ("pop", 1, 2, 0.30)))
MORPH_FIELDS["O-B3"] = (POPULATIONS, O_PARAMS, (("pop", 0, 2, 0.15), ("pop", 1, 2, 0.30), ("pop", 1, 1, 0.35),
                                                ("pop", 1, 3, 2.0), ("domain", 3, 0.7)))
MORPH_FIELDS["O-B12"] = (POPULATIONS, O_PARAMS, (("pop", 1, 0, 0.4), ("pop", 1, 1, 0.35),
                                                 ("pop", 0, 2, 0.15), ("pop", 1, 2, 0.30)))
# Track B candidate: B1 and B2 with shorter, younger meso filaments (the main cause of the
# combed look: sheared meso strands reach 1.9 r_g median length at r = 10), and the fine
# level's weight raised from 3.5 to 5.0 to keep O's fine-band detail. O-BE adds the split.
MESO_YOUNG = (("shape", 0, 1, 0.30), ("life", 0, 0, 0.35))
MORPH_FIELDS["O-B"] = (POPULATIONS, O_PARAMS, MORPH_FIELDS["O-B12"][2] + MESO_YOUNG + (("mix", 1, 5.0),))
MORPH_FIELDS["O-BE"] = (POPULATIONS + ("MORPH_SPLIT",), O_PARAMS, MORPH_FIELDS["O-B"][2])
INDEX_BINS = (4, 2)           # index bins per co-rotating cell (azimuthal) and per filament row (radial)
INDEX_RADII = (4.5, 20.5)     # texel radii indexed; outside, the full reference window is searched
RECORD_RADII = (2.5, 36.0)    # filament rows recorded (beyond the search of any indexed texel)
SUPPORT_WIDTHS = 14.0         # index support across a filament, in widths: exp(-q^2/2) underflows to 0 beyond 13.2
WIDE_SEARCH = (("search", 0, 0, 5), ("search", 0, 1, 9), ("search", 1, 0, 5), ("search", 1, 1, 9))
for narrow in ("O-fast", "O-B", "O-BE"):
    switches, parameters, overrides = MORPH_FIELDS[narrow]
    MORPH_FIELDS[narrow + "-wide"] = switches, parameters, overrides + WIDE_SEARCH
FLOW_FIELDS.update({name: 1.0 for name in MORPH_FIELDS})
VALUE_NOISE_SD = 0.166  # measured standard deviation of noise() - 0.5
FLOW_MAPPINGS = ("A", "B", "C", "D", "E")
# Parameters per mapping: log-density width, flux exponent, temperature exponent, fine-scale gain.
MAPPING_DEFAULTS = {
    "A": (0.0, 1.0, 0.0, 0.0),
    "B": (0.6, 1.0, 0.0, 0.0),
    "C": (0.6, 1.0, 0.25, 0.0),
    "D": (0.45, 1.0, 0.0, 1.2),
    # E (split fields only): log-density width of the broad part, flux exponent, temperature
    # exponent (C's restrained 1/8), and the share f of the local flux in the intermittent part.
    "E": (0.6, 1.0, 0.125, 0.35),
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
    # DISK-01/07 only: parameter overrides, (group, level, index, value) for per-level
    # groups and (group, index, value) for mix and nest.
    morph: tuple = ()
    # DISK-01/10 S3: anisotropic disk-footprint filtering in the scene shader (FLOW_ANISOTROPIC).
    anisotropic: bool = False

    @property
    def filaments(self) -> dict:
        _, base, preset = MORPH_FIELDS[self.field]
        source = dict(base or FILAMENTS)
        if base is not None and "MORPH_POPULATIONS" in MORPH_FIELDS[self.field][0]:
            source.update(POP_DEFAULTS)
        groups = {name: [list(level) for level in values] if name not in ("mix", "nest", "domain") else list(values)
                  for name, values in source.items()}
        for item in preset + tuple(self.morph):
            if item[0] == "define":
                continue
            if item[0] in ("mix", "nest", "domain"):
                groups[item[0]][item[1]] = item[2]
            elif item[0] == "search":
                groups.setdefault("search", [[0, 0], [0, 0]])[item[1]][item[2]] = item[3]
            else:
                groups[item[0]][item[1]][item[2]] = item[3]
        return groups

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


PALETTES = ("legacy", "neutral", "warm", "amber", "blackbody", "ember", "amber35", "amber45")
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
    extra = ("FLOW_ANISOTROPIC",) if settings.anisotropic else ()
    return _flow_defines(settings) + extra


def _flow_defines(settings: FlowSettings) -> tuple[str, ...]:
    if settings.field == "F2-fine":
        return ("FLOW_F2", "F2_FINE_WEIGHT")
    if settings.field in MORPH_FIELDS:
        # Review ablations may add shader switches, e.g. ("define", "F2_REMOVE_OFFSET").
        extra = tuple(item[1] for item in settings.morph if item[0] == "define")
        return ("FLOW_F2", "FLOW_MORPH") + MORPH_FIELDS[settings.field][0] + extra
    if settings.field != "F2":
        return ()
    if settings.ablation is None:
        return ("FLOW_F2",)
    if settings.ablation not in ("single", "lifetime", "amplitude", "offset", "intermittency", "saturation"):
        raise ValueError(f"Unknown F2 ablation {settings.ablation}")
    return ("FLOW_F2", "F2_REMOVE_" + settings.ablation.upper())


def flow_sources(settings: FlowSettings, main: str | None = None) -> tuple[str, ...]:
    """Shader files for the field, in dependency order (universe.glsl supplies noise)."""
    defines = flow_defines(settings)
    names = ("universe.glsl", "flow_field.glsl") + (("flow_morphology.glsl",) if "FLOW_MORPH" in defines else ()) \
        + (("flow_multiscale.glsl",) if "FLOW_F2" in defines else ()) \
        + (("flow_morphology_indexed.glsl",) if "MORPH_INDEXED" in defines else ()) \
        + (("flow_split.glsl",) if "MORPH_SPLIT" in defines else ())
    return names + ((main,) if main else ())


class FlowField:
    def __init__(self, context: moderngl.Context, vertex_shader: str, settings: FlowSettings,
                 inner_radius: float, outer_radius: float, omega_reference: float | None = None,
                 prefilter: float | None = None):
        if settings.field not in FLOW_FIELDS or settings.mapping not in FLOW_MAPPINGS:
            raise ValueError("Unknown flow field or mapping")
        if not 256 <= settings.size <= 8192 or settings.size & (settings.size - 1):
            raise ValueError("Flow texture side must be a power of two between 256 and 8192")
        self.split = "MORPH_SPLIT" in flow_defines(settings)
        if settings.mapping == "E" and not self.split:
            raise ValueError("Mapping E needs a split field such as O-E")
        shaders = files("cosmic_engine").joinpath("shaders")
        names = flow_defines(settings)

        def build(main, skip=()):
            defines = "".join(f"#define {name}\n" for name in names if name not in skip)
            if omega_reference is not None:      # JOURNEY-01/01: outer domains keep the inner pattern speed
                defines += f"#define FLOW_OMEGA_REF {float(omega_reference):.6f}\n"
            if prefilter:                        # JOURNEY-01/02: analytic texel prefilter (outer domains only)
                defines += "#define MORPH_PREFILTER\n"
            return "#version 330 core\n" + defines + "\n".join(
                shaders.joinpath(name).read_text(encoding="utf-8") for name in flow_sources(settings, main))
        source = build("flow_generate_split.frag" if self.split else "flow_generate.frag")
        self.context, self.settings = context, settings
        self.extent = 2.08 * outer_radius
        self.texel = self.extent / settings.size
        self.key = flow_key(settings.seed)
        self.radii = (inner_radius, outer_radius)
        # JOURNEY-01/01: an outer domain records and indexes filaments over the same span relative to its inner radius as the
        # accepted field does relative to 6 r_g; the accepted field keeps the module constants exactly.
        scale = 1.0 if omega_reference is None else inner_radius / 6.0
        self.index_radii = tuple(v * scale for v in INDEX_RADII)
        self.record_radii = tuple(v * scale for v in RECORD_RADII)
        self.program = context.program(vertex_shader=vertex_shader, fragment_shader=source)
        self.quad = context.vertex_array(self.program, [])
        # DISK-01/08: the calibration-only raw path lives in its own program for indexed fields.
        self.calibration = None
        if "MORPH_NO_RAW" in names:
            self.calibration = context.program(vertex_shader=vertex_shader,
                                               fragment_shader=build("flow_generate.frag", ("MORPH_NO_RAW",)))
            self.calibration_quad = context.vertex_array(self.calibration, [])
        self.aux = []
        self.index = None
        if "MORPH_INDEXED" in names:
            self._setup_index(vertex_shader, build)
        self.components = 2 if self.split else 1
        self.texture = context.texture((settings.size, settings.size), self.components, dtype="f2")
        self.texture.repeat_x = self.texture.repeat_y = False
        self.texture.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        if settings.anisotropic:
            self.texture.anisotropy = 16.0
        self.framebuffer = context.framebuffer(color_attachments=[self.texture])
        for name, value in (("flow_side", float(settings.size)), ("flow_extent", self.extent),
                            ("flow_margin", EDGE_MARGIN), ("flow_radii", self.radii),
                            ("flow_key", self.key), ("flow_lifetime", settings.lifetime),
                            ("morph_loop_count", 4)):
            self._set(name, value)  # F2 compiles out F's lifetime uniform
        self.time = None
        self.radiance = None
        self.extra = None          # JOURNEY-01/01: outer material domains (disk_domains.DiskDomains), updated and bound with this field
        self.prepared = None
        self.gain = 1.0
        self.morph = {}
        if "FLOW_F2" in flow_defines(settings):
            self._set("flow_f2_lifetime", settings.lifetime)
            self._set("flow_f2_intermittency", F2_INTERMITTENCY)
            self._set("flow_f2_gain", 1.0)
            if "FLOW_MORPH" in flow_defines(settings):
                self.calibrate_morphology()
                # Point samples at several times, so the gain is independent of texture size.
                for _ in range(2):
                    _, sd = self.raw_statistics(0)
                    self.gain *= TRACER_SD / sd
                    self._set("flow_f2_gain", self.gain)
                if self.split:
                    self.calibrate_split()
            else:
                self.gain = TRACER_SD / self.annulus_sd()
                self.program["flow_f2_gain"].value = self.gain
        self.normalization = self.calibrate()
        # JOURNEY-01/02: the prefilter (sigma = prefilter x texel, r_g) is enabled only after calibration, so the gain and
        # normalization are those of the unfiltered generator (the prefilter conserves each filament's integral).
        self.prefilter = float(prefilter or 0.0) * self.texel
        if prefilter:
            self._set("morph_prefilter", self.prefilter)
        self.blackbody = None
        if settings.palette == "blackbody":
            temperatures = np.logspace(*BLACKBODY_LOG10_RANGE, BLACKBODY_SAMPLES)
            table = blackbody_rgb(temperatures).astype("f4")
            self.blackbody = context.texture((BLACKBODY_SAMPLES, 1), 3, table.tobytes(), dtype="f4")
            self.blackbody.filter = (moderngl.LINEAR, moderngl.LINEAR)
            self.blackbody.repeat_x = self.blackbody.repeat_y = False

    def _programs(self):
        return [program for program in (self.program, self.calibration, *self.aux) if program is not None]

    def _set(self, name, value) -> None:
        """Set a uniform on every program of the field that uses it."""
        for program in self._programs():
            uniform = program.get(name, None)
            if uniform is not None:
                uniform.value = value

    def _setup_index(self, vertex_shader, build) -> None:
        """DISK-01/08: records and candidate-index passes and their textures."""
        params = self.settings.filaments
        rows = [level for level in params["rows"]]
        search = params.get("search", ((0, 0), (0, 0)))
        defaults = {"MORPH_ROW_SEARCH": 1, "MORPH_CELL_SEARCH": 3}
        for name in flow_defines(self.settings):
            key, _, value = name.partition(" ")
            if key in defaults and value:
                defaults[key] = int(value)
        inner = self.radii[0]
        geometry = []
        for level in range(2):
            dl, cells, slot_count = rows[level][0], int(rows[level][1]), sum(1 for s in range(4) if s < rows[level][2])
            if "pop" in params:
                slot_count += int(params["pop"][level][3])
            row_search = int(search[level][0]) or defaults["MORPH_ROW_SEARCH"]
            cell_search = int(search[level][1]) or defaults["MORPH_CELL_SEARCH"]
            first = int(np.floor(np.log(self.index_radii[0] / inner) / dl))
            count = int(np.floor(np.log(self.index_radii[1] / inner) / dl)) - first + 1
            record_first = int(np.floor(np.log(self.record_radii[0] / inner) / dl)) - row_search
            record_count = int(np.floor(np.log(self.record_radii[1] / inner) / dl)) + row_search - record_first + 1
            if (2 * cell_search + 1) * slot_count > 128:
                raise ValueError("Indexed search window exceeds 128 candidates per row")
            geometry.append({"cells": cells, "slots": slot_count, "rows": (first, count),
                             "records": (record_first, record_count), "search": (row_search, cell_search)})
        self.index_geometry = geometry
        width = max(level["cells"] * level["slots"] for level in geometry)
        height = geometry[0]["records"][1] + geometry[1]["records"][1]
        self.populations = "MORPH_POPULATIONS" in flow_defines(self.settings)
        self.records = [self.context.texture((width, height), 4, dtype="f4")
                        for _ in range(5 if self.populations else 4)]
        self.records_framebuffer = self.context.framebuffer(color_attachments=self.records)
        self.records_program = self.context.program(vertex_shader=vertex_shader,
                                                    fragment_shader=build("flow_morph_records.frag"))
        self.records_quad = self.context.vertex_array(self.records_program, [])
        self.aux = [self.records_program]
        self.index_textures, self.index_framebuffers = [], []
        indexed = "MORPH_INDEX_OFF" not in flow_defines(self.settings)
        if indexed:
            self.index_program = self.context.program(vertex_shader=vertex_shader,
                                                      fragment_shader=build("flow_morph_index.frag"))
            self.index_quad = self.context.vertex_array(self.index_program, [])
            self.aux.append(self.index_program)
            for level in geometry:
                size = (level["cells"] * INDEX_BINS[0],
                        level["rows"][1] * (2 * level["search"][0] + 1) * INDEX_BINS[1])
                texture = self.context.texture(size, 4, dtype="u4")
                self.index_textures.append(texture)
                self.index_framebuffers.append(self.context.framebuffer(color_attachments=[texture]))
        for texture in self.records + self.index_textures:
            texture.filter = (moderngl.NEAREST, moderngl.NEAREST)
            texture.repeat_x = texture.repeat_y = False
        self.index = {
            "morph_rec_rows": (*geometry[0]["records"], *geometry[1]["records"]),
            "morph_index_rows": (*geometry[0]["rows"], *geometry[1]["rows"]) if indexed else (0, 0, 0, 0),
            "morph_index_bins": INDEX_BINS,
        }
        self.records_program["morph_support_widths"].value = SUPPORT_WIDTHS

    def _index_textures(self):
        names = ["morph_record_a", "morph_record_b", "morph_record_c", "morph_record_d", "morph_index0", "morph_index1"]
        textures = self.records[:4] + (self.index_textures or [self.records[0], self.records[0]])
        if self.populations:
            names.append("morph_record_e")
            textures.append(self.records[4])
        return names, textures

    def _bind_index(self, unit: int = 4) -> None:
        """Bind records and index textures to units unit.. and point every program's samplers at them."""
        names, textures = self._index_textures()
        for offset, texture in enumerate(textures):
            texture.use(location=unit + offset)
        for offset, name in enumerate(names):
            self._set(name, unit + offset)
        for name, value in self.index.items():
            self._set(name, value)

    def prepare(self, time: float) -> None:
        """Indexed fields: generate filament records and the candidate index for a time."""
        if self.index is None or self.prepared == time:
            return
        previous = self.context.fbo
        self._bind_index()
        self._set("flow_time", time)
        self.records_framebuffer.use()
        self.records_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        for level, framebuffer in enumerate(self.index_framebuffers):
            framebuffer.use()
            self.index_program["index_level"].value = level
            self.index_quad.render(mode=moderngl.TRIANGLES, vertices=3)
        try:
            previous.use()
        except AttributeError:
            pass
        self.prepared = time

    def update(self, time: float, *, force: bool = False, tiles: int = 1) -> None:
        """Regenerate the field and its mip chain for a disk animation time.

        tiles > 1 splits the field pass into horizontal bands, each synchronized, so no
        single GPU submission runs long (the reference O takes about 1 s at 4096²)."""
        if time == self.time and not force:
            return
        self.prepare(time)
        if self.index is not None:
            self._bind_index()
        previous = self.context.fbo
        self.framebuffer.use()
        self.program["flow_time"].value = time
        if tiles <= 1:
            self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
        else:
            side = self.settings.size
            for band in range(tiles):
                y0, y1 = band * side // tiles, (band + 1) * side // tiles
                self.framebuffer.viewport = (0, y0, side, y1 - y0)
                self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
                self.context.finish()
            self.framebuffer.viewport = (0, 0, side, side)
        self.texture.build_mipmaps()
        # Restore the caller's target. A released framebuffer can remain the
        # context's current one in standalone contexts; there is nothing to restore then.
        try:
            previous.use()
        except AttributeError:
            pass
        self.time = time

    def read(self, level: int = 0) -> np.ndarray:
        """Read a mip level bottom-up (row 0 is the most negative disk y).

        Split fields return the broad tracer; read_split returns both channels."""
        data = self.read_split(level)
        return data[..., 0] if self.split else data

    def read_split(self, level: int = 0) -> np.ndarray:
        side = max(1, self.settings.size >> level)
        data = np.frombuffer(self.texture.read(level=level, alignment=1), np.float16).astype(np.float32)
        return data.reshape(side, side, self.components) if self.split else data.reshape(side, side)

    def annulus_mask(self) -> np.ndarray:
        centres = (np.arange(self.settings.size) + 0.5) / self.settings.size - 0.5
        radius = np.hypot(centres[None, :], centres[:, None]) * self.extent
        return (radius > self.radii[0]) & (radius < self.radii[1])

    def raw_statistics(self, mode: int, side: int = 1024, times=(0.0, 60.0, 180.0)) -> tuple[float, float]:
        """Annulus mean and standard deviation of a raw morphology quantity, in float32."""
        target_texture = self.context.texture((side, side), 1, dtype="f4")
        target = self.context.framebuffer(color_attachments=[target_texture])
        previous = self.context.fbo
        program = self.calibration or self.program
        quad = self.calibration_quad if self.calibration is not None else self.quad
        program["morph_raw"].value = mode
        program["flow_side"].value = float(side)
        centres = (np.arange(side) + 0.5) / side - 0.5
        radius = np.hypot(centres[None, :], centres[:, None]) * self.extent
        annulus = (radius > self.radii[0]) & (radius < self.radii[1])
        values = []
        for time in times:
            self.prepare(time)
            if self.index is not None:
                self._bind_index()
            target.use()
            program["flow_time"].value = time
            quad.render(mode=moderngl.TRIANGLES, vertices=3)
            values.append(np.frombuffer(target_texture.read(alignment=1), np.float32).reshape(side, side)[annulus])
        program["morph_raw"].value = 0
        program["flow_side"].value = float(self.settings.size)
        try:
            previous.use()
        except AttributeError:
            pass
        target.release()
        target_texture.release()
        values = np.concatenate(values)
        return float(values.mean()), float(values.std())

    def calibrate_morphology(self) -> None:
        """Match each filament level's spread to the F2 component(s) it replaces, then centre the total."""
        params = self.settings.filaments
        defines = flow_defines(self.settings)
        if self.program.get("morph_search", None) is not None:
            search = [tuple(int(v) for v in level) for level in params.get("search", ((0, 0), (0, 0)))]
            self._set("morph_search", search)
            self.morph["search"] = search
        for group in ("rows", "life", "shape", "deform", "detail", "pop"):
            if group in params:
                self._set("morph_" + group, [tuple(level) for level in params[group]])
        if "domain" in params:
            self._set("morph_domain", tuple(params["domain"]))
            self.morph["domain"] = tuple(params["domain"])
            self.morph["pop"] = [tuple(level) for level in params["pop"]]
        self._set("morph_offset", 0.0)
        mix, nest = list(params["mix"]), list(params["nest"])
        if "MORPH_FINE" in defines:
            two = "MORPH_TWO_LEVEL" in defines
            targets = (0.52 * VALUE_NOISE_SD, 0.375 * VALUE_NOISE_SD) if two else (0.375 * VALUE_NOISE_SD, 0.0)
            self._set("morph_mix", (1.0, 1.0 if two and mix[1] > 0 else 0.0, 0.0, mix[3]))
            self._set("morph_nest", (nest[0], 1.0, nest[2], 0.0))
            mean0, sd0 = self.raw_statistics(2)
            nest[1] = mean0
            self._set("morph_nest", tuple(nest))
            ratio0, ratio1 = mix[0], mix[1]
            mix[0] = ratio0 * targets[0] / sd0
            self.morph["level0_mean_sd"] = (mean0, sd0)
            if two and ratio1 > 0:
                mean1, sd1 = self.raw_statistics(3)
                mix[1] = ratio1 * targets[1] / sd1
                self.morph["level1_mean_sd"] = (mean1, sd1)
            else:
                mix[1] = 0.0
            self._set("morph_mix", tuple(mix))
        offset, _ = self.raw_statistics(1)
        self._set("morph_offset", offset)
        self.morph.update({"mix": tuple(mix), "nest": tuple(nest), "offset": offset,
                           "search": self.morph.get("search", [(0, 0), (0, 0)]),
                           **{g: [tuple(level) for level in params[g]]
                              for g in ("rows", "life", "shape", "deform", "detail")}})

    def calibrate_split(self, side: int = 1024, times=(0.0, 60.0, 180.0)) -> None:
        """C2: centre the broad total, as O's offset centres O's total (point samples)."""
        target_texture = self.context.texture((side, side), 2, dtype="f4")
        target = self.context.framebuffer(color_attachments=[target_texture])
        previous = self.context.fbo
        self._set("morph_split_offset", 0.0)
        self.program["morph_split_raw"].value = 1
        self.program["flow_side"].value = float(side)
        centres = (np.arange(side) + 0.5) / side - 0.5
        radius = np.hypot(centres[None, :], centres[:, None]) * self.extent
        annulus = (radius > self.radii[0]) & (radius < self.radii[1])
        broad = []
        for time in times:
            self.prepare(time)
            self._bind_index()
            target.use()
            self.program["flow_time"].value = time
            self.quad.render(mode=moderngl.TRIANGLES, vertices=3)
            values = np.frombuffer(target_texture.read(alignment=1), np.float32).reshape(side, side, 2)
            broad.append(values[..., 0][annulus])
        self.program["morph_split_raw"].value = 0
        self.program["flow_side"].value = float(self.settings.size)
        try:
            previous.use()
        except AttributeError:
            pass
        target.release()
        target_texture.release()
        self.morph["split_offset"] = float(np.concatenate(broad).mean())
        self._set("morph_split_offset", self.morph["split_offset"])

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
        self.split_norm = (1.0, 1.0)
        if self.split:
            # E: means of the thermal factor and of the intermittent channel, over three times.
            sigma, flux_exponent = self.settings.parameters[:2]
            thermal, intermittent = [], []
            for time in (0.0, 60.0, 180.0):
                self.update(time, force=True)
                both = self.read_split(0)
                z = (both[..., 0] - TRACER_MEAN) / TRACER_SD
                thermal.append(np.exp(sigma * flux_exponent * z)[annulus])
                intermittent.append(np.maximum(both[..., 1], 0.0)[annulus])
            self.split_norm = (float(np.concatenate(thermal).mean()), float(np.concatenate(intermittent).mean()))
            self.update(0.0, force=True)
        if self.settings.mapping == "E":
            both = self.read_split(0)
            sigma, flux_exponent, _, share = self.settings.parameters
            z = (both[..., 0] - TRACER_MEAN) / TRACER_SD
            modulation = (1 - share) * np.exp(sigma * flux_exponent * z) / self.split_norm[0] \
                + share * np.maximum(both[..., 1], 0.0) / self.split_norm[1]
        else:
            modulation = mapping_modulation(level0, low, self.settings.mapping, self.settings.parameters)
        self.time = None
        return float(modulation[annulus].mean())

    def bind(self, program: moderngl.Program, unit: int = 2) -> None:
        """Set the sampling uniforms on the scene program and bind the texture."""
        if self.extra is not None:             # JOURNEY-01/01: outer domains follow the inner field's time. Updated first: their
            self.extra.update(self.time if self.time is not None else 0.0)   # passes use units 2-12, which this field binds below
        if self.radiance is not None:          # LIGHT-01/02: the thermal material's filtered maps follow the field
            self.radiance.update(self)
            self.radiance.bind(program)
        if self.extra is not None:
            self.extra.bind(program)           # units 13-15 only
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
            "flow_split_norm": self.split_norm, "flow_split_part": getattr(self, "split_part", 0),
        }
        uniforms.update({"morph_" + name: value for name, value in self.morph.items() if "_mean_sd" not in name})
        if self.index is not None:
            # Scene diagnostics evaluate the exact field: records and index for this time.
            self.prepare(self.time if self.time is not None else 0.0)
            names, textures = self._index_textures()
            for offset, texture in enumerate(textures):
                texture.use(location=unit + 4 + offset)
            uniforms.update({name: unit + 4 + offset for offset, name in enumerate(names)})
            uniforms.update(self.index)
            uniforms["morph_loop_count"] = 4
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
        if self.radiance is not None:
            self.radiance.release()
        if self.extra is not None:
            self.extra.release()
            self.extra = None
        resources = [self.framebuffer, self.texture, self.quad, self.program, self.blackbody, self.calibration]
        if self.calibration is not None:
            resources.append(self.calibration_quad)
        if self.index is not None:
            resources += [self.records_framebuffer, *self.records, self.records_quad, self.records_program,
                          *self.index_framebuffers, *self.index_textures]
            if self.index_textures:
                resources += [self.index_quad, self.index_program]
        for resource in resources:
            if resource is not None:
                resource.release()
