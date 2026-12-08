"""LENS-01/03 lensed disk footprints: plumbing, formulas and (with OpenGL) the Jacobian and the disk modes."""
from dataclasses import replace
from math import pi, sqrt
import os
from pathlib import Path
import sys
import unittest

import numpy as np
import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))

from cosmic_engine.lens import DISK_MODES, defines, disk_two_pass, star_means, tables  # noqa: E402
from cosmic_engine.offline import PRESETS  # noqa: E402


def test_disk_modes_and_defines():
    assert defines("off", "off") == ""
    point = defines("point")
    assert point == ("#define LENS_SENSITIVITY\n#define LENS_FOOTPRINT\n#define LENS_STARS 1\n#define LENS_DIFFUSE 1\n"
                     "#define LENS_NONLINEAR 1\n")
    disk = defines("off", "line-emission")
    assert "#define LENS_SENSITIVITY" in disk and "#define LENS_DISK 3" in disk and "LENS_FOOTPRINT" not in disk
    assert "#define LENS_DISK_EXCEPTIONAL" in defines("point", "line-emission-x")
    assert "#define LENS_STAR_STRIP" in defines("point-strip") and "LENS_STAR_STRIP" not in point
    assert disk_two_pass("line-emission-x") and not disk_two_pass("line-emission") and not disk_two_pass("off")
    assert set(DISK_MODES) >= {"off", "grad", "grad-iso", "line", "line-emission", "line-x", "line-emission-x"}
    with pytest.raises(ValueError):
        defines("off", "other")


def test_digests_unchanged_when_the_disk_mode_is_off():
    config = replace(PRESETS["D09-S1-R3"], width=1920, height=1080, projection="perspective")
    assert config.digest() == "2888be3a331b28bb"          # DISK-01/10, LENS-01/01 and LENS-01/02
    assert "--lens-disk" not in config.scene_args()
    disk = replace(config, lens_disk="line-emission-x")
    assert disk.digest() != config.digest() and "--lens-disk" in disk.scene_args()
    point = replace(config, lens_footprint="point")
    assert replace(point, lens_disk="off").digest() == point.digest()


def test_star_means_by_seed():
    assert star_means(42) == tables()["star_mean"]
    other = star_means(7)
    assert set(other) == {"lens_star_mean1", "lens_star_mean2"}
    ratio = np.array(other["lens_star_mean1"]) / np.array(tables()["star_mean"]["lens_star_mean1"])
    assert np.all(np.abs(ratio - 1) < 0.06)
    with pytest.raises(ValueError):
        star_means(123456)


def coverage(radius, extent, inner=6.0, outer=18.0):
    # Python replica of lens_disk_coverage (shaders/lens_disk.glsl).
    def integral(x):
        c = np.clip(x, 0.0, 1.0)
        return c ** 3 - 0.5 * c ** 4 + np.maximum(x - 1.0, 0.0)
    inner_part = np.clip((radius - inner) / extent + 0.5, 0.0, 1.0)
    x = (radius - (outer - 1.8)) / 1.8
    h = 0.5 * extent / 1.8
    return inner_part * (1.0 - (integral(x + h) - integral(x - h)) / (2 * h))


@pytest.mark.parametrize("extent", [0.01, 0.3, 2.0, 6.0])
def test_edge_coverage_is_the_box_average_of_the_source_edges(extent):
    def source(r):
        x = np.clip((r - 16.2) / 1.8, 0.0, 1.0)
        return (r >= 6.0) * (1.0 - (3 * x * x - 2 * x ** 3))
    for radius in np.linspace(4.0, 20.0, 33):
        samples = radius + (np.arange(20000) + 0.5) / 20000 * extent - 0.5 * extent
        assert abs(coverage(radius, extent) - source(samples).mean()) < 2e-3


@pytest.mark.parametrize("r", [60.0, 5.0, 1.0])
def test_launch_curvature_is_the_second_derivative_of_the_launch_slope(r):
    slope = lambda a: -(sqrt(2 / r) + np.cos(a)) / (r * np.sin(a))        # infall_initial_state().y
    for alpha in (0.3, 1.2, 2.5):
        v = sqrt(2 / r)
        s, c = np.sin(alpha), np.cos(alpha)
        formula = -(v * s * s + 2 * c * (1 + v * c)) / (r * s ** 3)          # lens_disk_launch_curvature
        h = 1e-4
        numeric = (slope(alpha + h) - 2 * slope(alpha) + slope(alpha - h)) / h ** 2
        assert abs(formula / numeric - 1) < 1e-5


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class LensDiskGL(unittest.TestCase):
    def test_disk_jacobian_matches_float64_quadrature(self):
        from lens02_footprint import frame
        from lens03_gpu import DiskAudit, disk_axes, disk_normal
        from lens03_jacobian import reference_partials

        pitch = pi / 3840
        normal = disk_normal()
        ex, ey = disk_axes(normal)
        gpu = DiskAudit()
        try:
            for r in (14.0, 3.1):
                rng = np.random.default_rng(5)
                alpha, psi = rng.uniform(0.3, 2.9, (4, 32)), rng.uniform(0, 2 * pi, (4, 32))
                d, ea, ep = frame(alpha, psi)
                point, j_alpha, j_psi, _, _ = gpu.crossings(r, True, d, ea * pitch, ep * pitch)
                radius = np.linalg.norm(point, axis=-1)
                checked = 0
                for i, j, k in np.argwhere((radius >= 6) & (radius <= 18)):
                    if checked >= 8:
                        break
                    ref = reference_partials(r, alpha[i, j], psi[i, j], k + 1, normal, ex, ey)
                    if ref is None:
                        continue
                    limit = 1e-3 if k == 0 else 5e-3
                    for analytic, exact in ((j_alpha[i, j, k], ref[0]), (j_psi[i, j, k], ref[1])):
                        self.assertLess(np.linalg.norm(analytic - exact) / np.linalg.norm(exact), limit)
                    checked += 1
                self.assertGreater(checked, 3)
        finally:
            gpu.close()

    def test_disk_modes_render_finite_and_flag_a_minority(self):
        from cosmic_engine.offline import OfflineRenderer, Shot, film_time_at_radius
        from cosmic_engine.infall import InfallTimeline, RadialInfall

        t = film_time_at_radius(3.1, RadialInfall(60), InfallTimeline(300)) + 0.5
        shot = Shot("ps", t - 1, t + 1, 0.0, 0.0)
        for disk in ("grad", "line", "line-emission", "line-emission-x"):
            config = replace(PRESETS["D09-S1-R3"], width=512, height=256, lens_footprint="point", lens_disk=disk)
            renderer = OfflineRenderer(config, "RTX 3050", profile=True)
            try:
                renderer.render(t, shot)
                linear = renderer.scene_linear(t, shot)
                self.assertTrue(np.isfinite(linear).all())
                self.assertGreater(linear.mean(), 0.0)
                if disk.endswith("-x"):
                    import numpy as np_
                    flags = np_.frombuffer(renderer.flags.read(), np_.float16).reshape(256, 512, 4)[..., 0]
                    self.assertTrue(0.0 < float((flags > 0.5).mean()) < 0.25)
            finally:
                renderer.close()
