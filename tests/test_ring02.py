"""RING-01/02: closed-form orbits, the exact-edge coverage on degenerate footprints, the graded sub-sample cells."""
import os
from pathlib import Path
import re
import sys
import unittest

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import lens01_reference as quad  # noqa: E402
import ring02_orbit as orb  # noqa: E402


def test_elliptic_functions():
    # K(1/2), and sn(F(phi | m) | m) = sin(phi) close to m = 1.
    assert abs(float(orb.ellip_k(0.5)) - 1.8540746773013719) < 1e-14
    for m1 in (0.5, 1e-3, 1e-9, 1e-14):
        for phi in (0.3, 1.1, 1.5):
            sn, cn = orb.jacobi_sn_cn(np.array([float(orb.ellip_f(phi, m1))]), np.array([m1]))
            assert abs(sn[0] - np.sin(phi)) < 1e-13 and abs(cn[0] - np.cos(phi)) < 1e-12
    assert abs(float(orb.ellip_k(1e-14)) - np.log(4 / 1e-7)) < 1e-6        # K ~ ln(4 / sqrt(m1))


@pytest.mark.parametrize("r", [59.917, 3.0254, 0.9879])
def test_closed_form_orbits_match_quadrature(r):
    ac = orb.critical_alpha(r)
    alphas = ac + np.array([-1e-4, -1e-6, -0.05])
    psis = np.array([0.4, 2.0, 5.0])
    o = orb.Orbits(r, alphas, ac)
    phis = orb.first_crossing(psis, orb.disk_normal())[:, None] + np.pi * np.arange(4)
    u = o.u_at(phis)
    for i, a in enumerate(alphas):
        path = quad.trace(r, np.cos(a), np.sin(a), True)
        assert {"escape": 0, "capture": 1}[path.kind] == o.kind[i]
        assert abs(path.angle() - o.phi_end[i]) < 1e-7 * path.angle()
        for k in range(4):
            if phis[i, k] < o.phi_end[i] - 1e-6:
                rq = path.radius_at(phis[i, k])
                if rq < 40:
                    assert abs(1 / u[i, k] - rq) < 1e-7 * rq


def trapezoid_cdf64(x, a, b):
    hi, lo = max(a, b), min(a, b)
    if hi == 0:
        return float(x >= 0)
    if lo == 0:
        return float(np.clip(x / hi + 0.5, 0, 1))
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


EDGE_CASES = [(a, b) for a, b in [(0.0, 0.0), (0.0, 1.0), (1.0, 0.0), (1.0, 1.0), (1.0, 1.0 + 1e-6), (1.0, 1.0 - 1e-4),
                                  (1.0, 1e-5), (1.0, 1e-6), (1.0, 2e-6), (1.0, 1e-7), (1e-6, 3e-6), (300.0, 0.02),
                                  (1e-3, 1e-3), (0.25, 0.75)]]


def graded_cell(x0, xc, i, n, dmin):
    """Python replica of patch_graded_cell (tools/lens03_disk.py MAIN)."""
    da, db = x0 - xc, x0 + 1.0 - xc
    if da >= 0 or db <= 0:
        s = 1.0 if da >= 0 else -1.0
        near, far = min(abs(da), abs(db)), max(abs(da), abs(db))
        start = max(near, dmin)
        e0 = near if i == 0 else start * (far / start) ** (i / n)
        e1 = start * (far / start) ** ((i + 1) / n)
        cell = (xc + s * e0, xc + s * e1)
        return cell if s > 0 else cell[::-1]
    na = int(np.clip(np.floor(n * 0.875 + 0.5), 1, n - 1))
    left = i < na
    m = na if left else n - na
    j = na - 1 - i if left else i - na
    far = -da if left else db
    start = min(dmin, far)
    e0 = 0.0 if j == 0 else start * (far / start) ** (j / m)
    e1 = start * (far / start) ** ((j + 1) / m)
    return (xc - e1, xc - e0) if left else (xc + e0, xc + e1)


