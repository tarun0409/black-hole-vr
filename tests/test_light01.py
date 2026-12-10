"""LIGHT-01/01: spectral reference, frequency-shift conventions, compact tables and their GLSL decoding."""
from dataclasses import replace
import hashlib
import os
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from cosmic_engine import spectral as S  # noqa: E402
from cosmic_engine import spectral_gpu as SG  # noqa: E402


def test_cie_table_is_the_official_dataset():
    data = S.CIE_TABLE.read_bytes()
    assert hashlib.md5(data).hexdigest() == "17cca777db64b17170f06f67ce9d3ab7"
    wl, cmf = S.cie1931_table()
    assert wl[0] == 360 and wl[-1] == 830 and wl.size == 471
    # Equal-energy white has x = y = 1/3 (the CMFs have equal integrals by construction).
    assert np.allclose(S.chromaticity(cmf.sum(0)), 1 / 3, atol=2e-4)


def test_shifted_blackbody_is_a_blackbody_at_gT():
    lam = S.grid(1.0)
    for t, g in ((5800.0, 0.38), (5800.0, 8.22), (30000.0, 3.0), (3000.0, 0.5)):
        direct = S.shift_lam(lambda l: S.planck_lam(l, t), g)(lam)
        assert np.allclose(direct, S.planck_lam(lam, g * t), rtol=1e-12)
        nu = np.geomspace(1e13, 1e16, 500)
        assert np.allclose(S.shift_nu(lambda n: S.planck_nu(n, t), g)(nu), S.planck_nu(nu, g * t), rtol=1e-12)


def test_bolometric_radiance_scales_as_g4_and_band_radiance_does_not():
    nu = np.geomspace(1e10, 1e18, 100001)
    em = lambda n: S.planck_nu(n, 6000.0)
    base = np.trapezoid(em(nu), nu)
    for g in (0.38, 2.0, 8.22):
        assert abs(np.trapezoid(S.shift_nu(em, g)(nu), nu) / base / g ** 4 - 1) < 1e-6
    y1 = S.source_xyz(6000.0, 0.0, 1.0)[1]
    assert abs(S.source_xyz(6000.0, 0.0, 2.0)[1] / y1 - 16) > 5       # visible band: not g^4


def test_frequency_and_wavelength_densities_agree():
    lam = S.grid(1.0)
    nu = S.C / (lam * 1e-9)
    t, g = 7000.0, 2.5
    i_nu = S.shift_nu(lambda n: S.planck_nu(n, t), g)(nu)
    i_lam = S.shift_lam(lambda l: S.planck_lam(l, t), g)(lam)
    assert np.allclose(i_lam, i_nu * S.C / (lam * 1e-9) ** 2 * 1e-9, rtol=1e-10)    # I_lam = I_nu c / lam^2 (per nm)


def test_extinction_law_values():
    a = S.extinction_ccm(np.array([440.0, 551.0, 2200.0]))
    assert abs(a[0] - 1.32) < 0.01 and abs(a[1] - 1.0) < 0.01 and abs(a[2] - 0.114) < 0.003


def test_pack_unpack_round_trip():
    rng = np.random.default_rng(2)
    t = np.exp(rng.uniform(np.log(2000), np.log(60000), 1000))
    a = rng.uniform(0, 8, 1000)
    p = SG.pack_t_a(t, a)
    assert p.dtype == np.float32 and (p.astype(np.int64) == p).all() and p.max() < 2 ** 24
    tt, aa = SG.unpack_t_a(p)
    assert np.abs(tt / t - 1).max() < 5e-4 and np.abs(aa - a).max() < 1.1e-3


def test_source_table_is_deterministic_and_accurate():
    small = (16, 9, 32)
    a, axes = SG.source_table(small)
    b, _ = SG.source_table(small)
    assert np.array_equal(a, b)
    # Node values decode to the reference exactly (to float32).
    t, av, g = axes[0][5], axes[1][3], axes[2][20]
    ref = S.source_xyz(t, av, g) / S.source_xyz(t, av, 1.0)[1]
    got = SG.decode(a[5, 3, 20].astype(np.float64))
    assert np.allclose(got, ref, rtol=2e-6)


