"""TEMPORAL-01/01: temporal quadrature definitions, metrics, the 16-bit PNG writer, tolerant frame sidecars, the offline
renderer's own GL context and the frozen I6 temporal baseline."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import temporal as T  # noqa: E402

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


class Quadrature(unittest.TestCase):
    def test_rules_are_normalised_and_nested(self):
        rules = T.rules(128)
        for name, (idx, w) in rules.items():
            self.assertAlmostEqual(float(w.sum()), 1.0, places=12, msg=name)
        # the grid's midpoint rules are exactly the production positions (k + 1/2) / n
        for n in (1, 2, 4, 8, 16, 32, 64):
            idx, _ = rules[f"mid{n}"]
            np.testing.assert_allclose(T.grid_fractions(128)[idx], T.midpoint_fractions(n))

    def test_accuracy_on_smooth_and_moving_edge(self):
        f = T.grid_fractions(128)
        smooth = np.exp(np.sin(3 * f))
        exact = 2.0188898451844         # integral of exp(sin(3x)) over [0, 1]
        acc = T.RuleAccumulator(128)
        for j in acc.needed():
            acc.add(j, np.array([smooth[j]]))
        self.assertLess(abs(acc.result("simpson128")[0] - exact), 1e-6)
        self.assertLess(abs(acc.result("mid64")[0] - exact), 1e-4)
        self.assertLess(abs(acc.result("mid4")[0] - exact), abs(acc.result("mid1")[0] - exact))

    def test_sample_added_twice_is_refused(self):
        acc = T.RuleAccumulator(8)
        acc.add(4, np.zeros(1))
        with self.assertRaises(ValueError):
            acc.add(4, np.zeros(1))

    def test_relative_error_floor_guards_black(self):
        ref = np.zeros((2, 2, 3))
        cand = np.full((2, 2, 3), 1e-6)
        out = T.residual(cand, ref, {"all": np.ones((2, 2), bool)}, floor=1e-3)
        self.assertLess(out["all"]["rel_luminance"]["max"], 1e-2)

    def test_observer_kinematics_continuous_rate_at_horizon(self):
        from cosmic_engine.infall import InfallTimeline, RadialInfall
        k = T.observer_kinematics(np.array([239.99, 240.0, 240.01]), RadialInfall(60.0), InfallTimeline(300.0))
        self.assertLess(abs(k["dtau_dt"][0] - k["dtau_dt"][2]) / k["dtau_dt"][1], 0.02)
        self.assertTrue((np.diff(k["r"]) < 0).all())


class Output(unittest.TestCase):
    def test_png16_round_trip(self):
        from cosmic_engine.media import write_png
        a = np.random.default_rng(3).integers(0, 65536, (9, 13, 3)).astype(np.uint16)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.png"
            write_png(p, a)
            self.assertFalse((Path(d) / "a.png.partial").exists())
            raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(p), "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"], capture_output=True, check=True).stdout
            np.testing.assert_array_equal(np.frombuffer(raw, np.uint16).reshape(a.shape), a)

    def test_offline_renderer_owns_its_context(self):
        from cosmic_engine import offline  # noqa: F401
        import pyglet
        self.assertFalse(pyglet.options["shadow_window"])

    def test_truncated_sidecar_is_not_a_finished_frame(self):
        source = (ROOT / "cosmic_engine/offline.py").read_text(encoding="utf-8")
        self.assertIn("except (ValueError, OSError):", source)
        self.assertIn("partial.replace(sidecar)", source)


@GL
class Frozen(unittest.TestCase):
    def test_failing_cases_recorded(self):
        cases = json.loads((ROOT / "tools/data/temporal01_failing/cases.json").read_text())
        self.assertIn("acceptance_criteria", cases)
        self.assertTrue(cases["stars"])

    def test_freeze_record_exists(self):
        rec = json.loads((ROOT / "tools/data/temporal01_freeze/i6_temporal.json").read_text())
        self.assertEqual(rec["presets_full_size"]["I6-REF"], "f1c79254b16d4052")
        self.assertEqual(len(rec["sequences"]), 5)


if __name__ == "__main__":
    unittest.main()
