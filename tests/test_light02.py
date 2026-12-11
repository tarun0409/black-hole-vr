"""LIGHT-01/02: atmosphere source model, linear population maps, thermal material options and their GLSL evaluation."""
from dataclasses import replace
import json
import os
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from cosmic_engine import atmospheres as AT, sky_catalogue as SC, spectral as S, spectral_gpu as SG, spectral_sky as Q  # noqa: E402


def test_frozen_record_matches_the_configurations():
    import light02_control as C
    rec = json.loads(C.REC.read_text())
    assert set(rec["configs"]) == set(C.CONFIGS)
    assert all(C.config(n).digest() == rec["configs"][n]["digest"] for n in C.CONFIGS)        # new fields leave digests alone


def test_library_energy_and_classes():
    wl, teff, lr = AT.library()
    assert lr.shape == (3, teff.size, wl.size) and wl[0] < 137 and wl[-1] > 6820
    for c in range(3):
        for t in (4000.0, 5750.0, 12000.0):
            lam = np.geomspace(91, 10000, 6000)
            f = np.pi * S.planck_lam(lam, t) * np.exp(AT.ln_ratio(c, t, lam))
            assert abs(np.trapezoid(f, lam) / (S.SIGMA_SB * t ** 4) - 1) < 0.03            # the flux of its effective temperature
    assert (AT.TYPE_CLASS == np.array([0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 0])).all()


def test_temperature_floors_bound_the_spectrum_only():
    assert AT.spectral_teff(np.array([2, 1, 0]), np.array([1058.0, 3000.0, 2600.0])).tolist() == [3400.0, 3200.0, 2600.0]
    m = SC.SkySettings(source_spectra="atmosphere", spectral=True)
    assert m.key() == SC.SkySettings().key()                                                # the frozen catalogue


def test_shift_identity_holds_for_atmospheres():
    lam = S.grid(2.0)
    em = lambda l: S.planck_lam(l, 5750.0) * np.exp(AT.ln_ratio(0, 5750.0, l))
    for g in (0.4, 2.5, 8.0):
        direct = S.xyz(lam, S.shift_lam(em, g)(lam)) / S.xyz(lam, em(lam))[1]
        assert np.allclose(direct, AT.source_xyz(0, 5750.0, 0.0, g, lam=lam), rtol=1e-12)


def test_infrared_extinction_laws_agree_where_they_join():
    lam = np.array([2164.0])
    a = [S.extinction(lam, k)[0] for k in ("ccm", "g21", "i05")]
    assert max(a) / min(a) < 1.02
    far = S.extinction(np.array([6000.0]), "i05")[0], S.extinction(np.array([6000.0]), "g21")[0], S.extinction(np.array([6000.0]), "ccm")[0]
    assert far[0] > far[1] > far[2]


def test_pack_round_trip():
    rng = np.random.default_rng(1)
    c = rng.integers(0, 3, 2000)
    t, a = np.exp(rng.uniform(np.log(2000), np.log(60000), 2000)), rng.uniform(0, 8, 2000)
    p = Q.pack(c, t, a)
    assert (p.astype(np.int64) == p).all() and p.max() < 2 ** 24
    c2, t2, a2 = Q.unpack(p)
    assert (c2 == c).all() and np.abs(t2 / AT.spectral_teff(c, t) - 1).max() < 8e-4 and np.abs(a2 - a).max() < 4e-3


