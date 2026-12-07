from dataclasses import dataclass
from math import cos, hypot, radians, sin


@dataclass
class Camera:
    position: tuple[float, float, float] = (0.0, 0.0, 0.0)
    yaw: float = 0.0
    pitch: float = 0.0

    def basis(self) -> tuple[tuple[float, float, float], ...]:
        sy, cy = sin(self.yaw), cos(self.yaw)
        sp, cp = sin(self.pitch), cos(self.pitch)
        return (cy, 0.0, sy), (-sy * sp, cp, cy * sp), (sy * cp, sp, -cy * cp)

    def rotate(self, yaw_delta: float, pitch_delta: float) -> None:
        self.yaw = (self.yaw + yaw_delta) % radians(360)
        self.pitch = max(-radians(89), min(radians(89), self.pitch + pitch_delta))

    def update(self, dt: float, turn: tuple[int, int], move: tuple[int, int, int], speed: float) -> None:
        dt = max(0.0, min(dt, 0.1))
        self.rotate(turn[0] * dt, turn[1] * dt)
        distance = speed * dt / max(1.0, hypot(*move))
        displacement = tuple(
            distance * sum(axis * component for axis, component in zip(move, components))
            for components in zip(*self.basis())
        )
        self.position = tuple(a + b for a, b in zip(self.position, displacement))
