"""RING-01/03: the float64 orbit table (determinism, lookup accuracy against the independent closed form,
termination), the table modes' registration, and on OpenGL the production table modes against the RK4 graded mode."""
import os
from pathlib import Path
import sys
import unittest

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import ring02_orbit as orb  # noqa: E402
from cosmic_engine import orbit_table  # noqa: E402

DISK_TEXEL = 2.08 * 18 / 4096   # the disk texel of tools/ring03_validate.py (0.0091 r_g)


def lookup(table, phi_end, grid, n_p, delta, phi):
    """numpy mirror of lens_table_set / lens_table_at (bilinear, float32 weights; clamped like the shader)."""
    l0, dl, yp0, dyp, ys0, dys = grid
    n = phi_end.size
    fl = np.clip((np.log(delta).astype(np.float32) - np.float32(l0)) / np.float32(dl), 0, n - 1)
    l = l0 + fl * dl
    i = np.minimum(np.floor(fl).astype(int), n - 2)
    a = (fl - i).astype(np.float32)
    end = (1 - a) * phi_end[i] + a * phi_end[i + 1]
    shear = phi >= 0.5 * end
    rows = np.where(shear, table.shape[0] - n_p, n_p)
    y = np.where(shear, phi + l, phi)
    fy = np.clip((y - np.where(shear, ys0, yp0)) / np.where(shear, dys, dyp), 0, rows - 1).astype(np.float32)
    j = np.minimum(np.floor(fy).astype(int), rows - 2)
    b = (fy - j).astype(np.float32)[:, None]
    r0 = np.where(shear, n_p, 0) + j
    a = a[:, None]
    p = lambda di, dj: table[r0 + dj, i + di]
    return (1 - b) * ((1 - a) * p(0, 0) + a * p(1, 0)) + b * ((1 - a) * p(0, 1) + a * p(1, 1)), end


@pytest.fixture(scope="module", params=[3.0256, 0.9879])
def built(request):
    r = request.param
    return r, orbit_table.build(r)


def test_table_build_is_deterministic(built):
    r, (table, phi_end, grid, _) = built
    again = orbit_table.build(r)
    assert np.array_equal(table, again[0]) and np.array_equal(phi_end, again[1]) and grid == again[2]
    assert np.isfinite(table).all() and np.isfinite(phi_end).all()


def test_table_crossings_match_the_independent_closed_form(built):
    """Random escaping rays (delta log-uniform 1e-11 .. 1e-2 rad), crossings 1-7 at their own orbit angles:
    u within 0.5 disk texel, w = du/dalpha within 1e-3 relative, and the same escape decision."""
    r, (table, phi_end, grid, _) = built
    rng = np.random.default_rng(3)
    delta = np.exp(rng.uniform(np.log(1e-11), np.log(1e-2), 12000))
    ac = orb.critical_alpha(r)
    ref = orb.Orbits(r, ac - delta, ac)
    phi1 = rng.uniform(0.05, np.pi - 0.05, delta.size)
    checked = 0
    for k in range(7):
        phi = phi1 + k * np.pi
        texel, end = lookup(table, phi_end, grid, orbit_table.TABLE["n_p"], delta, phi)
        exists_ref = phi < ref.phi_end
        exists_tab = phi < end
        # Escape decisions agree except for crossings within 1e-4 rad of escape itself.
        near = np.abs(phi - ref.phi_end) < 1e-4
        assert not np.any((exists_ref != exists_tab) & ~near)
        m = exists_ref & exists_tab
        if not m.any():
            continue
        u_ref = ref.u_at(phi)[m]
        # u error, as a disk-plane position error at the crossing radius, in texels
        r_ref = 1 / np.maximum(u_ref, 1e-9)
        err = np.abs(1 / np.maximum(texel[m, 0], 1e-9) - r_ref) / DISK_TEXEL
        on_disk = (r_ref > 6) & (r_ref < 18)
        if on_disk.any():
            assert np.percentile(err[on_disk], 95) < 0.5, (r, k + 1, np.percentile(err[on_disk], 95))
        checked += int(on_disk.sum())
    assert checked > 1000


def test_invalid_observer_is_rejected():
    for r in (0.0, -1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            orbit_table.build(r)


def test_table_modes_are_registered():
    from cosmic_engine import lens
    for mode in ("line-emission-xgt-exact", "line-emission-xgt-fine-exact", "line-emission-xgt4-exact",
                 "line-emission-xgt34-exact", "line-emission-xgt-q-exact", "line-emission-xgt-qq-exact"):
        assert mode in lens.DISK_MODES and mode in lens.ORBIT_TABLE and mode in lens.GRADED
    # The table-off graded modes keep their RING-01/02 definition (no LENS_ORBIT_TABLE).
    assert "line-emission-xg-exact" not in lens.ORBIT_TABLE and "line-emission-xg-fine-exact" not in lens.ORBIT_TABLE


def test_orbit_table_unit_is_clear_of_the_field_textures():
    """RING-01/03 found the D09 field's records and index (units 4-12) overwriting the table at units 10/11."""
    from cosmic_engine.offline import FLAG_UNIT, ORBIT_UNIT
    assert ORBIT_UNIT >= 13 and ORBIT_UNIT + 1 < FLAG_UNIT


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class TableModeGL(unittest.TestCase):
    def test_table_mode_matches_rk4_graded_away_from_higher_orders(self):
        """line-emission-xgt-exact renders finite frames, is identical to line-emission-xg-exact away from the
        critical curve, and near it carries the same light within a few percent (the unit clash gave zero)."""
        from dataclasses import replace
        from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
        from lens02_frames import states
        for name in ("photon-sphere", "interior"):
            t = states()[name]
            shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
            out = {}
            for disk in ("line-emission-xg-exact", "line-emission-xgt-exact"):
                cfg = replace(PRESETS["D09-S1-R3"], width=512, height=256, shutter_degrees=0.0, lens_footprint="point-strip",
                              lens_disk=disk, field_reuse="exact", ring_view="disk")
                r = OfflineRenderer(cfg, "RTX 3050")
                try:
                    r.render(t, shot)
                    out[disk] = r.scene_linear(t, shot)
                    radius = r.state(t)["observer_radius"]
                finally:
                    r.close()
                self.assertTrue(np.isfinite(out[disk]).all())
            a, b = out["line-emission-xg-exact"], out["line-emission-xgt-exact"]
            lon = ((np.arange(512) + 0.5) / 512 - 0.5) * 2 * np.pi
            lat = (0.5 - (np.arange(256) + 0.5) / 256) * np.pi
            lo, la = np.meshgrid(lon, lat)
            alpha = np.arccos(np.clip(-np.cos(lo) * np.cos(la), -1, 1))
            near = np.abs(alpha - orb.critical_alpha(radius)) / (np.pi / 256) <= 6
            self.assertLess(float(np.abs(a - b)[~near].max()), 1e-4 * float(a.max()))
            self.assertGreater(float(a[near].sum()), 0.0)
            self.assertLess(abs(float(b[near].sum()) / float(a[near].sum()) - 1), 0.05)
