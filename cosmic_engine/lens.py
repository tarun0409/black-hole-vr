"""LENS-01/02 experimental lens-aware pixel footprints: shader switches and per-observer constants.

The mode is off by default; the production shader is then compiled exactly as before. Each mode
maps to (LENS_STARS, LENS_DIFFUSE, LENS_NONLINEAR); see shaders/lens_footprint.glsl. LENS-01/03 adds
the disk modes (DISK_MODES, shaders/lens_disk.glsl), also off by default and independent of the sky mode.
"""
from functools import lru_cache
from importlib.resources import files
import json
from math import atan2, log, sqrt

import numpy as np

MODES = {
    "off": None,
    "point": (1, 1, 1),     # candidate: point stars, diffuse box integration, nonlinear strata
    "finite": (2, 1, 1),    # the same with finite, resolved stars of the production width
    "linear": (1, 1, 0),    # ablation: no nonlinear strata
    "stars": (1, 0, 1),     # ablation: lens-aware stars only
    "diffuse": (0, 1, 1),   # ablation: lens-aware diffuse sky only, production stars
    "point-strip": (1, 1, 1),   # LENS-01/03: point, counting the stars beside the walked strip in the remainder
}
STRIP = {"point-strip"}


# LENS-01/03 experimental lensed disk footprints (shaders/lens_disk.glsl), independent of the sky mode:
# (LENS_DISK method, hardware anisotropy of the disk texture, LENS_DISK_EDGE, two-pass subdivision).
DISK_MODES = {
    "off": None,
    "grad": (1, 16, 1, 0),            # corrected footprint, hardware anisotropic filtering (16:1)
    "grad-iso": (1, 1, 1, 0),         # ablation: corrected footprint, isotropic trilinear (level of the major axis)
    "line": (2, 16, 1, 0),            # extended: up to LENS_DISK_TAPS hardware-filtered parts along the major axis
    "line-emission": (3, 16, 1, 0),   # as line, the emission evaluated per part and averaged
    "grad-smooth": (1, 16, 0, 0),     # ablation: production's edge-ramp form with the corrected width
    "line-emission-exact": (3, 16, 2, 0),     # RING-01/01: exact straight-edge (trapezoid) inner-edge coverage
    "line-emission-x-exact": (3, 16, 2, 4),
    "line-x": (2, 16, 1, 4),          # line, nonlinear samples re-rendered as 4 x 4 sub-samples (two passes)
    "line-emission-x": (3, 16, 1, 4),
    # RING-01/02 (experimental): as line-emission-x-exact, and samples within a few footprints of the critical
    # curve integrated by graded sub-sampling (GRADED: strips across alpha x points per strip; lens_disk.glsl).
    "line-emission-xg-exact": (3, 16, 2, 4),
    "line-emission-xg-fine-exact": (3, 16, 2, 4),
    # RING-01/03 (experimental): the graded modes with near-critical escaping sub-samples evaluated through the
    # float64 orbit table (cosmic_engine/orbit_table.py): xgt the whole orbit (H3); xgt4 RK4 with crossings 4+ from
    # the table (H1); xgt34 H1 and crossing 3 too inside the horizon (H2).
    "line-emission-xgt-exact": (3, 16, 2, 4),
    "line-emission-xgt-fine-exact": (3, 16, 2, 4),
    "line-emission-xgt4-exact": (3, 16, 2, 4),
    "line-emission-xgt34-exact": (3, 16, 2, 4),
    "line-emission-xgt-q-exact": (3, 16, 2, 4),     # 32 x 8 per S1 sample (more samples across psi)
    "line-emission-xgt-qq-exact": (3, 16, 2, 4),    # 64 x 16 per S1 sample
}
# Strips x points per S1 sample (each S1 sample covers half a pixel per axis): 32 x 2 is 256 rays per pixel in the
# graded band (tools/ring02_candidates.py graded-64x4), 64 x 4 is 1024 (graded-128x8).
GRADED = {"line-emission-xg-exact": (32, 2), "line-emission-xg-fine-exact": (64, 4),
          "line-emission-xgt-exact": (32, 2), "line-emission-xgt-fine-exact": (64, 4),
          "line-emission-xgt4-exact": (32, 2), "line-emission-xgt34-exact": (32, 2),
          "line-emission-xgt-q-exact": (32, 8), "line-emission-xgt-qq-exact": (64, 16)}
# RING-01/03: first crossing read from the float64 orbit table: 1 the whole orbit (H3), 4 (H1), "H2" (3 inside
# the horizon, else 4).
ORBIT_TABLE = {"line-emission-xgt-exact": 1, "line-emission-xgt-fine-exact": 1, "line-emission-xgt4-exact": 4,
               "line-emission-xgt34-exact": "H2", "line-emission-xgt-q-exact": 1, "line-emission-xgt-qq-exact": 1}


def table_from(disk: str, radius: float) -> int:
    spec = ORBIT_TABLE[disk]
    return (3 if radius < 2.0 else 4) if spec == "H2" else int(spec)


