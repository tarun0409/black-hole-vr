"""Checks for the DISK-01/07 morphology experiments (non-default fields)."""

import os
import unittest

import numpy as np

from cosmic_engine.flow import FLOW_FIELDS, MORPH_FIELDS, FlowSettings, flow_defines, flow_sources


class MorphologyConfigurationTests(unittest.TestCase):
    def test_f2_and_legacy_fields_do_not_include_the_morphology_module(self):
        for field in ("F", "F2", "F2-fine"):
            self.assertNotIn("flow_morphology.glsl", flow_sources(FlowSettings(field=field)))
            self.assertNotIn("FLOW_MORPH", flow_defines(FlowSettings(field=field)))

    def test_every_morphology_field_is_selectable_and_built_on_f2(self):
        for field in MORPH_FIELDS:
            self.assertIn(field, FLOW_FIELDS)
            defines = flow_defines(FlowSettings(field=field))
            self.assertEqual(defines[:2], ("FLOW_F2", "FLOW_MORPH"))
            sources = flow_sources(FlowSettings(field=field))
            self.assertLess(sources.index("flow_morphology.glsl"), sources.index("flow_multiscale.glsl"))

    def test_overrides_and_review_switches(self):
        settings = FlowSettings(field="O", morph=(("mix", 3, 0.0), ("shape", 1, 0, 0.02),
                                                  ("define", "F2_REMOVE_OFFSET")))
        params = settings.filaments
        self.assertEqual(params["mix"][3], 0.0)
        self.assertEqual(params["shape"][1][0], 0.02)
        self.assertIn("F2_REMOVE_OFFSET", flow_defines(settings))
        # The preset itself is untouched by an override.
        self.assertEqual(FlowSettings(field="O").filaments["mix"][3], 0.08)


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class MorphologyGpuTests(unittest.TestCase):
    def setUp(self):
        from importlib.resources import files
        import moderngl
        self.ctx = moderngl.create_standalone_context(require=330)
        self.vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")

    def tearDown(self):
        self.ctx.release()

    def test_candidate_o_is_calibrated_deterministic_and_finite(self):
        from cosmic_engine.flow import FlowField
        flow = FlowField(self.ctx, self.vertex, FlowSettings(field="O", size=512), 6.0, 18.0)
        try:
            mask = flow.annulus_mask()
            flow.update(48.0, force=True)
            first = flow.read(0)
            values = first[mask]
            self.assertTrue(np.isfinite(first).all())
            # Large-scale F2 structure moves the annulus mean; iteration 06 measured 0.45-0.54 for F2.
            self.assertAlmostEqual(float(values.mean()), 0.5, delta=0.06)
            self.assertAlmostEqual(float(values.std()), 0.19, delta=0.03)
            flow.update(7.0, force=True)
            flow.update(48.0, force=True)
            self.assertTrue(np.array_equal(first, flow.read(0)))
        finally:
            flow.release()

    def test_search_ranges_do_not_truncate_filaments(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        from flow07_morph import Patches
        wide = tuple(("search", level, index, value) for level in (0, 1) for index, value in ((0, 5), (1, 9)))
        samples = []
        for morph in ((), wide):
            patches = Patches(self.ctx, FlowSettings(field="O", morph=morph), side=192)
            samples.append(np.stack([patches.sample((7.0, 0.0), 2.0, 48.0),
                                     patches.sample((0.0, 12.0), 2.0, 200.0),
                                     patches.sample((9.56, -0.14), 1.0, 48.0)]))
            patches.release()
        self.assertLess(float(np.abs(samples[0] - samples[1]).max()), 0.005)


if __name__ == "__main__":
    unittest.main()
