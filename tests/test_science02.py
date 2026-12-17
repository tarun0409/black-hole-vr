"""SCIENCE-01/02: one pivot definition, four-ray pixel classes, images that know what they are, and the later images' own map."""
import json
import math
import os
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science01_compare as C  # noqa: E402
import science01_methods as M  # noqa: E402
import science01_survey as SV  # noqa: E402
import science02_store as S  # noqa: E402
from cosmic_engine import disk_delay as DD  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "set COSMIC_TEST_OPENGL=1")


class Pivot(unittest.TestCase):
    def test_reported_residuals_use_the_renderers_pivot(self):
        for r in (300.0, 14.0, 5.0 + 1e-9, 5.0, 5.0 - 1e-9, 3.0, 2.0, 0.7503634295124912):
            self.assertEqual([SV.renderer_pivot(k, r) for k in range(4)], [float(v) for v in DD.pivot(r)])
        self.assertEqual(SV.renderer_pivot(0, 2.0), SV.renderer_pivot(0, 5.0))             # held
        self.assertNotIn("pivot_fit", Path(SV.__file__).read_text(encoding="utf-8").split("def survey")[1].split("\ndef ")[0])

    def test_the_hold_lasts_4_96_M(self):
        self.assertAlmostEqual(SV.proper_time(0.75) - SV.proper_time(5.0), 4.964, places=3)

    def test_reviewers_first_and_second_percentiles_at_the_horizon(self):
        """|D - D_p| rho^(-3/2) at 2 r_g: 0.248 and 0.914 rad with the held pivot (a coarser grid: within 0.02)."""
        from science01_delay import directions, omega, trace, visible
        d, w = directions(768, 384)
        order, v = visible(trace(2.0, d, kmax=2, step=0.02))
        for k, want in ((0, 0.248), (1, 0.914)):
            m = (order == k) & (v["rho"] < 17)
            self.assertAlmostEqual(SV.wquant(np.abs(v["D"][m] - SV.renderer_pivot(0, 2.0)) * omega(v["rho"][m]), w[m], (0.95,))[0], want, delta=0.03)


class Later(unittest.TestCase):
    def test_schedule_is_continuous_and_advances(self):
        r = np.geomspace(0.75, 300, 20001)
        D = np.array([DD.later(x) for x in r])
        rate = 1 + np.sqrt(2 / r) * np.gradient(D, r)
        self.assertGreater(rate.min(), 0.8)
        self.assertLess(np.abs(np.diff(D)).max(), 0.5)                                       # no jump, the ramp and the hold included
        self.assertTrue(all(DD.later(x) == float(DD.pivot(x)[0]) for x in (60.0, 61.0, 300.0)))   # exactly equal: no second map
        self.assertGreater(DD.later(30.0) - DD.pivot(30.0)[0], 25)
        self.assertLess(abs(DD.later(60 - 1e-6) - DD.pivot(60 - 1e-6)[0]), 1e-9)

    def test_defaults_and_digests(self):
        rec = json.loads((ROOT / "tools/data/science02_freeze/pivot.json").read_text())
        c = replace(PRESETS["I8-DEV"], disk_delay="pivot")
        self.assertEqual(c.digest(), rec["digest_7680x3840"])
        self.assertEqual(PRESETS["I8-DEV"].digest(), "4a4cbab99b62a68f")
        self.assertEqual({p.disk_delay for p in PRESETS.values()}, {""})

    def test_outside_the_fit_is_refused(self):
        with self.assertRaises(ValueError):
            DD.DiskDelay("pivot", 0.2, SimpleNamespace(start_radius=400.0))


class Classes(unittest.TestCase):
    def test_a_pixel_is_pure_only_when_all_four_rays_agree(self):
        order = np.array([[2, 2, 2, 2, 1, 0], [2, 2, 1, 0, 1, 0], [2, 1, 2, 2, 1, 0], [2, 2, 2, 2, 1, 0]], np.int8)[:, None]
        rho = np.where(order > 0, 10.0, np.nan)
        rho[0, 0, 4], rho[3, 0, 4] = 16.0, 18.5
        pure, mixed, partial, mean, radial = C.classes(order, rho)
        self.assertEqual(pure[0].tolist(), [2, 0, 0, 0, 1, 0])                 # columns 1 to 3 agree on the old diagonal (rays 0 and 3) only
        self.assertEqual(mixed[0].tolist(), [False, True, True, False, False, False])
        self.assertEqual(partial[0].tolist(), [False, False, False, True, False, False])
        self.assertEqual(radial[0].tolist(), [False, False, False, False, True, False])

    def test_offsets_are_the_renderers(self):
        self.assertEqual({(x - 0.5, y - 0.5) for x, y in C.OFFSETS}, {((i + 0.5) / 2 - 0.5, (j + 0.5) / 2 - 0.5) for i in range(2) for j in range(2)})