def defines(mode: str, disk: str = "off") -> str:
    """Shader switches for a sky mode (MODES) and a disk mode (DISK_MODES); empty when both are off."""
    if mode not in MODES:
        raise ValueError(f"Unknown lens footprint mode {mode}")
    if disk not in DISK_MODES:
        raise ValueError(f"Unknown lens disk mode {disk}")
    if MODES[mode] is None and DISK_MODES[disk] is None:
        return ""
    text = "#define LENS_SENSITIVITY\n"
    if MODES[mode] is not None:
        stars, diffuse, nonlinear = MODES[mode]
        text += (f"#define LENS_FOOTPRINT\n#define LENS_STARS {stars}\n#define LENS_DIFFUSE {diffuse}\n"
                 f"#define LENS_NONLINEAR {nonlinear}\n")
        if mode in STRIP:
            text += "#define LENS_STAR_STRIP\n"
    if DISK_MODES[disk] is not None:
        method, _, edge, subdivision = DISK_MODES[disk]
        text += f"#define LENS_DISK {method}\n#define LENS_DISK_EDGE {edge}\n"
        if subdivision:
            text += f"#define LENS_DISK_EXCEPTIONAL\n#define LENS_DISK_SUBDIVISION {subdivision}\n"
        if disk in GRADED:
            u, v = GRADED[disk]
            text += f"#define LENS_DISK_GRADED\n#define LENS_DISK_GRADED_U {u}\n#define LENS_DISK_GRADED_V {v}\n"
        if disk in ORBIT_TABLE:
            text += "#define LENS_ORBIT_TABLE\n"
    return text


def disk_two_pass(disk: str) -> bool:
    """Whether a disk mode renders its nonlinear samples again in a second, subdivided pass."""
    return DISK_MODES[disk] is not None and DISK_MODES[disk][3] > 0


def disk_anisotropy(disk: str) -> float | None:
    """The disk texture's maximum anisotropy for a disk mode (None leaves the texture as configured)."""
    return None if DISK_MODES[disk] is None else float(DISK_MODES[disk][1])


@lru_cache(maxsize=1)
def tables() -> dict:
    """Measured constants (tools/lens02_tables.py): the critical-curve offset C(r) and star means."""
    return json.loads(files("cosmic_engine").joinpath("data/lens_footprint.json").read_text(encoding="utf-8"))


def critical_angle(radius: float, falling: bool = True) -> float:
    """The critical (shadow-edge) launch angle alpha_c from the outward radial: the static observer's
    (Perlick and Tsupko), aberrated for the radially falling one (LENS-01/01; RING-01/02 graded sub-sampling)."""
    static = (3.0 - radius) * sqrt((radius + 6.0) / radius ** 3)
    c = static
    if falling:
        k2, v = 27.0 / radius ** 2, sqrt(2.0 / radius)
        c = (static - k2 * v) / (1.0 + k2 * v * v)
    return atan2(sqrt(max(1.0 - c * c, 0.0)), c)


@lru_cache(maxsize=1)
def _graded_reach_table() -> np.ndarray:
    data = json.loads(files("cosmic_engine").joinpath("data/ring_graded.json").read_text(encoding="utf-8"))
    return np.asarray(data["reach"], float)


def graded_reach(radius: float) -> float:
    """How far (radians of launch angle) from the critical curve third-order disk images reach, for a falling
    observer (RING-01/02 tools/ring02_reach.py, float64), interpolated in log r with a 10% margin."""
    table = _graded_reach_table()
    return 1.1 * float(np.interp(log(radius), np.log(table[:, 0]), table[:, 1]))


def critical_offset(radius: float, falling: bool = True) -> float:
    """C in Phi ~ C - ln(alpha_c - alpha) near the critical direction, for an observer at radius."""
    table = np.asarray(tables()["critical_offset"]["falling" if falling else "static"])
    return float(np.interp(log(radius), np.log(table[:, 0]), table[:, 1]))


def star_means(seed: int = 42) -> dict:
    """The point-star layers' mean radiance for a star seed. Seed 42 has the LENS-01/02 constants; other
    seeds are calibrated in LENS-01/03 (tools/lens03_star_means.py). Uncalibrated seeds are refused:
    the layers' means differ by up to a few percent between seeds."""
    data = tables()
    if seed == 42:
        return data["star_mean"]
    by_seed = data.get("star_mean_by_seed", {})
    if str(seed) not in by_seed:
        raise ValueError(f"Star seed {seed} has no point-star constants; calibrated seeds are 42 and "
                         f"{', '.join(sorted(by_seed, key=int)) or 'none'}. Run tools/lens03_star_means.py {seed} {seed}.")
    return by_seed[str(seed)]


def set_uniforms(program, radius: float, falling: bool = True, seed: int = 42) -> None:
    """Per-observer and per-catalogue constants; no effect on a program without the mode."""
    if "lens_critical_offset" in program:
        program["lens_critical_offset"].value = critical_offset(radius, falling)
    if "lens_alpha_c" in program:      # RING-01/02 graded sub-sampling: the observer's critical angle
        program["lens_alpha_c"].value = critical_angle(radius, falling)
    if "lens_graded_reach" in program:
        program["lens_graded_reach"].value = graded_reach(radius)
    if "lens_star_mean1" not in program and "lens_star_mean2" not in program:
        return
    means = star_means(seed)
    for name in ("lens_star_mean1", "lens_star_mean2"):
        if name in program:
            program[name].value = tuple(means[name])
