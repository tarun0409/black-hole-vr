"""JOURNEY-01/03: outer opaque disk, full-sphere presentation, schedules and the journey as one configuration."""
import math
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import disk_domains as DD  # noqa: E402
from cosmic_engine.infall import RadialInfall  # noqa: E402
from cosmic_engine.journey import EXPOSURE_B, SCHEDULES, PacedTimeline, exposure_curve, exposure_path  # noqa: E402
from cosmic_engine.offline import LIGHT_DEFAULTS, PRESETS  # noqa: E402
from journey03_layers import CANDIDATES, WORKING  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


class Options(unittest.TestCase):
    def test_new_options_leave_the_digests(self):
        self.assertEqual(PRESETS["I7-DEV"].digest(), "b07f80e5d2531d55")
        self.assertEqual(PRESETS["I6-REF"].digest(), "f1c79254b16d4052")
        for k in ("disk_outer_smooth", "disk_outer_ramp", "journey", "sky_gain_scale", "exposure_curve"):
            self.assertIn(k, LIGHT_DEFAULTS)
            self.assertNotEqual(replace(PRESETS["I7-DEV"], **{k: 2.0 if isinstance(LIGHT_DEFAULTS[k], float) else "x"}).digest(), "b07f80e5d2531d55")

    def test_outer_fade_is_checked(self):
        a = lambda **k: SimpleNamespace(**{**dict(disk_extent=563.0, disk_domain_basis="cool", disk_outer_smooth="400,486"), **k})
        self.assertEqual(DD.outer_smooth(a()), (400.0, 486.0))
        self.assertEqual(len(DD.domains_for(563.0, (400.0, 486.0))), 3)
        for bad in (a(disk_outer_smooth="100,200"), a(disk_outer_smooth="400"), a(disk_domain_basis="accepted"), a(disk_extent=100.0)):
            with self.assertRaises(ValueError):
                DD.outer_smooth(bad)
        with self.assertRaises(ValueError):
            DD.domains_for(563.0)


class Journey(unittest.TestCase):
    def test_schedules_are_smooth_monotonic_falls(self):
        fall = RadialInfall(300.0)
        for name, (dur, beats) in SCHEDULES.items():
            tl = PacedTimeline(dur, beats)
            t = np.linspace(0, dur, int(dur * 10) + 1)
            r = np.array([tl.radius_at(x) for x in t])
            self.assertTrue((np.diff(r) < 0).all(), name)
            self.assertAlmostEqual(r[0], 300.0)
            self.assertAlmostEqual(r[-1], 0.75)
            rate = np.gradient([tl.proper_time_at(x, fall) for x in t], t)
            self.assertLess(np.abs(np.gradient(np.log(rate), t))[10:-10].max(), 0.10, name)      # the clock never changes by 10% in a second

    def test_exposure_is_continuous_monotonic_and_slow(self):
        for r, ev in EXPOSURE_B:
            self.assertAlmostEqual(exposure_path(r), ev)
            self.assertAlmostEqual(exposure_path(r * 1.0001), exposure_path(r / 1.0001), places=4)
        self.assertEqual(exposure_path(1000.0), EXPOSURE_B[0][1])
        self.assertEqual(exposure_path(0.75), EXPOSURE_B[-1][1])
        for dur, beats in SCHEDULES.values():
            ev = np.array([exposure_path(PacedTimeline(dur, beats).radius_at(k / 10)) for k in range(int(dur * 10) + 1)])
            self.assertTrue((np.diff(ev) <= 1e-12).all())
            self.assertLess(np.abs(np.diff(ev)).max() * 10, 0.02)         # EV per second
        # nothing special happens at the horizon: the slope there is no local extremum of the last leg
        f = lambda r: (exposure_path(r * 1.001) - exposure_path(r / 1.001)) / 0.002
        self.assertLess(abs(f(2.0)), abs(f(math.sqrt(6.0))) + 1e-9)
        self.assertIs(exposure_curve("B"), exposure_path)

    def test_dark_cone_grows_but_most_of_the_sphere_stays_lit(self):
        import lens01_reference as ref
        half = [math.pi - math.acos(ref.critical_cosine(r, True)) for r in (3.0, 2.0, 1.0, 0.75)]
        self.assertEqual(half, sorted(half))
        self.assertLess((1 - math.cos(half[-1])) / 2, 0.24)               # captured share of the celestial sphere at the end


@GL
class Renders(unittest.TestCase):
    def frame(self, t=None, radius=None, sky=True, **ch):
        from cosmic_engine import offline as O
        r = O.OfflineRenderer(replace(PRESETS["I7-DEV"], width=512, height=256, **ch))
        try:
            if not sky:
                r.view.sky.gain = 0.0
            t = O.film_time_at_radius(radius, r.fall, r.timeline) if t is None else t
            rgb, _ = r.render(t, O.Shot("s", 0.0, r.timeline.duration))
            return rgb, r.scene_linear(t, None), r.view.display.look.exposure_ev
        finally:
            r.close()

    def test_the_configuration_renders_the_working_composition(self):
        """One RenderConfig (what production uses) gives the frame the study tool builds by hand."""
        from journey03_film import Journey as Tool
        rgb, linear, ev = self.frame(radius=20.0, **WORKING)
        self.assertAlmostEqual(ev, exposure_path(20.0), places=6)
        tool = Tool(width=512, height=256)
        try:
            img, _, _ = tool.frame(tool.time_at(20.0))
            self.assertTrue(np.array_equal(img, (rgb >> 8).astype(np.uint8)))      # the tool keeps the high byte of the 16-bit frame
            self.assertTrue(np.array_equal(tool.r.scene_linear(0, None), linear))
        finally:
            tool.r.close()

    def test_a_mismatched_journey_is_refused(self):
        from cosmic_engine import offline as O
        with self.assertRaises(ValueError):
            O.OfflineRenderer(replace(PRESETS["I7-DEV"], width=64, height=32, **{**WORKING, "video_minutes": 5.0}))

    def test_outer_cover_hides_sky_keeps_the_mean_light_and_the_inner_disk(self):
        c = dict(CANDIDATES["C200"], fall_start=400.0)
        light = lambda **k: self.frame(t=0.0, sky=False, **{**c, **k})[1]
        c200, c400 = light(), light(disk_extent=400.0)
        smooth = light(disk_extent=400.0, disk_outer_smooth="200,202")
        cover = light(**{k: v for k, v in CANDIDATES["O563"].items()})
        w = np.cos((0.5 - (np.arange(256) + 0.5) / 256) * np.pi)[:, None]
        area, total = lambda a: ((a.sum(-1) > 0) * w).sum(), lambda a: (a.sum(-1) * w).sum()
        self.assertGreater(area(cover), 1.5 * area(c400))
        outer, flat = total(c400) - total(c200), total(smooth) - total(c200)
        self.assertLess(abs(flat / outer - 1), 0.08)                      # the fade keeps the ring-mean radiance
        inner = c200.sum(-1) > 0                                          # directions that meet the disk inside 200 r_g: unchanged
        self.assertGreater(inner.sum(), 500)
        self.assertLess(float((np.abs(cover[inner] - c400[inner]).max(-1) / c400[inner].max(-1)).max()), 5e-4)      # rounding (1.7e-4)


if __name__ == "__main__":
    unittest.main()
