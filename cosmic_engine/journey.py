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

# JOURNEY-01/03 schedules from 300 r_g (fractions of the film): less time on the approach, more between 18 and 2 r_g, where the disk
# turns from the ground below into an arch around the observer, and a shorter interior. Provisional, not selected.
SCHEDULES = {
    "A-7.5min": (450.0, BEATS[300.0]),
    "B-7.5min": (450.0, ((0.0, 300.0), (0.08, 245.0), (0.22, 105.0), (0.36, 43.0), (0.49, 18.0), (0.60, 10.0), (0.69, 6.2), (0.79, 4.0), (0.87, 2.75), (0.925, 2.0), (1.0, 0.75))),
    "C-6min": (360.0, ((0.0, 300.0), (0.08, 240.0), (0.21, 100.0), (0.34, 42.0), (0.46, 18.0), (0.57, 10.0), (0.66, 6.2), (0.77, 4.0), (0.855, 2.75), (0.91, 2.0), (1.0, 0.75))),
    "D-9min": (540.0, ((0.0, 300.0), (0.08, 248.0), (0.23, 107.0), (0.37, 44.0), (0.50, 18.0), (0.61, 10.0), (0.70, 6.2), (0.80, 4.0), (0.88, 2.75), (0.935, 2.0), (1.0, 0.75))),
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


# JOURNEY-01/03 presentation candidate B (sky gain x 0.5): (radius, EV). The last leg spans 6 to 1 r_g, so crossing the
# horizon is no event. Held at -0.4 EV the blueshifted ring would clip 9% of the disk's visible area at 1 r_g and 15% at the end;
# with the last leg it is 3% and 7%.
EXPOSURE_B = ((300.0, 0.1), (30.0, -0.4), (6.0, -0.4), (1.0, -0.9))


def exposure_curve(name: str):
    """The exposure function of RenderConfig.exposure_curve: "B" (JOURNEY-01/03) or "C" (JOURNEY-01/02)."""
    return {"B": exposure_path, "C": authored_exposure}[name]


def exposure_path(radius: float, nodes=EXPOSURE_B) -> float:
    """A global exposure (EV) as a function of the observer's radius only: smoothsteps in ln r between the nodes (continuous with a
    continuous first derivative, zero at every node), constant outside them."""
    if radius >= nodes[0][0]:
        return nodes[0][1]
    for (r0, e0), (r1, e1) in zip(nodes, nodes[1:]):
        if radius >= r1:
            t = math.log(r0 / radius) / math.log(r0 / r1)
            return e0 + (e1 - e0) * t * t * (3 - 2 * t)
    return nodes[-1][1]
