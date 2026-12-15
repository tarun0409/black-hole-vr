"""JOURNEY-01/02: photometry, the cool spectral basis, outer-domain options, pacing, emission times and source snapshots."""
import hashlib
import math
import os
import sys
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import disk_domains as DD, source_snapshot as SS  # noqa: E402
from cosmic_engine.disk_material import NODES, slope  # noqa: E402
from cosmic_engine.infall import RadialInfall  # noqa: E402
from cosmic_engine.journey import BEATS, PacedTimeline, authored_exposure  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
DEV = dict(disk_extent=200.0, disk_domain_prefilter=0.7, disk_domain_basis="cool", disk_domain_blend=0.25, disk_domain_scales="0.94,0.69,0.57")


class Photometry(unittest.TestCase):
    def test_visible_band_is_not_zero_and_matches_an_independent_planck_integral(self):
        from journey02_photometry import band, blackbody_checks
        c = blackbody_checks()
        self.assertLess(max(abs(v) for v in c["visible_rel_err"]), 1e-5)
        self.assertAlmostEqual(float(band(5800.0)[1][0] / band(5800.0)[2][0]), 92.5, delta=1.0)     # lm/W of a 5,800 K blackbody


class CoolBasis(unittest.TestCase):
    def test_nodes_cover_the_cool_range_the_accepted_ones_do_not(self):
        import journey02_nodes as JN
        keys = [k for k in JN.MIX if "0.25" not in k]
        d3 = JN.evaluate(*DD.COOL_BASIS[2])
        self.assertLess(JN.worst(d3, 1500, 9000, keys)[0], 0.03)
        self.assertLess(JN.worst(JN.evaluate(*DD.COOL_BASIS[1]), 2300, 20000, keys)[0], 0.01)
        self.assertGreater(JN.worst(JN.evaluate(NODES, 3000.0), 1500, 2500, keys)[0], 0.3)
        self.assertEqual(DD.COOL_BASIS[0], (NODES, 3000.0))

    def test_slope_tables(self):
        s, inv = DD.cool_slope_tables()
        t = np.geomspace(700, 20000, 80)
        b = np.interp(1 / t, np.linspace(0, 1 / DD.COOL_T_MIN, DD.TABLE), s)
        np.testing.assert_allclose(b, slope(t), rtol=4e-3)
        np.testing.assert_allclose(1 / np.interp(slope(t), np.linspace(*DD.COOL_SLOPE, DD.TABLE), inv), t, rtol=1e-2)


class Options(unittest.TestCase):
    def test_defaults_keep_digests_and_arguments(self):
        self.assertEqual(PRESETS["I7-DEV"].digest(), "b07f80e5d2531d55")
        old = replace(PRESETS["I7-DEV"], disk_extent=200.0)
        self.assertFalse([a for a in old.scene_args() if a.startswith("--disk-domain-") and a != "--disk-domain-size"])
        self.assertNotEqual(old.digest(), replace(old, **DEV).digest())

    def test_joins_narrow_about_the_centre(self):
        full, quarter = DD.joins(DD.DOMAINS), DD.joins(DD.DOMAINS, 0.25)
        self.assertEqual(full, [(48.0, 54.0), (144.0, 162.0)])
        for (a, b), (c, d) in zip(full, quarter):
            self.assertAlmostEqual(a * b, c * d, places=6)
            self.assertAlmostEqual(math.log(d / c), 0.25 * math.log(b / a), places=9)

    def test_scaled_morphology_changes_lengths_only(self):
        from cosmic_engine.flow import FlowSettings
        s = FlowSettings(field="O-BE-wide", mapping="E")
        a, b = s.filaments, replace(s, morph=DD.scaled_morphology(s, 0.5)).filaments
        for level in (0, 1):
            self.assertAlmostEqual(b["rows"][level][0], 0.5 * a["rows"][level][0])
            self.assertEqual(b["rows"][level][1], 2 * a["rows"][level][1])
            self.assertEqual(b["rows"][level][2:], a["rows"][level][2:])
            self.assertEqual(b["shape"][level][2:], a["shape"][level][2:])
            self.assertEqual(b["life"][level], a["life"][level])