class Store(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.ident = S.identity("14rg", "m", {"a": 1}, "pivot", 256)
        self.seen = {**self.ident["observer"], "digest": self.ident["digest"]}
        S.write(self.root, self.ident, self.seen, linear=np.ones((2, 2), np.float32))

    def test_cold_and_warm(self):
        self.assertTrue(S.has(self.root, self.ident))
        self.assertTrue((S.read(self.root, self.ident)["linear"] == 1).all())
        self.assertFalse(S.has(self.root, S.identity("5rg", "m", {"a": 1}, "pivot", 256)))

    def test_every_changed_input_is_refused(self):
        changed = [S.identity("14rg", "m", {"a": 2}, "pivot", 256), S.identity("14rg", "m", {"a": 1}, "later", 256)]
        for target, name, value in ((S, "source_hash", lambda: "0"), (S, "study_hash", lambda: "0"), (DD, "LATER", (1.0,)), (DD, "HOLD", 4.0), (S, "state_time", lambda n, c: 1.0)):
            with mock.patch.object(target, name, value):
                changed.append(S.identity("14rg", "m", {"a": 1}, "pivot", 256))
        for other in changed:
            with self.assertRaisesRegex(RuntimeError, "made for another"):
                S.read(self.root, other)

    def test_altered_or_appended_arrays_are_refused(self):
        path = S.path_of(self.root, self.ident)
        with np.load(path) as d:
            keep = {k: d[k] for k in d.files}
        np.savez(path, **{**keep, "linear": np.zeros((2, 2), np.float32)})
        with self.assertRaisesRegex(RuntimeError, "differs from its manifest"):
            S.read(self.root, self.ident)
        np.savez(path, **keep, orders=np.ones(3))                                              # what SCIENCE-01/01 did
        with self.assertRaisesRegex(RuntimeError, "differs from its manifest"):
            S.read(self.root, self.ident)

    def test_a_renderer_in_another_state_cannot_store(self):
        with self.assertRaisesRegex(RuntimeError, "renderer's state"):
            S.write(self.root, self.ident, {**self.seen, "radius": 13.0}, linear=np.ones(1))

    def test_the_delivered_files_of_iteration_01_are_not_readable(self):
        path = S.path_of(self.root, self.ident)
        np.savez(path, pivot=np.ones(1), info="{}")
        with self.assertRaisesRegex(RuntimeError, "no manifest"):
            S.read(self.root, self.ident)


class Ladder(unittest.TestCase):
    def test_tents_add_to_one_at_every_lookback_knots_included(self):
        rungs = M.rungs_for(np.array([[5.0, 48.0], [6.0, 90.0], [27.0, 166.0], [110.0, 212.0]]), 2.0)
        for k in range(4):
            knots = [q[0] for q in rungs[k]]
            for D in (*knots, *np.linspace(0, 260, 997)):
                total = 0.0
                for at, left, right in rungs[k]:                       # the shader's rule
                    o = D - at
                    limit = left if o < 0 else right
                    total += 0.0 if left < 0 else (max(1 - abs(o) / limit, 0.0) if limit > 0 else 1.0)
                self.assertAlmostEqual(total, 1.0, places=9)

    def test_an_exhausted_domain_is_switched_off_even_on_its_knot(self):
        seen = []
        base = SimpleNamespace(scale=1.0, left=None, right=None, bind=lambda *a: seen.append((base.left, base.right)))
        lad = M.Ladder(base, [[[1.0, 0.0, 1.0], [2.0, 1.0, 0.0]], [[5.0, 0.0, 0.0]], [], [[7.0, 0.0, 0.0]]])
        flow = SimpleNamespace(extra=SimpleNamespace(times=None), update=lambda t, tiles: None)
        for i in (0, 1):
            lad.i = i
            lad.update(flow, 0.0, 4)
            lad.bind(None, flow, 0.0)
        self.assertEqual(seen[0][0], (0.0, 0.0, -1.0, 0.0))
        self.assertEqual(seen[1][0], (1.0, -1.0, -1.0, -1.0))
        self.assertIn("if (disk_delay_left[k] < 0.0) return 0.0;", (ROOT / "cosmic_engine/shaders/disk_delay.glsl").read_text())


@GL
class Renderer(unittest.TestCase):
    def bench(self, mode, **k):
        return M.Bench(256, mode=mode, **k)

    def test_the_map_the_null_and_the_two_pass_image(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(M, "PATH", Path(tmp)):
            b = self.bench("pivot")
            try:
                t = S.state_time("2rg", b.s.cfg)
                pivot, two = b.linear(t), b.image("2rg", "two-pass")["linear"]
                parts, flat = b.image("2rg", "shares")["luminance"], b.image("2rg", "shares-flat")["luminance"]
                whole = b.image("2rg", "flat")["linear"] @ M.L
                self.assertTrue((b.image("2rg", "two-pass")["linear"] == two).all())             # warm
            finally:
                b.close()
            for mode in ("later-full", "later"):
                b = self.bench(mode)
                try:
                    a = b.linear(t)
                    np.testing.assert_allclose(a, two, atol=2e-6 * two.max() if mode == "later-full" else 0.05 * two.max())
                    self.assertGreater(np.abs(a - pivot).max(), 0.01 * pivot.max())
                    side = b.base.later_map.map.size[0]
                    self.assertEqual(side, 4096 if mode == "later-full" else 2048)
                    b.linear(S.state_time("300rg", b.s.cfg))
                    self.assertIsNone(b.base.later_held)                                         # far out: no second map
                    self.assertTrue((b.linear(t) == a).all())                                    # and back
                    if mode == "later":
                        # kept levels are the generator's own, bit for bit
                        k, f = b.base.later_map, b.r.flow
                        k.time = None
                        k.update(f, 12.0, 4)
                        for level in (0, 3, 10):
                            self.assertEqual(k.map.read(level=level), f.radiance.map.read(level=level + 1))
                finally:
                    b.close()
            np.testing.assert_allclose(parts.sum((0, 1)), pivot @ M.L, atol=2e-6 * (pivot @ M.L).max())         # orders and domains add up to the image
            np.testing.assert_allclose(flat.sum((0, 1)), whole, atol=2e-6 * whole.max())

    def test_off_and_pivot_programs_have_no_second_map(self):
        for mode in ("", "pivot"):
            b = self.bench(mode)
            try:
                self.assertFalse([n for n in b.r.view.program if "later" in n])
            finally:
                b.close()


if __name__ == "__main__":
    unittest.main()
