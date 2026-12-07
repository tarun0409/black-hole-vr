"""GPU checks of the DISK-01/05 experimental disk field integration."""

import os
import unittest

import numpy as np


def open_view(extra):
    import moderngl_window
    from cosmic_engine.preview import ShaderPreview

    args = ["--window", "pyglet", "--size", "64x64", "--hidden", "true", "--vsync", "false",
            "--scene", "black-hole", "--lensing", "schwarzschild", "--look", "cinematic", *extra]
    return moderngl_window.create_window_config_instance(ShaderPreview, args=args)


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class FlowIntegrationTests(unittest.TestCase):
    def test_legacy_program_has_no_experimental_field(self):
        view = open_view([])
        try:
            self.assertIsNone(view.flow)
            self.assertIsNone(view.program.get("flow_field", None))
            self.assertIsNotNone(view.program.get("elapsed_time", None))
        finally:
            view.wnd.close()

    def test_lensed_hits_sample_the_field_in_disk_coordinates(self):
        """The texture lookup at every disk crossing must match the exact tracer at that point.

        A large negative LOD bias forces mip level 0, so filtering cannot hide or cause a
        mismatch: only a wrong coordinate mapping, orientation or clock would."""
        view = open_view(["--disk-flow", "F", "--disk-flow-diagnostics", "--disk-flow-lod-bias", "-20"])
        try:
            size = (320, 180)
            view.set_animation_time(7.0)
            view.update_camera(0.0)
            view.program["resolution"].value = size
            view.flow.update(view.animation_time)
            view.flow.bind(view.program)
            textures = [view.ctx.texture(size, 4, dtype="f4") for _ in range(3)]
            target = view.ctx.framebuffer(textures)
            target.use()
            view.triangle.render(vertices=3)
            first = np.frombuffer(target.read(components=4, dtype="f4", attachment=1), np.float32).reshape(-1, 4)
            disk = first[:, 3] > 0
            self.assertGreater(disk.sum(), 1000)
            sampled, exact = first[disk, 0], first[disk, 1]
            self.assertGreater(np.corrcoef(sampled, exact)[0, 1], 0.97)
            self.assertLess(np.median(np.abs(sampled - exact)), 0.03)
            radius = first[disk, 3]
            self.assertGreaterEqual(radius.min(), 6.0 - 0.6)
            self.assertLessEqual(radius.max(), 18.0 + 0.6)
        finally:
            view.wnd.close()

    def test_field_is_reproducible_and_mean_brightness_does_not_drift(self):
        from cosmic_engine.flow import LEGACY_MODULATION_MEAN, LOW_PASS_LEVEL, mapping_modulation

        view = open_view(["--disk-flow", "F", "--disk-flow-mapping", "C"])
        try:
            flow = view.flow
            flow.update(40.0, force=True)
            first = flow.read(0)
            flow.update(3.0, force=True)
            flow.update(40.0, force=True)
            self.assertTrue(np.array_equal(first, flow.read(0)))
            # Calibration uses t = 0; the mean emission modulation at t = 40 must stay matched.
            factor = 1 << LOW_PASS_LEVEL
            low = np.repeat(np.repeat(flow.read(LOW_PASS_LEVEL), factor, axis=0), factor, axis=1)
            modulation = mapping_modulation(first, low, "C", flow.settings.parameters)
            mean = modulation[flow.annulus_mask()].mean() * LEGACY_MODULATION_MEAN / flow.normalization
            self.assertAlmostEqual(mean / LEGACY_MODULATION_MEAN, 1.0, delta=0.05)
        finally:
            view.wnd.close()


if __name__ == "__main__":
    unittest.main()
