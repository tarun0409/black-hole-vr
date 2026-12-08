"""LENS-01/02 experimental lens-aware pixel footprints: shader switches and per-observer constants.

The mode is off by default; the production shader is then compiled exactly as before. Each mode
maps to (LENS_STARS, LENS_DIFFUSE, LENS_NONLINEAR); see shaders/lens_footprint.glsl.
"""
from functools import lru_cache
from importlib.resources import files
import json
from math import log

import numpy as np

MODES = {
    "off": None,
    "point": (1, 1, 1),     # candidate: point stars, diffuse box integration, nonlinear strata
    "finite": (2, 1, 1),    # the same with finite, resolved stars of the production width
    "linear": (1, 1, 0),    # ablation: no nonlinear strata
    "stars": (1, 0, 1),     # ablation: lens-aware stars only
    "diffuse": (0, 1, 1),   # ablation: lens-aware diffuse sky only, production stars
}


def defines(mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"Unknown lens footprint mode {mode}")
    if MODES[mode] is None:
        return ""
    stars, diffuse, nonlinear = MODES[mode]
    return (f"#define LENS_FOOTPRINT\n#define LENS_STARS {stars}\n#define LENS_DIFFUSE {diffuse}\n"
            f"#define LENS_NONLINEAR {nonlinear}\n")


@lru_cache(maxsize=1)
def tables() -> dict:
    """Measured constants (tools/lens02_tables.py): the critical-curve offset C(r) and star means."""
    return json.loads(files("cosmic_engine").joinpath("data/lens_footprint.json").read_text(encoding="utf-8"))


def critical_offset(radius: float, falling: bool = True) -> float:
    """C in Phi ~ C - ln(alpha_c - alpha) near the critical direction, for an observer at radius."""
    table = np.asarray(tables()["critical_offset"]["falling" if falling else "static"])
    return float(np.interp(log(radius), np.log(table[:, 0]), table[:, 1]))


def set_uniforms(program, radius: float, falling: bool = True) -> None:
    """Per-observer and per-catalogue constants; no effect on a program without the mode."""
    if "lens_critical_offset" in program:
        program["lens_critical_offset"].value = critical_offset(radius, falling)
    means = tables()["star_mean"]
    for name in ("lens_star_mean1", "lens_star_mean2"):
        if name in program:
            program[name].value = tuple(means[name])
