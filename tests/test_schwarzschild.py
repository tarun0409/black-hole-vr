import math
import os
import struct
import unittest
from importlib.resources import files


def scattering_angle(impact: float) -> float:
    """Integrate the first integral independently of the shader's orbit ODE."""
    low, high = 0.0, 1 / 3
    for _ in range(60):
        turning = (low + high) / 2
        if turning**2 * (1 - 2 * turning) < 1 / impact**2:
            low = turning
        else:
            high = turning
    turning = (low + high) / 2

    def integrand(t: float) -> float:
        u = turning * (1 - t * t)
        return 2 * math.sqrt(turning / (turning + u - 2 * (turning**2 + turning * u + u**2)))

    count = 1024
    odd = sum(integrand(i / count) for i in range(1, count, 2))
    even = sum(integrand(i / count) for i in range(2, count, 2))
    return 2 * (integrand(0) + 4 * odd + 2 * even + integrand(1)) / (3 * count)


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class SchwarzschildShaderTests(unittest.TestCase):
    def test_capture_scattering_and_photon_sphere(self):
        import moderngl_window

        window_type = moderngl_window.get_local_window_cls("pyglet")
        window = window_type(size=(16, 16), visible=False, gl_version=(3, 3), vsync=False)
        try:
            shaders = files("cosmic_engine").joinpath("shaders")
            program = window.ctx.program(
                vertex_shader=shaders.joinpath("preview.vert").read_text(encoding="utf-8"),
                fragment_shader="#version 330 core\n"
                + shaders.joinpath("schwarzschild.glsl").read_text(encoding="utf-8")
                + """
                out vec4 result;
                void main() {
                    const float impacts[6] = float[6](5.18, 5.22, 6.0, 10.0, 200.0, 5.1961524);
                    int index = int(gl_FragCoord.x);
                    bool accurate = gl_FragCoord.y > 1.0;
                    float b = impacts[index];
                    vec2 state = index == 5 ? orbit_initial_state(3.0, 0.0, 1.0) : vec2(0.0, 1.0 / b);
                    float angle = 0.0;
                    float outcome = 0.0;
                    float initial_energy = dot(state, state) - 2.0 * pow(state.x, 3.0);
                    float max_error = 0.0;
                    for (int i = 0; i < (accurate ? 1152 : 224); ++i) {
                        float step_size = orbit_step_size(state, accurate);
                        vec2 next = orbit_step(state, step_size, accurate);
                        float energy = dot(next, next) - 2.0 * next.x * next.x * next.x;
                        max_error = max(max_error, abs(energy - initial_energy));
                        if (next.x <= 0.0) {
                            outcome = 1.0;
                            angle += step_size * state.x / (state.x - next.x);
                            break;
                        }
                        if (next.x >= 0.5) {
                            outcome = -1.0;
                            break;
                        }
                        angle += step_size;
                        state = next;
                        if (index == 5 && angle >= 2.0 * orbit_pi) {
                            break;
                        }
                    }
                    result = vec4(outcome, angle, max_error, state.x);
                }
                """,
            )
            target = window.ctx.simple_framebuffer((6, 2), components=4, dtype="f4")
            target.use()
            window.ctx.vertex_array(program, []).render(vertices=3)
            data = list(struct.iter_unpack("=4f", target.read(components=4, dtype="f4")))
        finally:
            window.destroy()

        for mode, tolerance in enumerate((0.05, 0.001)):
            with self.subTest(mode=mode):
                capture, escape, *rays, circular = data[mode * 6:(mode + 1) * 6]
                self.assertEqual(capture[0], -1)
                self.assertEqual(escape[0], 1)
                self.assertAlmostEqual(circular[3], 1 / 3, places=6)
                for measured, b in zip(rays, (6.0, 10.0, 200.0)):
                    self.assertEqual(measured[0], 1)
                    self.assertLess(abs(measured[1] - scattering_angle(b)), tolerance)
                    if mode:
                        self.assertLess(measured[2], 1e-6)
                if mode:
                    self.assertLess(abs(rays[-1][1] - math.pi - 4 / 200), 0.0004)
