"""LIGHT-01/03: the consolidated thermal material (cosmic_engine.disk_material) and the I5 reference configurations."""
import json
import os
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

from cosmic_engine import disk_material as D, spectral as S
from cosmic_engine.offline import PRESETS

ROOT = Path(__file__).resolve().parents[1]
GL = unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")


def spectra(t, x):
    lam = S.grid(2.0)
    return S.xyz(lam, S.planck_lam(lam, (t * x ** 0.25)[..., None]))


def test_bound_limits_the_flux_and_is_transparent_for_the_mean():
    q = np.geomspace(1e-4, 1e6, 200)
    b = D.bound(q, 10.0)
    assert b.max() < 10.0 and np.all(np.diff(b) > 0) and abs(D.bound(0.1, 10.0) / 0.1 - 1) < 0.011
    assert np.array_equal(D.bound(q, 0.0), q)


def test_mixture_brightness_and_colour():
    """Averages of the four responses give the brightness and colour of the averaged spectra."""
    rng = np.random.default_rng(2)
    x = D.bound(np.exp(rng.normal(-1.0, 1.1, (40, 16))), 10.0)
    f = np.stack([D.luminance(t * x ** 0.25) / D.luminance(np.array([t])) for t in D.NODES], -1).mean(1)
    for t in (4500.0, 8000.0, 16434.0, 29225.0, 9.0e4):
        ref = spectra(t, x).mean(1)
        for i in range(0, 40, 8):
            y, tc = D.reconstruct(f[i], t)
            assert abs(y * D.luminance(np.array([t]))[0] / (ref[i, 1] * S.KM) - 1) < 0.03, t
            assert S.delta_uv(spectra(tc, np.ones(1))[0], ref[i]) < 0.005, t


def test_reference_presets():
    b, c, d = PRESETS["I5-B"], PRESETS["I5-C"], PRESETS["D09-S1-R3"]
    assert (b.sky_model, b.disk_spectral, b.disk_t_peak, b.disk_flux_power, b.disk_flux_limit, b.disk_radiance_version) == ("sky02ga", "D2", 29225.0, 2.0, 10.0, 2)
    assert b.disk_limb and b.disk_part_g and b.disk_radiance_filter and b.scene_f32 and b.spectral_g_cap == 0.0
    assert replace(b, name="I5-C", disk_t_peak=16434.0) == c
    assert d.disk_spectral == "off" and d.sky_model == "s0" and "disk_flux_limit" not in json.dumps(d.scene_args())


def test_frozen_digests():
    for name in ("light02", "i5"):
        for n, rec in json.loads((ROOT / f"tools/data/light02_freeze/{name}.json").read_text())["configs"].items():
            c = PRESETS["D09"].__class__(**{k: v for k, v in rec["settings"].items()})
            assert c.digest() == rec["digest"], n


@GL
def test_every_thermal_model_conserves_light():
    """One sample per pixel against 8 x 8, first order at the film's end, where averaging the field instead was off by 17%."""
    from cosmic_engine.offline import OfflineRenderer, Shot
    shot = Shot("x", 299.0, 301.0, 60.0, 0.0)
    for model in (dict(), dict(disk_spectral="D1", disk_flux_power=1.0, disk_flux_limit=0.0), dict(disk_spectral="D3", disk_fcol=-1.0)):
        total = []
        for n in (1, 8):
            r = OfflineRenderer(replace(PRESETS["I5-B"], **{**dict(width=256, height=256, projection="perspective", fov=12.0, spatial_samples=n, shutter_degrees=0.0, field_reuse="exact", ring_view="order-1"), **model}))
            r.render(300.0, shot)
            total.append(float(r.scene_linear(300.0, shot).astype(float).sum()))
            r.close()
        assert total[1] > 0 and abs(total[0] / total[1] - 1) < 0.015, (model, total)
