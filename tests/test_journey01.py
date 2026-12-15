"""JOURNEY-01/01: the extended physical disk (experimental, disk_extent > 0), its radial flux and reach, and the I7 freeze."""
import hashlib
import json
import math
import os
import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import disk_domains as DD  # noqa: E402
from cosmic_engine.offline import LIGHT_DEFAULTS, PRESETS  # noqa: E402
from cosmic_engine.spectral_gpu import page_thorne_flux  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


class RadialFlux(unittest.TestCase):
    def test_implemented_flux_matches_the_closed_form_far_out(self):
        import light02_scenario as LS
        r = np.array([9.55, 18.0, 60.0, 200.0, 1000.0])
        np.testing.assert_allclose(page_thorne_flux(r), LS.pt_closed(r), rtol=5e-5)

    def test_annulus_share_and_peak_temperature(self):
        import light02_scenario as LS
        r = np.geomspace(6.0, 1e6, 400001)
        d = 4 * math.pi * r * LS.pt_closed(r) * LS.energy(r)
        d[0] = 0.0
        c = np.concatenate([[0.0], np.cumsum(0.5 * (d[1:] + d[:-1]) * np.diff(r))])
        eta = 1 - LS.energy(6.0)
        self.assertAlmostEqual(c[-1] / eta, 1.0, delta=2e-3)                         # integral = eta Mdot c^2
        self.assertAlmostEqual(np.interp(18.0, r, c) / eta, 0.285, delta=0.002)     # the accepted 28.5%


class Domains(unittest.TestCase):
    def test_domains_and_units(self):
        self.assertEqual(DD.domains_for(60.0), [(16.0, 54.0), (48.0, 162.0)])
        self.assertEqual(len(DD.domains_for(200.0)), 3)
        with self.assertRaises(ValueError):
            DD.domains_for(18.0)
        with self.assertRaises(ValueError):
            DD.domains_for(600.0)
        for (a0, b0), (a1, b1) in zip(DD.DOMAINS, DD.DOMAINS[1:]):
            self.assertLess(a1, b0)                                                  # neighbours overlap
        self.assertTrue(set(DD.UNITS).isdisjoint({16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 3}))

    def test_outer_profile_continues_the_accepted_table(self):
        from cosmic_engine.spectral_gpu import temperature_profile
        inner, r_in = temperature_profile()
        outer, r_out = DD.outer_profile(200.0)
        self.assertAlmostEqual(float(np.interp(18.0, r_in, inner)), float(outer[0]), places=3)
        self.assertTrue(np.all(np.diff(outer) < 0))                                  # cooler outward
        self.assertLess(outer[-1] * 29225.0, 5200.0)                                  # about 4,900 K at 200 r_g

    def test_new_fields_keep_every_digest(self):
        rec = json.loads((ROOT / "tools/data/journey01_freeze/i7.json").read_text())
        for name, v in rec["presets"].items():
            self.assertEqual(PRESETS[name].digest(), v["digest"], name)
        for key in ("disk_extent", "disk_domain_size", "disk_outer_edge"):
            self.assertIn(key, LIGHT_DEFAULTS)
        self.assertEqual(PRESETS["I7-DEV"].digest(), "b07f80e5d2531d55")
        self.assertNotIn("--disk-extent", PRESETS["I7-DEV"].scene_args())
        self.assertIn("--disk-extent", replace(PRESETS["I7-DEV"], disk_extent=200.0).scene_args())


class Reach(unittest.TestCase):
    def test_reference_crossings_reach_far_beyond_the_disk(self):
        import journey01_reach as R
        import lens01_reference as ref
        far = 0.0
        for alpha in (1.2, 1.6, 2.0, 2.4):                       # escaping rays from 30 r_g cross the plane far out
            path = ref.trace(30.0, math.cos(alpha), math.sin(alpha), True)
            self.assertEqual(path.kind, "escape")
            for beta in np.linspace(0.1, 6.2, 16):
                phi = R.first_crossing(beta)
                if phi < path.angle():
                    far = max(far, path.radius_at(phi) or 0.0)
        self.assertGreater(far, 200.0)


@GL
class ExtendedDiskGL(unittest.TestCase):
    def test_extended_disk_renders_and_keeps_the_inner_material(self):
        from cosmic_engine import offline as O
        shot = O.Shot("film", 0.0, O.FILM_SECONDS)
        out = {}
        for tag, kw in (("control", {}), ("extended", dict(disk_extent=60.0))):
            r = O.OfflineRenderer(replace(O.PRESETS["I7-DEV"], width=256, height=128, **kw))
            try:
                r.render(125.4, shot)
                out[tag] = (r.scene_linear(0, None), hashlib.sha256(r.flow.radiance.map.read(alignment=1)).hexdigest())
            finally:
                r.close()
        self.assertTrue(np.isfinite(out["extended"][0]).all())
        self.assertGreater(float(out["extended"][0].mean()), float(out["control"][0].mean()))   # more disk light
        self.assertEqual(out["extended"][1], out["control"][1])                                  # inner material unchanged


if __name__ == "__main__":
    unittest.main()
