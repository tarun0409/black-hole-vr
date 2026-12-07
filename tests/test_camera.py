from math import hypot, radians
import unittest

from cosmic_engine.camera import Camera


class CameraTests(unittest.TestCase):
    def test_basis_is_orthonormal(self):
        basis = Camera(yaw=0.7, pitch=-0.4).basis()
        for i, axis in enumerate(basis):
            for j, other in enumerate(basis):
                self.assertAlmostEqual(sum(a * b for a, b in zip(axis, other)), float(i == j))

    def test_movement_follows_heading_without_diagonal_speedup(self):
        camera = Camera(yaw=radians(90))
        camera.update(0.1, (0, 0), (0, 0, 1), speed=2)
        self.assertAlmostEqual(camera.position[0], 0.2)
        self.assertAlmostEqual(camera.position[2], 0.0)
        camera = Camera()
        camera.update(0.1, (0, 0), (1, 1, 1), speed=2)
        self.assertAlmostEqual(hypot(*camera.position), 0.2)

    def test_pitch_and_large_time_steps_are_bounded(self):
        camera = Camera(pitch=radians(88))
        camera.update(5.0, (0, 1), (1, 0, 0), speed=2)
        self.assertAlmostEqual(camera.pitch, radians(89))
        self.assertAlmostEqual(hypot(*camera.position), 0.2)
