"""CINEMA-01/01: the presentation pipeline (cosmic_engine.cinema)."""
import math
import os
import unittest
from dataclasses import replace

import numpy as np

from cosmic_engine import cinema as C, spectral as S
from cosmic_engine.offline import PRESETS

GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


def test_point_spread_functions_are_normalised():
    t = np.linspace(0, math.pi, 200001)
    for name, (fraction, psf) in C.GLARE.items():
        assert 0 <= fraction < 0.2
        if psf:
            assert abs(sum(w for _, w in psf) - 1) < 1e-12
            assert abs(np.trapezoid(C.halo(np.degrees(t), psf) * 2 * math.pi * np.sin(t), t) - 1) < 2e-3, name


def test_levels_have_the_same_angle_at_every_resolution():
    for psf in (C.GLARE["strong"][1],):
        for w in (3840, 7680):
            for (f, texel, sigma, _), (s, _) in zip(C.levels(w, w // 2, psf), psf):
                assert abs(texel * sigma - s) < 1e-9 and texel <= s / 1.599


def test_adaptation_moves_the_white():
    xy = C.hot_disk_white()
    rgb = S.XYZ_TO_SRGB @ np.array([xy[0] / xy[1], 1, (1 - sum(xy)) / xy[1]])
    out = C.adaptation(xy) @ rgb
    assert np.ptp(out) < 5e-3 * out.mean()
    assert np.allclose(C.adaptation(xy, 0.0), np.eye(3)) and np.allclose(C.adaptation(None), np.eye(3))


def test_display_is_opt_in_and_leaves_digests_alone():
    b = PRESETS["I5-B"]
    assert b.display == "legacy" and b.digest() == "af43d95d68a76cef" and "--display" not in b.scene_args()
    assert PRESETS["I6-DEV"] == replace(b, name="I6-DEV", display="cinema", cinema_look="C1", disk_edge_exact=True)


@GL
class CinemaGl(unittest.TestCase):
    W, H = 1024, 512

    def setUp(self):
        lat = (0.5 - (np.arange(self.H) + 0.5) / self.H) * math.pi
        self.omega = (np.cos(lat) * (2 * math.pi / self.W) * (math.pi / self.H))[:, None]

    def halos(self, x, look=C.Look(glare="strong"), **kw):
        p = C.PostProcessor(look, **kw)
        try:
            p.load(np.repeat(x[..., None], 3, 2).astype(np.float32))
            return p.scattered()
        finally:
            p.close()

    def test_light_is_conserved_from_equator_to_pole_and_across_the_seam(self):
        for row, col in ((256, 512), (100, 0), (30, 1023), (6, 300)):
            x = np.zeros((self.H, self.W)); x[row, col] = 100.0
            want = float((x * self.omega).sum())
            for lv, a in self.halos(x, buffer="f4"):
                h, w = a.shape[:2]
                om = np.cos((0.5 - (np.arange(h) + 0.5) / h) * math.pi)[:, None] * (2 * math.pi / w) * (math.pi / h)
                assert abs((a[..., 0] * om).sum() / want - 1) < 0.05, (row, lv["factor"])

    def test_a_constant_sky_is_unchanged(self):
        for _, a in self.halos(np.full((self.H, self.W), 2.0)):
            assert np.abs(a / 2 - 1).max() < 3e-3

    def test_seam_is_invisible(self):
        x = np.zeros((self.H, self.W)); x[200, 0] = 100.0
        y = np.roll(x, self.W // 2, 1)
        for (_, a), (_, b) in zip(self.halos(x), self.halos(y)):
            assert np.allclose(np.roll(a, a.shape[1] // 2, 1), b, atol=2e-3 * a.max())

    def test_negative_components_keep_their_luminance_and_negative_light_is_black(self):
        rgb = np.zeros((self.H, self.W, 3), np.float32)
        rgb[:, :512] = (0.3, 0.1, -0.05)
        rgb[:, 512:] = (-0.2, 0.01, 0.0)
        for tone in C.TONES:
            p = C.PostProcessor(C.Look(glare="off", tone=tone, exposure_ev=0.0, dither=False), bits=32)
            p.load(rgb); out = p.show(); p.close()
            assert np.isfinite(out).all() and out.min() >= 0 and out.max() <= 1
            assert out[:, 600:].max() < 1e-6, tone
            if tone == "linear":
                lin = ((out[0, 0] + 0.055) / 1.055) ** 2.4 * (out[0, 0] > 0.04045) + out[0, 0] / 12.92 * (out[0, 0] <= 0.04045)
                want = np.dot((0.3, 0.1, -0.05), (0.2126, 0.7152, 0.0722))
                assert abs(lin @ (0.2126, 0.7152, 0.0722) / want - 1) < 2e-3

    def test_tone_curves_rise(self):
        ramp = np.repeat(np.geomspace(1e-4, 1e4, self.W)[None, :, None], self.H, 0) * np.array([0.6, 0.75, 1.0])
        for tone in C.TONES[:5]:
            p = C.PostProcessor(C.Look(glare="off", tone=tone, exposure_ev=0.0, dither=False), bits=32)
            p.load(ramp.astype(np.float32)); y = p.show()[10] @ np.array([0.2126, 0.7152, 0.0722]); p.close()
            assert np.diff(y).min() > -2e-4, tone

    def test_offline_renderer_uses_it_without_touching_the_radiance(self):
        from cosmic_engine.offline import OfflineRenderer, Shot
        small = dict(width=256, height=128, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact")
        shot, lin, out = Shot("x", 180.0, 184.0), [], []
        for c in (PRESETS["I5-B"], replace(PRESETS["I5-B"], display="cinema"), replace(PRESETS["I5-B"], display="cinema", output_bits=10)):
            r = OfflineRenderer(replace(c, **small))
            rgb, _ = r.render(182.0, shot); lin.append(r.scene_linear(182.0, shot)); out.append(rgb); r.close()
        assert np.array_equal(lin[0], lin[1]) and np.array_equal(lin[0], lin[2])
        assert out[1].dtype == np.uint8 and out[2].dtype == np.uint16 and not np.array_equal(out[0], out[1])
        assert np.abs(out[2] / 257.0 - out[1]).max() <= 1.6
