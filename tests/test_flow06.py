"""Checks for the DISK-01/06 colour, display and field-ablation additions."""

import os
import unittest

import numpy as np

from cosmic_engine.flow import blackbody_rgb, blackbody_xyz


class BlackbodyColourTests(unittest.TestCase):
    def test_chromaticity_matches_the_planckian_locus(self):
        # CIE illuminant A (2856 K), the locus at 6500 K and the infinite-temperature limit.
        for temperature, (x_ref, y_ref) in ((2856, (0.4476, 0.4074)), (6500, (0.3135, 0.3237)),
                                            (1e8, (0.2399, 0.2342))):
            xyz = blackbody_xyz(temperature)[0]
            x, y = xyz[:2] / xyz.sum()
            self.assertAlmostEqual(x, x_ref, delta=0.003)
            self.assertAlmostEqual(y, y_ref, delta=0.003)

    def test_hot_disks_converge_to_one_blue_white_hue(self):
        # Above about 1e5 K the chromaticity is within 0.005 of the T -> infinity limit.
        limit = blackbody_xyz(1e8)[0]
        for temperature in (1e5, 1e6, 1e7):
            xyz = blackbody_xyz(temperature)[0]
            self.assertLess(float(np.hypot(*(xyz[:2] / xyz.sum() - limit[:2] / limit.sum()))), 0.005)
        hot = blackbody_rgb(1e7)[0]
        self.assertGreater(hot[2], hot[0])  # blue exceeds red in the hot limit


class DisplayCurveTests(unittest.TestCase):
    def test_curves_are_monotonic_bounded_and_smooth(self):
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        from flow06_display import curve

        x = np.geomspace(1e-4, 1e3, 20000)
        for operator in ("T0", "T2", "T3"):
            y = curve(x, operator)
            self.assertTrue(np.all(np.diff(y) > 0), operator)
            self.assertLess(float(y.max()), 1.0)
            slope = np.diff(np.log(y)) / np.diff(np.log(x))
            self.assertLess(float(np.abs(np.diff(slope)).max()), 0.02, operator)  # no kinks


def open_view(extra):
    import moderngl_window
    from cosmic_engine.preview import ShaderPreview

    args = ["--window", "pyglet", "--size", "64x64", "--hidden", "true", "--vsync", "false",
            "--scene", "black-hole", "--lensing", "schwarzschild", "--look", "cinematic",
            "--disk-flow", "F2", "--disk-flow-mapping", "C", "--disk-flow-diagnostics", *extra]
    return moderngl_window.create_window_config_instance(ShaderPreview, args=args)


def emitted_luminance(extra):
    view = open_view(extra)
    try:
        size = (160, 90)
        view.set_animation_time(9.0)
        view.update_camera(0.0)
        view.program["resolution"].value = size
        view.flow.update(view.animation_time)
        view.flow.bind(view.program)
        textures = [view.ctx.texture(size, 4, dtype="f4") for _ in range(3)]
        target = view.ctx.framebuffer(textures)
        target.use()
        view.triangle.render(vertices=3)
        first = np.frombuffer(target.read(components=4, dtype="f4", attachment=1), np.float32).reshape(-1, 4)
        return first[:, 2], first[:, 3] > 0
    finally:
        view.wnd.close()


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class PaletteAndAblationGpuTests(unittest.TestCase):
    def test_palettes_change_chromaticity_only(self):
        reference, disk = emitted_luminance([])
        self.assertGreater(disk.sum(), 200)
        for palette in ("neutral", "warm", "amber", "blackbody"):
            luminance, _ = emitted_luminance(["--disk-flow-palette", palette])
            relative = np.abs(luminance[disk] - reference[disk]) / np.maximum(reference[disk], 1e-6)
            self.assertLess(float(relative.max()), 1e-3, palette)

    def test_every_f2_ablation_compiles_and_is_deterministic(self):
        from importlib.resources import files
        import moderngl
        from cosmic_engine.flow import FlowField, FlowSettings

        ctx = moderngl.create_standalone_context(require=330)
        vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
        try:
            for ablation in (None, "single", "lifetime", "amplitude", "offset", "intermittency", "saturation"):
                flow = FlowField(ctx, vertex, FlowSettings(field="F2", size=256, ablation=ablation), 6.0, 18.0)
                flow.update(17.0, force=True)
                first = flow.read(0)
                flow.update(3.0, force=True)
                flow.update(17.0, force=True)
                self.assertTrue(np.array_equal(first, flow.read(0)), ablation)
                self.assertAlmostEqual(float(first[flow.annulus_mask()].std()), 0.19, delta=0.03)
                flow.release()
        finally:
            ctx.release()


if __name__ == "__main__":
    unittest.main()
