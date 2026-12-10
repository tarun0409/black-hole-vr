"""SKY-01/03: frozen SKY-01/02 records, the P1 significance maps, and the forward-mapping prototype."""
from dataclasses import replace
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from cosmic_engine import sky_catalogue as SC  # noqa: E402


def test_frozen_records_match_the_presets():
    for name in ("sky02", "sky02g"):
        rec = json.loads((ROOT / "tools/data/sky02_freeze" / f"{name}.json").read_text())
        st = SC.preset(name)
        assert rec["cache_key"] == st.key() == "c2b4cb9313cd2725"
        from dataclasses import asdict
        full = json.loads(json.dumps({k: v for k, v in asdict(st).items() if k != "galaxy"}))
        assert all(full[k] == v for k, v in rec["settings_full"].items())
        assert rec["sky_gain"] == st.sky_gain
        assert rec["references"]["stars"] == 1071376


def test_p1_preset_is_sky02g_with_a_threshold():
    a, b = SC.preset("sky02p"), SC.preset("sky02g")
    assert a.significance > 0 and b.significance == 0
    assert replace(a, significance=0.0) == b
    assert a.key() == b.key()                                    # same catalogue


def test_significance_maps_partition_the_mean_and_bound_each_texel():
    rng = np.random.default_rng(4)
    d = rng.standard_normal((5000, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    rgb = rng.uniform(0.1, 1.0, (5000, 3)) * 1e-6
    mean, atlas = SC._significance_maps(d, rgb, 64)
    omega = SC.cube_texel_solid_angle(64)
    flux = (mean * omega[None, :, :, None]).sum((0, 1, 2))
    assert np.allclose(flux, rgb.sum(0), rtol=1e-10)             # the explicit set's mean carries exactly its flux
    lum = rgb @ SC.LUMA
    assert atlas.shape == (192, 63)
    for level in range(6):
        n = 32 >> level
        off = 64 - (64 >> level)
        face, sc, tc, ma = SC.cube_face_coords(d)
        i = np.clip(((sc / ma) * 0.5 + 0.5) * n, 0, n - 1).astype(int)
        j = np.clip(((tc / ma) * 0.5 + 0.5) * n, 0, n - 1).astype(int)
        assert np.all(atlas[face * 32 + j, off + i] >= lum.astype(np.float32) - 1e-12)
    assert np.isclose(atlas[:, 62].max(), lum.max(), rtol=1e-6)    # level 5: one texel per face


def test_forward_map_weak_field_and_occultation():
    import sky03_forward as F
    t = F.Table(60.0)
    s = np.array([[np.sin(2.0), 0.0, np.cos(2.0)]])            # 115 degrees from the outward radial
    imgs = F.images(t, s, kmax=1)
    primary = [i for i in imgs if i["k"] == 0 and i["side"] == 1][0]
    assert 0.8 < primary["mu"] < 1.2                              # weak lensing far from the hole
    secondary = [i for i in imgs if i["k"] == 0 and i["side"] == -1][0]
    assert secondary["mu"] < 0.05
    occ, radii = F.disk_crossings(3.0254, np.radians(100.0), 0.3)
    assert isinstance(occ, bool) and all(r > 0 for r in radii)


import os  # noqa: E402
import unittest  # noqa: E402


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class Sky03GL(unittest.TestCase):
    def test_p1_frame_is_finite(self):
        from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
        from lens02_frames import states
        t = states()["photon-sphere"]
        cfg = replace(PRESETS["D09-S1-R3"], width=512, height=256, shutter_degrees=0.0, lens_footprint="point-strip",
                      lens_disk="line-emission-exact", sky_model="sky02p")
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            shot = Shot("ps", t - 1.0, t + 1.0, 0.0, 0.0)
            r.render(t, shot)
            lin = r.scene_linear(t, shot)
            self.assertTrue(np.isfinite(lin).all())
            self.assertGreater(float(lin.mean()), 0.0)
        finally:
            r.close()
