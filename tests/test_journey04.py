"""JOURNEY-01/04: the I8-DEV preset, the domain crop, the shared film states and the ending's geometry."""
import json
import math
import os
import sys
import unittest
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine.offline import PRESETS  # noqa: E402
from journey03_layers import WORKING  # noqa: E402
from journey04_state import CROP, expected_proper_time, kepler_phase  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "set COSMIC_TEST_OPENGL=1")


class Configuration(unittest.TestCase):
    def test_i8_dev_is_the_studied_configuration(self):
        want = replace(PRESETS["I7-DEV"], name="I8-DEV", **{**WORKING, **CROP})
        self.assertEqual(asdict(PRESETS["I8-DEV"]), asdict(want))
        self.assertEqual(PRESETS["I8-DEV"].scene_args(), want.scene_args())
        self.assertEqual(PRESETS["I8-DEV"].material_clock_scale, 0.19440394783993475)

    def test_older_digests_are_unchanged(self):
        rec = json.loads((ROOT / "tools/data/journey04_freeze/journey03.json").read_text())
        for n, v in rec["presets"].items():
            self.assertEqual(PRESETS[n].digest(), v["digest"], n)
        self.assertEqual((PRESETS["I7-DEV"].digest(), PRESETS["I6-REF"].digest()), ("b07f80e5d2531d55", "f1c79254b16d4052"))
        self.assertEqual(replace(PRESETS["I7-DEV"], **WORKING).digest(), rec["working"]["WORKING"]["digest"])

    def test_production_lists_the_preset_and_its_length(self):
        c = PRESETS["I8-DEV"]
        self.assertEqual((c.width, c.height, c.fps, c.output_bits, round(c.video_minutes * 60 * c.fps)), (7680, 3840, 60.0, 10, 27000))


class Clock(unittest.TestCase):
    def test_proper_time_from_the_radius_alone(self):
        from journey04_clock import timeline
        tl, fall, c = timeline()
        for t in np.linspace(0, 450, 301):
            self.assertAlmostEqual(tl.proper_time_at(t, fall), expected_proper_time(tl.radius_at(t)), places=8)
        self.assertAlmostEqual(expected_proper_time(0.75), 2449.1835565653305, places=9)
        self.assertLess(abs(tl.radius_at(416.25) - 2.0), 1e-9)
        # the generator's pattern angle 1.4 (6 / r)^1.5 per unit of disk time equals r^-1.5 per M of proper time
        for rho in (6.0, 60.0, 190.0):
            angle = 1.4 * (6 / rho) ** 1.5 * expected_proper_time(14.0) / 4 * c.material_clock_scale
            self.assertAlmostEqual((angle - kepler_phase(rho, expected_proper_time(14.0)) + math.pi) % (2 * math.pi), math.pi, places=8)


class Ending(unittest.TestCase):
    def test_a_rectangle_is_dark_only_at_its_corner(self):
        from journey04_ending import corner, dark_half, outside_pixels
        self.assertAlmostEqual(corner(100, 100), 59.318, places=3)
        self.assertAlmostEqual(corner(100, 90), 57.268, places=3)
        self.assertAlmostEqual(dark_half(0.75), 57.462, places=3)
        self.assertAlmostEqual(outside_pixels(100, 100, dark_half(0.75)), 0.0101, places=4)
        self.assertEqual(outside_pixels(90, 90, 54.74), 0.0)


@GL
class Crop(unittest.TestCase):
    def test_cropped_cells_are_the_full_texture_cells(self):
        from journey04_crop import levels
        from journey04_state import Study
        keep = {}
        for v in ("fine", "crop"):
            with Study(v, width=256) as s:
                s.r.flow.extra.update(77.7)
                f, m = s.r.flow.extra.fields[2], s.r.flow.extra.materials[2]
                keep[v] = (levels(f.texture, f.components), levels(m.map, 4), f.texel, list(m.norm))
        a, b = keep["fine"], keep["crop"]
        self.assertEqual(a[2:], b[2:])
        for full, part in zip(a[:2], b[:2]):
            for k in range(11):
                n = part[k].shape[0]
                o = (full[k].shape[0] - n) // 2
                self.assertTrue((full[k][o:o + n, o:o + n] == part[k]).all() if n > 1 else full[k].shape[0] == 2)

    def test_crop_refuses_what_it_cannot_hold(self):
        from journey04_state import Study
        for changes in (dict(disk_domain_crop="0,0,1024"), dict(disk_domain_crop="0,0,4096"), dict(disk_domain_crop="0,1024,0"), dict(disk_extent=400.0)):
            with self.assertRaises(ValueError):
                Study("crop", width=64, **changes)

    def test_preset_frames_equal_the_study_path_and_layers_know_their_clock(self):
        from cosmic_engine import offline as O
        from journey04_state import Study
        with Study("crop", width=512) as s:
            t = s.at_radius(14.0)["t"]
            a, meta = s.render(t)
            la, rec = s.linear(), s.record(t, meta)
            self.assertNotEqual(s.key(t), s.key(t + 1 / 60))
            self.assertAlmostEqual(rec["proper_time"], rec["proper_time_expected"], places=7)
            self.assertEqual(rec["field_time_after_frame"], rec["sample_disk_times"][-1])
            self.assertEqual(set(rec["domain_times_after_frame"] + rec["material_times_after_frame"]), {rec["sample_disk_times"][-1]})
        r = O.OfflineRenderer(replace(PRESETS["I8-DEV"], width=512, height=256), require_renderer="RTX 3050")
        try:
            b, _ = r.render(t, O.Shot("journey", 0.0, 450.0))
            self.assertTrue((a == b).all())
            self.assertTrue((la == r.scene_linear(0, None)).all())
        finally:
            r.close()


if __name__ == "__main__":
    unittest.main()
