"""SKY-01/02: accounting v2, presets, structured galaxies, the bright-star index and the sky02 shader paths."""
from dataclasses import replace
import os
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from cosmic_engine import sky_catalogue as SC  # noqa: E402
from cosmic_engine import sky_model as SM  # noqa: E402

SCALE = 6.973214e-05          # the control's presentation scale (tools/data/sky01_control/control.json)


def _small_v2(seed=5):
    return SM.generate_v2(SM.SkyModel(seed=seed), v_cand=9.0, shape=(32, 64), n_shell=40)


def test_control_key_is_unchanged():
    # The SKY-01/01 cache key (recorded in the control) must not move when SKY-01/02 fields are added.
    assert SC.preset("sky01").key() == "be3d7d1d569c6a92"
    assert SC.preset("sky02").key() != SC.preset("sky01").key()
    assert SC.preset("sky02").key() == SC.preset("sky02g").key()           # the gain is presentation only
    assert SC.preset("sky02g-geo") == SC.preset("sky02g")


def test_v2_split_counts_every_star_once():
    cand, faint, extra = _small_v2()
    omega = extra["omega"]
    totals = []
    for v_lim in (6.0, 7.0, 8.0, 9.0):
        keep, unresolved = SM.split(cand, faint, omega, v_lim)
        total = (unresolved * omega[:, None, None]).sum((0, 1)) + cand.rgb[keep].sum(0)
        totals.append(total)
        assert np.all(cand.v[keep] <= v_lim) and np.all(cand.v[~keep] > v_lim)
    totals = np.array(totals)
    assert np.abs(totals / totals[0] - 1).max() < 1e-12                  # threshold invariance
    assert np.isfinite(faint).all() and (faint >= 0).all()


def test_v2_is_deterministic_and_close_to_expected():
    a, fa, ea = _small_v2(7)
    b, fb, _ = _small_v2(7)
    assert np.array_equal(a.v, b.v) and np.array_equal(fa, fb)
    realised = (fa * ea["omega"][:, None, None]).sum((0, 1)) @ SC.LUMA + a.rgb.sum(0) @ SC.LUMA
    expected = float((ea["expected"] * ea["omega"][:, None, None]).sum((0, 1)) @ SC.LUMA)
    # Bright Poisson draws dominate the scatter at this tiny grid; the production grid realises 0.996.
    assert 0.8 < realised / expected < 1.25


def test_galaxy_total_light_is_independent_of_inclination():
    m = dict(dust_column_av=np.zeros((8, 16)))
    totals = []
    for inc in (20.0, 55.0, 80.0):
        s = SC.galaxy_sources_v2(replace(SC.preset("sky02"), gal_inclination_deg=inc), SC.galactic_frame(), SCALE,
                                 m["dust_column_av"])[0]
        # Projected area scales with q, the inclined surface brightness with 1/q.
        totals.append(float(np.asarray(s["disk_rgb"]) @ SC.LUMA) * s["axis_ratio"])
    assert np.allclose(totals, totals[0], rtol=1e-12)


def test_galaxy_packing_and_placement():
    st = SC.preset("sky02")
    src = SC.galaxy_sources_v2(st, SC.galactic_frame(st.centre_angle_deg), SCALE, np.zeros((8, 16)))
    rows = SC.pack_galaxies(src)
    assert len(rows) == 32 and all(len(r) == 4 for r in rows)
    c = np.array(src[0]["centre"])
    assert abs(np.degrees(np.arccos(-c[2])) - st.gal_offset_deg) < 1e-9          # offset from the hole's direction
    north = SC.galactic_frame(st.centre_angle_deg)[:, 2]
    assert c @ north > np.array([0, 0, -1.0]) @ north                             # gal_side -1: toward the north


def test_bright_index_covers_each_star_in_its_own_cell():
    rng = np.random.default_rng(2)
    d = rng.standard_normal((3000, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    rgb = rng.uniform(0.1, 1.0, (3000, 3)); teff = rng.uniform(3000, 30000, 3000)
    nb = 8
    pos, rec, cells = SC._bright_index(d, rgb, teff, nb)
    pos = pos.reshape(-1, 4)
    cell_of = SC.star_cells(pos[:3000, :3].astype(float), nb)
    flat = cells.reshape(-1, 2)
    assert flat[:, 1].sum() == 3000
    for k in range(6 * nb * nb):
        s, n = flat[k]
        assert np.all(cell_of[s:s + n] == k)
    mask = SC._bright_set(rgb @ SC.LUMA, 100)
    assert mask.sum() == 100 and (rgb @ SC.LUMA)[mask].min() >= (rgb @ SC.LUMA)[~mask].max()


def test_preview_offers_sky02_presets():
    import argparse
    from cosmic_engine.preview_options import add_scene_arguments
    parser = argparse.ArgumentParser()
    add_scene_arguments(parser)
    for name in ("sky02", "sky02-geo", "sky02g", "sky02g-geo"):
        assert parser.parse_args(["--sky-model", name]).sky_model == name


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class Sky02GL(unittest.TestCase):
    def test_sky02_frame_is_finite_and_repeatable(self):
        from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
        from lens02_frames import states
        t = states()["photon-sphere"]
        cfg = replace(PRESETS["D09-S1-R3"], width=512, height=256, shutter_degrees=0.0, lens_footprint="point-strip",
                      lens_disk="line-emission-exact", sky_model="sky02g")
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            shot = Shot("ps", t - 1.0, t + 1.0, 0.0, 0.0)
            r.render(t, shot)
            a = r.scene_linear(t, shot)
            b = r.scene_linear(t, shot)
            self.assertTrue(np.isfinite(a).all())
            self.assertGreater(float(a.mean()), 0.0)
            self.assertTrue(np.array_equal(a, b))
        finally:
            r.close()

    def test_sky02_harness_conserves_star_flux(self):
        import sky01_gpu as G
        assets = SC.build(SC.preset("sky02"))
        sky = G.CatalogueSky(assets, (2048, 1024), defines=G.SKY02_DEFINES)
        try:
            img, _ = sky.render(1)
            total = float(((img @ SC.LUMA) * G.equirect_solid_angle(2048, 1024)).sum())
            catalogue = float((assets.rgb.reshape(-1, 4)[:, :3] @ SC.LUMA).sum()) * assets.gain
            self.assertTrue(np.isfinite(img).all())
            self.assertLess(abs(total / catalogue - 1), 0.005)
        finally:
            sky.close()
