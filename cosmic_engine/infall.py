from dataclasses import dataclass
from math import sqrt


HORIZON_RADIUS = 2.0
END_RADIUS = 0.75
FREE_FALL_FACTOR = 1.5 * sqrt(2.0)
APPROACH_FRACTION = 0.8


@dataclass(frozen=True)
class RadialInfall:
    """Free fall from rest at infinity, in units with G = c = M = 1."""

    start_radius: float = 30.0

    def time_at_radius(self, radius: float) -> float:
        return (self.start_radius**1.5 - radius**1.5) / FREE_FALL_FACTOR

    def radius_at_time(self, proper_time: float) -> float:
        if proper_time >= self.time_at_radius(END_RADIUS):
            return END_RADIUS
        return (self.start_radius**1.5 - FREE_FALL_FACTOR * max(0.0, proper_time))**(2 / 3)


@dataclass(frozen=True)
class InfallTimeline:
    duration: float

    @property
    def crossing_time(self) -> float:
        return APPROACH_FRACTION * self.duration

    def proper_time_at(self, playback_time: float, fall: RadialInfall) -> float:
        time = max(0.0, min(playback_time, self.duration))
        crossing = self.crossing_time
        horizon = fall.time_at_radius(HORIZON_RADIUS)
        end = fall.time_at_radius(END_RADIUS)
        if time >= self.duration:
            return end
        if time >= crossing:
            fraction = (time - crossing) / (self.duration - crossing)
            return horizon + fraction * (end - horizon)

        # Match the positive interior clock rate at the join without a pause.
        interior_rate = (end - horizon) / (self.duration - crossing)
        fraction = time / crossing
        correction = horizon - interior_rate * crossing
        return horizon * fraction + correction * fraction**2 * (1.0 - fraction)
