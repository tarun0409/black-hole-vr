from array import array
from math import sin, tau
import os
import sys
import unittest
import wave

from cosmic_engine.ambient import LOOP_SECONDS, SAMPLE_RATE, ambient_wave


class AmbientScoreTests(unittest.TestCase):
    def test_loop_is_deterministic_mono_and_continuous(self):
        first = ambient_wave()
        self.assertEqual(first.getvalue(), ambient_wave().getvalue())
        with wave.open(first, "rb") as audio:
            self.assertEqual((audio.getnchannels(), audio.getsampwidth(), audio.getframerate()), (1, 2, SAMPLE_RATE))
            self.assertEqual(audio.getnframes(), SAMPLE_RATE * LOOP_SECONDS)
            samples = array("h", audio.readframes(audio.getnframes()))
        if sys.byteorder != "little":
            samples.byteswap()
        self.assertGreater(max(samples), 1000)
        self.assertLess(max(abs(sample) for sample in samples), 12000)
        adjacent_step = max(abs(samples[1] - samples[0]), abs(samples[-1] - samples[-2]))
        self.assertLessEqual(abs(samples[0] - samples[-1]), adjacent_step + 2)
        midrange = sum(sample * sin(tau * 220 * index / SAMPLE_RATE)
                       for index, sample in enumerate(samples[:SAMPLE_RATE]))
        self.assertGreater(2.0 * midrange / SAMPLE_RATE, 1000)


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class CinematicDisplayTests(unittest.TestCase):
    def test_bloom_spreads_hdr_highlights_and_resizes_to_odd_dimensions(self):
        from importlib.resources import files
        import moderngl_window

        from cosmic_engine.postprocess import CinematicDisplay

        window = moderngl_window.get_local_window_cls("pyglet")(size=(16, 16), visible=False)
        try:
            vertex = files("cosmic_engine").joinpath("shaders", "preview.vert").read_text(encoding="utf-8")
            program = window.ctx.program(vertex_shader=vertex, fragment_shader="""
                #version 330 core
                out vec4 fragment_color;
                void main() {
                    float peak = distance(gl_FragCoord.xy, vec2(16.0)) < 3.0 ? 3.0 : 0.0;
                    fragment_color = vec4(peak, peak, peak, 1.0);
                }
            """.lstrip())
            triangle = window.ctx.vertex_array(program, [])
            display = CinematicDisplay(window.ctx, vertex, bloom=0.25)

            for size in ((32, 32), (39, 27)):
                with self.subTest(size=size):
                    frame = window.ctx.simple_framebuffer(size, components=3)
                    frame.use()
                    display.present["bloom_strength"].value = 0.25
                    display.draw(triangle, size)
                    self.assertIs(window.ctx.fbo, frame)
                    glowing = frame.read(components=3)
                    display.present["bloom_strength"].value = 0.0
                    display.draw(triangle, size)
                    clear = frame.read(components=3)
                    self.assertGreater(max(clear), 200)
                    offset = 3 * (16 * size[0] + 21)
                    self.assertEqual(clear[offset], 0)
                    self.assertGreater(glowing[offset], 0)
                    frame.release()
        finally:
            window.destroy()
