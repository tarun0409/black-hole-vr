"""CINEMA-01/03: delivery transforms, invalid-light sanitation, the R1 curve's joints and the I6 development reference."""
import json
import os
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from cosmic_engine import cinema as C, delivery as D, media
from cosmic_engine.offline import PRESETS

ROOT = Path(__file__).resolve().parents[1]
L = np.array([0.2126, 0.7152, 0.0722])
GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


def test_reference_preset_changes_only_presentation():
    rec = json.loads((ROOT / "tools/data/cinema02_freeze/cinema02.json").read_text())
    assert {n: PRESETS[n].digest() for n in rec["presets_full_size"]} == rec["presets_full_size"]
    assert PRESETS["I6-REF"] == replace(PRESETS["I6-R1"], name="I6-REF", cinema_look="I6", output_bits=10, delivery="srgb-bt709")
    assert C.LOOKS["I6"] == replace(C.LOOKS["R1"], sanitize=True) and not C.Look().sanitize
    assert PRESETS["I5-B"].delivery == "" and PRESETS["I5-B"].display == "legacy"


def test_each_delivery_inverts_its_display():
    v = np.linspace(0, 1, 2001)
    for name, display in (("srgb", "srgb"), ("srgb-bt709", "srgb"), ("bt1886", "power 2.4"), ("power22", "power 2.2")):
        assert np.abs(D.decode(D.encode(v, D.DELIVERY[name].transfer), display) - v).max() < 2e-4, name
    assert np.allclose(D.encode(v, "power 2.4"), D.bt1886_inverse(100 * v), atol=1e-12)
    for black in (0.0, 0.01, 0.1):
        assert np.allclose(D.bt1886([0.0, 1.0], black=black), [black, 100.0])
        s = np.linspace(0, 1, 101); assert np.allclose(D.bt1886_inverse(D.bt1886(s, black=black), black=black), s, atol=1e-9)
    assert D.DELIVERY["srgb"].transfer == D.DELIVERY["srgb-bt709"].transfer


@pytest.mark.skipif(not media.available(), reason="FFmpeg is not installed")
def test_transfer_tag_is_written_and_changes_no_sample(tmp_path):
    import subprocess
    img = np.random.default_rng(1).integers(0, 65535, (64, 128, 1), dtype=np.uint16).repeat(3, 2); raw = []
    for n in ("srgb", "srgb-bt709"):
        f = tmp_path / f"{n}.mp4"; e = media.Encoder(f, (128, 64), 30, "hevc-master10", transfer=D.DELIVERY[n].tag); e.write(img); e.close()
        p = media.probe(f); assert p["color"] == ["tv", "bt709", "bt709", D.DELIVERY[n].tag]
        raw.append(subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True, check=True).stdout)
    assert raw[0] == raw[1]


@GL
class Presentation(unittest.TestCase):
    def show(self, x, look, bits=32, **kw):
        p = C.PostProcessor(look, bits=bits, **kw); p.load(x.astype(np.float32)); a = p.show(); p.close()
        return a

    def test_invalid_light_does_not_spread(self):
        z = np.full((1024, 2048, 3), 1e-3); z[512, 1024] = -5.0
        clean = z.copy(); clean[512, 1024] = 0.0
        look = replace(C.LOOKS["I6"], dither=False)
        a, b = self.show(z, look), self.show(clean, look)
        assert np.array_equal(a, b) and a.max(-1).min() >= 0 and (a[505:520, 1017:1032].max(-1) == 0).sum() == 0   # the neighbours' glare lights the pixel itself
        assert (self.show(z, replace(look, sanitize=False))[505:520, 1017:1032].max(-1) == 0).sum() > 10

    def test_valid_colours_outside_the_gamut_are_untouched(self):
        x = np.abs(np.random.default_rng(3).normal(0, 0.2, (512, 1024, 3))); x[::2, :, 0] = -0.05 * x[::2, :, 1]
        assert (x @ L).min() > 0 and (x < 0).any()
        for g in ("off", "compact"):
            assert np.array_equal(self.show(x, replace(C.LOOKS["I6"], glare=g)), self.show(x, replace(C.LOOKS["R1"], glare=g)))

    def test_nan_and_negative_never_reach_the_output(self):
        x = np.full((512, 1024, 3), 0.1); x[100, 100] = np.nan; x[300] = -1.0
        a = self.show(x, C.LOOKS["I6"]); assert np.isfinite(a).all() and a.min() >= -1 / 1023 and a.max() <= 1 + 1 / 1023

    def test_curve_matches_its_definition(self):
        import sys
        sys.path.insert(0, str(ROOT / "tools"))
        from cinema03_study import curve
        x = np.geomspace(1e-5, 50, 1024)[:, None] * np.array([0.7, 0.95, 1.6]); look = replace(C.LOOKS["I6"], glare="off", white_xy=None, exposure_ev=0.0, dither=False)
        a = D.decode(self.show(np.repeat(x[None], 512, 0), look)[200], "srgb")
        assert np.abs(a - curve(x)).max() < 2e-6
