"""SCIENCE-01/01: emission times. Units, sign and epoch; three independent lookbacks; the opt-in renderer mode and its untouched off path."""
import json
import math
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science01_delay as D  # noqa: E402
from cosmic_engine import disk_delay as DD  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "set COSMIC_TEST_OPENGL=1")


class Fixture(unittest.TestCase):
    """The reviewer's prescribed opening rays (22 degrees, 300 r_g, inward past branch)."""
    ROWS = ((10.0, 3.88131538434, 339.6321905234, 10.74011289), (60.0, 27.50993843367, 276.1690910754, 0.59422127))

    def test_impact_parameter_and_lookback(self):
        for rho, b, d, phase in self.ROWS:
            got = D.fixture(300.0, rho, math.radians(22))
            self.assertAlmostEqual(got[0], b, places=9)
            self.assertAlmostEqual(got[1], d, places=8)
            self.assertAlmostEqual(D.omega(rho) * got[1], phase, places=7)

    def test_generator_time_is_converted_once(self):
        self.assertAlmostEqual(D.generator_time(-339.6321905234), -16.50646, places=5)
        self.assertEqual(D.CLOCK, PRESETS["I8-DEV"].material_clock_scale)
        # pattern speed 1.4 (6/r)^1.5 per generator unit is r^-1.5 per M
        self.assertAlmostEqual(1.4 * (6 / 10) ** 1.5 * D.generator_time(1.0), 10 ** -1.5, places=14)


class Paths(unittest.TestCase):
    def test_two_integrators_agree_for_every_kind_of_ray(self):
        from journey02_retarded import trace as affine
        rng = np.random.default_rng(0)
        for r0 in (300.0, 14.0, 2.02, 2.0, 1.25):
            d = rng.normal(size=(600, 3))
            a = D.trace(r0, d, kmax=2, r_out=600.0)
            rho, dT, *_ = affine(r0, d, r_out=600.0, kmax=2, step=0.005)
            both = np.isfinite(rho)
            self.assertTrue((both == np.isfinite(a["rho"])).all(), r0)
            self.assertLess(np.abs(a["D"] + dT)[both].max(), 1e-3, r0)
            two = both.all(1)
            self.assertTrue((a["D"][two, 1] > a["D"][two, 0]).all())
            self.assertGreater(np.nanmin(a["D"]), 0)

    def test_emission_time_runs_at_the_photon_energy(self):
        """dT_em / dT_obs of a fixed source is 1 / E: the images of one source, independently of any integral."""
        r0, tau = 14.0, 1.0
        move = lambda s: (r0 ** 1.5 - s * 1.5 * math.sqrt(2) * tau) ** (2 / 3)
        for a, b, c in zip(D.images(r0, 8.0, 0.4, 2), D.images(move(1), 8.0, 0.4, 2), D.images(move(-1), 8.0, 0.4, 2)):
            self.assertAlmostEqual(1 - (b["D"] - c["D"]) / (2 * tau), a["dTem_dTobs"], places=3)

    def test_covector_is_the_gradient(self):
        r0, rho, psi, e = 5.0, 12.0, 2.5, 1e-3
        x, y = rho * math.cos(psi), rho * math.sin(psi)
        at = lambda X, Y: D.images(r0, math.hypot(X, Y), math.atan2(Y, X), 1)[0]
        g = D.trace(r0, np.array([at(x, y)["direction"]]), kmax=1)
        self.assertAlmostEqual(g["gx"][0, 0], (at(x + e, y)["D"] - at(x - e, y)["D"]) / (2 * e), places=5)
        self.assertAlmostEqual(g["gy"][0, 0], (at(x, y + e)["D"] - at(x, y - e)["D"]) / (2 * e), places=5)


