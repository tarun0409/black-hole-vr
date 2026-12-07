from argparse import ArgumentTypeError
import unittest

from cosmic_engine.plasma import resolve_plasma
from tools.disk_diagnostics import percentiles, srgb_linear


class PlasmaPresetTests(unittest.TestCase):
    def test_legacy_stays_available_without_plasma(self):
        self.assertIsNone(resolve_plasma("legacy", {}))
        with self.assertRaises(ArgumentTypeError):
            resolve_plasma("legacy", {"turbulence": 0.4})

    def test_controls_only_replace_the_named_preset_value(self):
        baseline = resolve_plasma("conservative", {})
        candidate = resolve_plasma("conservative", {"optical_depth": 4.5})
        self.assertEqual(candidate.temperature, baseline.temperature)
        self.assertEqual(candidate.optical_depth, 4.5)
        self.assertLess(baseline.turbulence, resolve_plasma("cinematic", {}).turbulence)

    def test_rejects_nan_and_geometrically_thick_values(self):
        for height in (float("nan"), 0.5, 0.0):
            with self.subTest(height=height), self.assertRaises(ArgumentTypeError):
                resolve_plasma("cinematic", {"aspect_ratio": height})

    def test_diagnostics_preserve_raw_units_and_decode_srgb(self):
        self.assertEqual(percentiles([]), {})
        self.assertEqual(percentiles([4.0] * 6)["contrast_p05_p95"], 0.0)
        self.assertLess(srgb_linear(128), 0.25)
        self.assertEqual(srgb_linear(255), 1.0)