@pytest.mark.parametrize("xc", [-3.0, -1e-5, 0.0, 1e-9, 0.37, 0.9999, 1.0, 1.2, 25.0])
def test_graded_cells_partition_the_pixel(xc):
    for n in (32, 64, 128):
        cells = np.array([graded_cell(0.0, xc, i, n, 1e-4) for i in range(n)])
        cells = cells[np.argsort(cells[:, 0])]          # order along x is irrelevant to the weighted mean
        assert abs(cells[0, 0]) < 1e-12 and abs(cells[-1, 1] - 1.0) < 1e-12
        assert np.allclose(cells[1:, 0], cells[:-1, 1], atol=1e-12)
        assert (np.diff(cells, axis=1) >= 0).all()


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class ExactEdgeGL(unittest.TestCase):
    def test_trapezoid_cdf_on_degenerate_footprints(self):
        import moderngl
        source = (ROOT / "cosmic_engine/shaders/lens_disk.glsl").read_text()
        fn = re.search(r"float lens_disk_trapezoid_cdf\(.*?\n}\n", source, re.S).group(0)
        ctx = moderngl.create_standalone_context()
        try:
            prog = ctx.program(vertex_shader="#version 330\nin vec3 abx; out float cdf;\n" + fn +
                               "void main() { cdf = lens_disk_trapezoid_cdf(abx.z, abx.x, abx.y); }",
                               varyings=["cdf"])
            rows = []
            for a, b in EDGE_CASES:
                h = 0.5 * (a + b)
                for x in np.concatenate([np.linspace(-1.2 * h - 1e-9, 1.2 * h + 1e-9, 41), [0.0, -h, h, -0.5 * abs(a - b), 0.5 * abs(a - b)]]):
                    rows.append((a, b, x))
            data = np.array(rows, np.float32)
            vbo = ctx.buffer(data.tobytes())
            out = ctx.buffer(reserve=len(rows) * 4)
            vao = ctx.vertex_array(prog, [(vbo, "3f", "abx")])
            vao.transform(out, moderngl.POINTS, len(rows))
            got = np.frombuffer(out.read(), np.float32)
        finally:
            ctx.release()
        self.assertTrue(np.isfinite(got).all())
        self.assertTrue(((got >= 0) & (got <= 1)).all())
        for (a, b, x), g in zip(data.astype(float), got):
            # Away from a jump (both widths zero), the float32 CDF matches the exact one to 1e-5 absolute, except
            # within 1e-6 relative width of the switch to the uniform limit (error O(lo / hi)).
            if max(a, b) == 0 and abs(x) < 1e-30:
                continue
            self.assertLess(abs(g - trapezoid_cdf64(x, a, b)), 2e-5 + 2e-6, (a, b, x, g))
        # Monotone in x for every footprint.
        for a, b in EDGE_CASES:
            xs = np.linspace(-(a + b), a + b, 101).astype(np.float32)
            sel = (data[:, 0] == np.float32(a)) & (data[:, 1] == np.float32(b))
            v = got[sel][:41]
            self.assertTrue((np.diff(v) >= -1e-7).all(), (a, b))


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class GradedGL(unittest.TestCase):
    def test_graded_strips_partition_the_footprint(self):
        """The production graded strips (lens_disk.glsl) have weights summing to 1, and each strip's chord is the
        square's cross-section (the trapezoid density), for footprints at any orientation and critical point."""
        import moderngl
        source = (ROOT / "cosmic_engine/shaders/lens_disk.glsl").read_text()
        cdf = re.search(r"float lens_disk_trapezoid_cdf\(.*?\n}\n", source, re.S).group(0)
        graded = source[source.index("#ifdef LENS_DISK_GRADED"):]
        body = """
in vec3 p;          // gradient angle, critical point (units of half_u), strip count
out vec2 result;    // sum of weights, worst |chord - density| over the strips
void main() {
    LensGraded f;
    f.uh = vec2(cos(p.x), sin(p.x));
    f.vh = vec2(-f.uh.y, f.uh.x);
    f.a = abs(f.uh.x);
    f.b = abs(f.uh.y);
    f.half_u = 0.5 * (f.a + f.b);
    f.uc = p.y * f.half_u;
    int n = int(p.z);
    float total = 0.0;
    float worst = 0.0;
    float hi = max(f.a, f.b);
    float lo = min(f.a, f.b);
    for (int i = 0; i < n; ++i) {
        vec2 cell = lens_graded_cell(-f.half_u, f.half_u, f.uc, i, n, lens_graded_dmin);
        total += lens_disk_trapezoid_cdf(cell.y, f.a, f.b) - lens_disk_trapezoid_cdf(cell.x, f.a, f.b);
        float u = 0.5 * (cell.x + cell.y);
        vec2 chord = lens_graded_chord(f, u);
        float density = lo < 1e-6 * hi ? (abs(u) <= 0.5 * hi ? 1.0 / hi : 0.0)
            : (abs(u) <= 0.5 * (hi - lo) ? 1.0 / hi : max(0.0, (0.5 * (hi + lo) - abs(u)) / (hi * lo)));
        worst = max(worst, abs((chord.y - chord.x) - density) / max(density, 1.0));
    }
    result = vec2(total, worst);
}
"""
        ctx = moderngl.create_standalone_context()
        try:
            prog = ctx.program(vertex_shader="#version 330\n#define LENS_DISK_GRADED\n" + cdf + graded + body,
                               varyings=["result"])
            rng = np.random.default_rng(3)
            rows = [(th, uc, n) for th in np.concatenate([[0.0, np.pi / 4, np.pi / 2, 1e-4], rng.uniform(0, 2 * np.pi, 12)])
                    for uc in (-40.0, -3.0, -1.0, -0.4, 0.0, 1e-5, 0.3, 0.999, 1.0, 2.0, 25.0) for n in (32, 64, 128)]
            data = np.array(rows, np.float32)
            vbo = ctx.buffer(data.tobytes())
            out = ctx.buffer(reserve=len(rows) * 8)
            ctx.vertex_array(prog, [(vbo, "3f", "p")]).transform(out, moderngl.POINTS, len(rows))
            got = np.frombuffer(out.read(), np.float32).reshape(-1, 2)
        finally:
            ctx.release()
        self.assertTrue(np.isfinite(got).all())
        self.assertLess(float(np.abs(got[:, 0] - 1.0).max()), 2e-5)
        self.assertLess(float(got[:, 1].max()), 5e-3)   # float32 chord arithmetic


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class GradedModeGL(unittest.TestCase):
    def test_graded_mode_renders_finite_and_changes_only_near_the_curve(self):
        """line-emission-xg-exact compiles, renders finite scene-linear frames, and differs from
        line-emission-x-exact only within a few pixels of the critical curve (the graded samples)."""
        from dataclasses import replace
        sys.path.insert(0, str(ROOT))
        from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
        from lens02_frames import states
        t = states()["photon-sphere"]
        shot = Shot("ps", t - 1.0, t + 1.0, 0.0, 0.0)
        out = {}
        for disk in ("line-emission-x-exact", "line-emission-xg-exact"):
            cfg = replace(PRESETS["D09-S1-R3"], width=512, height=256, shutter_degrees=0.0, lens_footprint="point-strip",
                          lens_disk=disk)
            r = OfflineRenderer(cfg, "RTX 3050")
            try:
                r.render(t, shot)
                out[disk] = r.scene_linear(t, shot)
                radius = r.state(t)["observer_radius"]
            finally:
                r.close()
            self.assertTrue(np.isfinite(out[disk]).all())
        diff = np.abs(out["line-emission-xg-exact"] - out["line-emission-x-exact"]).max(-1)
        # Distance of each pixel centre from the critical curve, in pixels (equirectangular, yaw 0).
        lon = ((np.arange(512) + 0.5) / 512 - 0.5) * 2 * np.pi
        lat = (0.5 - (np.arange(256) + 0.5) / 256) * np.pi
        lo, la = np.meshgrid(lon, lat)
        alpha = np.arccos(np.clip(-np.cos(lo) * np.cos(la), -1, 1))
        ac = orb.critical_alpha(radius)
        far = np.abs(alpha - ac) / (np.pi / 256) > 6
        self.assertTrue((diff[~far] > 0).any())
        # Away from the curve the same samples take the same path; allow compiler-level rounding only.
        self.assertLess(float(diff[far].max()), 1e-4 * float(out["line-emission-x-exact"].max()))
