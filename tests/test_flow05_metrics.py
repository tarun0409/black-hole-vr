"""Synthetic checks of the DISK-01/05 image metrics."""

import unittest

import numpy as np

from tools.flow05_metrics import BANDS, band_pass, detail_spectrum, interior, masked_blur, relative_contrast


class Flow05MetricTests(unittest.TestCase):
    def test_masked_blur_ignores_values_outside_the_mask(self):
        values = np.full((40, 40), 2.0)
        values[:, :20] = 1000.0
        mask = np.zeros((40, 40), bool)
        mask[:, 20:] = True
        np.testing.assert_allclose(masked_blur(values, mask, 3.0)[mask], 2.0, rtol=1e-9)

    def test_band_pass_selects_scale(self):
        y, x = np.indices((128, 128))
        fine = np.sin(2 * np.pi * x / 4.0)
        coarse = np.sin(2 * np.pi * x / 40.0)
        mask = np.ones((128, 128), bool)
        core = interior(mask, 34)
        fine_energy = [np.sqrt(np.mean(band_pass(fine, mask, a, b)[core] ** 2)) for a, b in BANDS]
        coarse_energy = [np.sqrt(np.mean(band_pass(coarse, mask, a, b)[core] ** 2)) for a, b in BANDS]
        self.assertEqual(int(np.argmax(fine_energy)), 0)
        self.assertGreaterEqual(int(np.argmax(coarse_energy)), 3)

    def test_detail_correlation_is_one_for_scaled_copy_and_zero_for_noise(self):
        rng = np.random.default_rng(3)
        reference = rng.normal(size=(96, 96))
        mask = np.ones((96, 96), bool)
        same = detail_spectrum(3.0 * reference + 7.0, mask, reference)
        self.assertGreater(same[0]["correlation"], 0.999)
        other = detail_spectrum(rng.normal(size=(96, 96)), mask, reference)
        self.assertLess(abs(other[0]["correlation"]), 0.1)

    def test_relative_contrast(self):
        values = np.linspace(1.0, 3.0, 1001)[None, :]
        stats = relative_contrast(values, np.ones_like(values, bool))
        self.assertAlmostEqual(stats["relative_p05_p95"], (2.9 - 1.1) / 4.0, places=3)


if __name__ == "__main__":
    unittest.main()
