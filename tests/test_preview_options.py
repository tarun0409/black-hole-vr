import argparse
import unittest

from cosmic_engine.preview_options import parse_resolution, timing_label


class PreviewOptionsTests(unittest.TestCase):
    def test_positive_resolution(self):
        self.assertEqual(parse_resolution("1920x960"), (1920, 960))
        self.assertEqual(parse_resolution("800X600"), (800, 600))

    def test_invalid_resolution(self):
        for value in ("0x720", "1280x0", "1280", "-1x720", "wide", "1920x960x2"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                parse_resolution(value)

    def test_timing_uses_mean_frame_duration(self):
        self.assertEqual(timing_label(15, 0.5), "30.0 FPS | 33.33 ms/frame")
