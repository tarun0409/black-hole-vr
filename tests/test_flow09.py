"""DISK-01/09: wide-search presets and the intermediate palettes."""

import argparse
import os
from importlib.resources import files
import unittest

import numpy as np

from cosmic_engine.flow import MORPH_FIELDS, PALETTES, FlowSettings
from cosmic_engine.preview_options import add_scene_arguments


class WidePresetTest(unittest.TestCase):
    def test_wide_presets_widen_only_the_search(self):
        for narrow in ("O-fast", "O-B", "O-BE"):
            wide = narrow + "-wide"
            self.assertIn(wide, MORPH_FIELDS)
            self.assertEqual(MORPH_FIELDS[wide][0], MORPH_FIELDS[narrow][0])
            self.assertEqual(FlowSettings(field=wide).filaments["search"], [[5, 9], [5, 9]])
            # The narrow reference keeps O's window.
            self.assertEqual(FlowSettings(field=narrow).filaments["search"], [[1, 4], [3, 5]])

    def test_intermediate_palettes(self):
        self.assertEqual(PALETTES[6:8], ("amber35", "amber45"))
        parser = argparse.ArgumentParser()
        add_scene_arguments(parser)
        args = parser.parse_args(["--disk-flow", "O-BE-wide", "--disk-flow-mapping", "E",
                                  "--disk-flow-palette", "amber35"])
        self.assertEqual(args.disk_flow_palette, "amber35")


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class WideFieldTest(unittest.TestCase):
    def test_wide_split_field_deterministic_and_finite(self):
        import moderngl
        from cosmic_engine.flow import FlowField
        ctx = moderngl.create_standalone_context(require=330)
        vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        textures = []
        for _ in range(2):
            flow = FlowField(ctx, vertex, FlowSettings(field="O-BE-wide", mapping="E", size=512, seed=137), 6.0, 18.0)
            self.assertAlmostEqual(flow.normalization, 1.0, delta=0.05)
            flow.update(120.0, force=True)
            flow.update(48.0, force=True)
            data = flow.read_split(0)
            self.assertTrue(np.isfinite(data).all())
            self.assertGreaterEqual(float(data[..., 1].min()), 0.0)
            textures.append(flow.texture.read(alignment=1))
            flow.release()
        self.assertEqual(textures[0], textures[1])
        ctx.release()


if __name__ == "__main__":
    unittest.main()
