"""SKY-01/01: the population-model sky (cosmic_engine.sky_model, cosmic_engine.sky_catalogue, sky_catalogue.glsl)."""
import os
from pathlib import Path
import sys
import unittest

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from cosmic_engine import sky_catalogue as SC  # noqa: E402
from cosmic_engine import sky_model as SM  # noqa: E402


def test_normal_cdf_and_ppf():
    p = np.array([1e-6, 0.01, 0.3, 0.5, 0.8, 0.975, 0.999999])
    x = SM._normal_ppf(p)
    # The quantile approximation is good to about 1.3e-5 in x (no refinement step): under 3e-5 mag here.
    exact = np.array([-4.753424309, -2.326347874, -0.524400513, 0.0, 0.841621234, 1.959963985, 4.753424309])
    assert np.abs(x - exact).max() < 2e-5
    # A&S 7.1.26 erf: |error| < 1.5e-7.
    assert np.abs(SM.normal_cdf(exact) - p).max() < 2e-7


def test_cube_texels_map_to_their_own_texels():
    size = 64
    d = SC.cube_directions(size).reshape(-1, 3)
    face, sc, tc, ma = SC.cube_face_coords(d)
    i = np.floor(((sc / ma) * 0.5 + 0.5) * size).astype(int)
    j = np.floor(((tc / ma) * 0.5 + 0.5) * size).astype(int)
    f0, j0, i0 = np.meshgrid(np.arange(6), np.arange(size), np.arange(size), indexing="ij")
    assert np.array_equal(face, f0.ravel()) and np.array_equal(i, i0.ravel()) and np.array_equal(j, j0.ravel())


def test_star_cells_cover_the_sphere_without_gaps():
    rng = np.random.default_rng(1)
    d = rng.standard_normal((2000000, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    n = 16                                                        # about 1,300 points per cell
    cells = SC.star_cells(d, n)
    counts = np.bincount(cells, minlength=6 * n * n)
    assert counts.min() > 0
    # Equi-angular cells: solid angles within a factor of about 1.4 of each other (plus Poisson noise).
    assert counts.max() / counts.min() < 1.6


def test_galactic_frame_is_a_rotation():
    f = SC.galactic_frame()
    assert np.allclose(f.T @ f, np.eye(3), atol=1e-12) and abs(np.linalg.det(f) - 1) < 1e-12


def test_colour_table_luminance_and_reddening():
    m = SM.SkyModel(seed=1, clumpy_dust=False)
    t = m.colour_table(np.array([3000.0, 5800.0, 20000.0]), np.array([0.0, 1.0]))
    y = t @ np.array([0.2126, 0.7152, 0.0722])
    assert np.allclose(y[:, 0], 1.0, atol=0.03)                  # unreddened: luminance = V flux (Y = 1)
    assert np.all((y[:, 1] > 0.3) & (y[:, 1] < 0.5))              # A_V = 1: about 10^-0.4
    assert t[2, 0, 2] > t[2, 0, 0] and t[0, 0, 0] > t[0, 0, 2]   # hot stars blue, cool stars red


def test_generation_is_deterministic_and_counts_are_calibrated():
    m = SM.SkyModel(seed=3)
    a, da, _ = SM.generate(m, v_lim=7.0, n_lat=64, n_lon=128, n_shell=80, diffuse_shape=(16, 32))
    b, db, _ = SM.generate(SM.SkyModel(seed=3), v_lim=7.0, n_lat=64, n_lon=128, n_shell=80, diffuse_shape=(16, 32))
    assert np.array_equal(a.v, b.v) and np.array_equal(a.direction, b.direction) and np.array_equal(da, db)
    n6 = int((a.v < 6).sum())
    assert 3000 < n6 < 8000                                       # the whole-sky anchor: about 5,000 at V < 6
    assert np.isfinite(da).all() and (da >= 0).all()


def test_texture_units_are_disjoint():
    from cosmic_engine.offline import FLAG_UNIT, ORBIT_UNIT
    assert ORBIT_UNIT + 1 < FLAG_UNIT < SC.SKY_UNIT and SC.SKY_UNIT + 4 < 32


def test_production_digest_unchanged_by_sky_option():
    from dataclasses import replace
    from cosmic_engine.offline import PRESETS
    cfg = PRESETS["D09-S1-R3"]
    assert replace(cfg, sky_model="s0").digest() == cfg.digest()
    assert replace(cfg, sky_model="sky01").digest() != cfg.digest()


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class CatalogueSkyGL(unittest.TestCase):
    def test_catalogue_stars_conserve_flux_and_render_finite(self):
        import sky01_gpu as G
        assets = SC.build()
        sky = G.CatalogueSky(assets, (2048, 1024))
        try:
            img, _ = sky.render(1)
            total = float(((img @ SC.LUMA) * G.equirect_solid_angle(2048, 1024)).sum())
            catalogue = float((assets.rgb.reshape(-1, 4)[:, :3] @ SC.LUMA).sum())
            self.assertTrue(np.isfinite(img).all())
            self.assertLess(abs(total / catalogue - 1), 0.005)
        finally:
            sky.close()

    def test_lensed_frame_with_catalogue_sky_is_finite(self):
        from dataclasses import replace
        from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
        from lens02_frames import states
        t = states()["photon-sphere"]
        cfg = replace(PRESETS["D09-S1-R3"], width=512, height=256, shutter_degrees=0.0, lens_footprint="point-strip",
                      lens_disk="line-emission-exact", sky_model="sky01")
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            r.render(t, Shot("ps", t - 1.0, t + 1.0, 0.0, 0.0))
            lin = r.scene_linear(t, Shot("ps", t - 1.0, t + 1.0, 0.0, 0.0))
            self.assertTrue(np.isfinite(lin).all())
            self.assertGreater(float(lin.mean()), 0.0)
        finally:
            r.close()
