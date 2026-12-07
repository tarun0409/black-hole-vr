from importlib.resources import files
from math import sqrt
import os
import struct
import unittest

from cosmic_engine.infall import END_RADIUS, HORIZON_RADIUS, InfallTimeline, RadialInfall


class RadialInfallTests(unittest.TestCase):
    def test_crosses_horizon_at_finite_proper_time(self):
        fall = RadialInfall()
        crossing = fall.time_at_radius(HORIZON_RADIUS)
        self.assertAlmostEqual(fall.radius_at_time(crossing), HORIZON_RADIUS)
        self.assertGreater(fall.radius_at_time(crossing - 0.1), HORIZON_RADIUS)
        self.assertLess(fall.radius_at_time(crossing + 0.1), HORIZON_RADIUS)
        self.assertAlmostEqual(fall.time_at_radius(0.0) - crossing, 4 / 3)

    def test_radial_velocity_and_preview_bounds(self):
        fall = RadialInfall()
        for radius in (20.0, 2.0, 1.0):
            with self.subTest(radius=radius):
                t = fall.time_at_radius(radius)
                h = 1e-4
                derivative = (fall.radius_at_time(t + h) - fall.radius_at_time(t - h)) / (2 * h)
                self.assertAlmostEqual(derivative, -sqrt(2 / radius), places=6)
        self.assertAlmostEqual(fall.radius_at_time(-1), fall.start_radius)
        self.assertAlmostEqual(fall.radius_at_time(1e5), END_RADIUS)

    def test_cinematic_timeline_crosses_at_eighty_percent_without_stopping(self):
        fall = RadialInfall()
        horizon = fall.time_at_radius(HORIZON_RADIUS)
        for minutes, crossing in ((5, 240), (8, 384), (9, 432), (10, 480)):
            with self.subTest(minutes=minutes):
                timeline = InfallTimeline(minutes * 60)
                self.assertEqual(timeline.crossing_time, crossing)
                self.assertEqual(timeline.proper_time_at(0, fall), 0)
                self.assertAlmostEqual(timeline.proper_time_at(crossing, fall), horizon)
                self.assertAlmostEqual(timeline.proper_time_at(minutes * 60, fall), fall.time_at_radius(END_RADIUS))
                h = 0.001
                before = (horizon - timeline.proper_time_at(crossing - h, fall)) / h
                after = (timeline.proper_time_at(crossing + h, fall) - horizon) / h
                self.assertGreater(after, 0)
                self.assertAlmostEqual(before, after, places=5)
                poses = [timeline.proper_time_at(i, fall) for i in range(minutes * 60 + 1)]
                self.assertTrue(all(a < b for a, b in zip(poses, poses[1:])))


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class InfallShaderTests(unittest.TestCase):
    def test_exterior_sky_boundary_and_axial_redshift_against_cunningham(self):
        import moderngl_window

        window_type = moderngl_window.get_local_window_cls("pyglet")
        window = window_type(size=(16, 16), visible=False, gl_version=(3, 3))
        try:
            shaders = files("cosmic_engine").joinpath("shaders")
            scene, _ = shaders.joinpath("black_hole.frag").read_text(encoding="utf-8").rsplit("void main()", 1)
            source = "\n".join((
                "#version 330 core",
                shaders.joinpath("universe.glsl").read_text(encoding="utf-8"),
                shaders.joinpath("schwarzschild.glsl").read_text(encoding="utf-8"),
                "vec3 uniform_sky(vec3 origin, vec3 direction, float footprint) { return vec3(1.0); }",
                "#define sample_universe uniform_sky",
                scene,
                """
                uniform float boundary_angle;
                void main() {
                    int index = int(gl_FragCoord.x);
                    float angle = index == 0 ? 0.0 : radians(boundary_angle + (index == 1 ? -0.5 : 0.5));
                    vec3 direction = vec3(sin(angle), 0.0, cos(angle));
                    vec3 origin = center + vec3(0.0, 0.0, observer_radius * gravitational_radius);
                    fragment_color = vec4(lensed_scene(origin, direction, 0.001), 1.0);
                }
                """,
            ))
            program = window.ctx.program(
                vertex_shader=shaders.joinpath("preview.vert").read_text(encoding="utf-8"),
                fragment_shader=source,
            )
            program["infalling"].value = True
            program["lensing_mode"].value = 2
            program["disk_normal"].value = (0.0, 1.0, 0.0)
            target = window.ctx.simple_framebuffer((3, 1), components=4, dtype="f4")
            target.use()
            triangle = window.ctx.vertex_array(program, [])
            # Cunningham Eq. 14 and the critical impact parameter b = sqrt(27).
            for radius, boundary, ratio in (
                (2.0, 137.89655, 0.5),
                (1.0, 126.72973, 0.41421356),
                (0.75, 122.53794, 0.37979590),
            ):
                with self.subTest(radius=radius):
                    program["observer_radius"].value = radius
                    program["boundary_angle"].value = boundary
                    triangle.render(vertices=3)
                    axial, inside, outside = struct.iter_unpack("=4f", target.read(components=4, dtype="f4"))
                    self.assertAlmostEqual(axial[0], ratio**2.35, places=5)
                    self.assertGreater(inside[0], 0.01)
                    self.assertEqual(outside[:3], (0.0, 0.0, 0.0))
        finally:
            window.destroy()

    def test_exterior_sky_remains_visible_through_horizon(self):
        import moderngl_window

        from cosmic_engine.preview import ShaderPreview

        preview = moderngl_window.create_window_config_instance(
            ShaderPreview, args=["--window", "pyglet", "--hidden", "true", "--size", "320x180", "--scene", "infall"]
        )
        try:
            frame = preview.ctx.simple_framebuffer(preview.wnd.buffer_size, components=3)
            frame.use()

            def capture(time):
                preview.on_render(time, 0.0)
                return frame.read(components=3)

            fall = RadialInfall()
            crossing = fall.time_at_radius(HORIZON_RADIUS) / preview.argv.fall_rate
            keys = preview.wnd.keys
            preview.on_key_event(keys.B, keys.ACTION_PRESS, None)
            before = capture(crossing - 0.0005)
            horizon = capture(crossing)
            after = capture(crossing + 0.0005)
            self.assertGreater(max(horizon), 10)
            self.assertLess(sum(abs(a - b) for a, b in zip(before, after)) / len(before), 2.0)
            interior = capture(fall.time_at_radius(1.0) / preview.argv.fall_rate)
            self.assertGreater(max(interior), 10)
            preview.on_key_event(keys.SPACE, keys.ACTION_PRESS, None)
            self.assertEqual(interior, capture(crossing + 5.0))
        finally:
            preview.wnd.destroy()
