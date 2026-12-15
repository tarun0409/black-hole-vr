"""JOURNEY-01/02 (experimental planning): playback pacing of the film's radial fall.

The observer's path and frame stay the accepted marginally bound geodesic (infall.RadialInfall); only the map from playback time to
the observer's proper time changes, so the local tetrad, aberration and frequency shifts at every radius are untouched. A pacing is a
list of (playback fraction, radius) waypoints joined by a monotone cubic (Fritsch-Carlson) in ln r: ln r is the natural coordinate of
an approach, since equal steps of ln r change the apparent size by equal factors. The clock rate d(tau)/ds is therefore continuous
everywhere, the horizon is not a waypoint's corner, and nothing happens there. Same interface as infall.InfallTimeline.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

# Provisional waypoints: (fraction of the film, radius as a fraction of the start radius or absolute below it).
# establishing / distant approach / the disk becomes a landscape / close material / strong field / interior.
BEATS = {
    300.0: ((0.0, 300.0), (0.10, 262.0), (0.30, 110.0), (0.48, 45.0), (0.64, 17.0), (0.76, 6.5), (0.84, 3.2), (0.89, 2.1), (1.0, 0.75)),
    400.0: ((0.0, 400.0), (0.10, 350.0), (0.31, 130.0), (0.49, 47.0), (0.65, 17.0), (0.76, 6.5), (0.84, 3.2), (0.89, 2.1), (1.0, 0.75)),
    600.0: ((0.0, 600.0), (0.10, 520.0), (0.33, 160.0), (0.51, 50.0), (0.66, 17.0), (0.77, 6.5), (0.84, 3.2), (0.89, 2.1), (1.0, 0.75)),
}


def _slopes(x, y):
    h, d = np.diff(x), np.diff(y) / np.diff(x)
    m = np.empty_like(y)
    m[0], m[-1] = d[0], d[-1]
    w1, w2 = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]
    same = d[:-1] * d[1:] > 0
    m[1:-1] = np.where(same, (w1 + w2) / np.where(same, w1 / np.where(same, d[:-1], 1) + w2 / np.where(same, d[1:], 1), 1), 0.0)
    return m


@dataclass(frozen=True)
class PacedTimeline:
    duration: float
    beats: tuple

    def radius_at(self, playback_time: float) -> float:
        x = np.array([b[0] for b in self.beats]) * self.duration
        y = np.log([b[1] for b in self.beats])
        m = _slopes(x, y)
        s = min(max(playback_time, 0.0), self.duration)
        k = int(np.clip(np.searchsorted(x, s, side="right") - 1, 0, len(x) - 2))
        h = x[k + 1] - x[k]
        t = (s - x[k]) / h
        return math.exp((1 + 2 * t) * (1 - t) ** 2 * y[k] + t * (1 - t) ** 2 * h * m[k] + t * t * (3 - 2 * t) * y[k + 1] + t * t * (t - 1) * h * m[k + 1])

    def proper_time_at(self, playback_time: float, fall) -> float:
        if abs(fall.start_radius - self.beats[0][1]) > 1e-9:
            raise ValueError("the pacing starts at another radius than the fall")
        return fall.time_at_radius(self.radius_at(playback_time))


def authored_exposure(radius: float, far_ev: float = 1.1, near_ev: float = -0.9, far: float = 300.0, near: float = 30.0) -> float:
    """JOURNEY-01/02 presentation candidate: a global exposure (EV) authored along the path, a smoothstep in ln r between `far` and
    `near` and constant outside. It depends on the observer's radius only, never on the image, so it cannot react to content."""
    t = min(max(math.log(far / radius) / math.log(far / near), 0.0), 1.0)
    return far_ev + (near_ev - far_ev) * t * t * (3 - 2 * t)
