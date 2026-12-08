"""LENS-01/02 lens-aware footprints: CPU references, plumbing and (with OpenGL) the experimental mode."""
from dataclasses import replace
from math import cos, log, pi, sin
import os
from pathlib import Path
import sys
import unittest

import numpy as np
import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

from lens02_catalogue import catalogue, stars  # noqa: E402
from lens02_reference import LensMap, critical_angle, dphi, phi  # noqa: E402
from cosmic_engine.lens import MODES, critical_offset, defines  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402


@pytest.fixture(scope="module")
def lens14():
    return LensMap(14.0, True, 400)


@pytest.mark.parametrize("delta", [0.5, 1e-2, 1e-4, 1e-7])
def test_lens_map_matches_quadrature(lens14, delta):
    alpha = lens14.edge - delta
    assert abs(float(lens14(alpha)) - phi(14.0, alpha, True)) < 2e-4
    assert abs(float(lens14.derivative(alpha)) / dphi(14.0, alpha, True) - 1) < 1e-2


def test_inverse_and_point_images(lens14):
    theta = 2.0
    images = lens14.images(theta, orders=3)
    assert len(images) >= 4
    for image in images:
        target = theta + 2 * pi * image["order"] if image["side"] == 1 else 2 * pi - theta + 2 * pi * image["order"]
        assert abs(float(lens14(image["alpha"])) - target) < 1e-6
        assert image["mu"] > 0
    # higher orders lie closer to the critical direction and are demagnified
    same_side = [x for x in images if x["side"] == 1]
    assert same_side[0]["mu"] > same_side[-1]["mu"]


def test_near_critical_asymptote_matches_table():
    for r in (60.0, 3.1, 1.0):
        alpha = critical_angle(r, True) - 1e-6
        assert abs(critical_offset(r) - log(1e-6) - phi(r, alpha, True)) < 2e-3


def test_catalogue_is_deterministic_and_bounded():
    v = np.array([[0.3, 0.4, 0.866], [-0.7, 0.1, 0.7]])
    v = v / np.linalg.norm(v, axis=1, keepdims=True)
    a, b = catalogue(v), catalogue(v)
    assert np.array_equal(a["flux"], b["flux"])
    assert np.all((a["width"] >= 0.018 / 145) & (a["width"] <= 0.065 / 74))
    assert np.all(a["support"] > 0) and np.all(a["support"] <= 1)
    record = stars(np.array([[10, -3, 70]]), 74.0, 42)
    assert np.isclose(np.linalg.norm(record["direction"]), 1.0)


def test_modes_and_defines():
    assert defines("off") == ""
    assert "#define LENS_STARS 1" in defines("point")
    assert "#define LENS_STARS 2" in defines("finite")
    assert "#define LENS_NONLINEAR 0" in defines("linear")
    assert {"off", "point", "finite", "linear", "stars", "diffuse"} <= set(MODES)   # LENS-01/03 adds point-strip
    with pytest.raises(ValueError):
        defines("other")


def test_production_digest_and_arguments_unchanged_when_off():
    config = replace(PRESETS["D09-S1-R3"], width=1920, height=1080, projection="perspective")
    assert config.digest() == "2888be3a331b28bb"          # recorded by DISK-01/10 and LENS-01/01
    assert "--lens-footprint" not in config.scene_args()
    lens = replace(config, lens_footprint="point")
    assert lens.digest() != config.digest()
    assert "--lens-footprint" in lens.scene_args()


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class LensFootprintGL(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from lens02_gpu import Context
        cls.gpu = Context()

    @classmethod
    def tearDownClass(cls):
        cls.gpu.close()

    @staticmethod
    def frame(alpha, psi):
        sa, ca, sp, cp = np.sin(alpha), np.cos(alpha), np.sin(psi), np.cos(psi)
        return (np.stack((sa * cp, sa * sp, ca), -1), np.stack((ca * cp, ca * sp, -sa), -1),
                np.stack((-sp, cp, 0 * alpha), -1))

    def test_integrated_sensitivity_matches_reference(self):
        m = LensMap(3.1, True, 400)
        alpha = (m.edge - np.array([1.0, 0.1, 1e-3]))[:, None]
        d, ea, ep = self.frame(alpha, np.full_like(alpha, 0.4))
        _, path, _, _ = self.gpu.trace(3.1, True, d, ep * 8e-4, ea * 8e-4, mode="point", no_disk=True)
        ratio = path[:, 0, 3] / m.derivative(alpha[:, 0])
        self.assertTrue(np.all(np.abs(ratio - 1) < 2e-3), ratio)

    def test_uniform_sky_is_conserved_and_does_not_leak(self):
        pitch = pi / 3840
        for r in (14.0, 3.1, 1.0):
            m = LensMap(r, True, 200)
            # rows: 3 visible, one straddling the curve at its middle, 3 captured; 2 x 2 sub-samples each
            k = np.arange(14) / 2 + 0.25
            alpha = (m.edge - 3.5 * pitch + k * pitch)[:, None] + np.zeros((1, 8))
            psi = 0.5 + (np.arange(8) + 0.5)[None, :] * pitch / np.sin(m.edge) + 0 * alpha
            d, ea, ep = self.frame(alpha, psi)
            light, *_ = self.gpu.trace(r, True, d, ep * pitch / 2, ea * pitch / 2, mode="point",
                                       geometry_only=True, no_disk=True, sky="uniform")
            row = light[..., 1].reshape(7, 2, 8).mean((1, 2))
            np.testing.assert_allclose(row[:3], 1.0, atol=1e-6)
            np.testing.assert_allclose(row[3], 0.5, atol=1e-6)
            np.testing.assert_allclose(row[4:], 0.0, atol=1e-7)
