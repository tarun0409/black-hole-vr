"""CINEMA-01/02: the refined look, the 2.2 code, headroom, 10-bit encoding and the frozen CINEMA-01/01 digests."""
import json
import os
import subprocess
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from cosmic_engine import cinema as C, media
from cosmic_engine.offline import PRESETS

ROOT = Path(__file__).resolve().parents[1]
L = np.array([0.2126, 0.7152, 0.0722])
GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


def test_presets_and_frozen_record():
    rec = json.loads((ROOT / "tools/data/cinema01_freeze/cinema01.json").read_text())
    assert {n: PRESETS[n].digest() for n in rec["presets_full_size"]} == rec["presets_full_size"]
    assert PRESETS["I6-R1"] == replace(PRESETS["I6-DEV"], name="I6-R1", cinema_look="R1")
    r, d = C.LOOKS["R1"], C.LOOKS["C1"]
    assert (r.tone, r.contrast, r.white, r.white_strength, r.transfer) == ("radiant", 1.15, 2.0, 0.4, "srgb") and d.tone == "balanced"


@pytest.mark.skipif(not media.available(), reason="FFmpeg is not installed")
def test_ten_bit_encoding_keeps_levels(tmp_path):
    """Full-scale 16-bit frames decode to their own level (FFmpeg takes 65,280 as white)."""
    levels = np.linspace(0, 1, 16)
    img = np.repeat(np.repeat(np.round(levels * 65535).astype(np.uint16)[None, :, None], 16, 1), 64, 0)[..., None].reshape(64, 256, 1).repeat(3, 2)
    e = media.Encoder(tmp_path / "a.mp4", (256, 64), 30, "hevc-master10")
    for _ in range(3):
        e.write(img)
    e.close()
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(tmp_path / "a.mp4"), "-frames:v", "1", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, np.uint16)[: 256 * 64].reshape(64, 256)[32, 8::16] / 4.0
    assert np.abs((y - 16) / 219 - levels).max() < 0.4 / 255


@GL
class RefinedLook(unittest.TestCase):
    def show(self, x, look, **kw):
        p = C.PostProcessor(look, bits=32, **kw); p.load(x.astype(np.float32)); a = p.show(); p.close()
        return a

    def test_curve_rises_keeps_shadows_and_never_clips(self):
        v = np.geomspace(1e-4, 1e5, 1024)
        x = np.repeat(v[None, :, None], 512, 0) * np.array([0.8, 0.95, 1.2])
        look = replace(C.LOOKS["R1"], glare="off", white_xy=None, exposure_ev=0.0, dither=False)
        a = self.show(x, look)[100]; lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4) @ L
        y = x[100] @ L
        assert np.diff(lin).min() > -1e-5 and a.max() <= 1.0
        assert np.abs(lin[y < 2e-3] / y[y < 2e-3] - 1).max() < 0.01           # the faint sky is untouched
        assert lin[np.argmin(np.abs(y - 10))] < 0.9999 and lin[np.argmin(np.abs(y - 2))] > 0.6

    def test_invalid_light_stays_finite_and_black(self):
        x = np.zeros((512, 1024, 3)); x[:, :512] = (-0.3, -0.1, 0.2); x[:, 512:] = (0.4, 0.2, -0.05)
        a = self.show(x, replace(C.LOOKS["R1"], glare="off", dither=False))
        assert np.isfinite(a).all() and a.min() >= 0 and a.max() <= 1 and a[:, 600:].max() > 0.1 and a[:, :500].max() < 1e-6

    def test_power_code_changes_only_the_code(self):
        x = np.repeat(np.geomspace(1e-3, 10, 1024)[None, :, None], 512, 0).repeat(3, 2)
        a = self.show(x, replace(C.LOOKS["R1"], dither=False))[256]; b = self.show(x, replace(C.LOOKS["R1"], dither=False, transfer="power 2.2"))[256]
        lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
        assert np.abs(lin - b ** 2.2).max() < 2e-4

    def test_headroom_is_fixed_and_configurable(self):
        x = np.zeros((512, 1024, 3)); x[200, 300] = 3e6
        for h, clipped in ((8.0, True), (64.0, False)):
            p = C.PostProcessor(C.LOOKS["R1"], headroom=h); p.load(x.astype(np.float32)); p.show(); assert (p.display.glare_peak() >= 1.0) == clipped, h; p.close()

    def test_dither_is_deterministic(self):
        x = np.full((512, 1024, 3), 0.02)
        out = []
        for seed in (0, 0, 1):
            p = C.PostProcessor(C.LOOKS["R1"]); p.display.seed = seed; p.load(x.astype(np.float32)); out.append(p.show()); p.close()
        assert np.array_equal(out[0], out[1]) and not np.array_equal(out[0], out[2])
