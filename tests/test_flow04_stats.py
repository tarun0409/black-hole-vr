"""Synthetic checks of the DISK-01/04 diagnostics, independent of any GPU capture."""

import unittest

import numpy as np

from tools.flow04_stats import (EXTENT, BAND, INNER, band_profile, comoving_correlation, e_folding,
                                fold_band, omega, pattern_speed, ring_sample, shift_rings)


def periodic_noise(rng, count, modes=40):
    theta = np.arange(count)*2*np.pi/count
    k = np.arange(1, modes+1)
    phases = rng.uniform(0, 2*np.pi, modes)
    return (np.cos(np.outer(theta, k)+phases)/k**0.5).sum(axis=1)


class Flow04StatisticsTests(unittest.TestCase):
    def test_shift_moves_pattern_in_positive_direction(self):
        ring = np.zeros(64)
        ring[3] = 1
        moved = shift_rings(ring, 5*2*np.pi/64)
        self.assertEqual(int(np.argmax(moved)), 8)

    def test_pattern_speed_recovers_rotation_rate(self):
        rng = np.random.default_rng(1)
        base = np.stack([periodic_noise(rng, 2048) for _ in range(2)])
        speeds = (0.83, -0.31)
        tracks = np.stack([[shift_rings(b, s*t) for b, s in zip(base, speeds, strict=True)]
                           for t in range(20)])
        for measured, expected in zip(pattern_speed(tracks, 1.0), speeds, strict=True):
            self.assertAlmostEqual(measured, expected, delta=0.002)

    def test_comoving_correlation_separates_rotation_from_renewal(self):
        rng = np.random.default_rng(2)
        speed = 0.6
        frozen = np.stack([shift_rings(periodic_noise(np.random.default_rng(3), 1024), speed*t)
                           for t in range(80)])
        lags = list(range(1, 40))
        self.assertGreater(min(comoving_correlation(frozen, speed, lags)), 0.999)
        # An AR(1) renewal with known memory, all of it carried along at the same speed.
        memory = 8.0
        keep = np.exp(-1/memory)
        state = periodic_noise(rng, 1024)
        renewed = []
        for _ in range(400):
            renewed.append(state)
            state = shift_rings(keep*state + np.sqrt(1-keep**2)*periodic_noise(rng, 1024), speed)
        values = comoving_correlation(np.stack(renewed), speed, lags)
        self.assertAlmostEqual(e_folding(lags, values), memory, delta=1.2)

    def test_ring_sample_follows_disk_coordinates(self):
        n = 512
        centers = (np.arange(n)+0.5)/n - 0.5
        x_field = np.tile(centers*EXTENT, (n, 1))
        ring = ring_sample(x_field, 10.0, 4)
        np.testing.assert_allclose(ring, [10, 0, -10, 0], atol=0.05)

    def test_fold_detects_rings_locked_to_renewal_bands(self):
        r = np.arange(6.3, 17.5, 0.01)
        lr = np.log(r/INNER)
        trend = 1 + 0.3*(r-6)/12
        banded = trend*(1 + 0.08*np.cos(2*np.pi*lr/BAND))
        _, amplitude = fold_band(r, banded)
        self.assertAlmostEqual(amplitude, 0.16, delta=0.02)
        _, flat = fold_band(r, trend)
        self.assertLess(flat, 0.005)

    def test_band_profile_of_constant_field_has_no_gradients(self):
        profile = band_profile(np.full((256, 256), 0.4, dtype=np.float32))
        self.assertTrue(np.allclose(profile["mean"], 0.4))
        self.assertLess(float(profile["variance"].max()), 1e-12)
        self.assertLess(float(profile["angular_gradient"].max()), 1e-9)

    def test_angular_speed_matches_shader_law(self):
        self.assertAlmostEqual(float(omega(6.0)), 1.4)
        self.assertAlmostEqual(float(omega(24.0)), 1.4/8)
        self.assertAlmostEqual(float(omega(3.0)), 1.4)


if __name__ == "__main__":
    unittest.main()