def test_linear_basis_reproduces_mixtures_it_has_not_seen():
    b = Q.type_basis()
    rng = np.random.default_rng(2)
    w = rng.dirichlet(np.full(8, 0.5), 700)
    cols = rng.choice(b.shape[0] * 100, 8, replace=False)
    full = np.zeros((700, b.shape[0] * b.shape[1]))
    full[:, [(c // 100) * b.shape[1] + c % 100 for c in cols]] = w
    basis, p = Q.linear_basis(full[:500], b, 8, iterations=5)
    x = (full[500:] @ p) @ basis.reshape(8, -1)
    y = full[500:] @ b.reshape(full.shape[1], -1)
    assert np.abs(x.reshape(200, -1, 3)[..., 1] / y.reshape(200, -1, 3)[..., 1] - 1).max() < 0.02    # 8 spectra span exactly


def test_colour_correction_is_one_for_cool_disks():
    f = SG.colour_correction(np.array([1.6e4, 2.9e4, 7.0e4, 1e5, 1e7]))
    assert f[0] == f[1] == 1.0 and 1.9 < f[2] < 2.1 and 2.6 < f[3] < 2.8 and 1.5 < f[4] < 1.8


def test_scenario_luminosity_and_annulus_fraction():
    import light02_scenario as L
    r = np.unique(np.concatenate([6 + np.geomspace(1e-6, 12, 2000), np.geomspace(18, 1e7, 4000)]))
    dl = 4 * np.pi * r * L.pt_closed(r) * L.energy(r)
    assert abs(np.trapezoid(dl, r) / (1 - np.sqrt(8 / 9)) - 1) < 1e-4                         # L = eta Mdot c^2
    m = r <= 18
    assert abs(np.trapezoid(dl[m], r[m]) / np.trapezoid(dl, r) - 0.2855) < 1e-3
    assert abs(0.03 * 1e9 * 4 * np.pi * L.G * L.MSUN * L.MP * L.C / L.SIGMA_T / 3.77e38 - 1) < 2e-3


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
class AtmosphereGlsl(unittest.TestCase):
    def test_records_and_populations_match_the_cpu(self):
        import moderngl
        ctx = moderngl.create_standalone_context(require=330)
        try:
            a = SC.build(SC.preset("sky02ga"))
            tex = Q.SkyTextures(ctx, a.spectral)
            glsl = (ROOT / "cosmic_engine/shaders/light_spectral.glsl").read_text(encoding="utf-8")
            prog = ctx.program(vertex_shader="#version 330\nvoid main(){ vec2 p = vec2(gl_VertexID & 1, gl_VertexID >> 1); gl_Position = vec4(4.0 * p - 1.0, 0.0, 1.0); }",
                               fragment_shader="#version 330\n#define SPEC_ATMOSPHERE\n" + glsl + """
uniform sampler2D params;
out vec4 colour;
void main() {
    vec4 p = texelFetch(params, ivec2(gl_FragCoord.xy), 0);
    if (gl_FragCoord.y < 1.0) { colour = vec4(spec_record(p.x, p.y), 1.0); return; }
    sky_spec_g = p.w;
    if (gl_FragCoord.y < 2.0) colour = vec4(sky_population(textureLod(sky_diffuse_k0, p.xyz, 0.0), textureLod(sky_diffuse_k1, p.xyz, 0.0), textureLod(sky_diffuse_k2, p.xyz, 0.0), 0), 1.0);
    else colour = vec4(sky_population(textureLod(sky_mean_k0, p.xyz, 0.0), textureLod(sky_mean_k1, p.xyz, 0.0), textureLod(sky_mean_k2, p.xyz, 0.0), 12), 1.0);
}""")
            tex.bind(prog)
            rng = np.random.default_rng(4)
            n = 512
            c = rng.integers(0, 3, n)
            t, av = np.exp(rng.uniform(np.log(2600), np.log(50000), n)), rng.uniform(0, 7.5, n)
            g = np.exp(rng.uniform(np.log(0.4), np.log(8.2), n))
            d = SC.cube_directions(Q.FACE).reshape(6, Q.FACE, Q.FACE, 3)
            f, j, i = rng.integers(0, 6, n), rng.integers(0, Q.FACE, n), rng.integers(0, Q.FACE, n)
            par = np.zeros((3, n, 4), np.float32)
            code = Q.pack(c, t, av)
            par[0, :, 0], par[0, :, 1] = code, g
            par[1:, :, :3], par[1:, :, 3] = d[f, j, i], g
            pt = ctx.texture((n, 3), 4, par.tobytes(), dtype="f4")
            pt.use(location=5)
            prog["params"].value = 5
            out = ctx.texture((n, 3), 4, dtype="f4")
            ctx.framebuffer(color_attachments=[out]).use()
            ctx.vertex_array(prog, []).render(mode=moderngl.TRIANGLES, vertices=3)
            res = np.frombuffer(out.read(), np.float32).reshape(3, n, 4)[..., :3].astype(float) @ S.SRGB_TO_XYZ.T
            ref = Q.lookup(*Q.unpack(code), g, a.spectral["source"])
            assert np.percentile(np.abs(res[0][:, 1] / ref[:, 1] - 1), 99) < 5e-3 and S.delta_uv(res[0], ref).max() < 2e-3
            for row, name in ((1, "diffuse"), (2, "mean")):
                co = a.spectral[name][f, j, i]
                ref = np.stack([co[q] @ Q.at_g(a.spectral["basis_" + name], g[q]) for q in range(n)])
                ok = ref[:, 1] > np.percentile(ref[:, 1], 20)
                e = np.abs(res[row][ok, 1] / ref[ok, 1] - 1)
                assert np.median(e) < 2e-3 and np.percentile(e, 95) < 0.02, (name, np.median(e), np.percentile(e, 95))
        finally:
            ctx.release()


def test_disk_radiance_responses():
    """Brightness from the four stored responses matches the blackbody, for single texels and for averages."""
    from cosmic_engine import disk_radiance as D
    rng = np.random.default_rng(3)
    x = np.exp(rng.normal(-1.5, 1.2, (300, 16)))
    f = D.responses(x.ravel()).reshape(300, 16, 4)
    for t in (5500.0, 8000.0, 16434.0, 29225.0, 9.0e4, 1.0e6):
        y = D.luminance(t * x ** 0.25) / D.luminance(np.array([t]))
        for got, ref in ((D.interpolate(f[:, 0], t), y[:, 0]), (D.interpolate(f.mean(1), t), y.mean(1))):
            assert np.percentile(np.abs(got / ref - 1), 95) < 0.04, t


@unittest.skipUnless(os.environ.get("COSMIC_TEST_OPENGL") == "1", "requires a desktop OpenGL driver")
def test_disk_radiance_filter_conserves_light():
    """D5's first-order light at the film's end, 8K pitch, one sample against 8 x 8: 0.3% filtered as radiance, 17% as the field."""
    from dataclasses import replace
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    total = []
    for n in (1, 8):
        r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], width=512, height=512, projection="perspective", fov=24.0, spatial_samples=n, shutter_degrees=0.0, field_reuse="exact",
                                    lens_footprint="point-strip", lens_disk="line-emission-exact", ring_view="order-1", disk_spectral="D2", disk_t_peak=16434.0, disk_limb=True,
                                    disk_flux_power=2.0, disk_part_g=True, disk_radiance_filter=True, scene_f32=True))
        shot = Shot("x", 299.0, 301.0, 60.0, 0.0)
        r.render(300.0, shot)
        total.append(float(r.scene_linear(300.0, shot).astype(float).sum()))
        r.close()
    assert total[1] > 0 and abs(total[0] / total[1] - 1) < 0.02, total
