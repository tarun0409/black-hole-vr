"""SCIENCE-01/01 (experimental, disk_delay != ""): the disk seen at its emission times instead of on one time slice.

A frame at observer time T_obs receives light that left the disk D = T_obs - T_em earlier (Painleve-Gullstrand time, M): 340 M for the inner
disk at the film's opening, 6 to 30 M near the hole, longer still for later images. The accepted renderer (disk_delay = "") shows the slice
T_obs everywhere. Modes:
    phase   the same slice, every lookup turned back by the Keplerian angle of its whole lookback: the right place, the wrong age
    pivot   each of the four material domains holds its own slice at a reference lookback D_p(domain, r_obs); lookups are turned by what remains,
            D - D_p. No extra textures: the domains have separate fields already
The reference lookback keeps its full change along the fall, so the material visibly runs faster on the approach, as it should.

PIVOT: Chebyshev coefficients in x = (2 ln(r + 2) - ln 302 - ln 2.75) / (ln 302 - ln 2.75) of the solid angle x omega mean of D over the direct
image of each domain (tools/science01_survey.py pivot, for the film's camera and fall from 300 r_g). Held constant inside 5 r_g: the rest of
the fall lasts 10 M and D_p moves by under 1 M. The pivot is an expansion point, not a result: the shader uses every ray's own D.
Material times before the opening event are negative; the generator is defined there (docs/SCIENCE-01-01.md).
"""
from __future__ import annotations

import math

import numpy as np

MODES = ("phase", "pivot")
PIVOT = ((100.43696, 150.50593, 72.77610, 20.22585, 5.27210, 2.74161, 0.14347, -0.45552, 0.12130, 0.21714, -0.05636, -0.18603, 0.08674),
         (95.59100, 133.12982, 79.01320, 27.57816, 2.38511, -0.57502, 1.06569, 0.78636, 0.20115, -0.21826, -0.40245, -0.06212, 0.37558),
         (98.98993, 77.54526, 63.62081, 39.42127, 14.45661, 1.11056, -0.92478, -0.14188, -0.36870, -1.20127, -0.49255, 0.24555, 0.84127),
         (146.42359, 4.69687, 16.76801, 25.41942, 22.67817, 13.14942, 4.44626, -0.87094, -1.99251, -1.52879, -0.61592, 0.07049, 0.27079))
HOLD = 5.0


def defines(argv) -> str:
    mode = getattr(argv, "disk_delay", "")
    if not mode:
        return ""
    if mode not in MODES:
        raise ValueError(f"disk_delay must be one of {MODES}")
    if not argv.disk_extent > 0 or argv.disk_domain_basis != "cool" or argv.lens_disk == "off" or argv.disk_outer_smooth:
        raise ValueError("disk_delay needs the extended disk with the cool basis and a lens_disk mode, without disk_outer_smooth")
    return "#define DISK_DELAY\n"


def pivot(radius: float) -> np.ndarray:
    """Reference lookback (M) of the four material domains for an observer at `radius`."""
    a, b = math.log(2.75), math.log(302.0)
    x = (2 * math.log(max(radius, HOLD) + 2) - a - b) / (b - a)
    return np.array([np.polynomial.chebyshev.chebval(x, c) for c in PIVOT])


class DiskDelay:
    """Chooses the domains' slices and tells the scene shader which ones it holds."""

    def __init__(self, mode: str, clock_scale: float, fall):
        self.mode, self.scale, self.fall = mode, clock_scale, fall
        self.rate = clock_scale * 1.4 * 6 ** 1.5 / 4            # generator pattern speed x r^1.5 per M
        self.left = self.right = (0.0, 0.0, 0.0, 0.0)            # weights of a ladder of slices (tools/science01_methods.py); 0: one slice
        self.image = 0

    def lookbacks(self, proper_time: float) -> np.ndarray:
        return np.zeros(4) if self.mode == "phase" else pivot(self.fall.radius_at_time(proper_time))

    def update(self, flow, disk_time: float, tiles: int) -> None:
        """Fields for a frame whose observer clock reads disk_time (generator units, = scale T_obs / 4)."""
        times = disk_time - self.scale * self.lookbacks(4 * disk_time / self.scale) / 4
        flow.extra.times = tuple(float(t) for t in times[1:])
        flow.update(float(times[0]), tiles=tiles)

    def bind(self, program, flow, proper_time: float) -> None:
        """Lookback of the slices actually held, seen from the exact time of the rays drawn next (a sub-sample may reuse a field)."""
        held = (flow.time, *flow.extra.times)
        for name, value in (("disk_delay_slice", tuple(proper_time - 4 * t / self.scale for t in held)), ("disk_delay_left", tuple(self.left)), ("disk_delay_right", tuple(self.right)), ("disk_delay_rate", self.rate), ("disk_delay_image", self.image)):
            if name in program:
                program[name].value = value
