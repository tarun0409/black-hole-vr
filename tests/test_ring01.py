"""RING-01/01: image-order diagnostic views, exact edge coverage and the construction frame."""
from dataclasses import replace
import os
import unittest

import numpy as np
import pytest

from cosmic_engine.lens import DISK_MODES, defines
from cosmic_engine.offline import PRESETS
from cosmic_engine.ring import VIEWS


def test_ring_views_and_digests():
    assert VIEWS["off"] is None and VIEWS["normal"] == 0 and VIEWS["order-3"] == 13
    config = replace(PRESETS["D09-S1-R3"], width=1920, height=1080, projection="perspective")
    assert config.digest() == "2888be3a331b28bb"
    assert "--ring-view" not in config.scene_args()
    view = replace(config, ring_view="order-2")
    assert view.digest() != config.digest() and "--ring-view" in view.scene_args()
    assert "#define LENS_DISK_EDGE 2" in defines("off", "line-emission-exact")
    assert DISK_MODES["line-emission-x-exact"][3] == 4


def trapezoid_cdf(x, a, b):
    hi, lo = max(a, b), min(a, b)
    h1, h2 = (hi - lo) / 2, (hi + lo) / 2
    if x <= -h2:
        return 0.0
    if x >= h2:
        return 1.0
    if x < -h1:
        return (x + h2) ** 2 / (2 * hi * lo)
    if x > h1:
        return 1 - (h2 - x) ** 2 / (2 * hi * lo)
    return lo / (2 * hi) + (x + h1) / hi


@pytest.mark.parametrize("a,b", [(1.0, 1.0), (1.0, 0.3), (0.2, 1.7)])
def test_exact_edge_is_the_parallelogram_coverage(a, b):
    # Replica of lens_disk_trapezoid_cdf against Monte Carlo over the footprint parallelogram.
    rng = np.random.default_rng(0)
    s, t = rng.uniform(-0.5, 0.5, (2, 400000))
    projected = s * a + t * b
    for x in np.linspace(-(a + b) / 2, (a + b) / 2, 21):
        assert abs(trapezoid_cdf(x, a, b) - (projected <= x).mean()) < 4e-3


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class RingViewsGL(unittest.TestCase):
    def test_parts_sum_to_the_image_and_frames_are_finite(self):
        from cosmic_engine.offline import OfflineRenderer, Shot, film_time_at_radius
        from cosmic_engine.infall import InfallTimeline, RadialInfall

        t = film_time_at_radius(3.1, RadialInfall(60), InfallTimeline(300)) + 0.5
        shot = Shot("ps", t - 1, t + 1, 0.0, 0.0)
        cfg = replace(PRESETS["D09-S1-R3"], width=256, height=128, shutter_degrees=0.0, lens_footprint="point-strip",
                      lens_disk="line-emission", ring_view="normal")
        renderer = OfflineRenderer(cfg, "RTX 3050")
        try:
            construction = np.frombuffer(renderer.scene_texture.read(), np.float16).astype(np.float32)
            self.assertTrue(np.isfinite(construction).all())
            self.assertLess(float(construction.max()), 1000.0)
            linear = {}
            for view in ("normal", "order-1", "order-2", "order-3", "order-4", "order-5+", "sky"):
                renderer.config = replace(cfg, ring_view=view)
                renderer.render(t, shot)
                linear[view] = renderer.scene_linear(t, shot)
                self.assertTrue(np.isfinite(linear[view]).all())
        finally:
            renderer.close()
        parts = sum(linear[v] for v in ("order-1", "order-2", "order-3", "order-4", "order-5+", "sky"))
        self.assertLess(float(np.abs(parts - linear["normal"]).max()), 1e-3 * float(linear["normal"].max()))