class Option(unittest.TestCase):
    def test_default_is_off_and_digests_are_unchanged(self):
        rec = json.loads((ROOT / "tools/data/science01_freeze/i8.json").read_text())
        for n, v in rec["presets"].items():
            self.assertEqual(PRESETS[n].disk_delay, "")
            self.assertEqual(PRESETS[n].digest(), v["digest"], n)
        c = PRESETS["I8-DEV"]
        self.assertNotIn("--disk-delay", c.scene_args())
        self.assertNotEqual(replace(c, disk_delay="pivot").digest(), c.digest())
        self.assertIn("--disk-delay", replace(c, disk_delay="pivot").scene_args())

    def test_defines_are_refused_where_the_mapping_does_not_apply(self):
        good = dict(disk_delay="pivot", disk_extent=200.0, disk_domain_basis="cool", lens_disk="line-emission-exact", disk_outer_smooth="")
        self.assertEqual(DD.defines(SimpleNamespace(**good)), "#define DISK_DELAY\n")
        self.assertEqual(DD.defines(SimpleNamespace(**{**good, "disk_delay": ""})), "")
        for bad in (dict(disk_delay="other"), dict(disk_extent=0.0), dict(disk_domain_basis="accepted"), dict(lens_disk="off"), dict(disk_outer_smooth="400,486")):
            with self.assertRaises(ValueError):
                DD.defines(SimpleNamespace(**{**good, **bad}))

    def test_slices_keep_the_whole_lookback(self):
        """At the opening every domain holds material from before the film; nothing is clamped at zero."""
        fall = SimpleNamespace(radius_at_time=lambda tau: (300 ** 1.5 - 1.5 * math.sqrt(2) * tau) ** (2 / 3))
        d = DD.DiskDelay("pivot", D.CLOCK, fall)
        self.assertAlmostEqual(d.rate, 1.0, places=14)
        p = d.lookbacks(0.0)
        self.assertTrue((p > 200).all() and p[0] > 340)
        self.assertEqual(DD.DiskDelay("phase", D.CLOCK, fall).lookbacks(0.0).tolist(), [0.0] * 4)
        flow = SimpleNamespace(extra=SimpleNamespace(times=None), time=None)
        flow.update = lambda t, tiles: setattr(flow, "time", t)
        d.update(flow, 0.0, 4)
        self.assertAlmostEqual(flow.time, D.generator_time(-p[0]))
        program = {k: SimpleNamespace(value=None) for k in ("disk_delay_slice", "disk_delay_rate")}
        d.bind(program, flow, 0.5)                     # a later sub-sample that reuses this field sees it half an M further back
        np.testing.assert_allclose(program["disk_delay_slice"].value, p + 0.5)


@GL
class Renderer(unittest.TestCase):
    SMALL = dict(width=256, shutter_degrees=0.0, spatial_samples=1, boundary_total=0)

    def test_off_path_has_no_trace_of_the_mode(self):
        from journey04_state import Study
        with Study("crop", width=64) as s:
            self.assertFalse([n for n in s.r.view.program if "delay" in n])
            self.assertIsNone(s.r.delay)

    def test_opening_frame_random_access_and_ladder_weights(self):
        from journey04_state import L, Study
        from science01_methods import Ladder, rungs_for
        with Study("crop", disk_delay="pivot", **self.SMALL) as s:
            s.r.render(0.0, s.shot)
            first = s.linear()
            self.assertTrue(np.isfinite(first).all())
            self.assertLess(max(s.r.flow.time, *s.r.flow.extra.times), -10.0)
            t = s.at_radius(14.0)["t"]
            s.r.render(t, s.shot)
            s.r.render(0.0, s.shot)
            self.assertTrue((s.linear() == first).all())
            # flat material: any ladder of slices must add up to the single slice, in every domain and join
            r, real = s.r, s.r._field

            def flat(disk_time):
                real(disk_time)
                r.flow.extra.update(r.flow.time)
                r.flow.radiance.update(r.flow)
                for m in (r.flow.radiance, *r.flow.extra.materials):
                    m.map.write(np.ones((*m.map.size, 4), np.float16).tobytes())
                    m.map.build_mipmaps()
            r._field = flat
            r.view.sky.gain = 0.0
            r.render(t, s.shot)
            one = s.linear() @ L
            base, total = r.delay, 0.0
            rungs = rungs_for([[5.6, 72.0], [5.7, 90.0], [27.0, 166.0], [110.0, 212.0]], 10.0)
            lad = r.delay = Ladder(base, rungs)
            for i in range(max(map(len, rungs))):
                lad.i = i
                r.render(t, s.shot)
                total = total + s.linear().astype(np.float64)
            r.delay = base                                   # what the renderer made is what it releases
            on = one > 1e-6 * one.max()
            np.testing.assert_allclose((total @ L)[on] / one[on], 1.0, atol=1e-4)


if __name__ == "__main__":
    unittest.main()