class Pacing(unittest.TestCase):
    def test_paced_fall_is_monotonic_smooth_and_ends_where_the_film_does(self):
        for r0, beats in BEATS.items():
            tl, fall = PacedTimeline(450.0, beats), RadialInfall(r0)
            t = np.linspace(0, 450, 9001)
            tau = np.array([tl.proper_time_at(v, fall) for v in t])
            rate = np.diff(tau) / np.diff(t)
            self.assertTrue((rate > 0).all())
            self.assertLess(np.abs(np.diff(np.log(rate))).max() / (t[1] - t[0]), 0.08)      # no clock jump anywhere, horizon included
            self.assertAlmostEqual(fall.radius_at_time(tau[-1]), 0.75, places=6)
        self.assertAlmostEqual(RadialInfall(300.0).time_at_radius(0.75) * 4925.5 / 86400, 139.6, delta=0.1)
        with self.assertRaises(ValueError):
            PacedTimeline(450.0, BEATS[300.0]).proper_time_at(1.0, RadialInfall(60.0))

    def test_exposure_is_authored_by_radius(self):
        r = np.geomspace(1000, 0.75, 400)
        ev = np.array([authored_exposure(v) for v in r])
        self.assertTrue((np.diff(ev) <= 1e-12).all())
        self.assertAlmostEqual(authored_exposure(30.0), -0.9)
        self.assertAlmostEqual(authored_exposure(300.0), 1.1)


class EmissionTime(unittest.TestCase):
    def test_painleve_gullstrand_delay(self):
        from journey02_retarded import schwarzschild_check, sphere, trace
        worst, radius, n = schwarzschild_check()
        self.assertGreater(n, 20)
        self.assertLess(worst, 1e-5)
        self.assertLess(radius, 1e-7)
        for r0 in (3.0, 2.0, 1.0):                     # regular through and inside the horizon; emission precedes reception
            rho, dt, _, _ = trace(r0, sphere(24, 24))
            self.assertLess(np.nanmax(dt), 0)
            both = np.isfinite(dt).all(1)
            self.assertTrue((dt[both, 1] < dt[both, 0]).all())


class Snapshot(unittest.TestCase):
    def test_snapshot_rebuilds_the_tree_and_detects_damage(self):
        with tempfile.TemporaryDirectory() as d:
            rec = SS.write(d, {"probe": 1})
            path = Path(d) / rec["file"]
            self.assertEqual(SS.rebuild(path, Path(d) / "zip"), [])
            self.assertEqual(SS.rebuild_from_git(path, Path(d) / "git"), [])
            broken = Path(d) / "broken.zip"
            with zipfile.ZipFile(path) as a, zipfile.ZipFile(broken, "w") as b:
                for n in a.namelist():
                    b.writestr(n, a.read(n) + (b"x" if n == "tree/pyproject.toml" else b""))
            self.assertEqual(SS.check(broken), ["pyproject.toml"])


@GL
class OuterDomainsGL(unittest.TestCase):
    def test_candidate_keeps_the_inner_disk_and_owns_its_units(self):
        from cosmic_engine import offline as O
        out = {}
        for tag, kw in (("control", {}), ("dev", DEV)):
            r = O.OfflineRenderer(replace(O.PRESETS["I7-DEV"], width=256, height=128, **kw))
            try:
                r.render(125.4, O.Shot("film", 0.0, O.FILM_SECONDS))
                out[tag] = (r.scene_linear(0, None), hashlib.sha256(r.flow.texture.read(alignment=1) + r.flow.radiance.map.read(alignment=1)).hexdigest())
                if tag == "dev":
                    self.assertTrue(r.flow.extra.checked)
                    self.assertEqual([f.prefilter > 0 for f in r.flow.extra.fields], [True] * 3)
                    self.assertEqual(r.flow.prefilter, 0.0)
                    self.assertEqual(r.ctx.error, "GL_NO_ERROR")
            finally:
                r.close()
        self.assertTrue(np.isfinite(out["dev"][0]).all())
        self.assertEqual(out["dev"][1], out["control"][1])

    def test_cool_basis_agrees_with_the_accepted_one_where_both_are_valid(self):
        """60 r_g disk seen from 30 r_g: T_obs above 4,000 K, so the two bases must give the same light to their own errors."""
        from cosmic_engine import offline as O
        img = {}
        for basis in ("accepted", "cool"):
            r = O.OfflineRenderer(replace(O.PRESETS["I7-DEV"], width=512, height=256, boundary_total=0, disk_extent=60.0, disk_domain_basis=basis))
            try:
                r.render(125.4, O.Shot("film", 0.0, O.FILM_SECONDS))
                img[basis] = r.scene_linear(0, None).astype(np.float64)
            finally:
                r.close()
        a, b = img["accepted"], img["cool"]
        self.assertLess(abs(b.sum() / a.sum() - 1), 2e-3)
        self.assertLess(np.sqrt(((a - b) ** 2).mean()) / a.mean(), 1e-2)


if __name__ == "__main__":
    unittest.main()
