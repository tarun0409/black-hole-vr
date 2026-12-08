"""DISK-01/08 track A: the indexed O evaluator must reproduce the reference O exactly."""

import os
from importlib.resources import files
import unittest

import numpy as np

from cosmic_engine.flow import MORPH_FIELDS, FlowSettings, flow_defines, flow_sources


class IndexedConfigTest(unittest.TestCase):
    def test_reference_o_is_unchanged(self):
        # The reference O compiles none of the iteration 08 switches.
        defines = flow_defines(FlowSettings(field="O"))
        for name in ("MORPH_INDEXED", "MORPH_SKIP_ENVELOPE", "MORPH_DISPLACEMENT_LOOP", "MORPH_NO_RAW"):
            self.assertNotIn(name, defines)
        self.assertNotIn("flow_morphology_indexed.glsl", flow_sources(FlowSettings(field="O")))

    def test_new_switches_stay_out_of_o_fast(self):
        defines = flow_defines(FlowSettings(field="O-fast"))
        for name in ("MORPH_POPULATIONS", "MORPH_SPLIT", "MORPH_INDEX_OFF"):
            self.assertNotIn(name, defines)

    def test_mapping_e_needs_a_split_field(self):
        from cosmic_engine.flow import FLOW_MAPPINGS, MAPPING_DEFAULTS
        self.assertIn("E", FLOW_MAPPINGS)
        self.assertEqual(len(MAPPING_DEFAULTS["E"]), 4)
        self.assertIn("flow_split.glsl", flow_sources(FlowSettings(field="O-E")))
        self.assertIn("flow_split.glsl", flow_sources(FlowSettings(field="O-BE")))

    def test_population_overrides(self):
        groups = FlowSettings(field="O-B").filaments
        self.assertEqual(groups["pop"][1][:3], [0.4, 0.35, 0.30])
        self.assertEqual(groups["shape"][0][1], 0.30)    # shorter meso filaments
        self.assertEqual(groups["life"][0][0], 0.35)     # younger meso filaments
        self.assertEqual(FlowSettings(field="O-fast").filaments.get("pop"), None)

    def test_fast_fields_share_o_parameters(self):
        for name in ("O-fast", "O-records"):
            self.assertIs(MORPH_FIELDS[name][1], MORPH_FIELDS["O"][1])
            self.assertEqual(MORPH_FIELDS[name][0][:len(MORPH_FIELDS["O"][0])], MORPH_FIELDS["O"][0])
            self.assertIn("flow_morphology_indexed.glsl", flow_sources(FlowSettings(field=name)))


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class IndexedEquivalenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import moderngl

        from cosmic_engine.flow import FlowField

        cls.ctx = moderngl.create_standalone_context(require=330)
        vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        cls.fields = {name: FlowField(cls.ctx, vertex, FlowSettings(field=name, size=512, seed=137), 6.0, 18.0)
                      for name in ("O", "O-fast", "O-records")}

    @classmethod
    def tearDownClass(cls):
        for field in cls.fields.values():
            field.release()
        cls.ctx.release()

    def test_calibration_identical(self):
        reference = self.fields["O"]
        for name in ("O-fast", "O-records"):
            field = self.fields[name]
            self.assertEqual(field.gain, reference.gain)
            for key in ("mix", "nest", "offset"):
                self.assertEqual(field.morph[key], reference.morph[key])

    def test_fields_bit_identical(self):
        for time in (0.0, 48.0, 299.5):
            reference = self.fields["O"]
            reference.update(time, force=True)
            expected = reference.texture.read(alignment=1)
            for name in ("O-fast", "O-records"):
                field = self.fields[name]
                field.update(time, force=True)
                self.assertEqual(field.texture.read(alignment=1), expected, f"{name} differs at t = {time}")

    def test_split_mean_flux_conserved(self):
        import moderngl
        from cosmic_engine.flow import FlowField
        vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        for field in ("O-E", "O-BE"):
            flow = FlowField(self.ctx, vertex, FlowSettings(field=field, mapping="E", size=512, seed=42), 6.0, 18.0)
            # Both parts are normalized to mean one, so the mean modulation is one (the scene's
            # flow_norm then matches every mapping to the legacy mean).
            self.assertAlmostEqual(flow.normalization, 1.0, delta=0.05)
            flow.update(48.0, force=True)
            both = flow.read_split(0)
            self.assertTrue(np.isfinite(both).all())
            self.assertGreaterEqual(float(both[..., 1].min()), 0.0)
            flow.release()

    def test_populations_deterministic(self):
        from cosmic_engine.flow import FlowField
        vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        textures = []
        for _ in range(2):
            flow = FlowField(self.ctx, vertex, FlowSettings(field="O-B", size=512, seed=917), 6.0, 18.0)
            flow.update(120.0, force=True)
            flow.update(48.0, force=True)
            textures.append(flow.texture.read(alignment=1))
            flow.release()
        self.assertEqual(textures[0], textures[1])

    def test_tiled_update_identical(self):
        field = self.fields["O"]
        field.update(48.0, force=True)
        whole = field.texture.read(alignment=1)
        field.update(48.0, force=True, tiles=4)
        self.assertEqual(field.texture.read(alignment=1), whole)
        values = np.frombuffer(whole, np.float16)
        self.assertTrue(np.isfinite(values).all())


if __name__ == "__main__":
    unittest.main()