def test_renderer_disk_formula_matches_the_covariant_g():
    import light01_geodesic as G
    import light01_frequency as F
    d = F.sphere(300)
    for r_o in (14.0, 3.03, 0.75):
        tr = G.trace(r_o, d, F.N_D, "raindrop", max_crossings=3)
        assert np.allclose(tr["sky_g"][tr["escaped"]], G.shader_sky_g(r_o, d[tr["escaped"]]), rtol=1e-10)
        for k in range(3):
            rc = tr["cross_r"][:, k]
            sel = np.isfinite(rc) & (rc >= 6) & (rc <= 18)
            if sel.any():
                gs = G.shader_disk_g(r_o, d[sel], tr["cross_pos"][sel, k], tr["cross_dir"][sel, k], F.N_D)
                assert np.allclose(gs, tr["cross_g"][sel, k], rtol=1e-8)


def test_legacy_digests_and_presets_are_unchanged():
    from cosmic_engine.offline import D09, PRESETS
    from cosmic_engine import sky_catalogue as SC
    assert PRESETS["D09-S1-R3"].digest() == replace(PRESETS["D09-S1-R3"]).digest()
    assert replace(D09, scene_f32=False, legacy_g_cap=4.0).digest() == D09.digest()
    assert replace(D09, scene_f32=True).digest() != D09.digest()
    assert SC.preset("sky02s").key() == SC.preset("sky02").key()          # the same catalogue
    assert replace(SC.preset("sky02gs"), spectral=False) == SC.preset("sky02g")


def test_page_thorne_profile_peaks_near_9_5_rg():
    prof, r = SG.temperature_profile(256)
    assert 9.2 < r[np.argmax(prof)] < 9.8 and prof[0] == 0.0


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class SpectralGlslDecode(unittest.TestCase):
    def test_glsl_matches_the_reference(self):
        import moderngl
        ctx = moderngl.create_standalone_context(require=330)
        try:
            source = SG.cached_source()
            bb = SG.cached("blackbody-v1", lambda: SG.blackbody_table()[0])
            tex = SG.SpectralTextures(ctx, source, blackbody=bb)
            glsl = (ROOT / "cosmic_engine/shaders/light_spectral.glsl").read_text(encoding="utf-8")
            prog = ctx.program(vertex_shader="#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); "
                                             "gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }",
                               fragment_shader="#version 330\n" + glsl + """
uniform sampler2D params;   // per pixel: packed T/A code, g, blackbody T
out vec4 colour;
void main() {
    vec4 p = texelFetch(params, ivec2(gl_FragCoord.xy), 0);
    vec2 ta = spec_unpack(p.x);
    colour = gl_FragCoord.y < 1.0 ? vec4(spec_source(ta.x, ta.y, p.y), 1.0) : vec4(spec_blackbody(p.z), 1.0);
}""")
            tex.bind(prog)
            rng = np.random.default_rng(9)
            n = 256
            t = np.exp(rng.uniform(np.log(2500), np.log(50000), n))
            a = rng.uniform(0, 6, n)
            g = np.exp(rng.uniform(np.log(0.38), np.log(8.22), n))
            tb = np.exp(rng.uniform(np.log(1000), np.log(5e6), n))
            code = SG.pack_t_a(t, a)
            par = np.zeros((2, n, 4), np.float32)
            par[:, :, 0], par[:, :, 1], par[:, :, 2] = code, g, tb
            ptex = ctx.texture((n, 2), 4, par.tobytes(), dtype="f4")
            ptex.use(location=5)
            prog["params"].value = 5
            out = ctx.texture((n, 2), 4, dtype="f4")
            fbo = ctx.framebuffer(color_attachments=[out])
            fbo.use()
            ctx.vertex_array(prog, []).render(mode=moderngl.TRIANGLES, vertices=3)
            res = np.frombuffer(out.read(), np.float32).reshape(2, n, 4)[..., :3]
            tt, aa = SG.unpack_t_a(code)
            ref = S.to_srgb(S.source_xyz(tt, aa, g) / S.source_xyz(tt, aa, 1.0)[..., 1:2])
            y = res[0] @ S.SRGB_TO_XYZ[1]
            yr = ref @ S.SRGB_TO_XYZ[1]
            assert np.abs(y / yr - 1).max() < 0.02, np.abs(y / yr - 1).max()
            assert np.percentile(np.abs(y / yr - 1), 99) < 0.006
            assert S.delta_uv(res[0] @ S.SRGB_TO_XYZ.T, ref @ S.SRGB_TO_XYZ.T).max() < 0.004
            lam = S.grid(1.0)
            refb = S.to_srgb(S.xyz(lam, S.planck_lam(lam, tb[:, None])) * S.KM)
            yb = res[1] @ S.SRGB_TO_XYZ[1]
            assert np.abs(yb / (refb @ S.SRGB_TO_XYZ[1]) - 1).max() < 0.01
        finally:
            ctx.release()
