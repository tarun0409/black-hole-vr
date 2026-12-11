"""LIGHT-01/02 sections 14-15, 11: the built coefficient maps against direct integration.

  mean      per sky patch (equal-area cells of about 15, 4 and 1 degrees), the map's integrated observed XYZ against the sum over
            the patch's own catalogue stars (each through the float64-validated source table);
  diffuse   the cube at random directions against the direct mixture times the generator's faint map plus the
            candidates of the same pixel neighbourhood (a 5 x 5 pixel mean);
  rest      luminance at g = 1 against the frozen RGB maps (accounting: no light gained or lost);
  f16       half-float quantisation of the cubes (as uploaded).
Run from the project venv: python tools/light02_maps.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import atmospheres as AT, sky_catalogue as SC, sky_model as SM, spectral as S, spectral_sky as Q  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/maps"
G = (0.4, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.2)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    a = SC.build(SC.preset("sky02ga"))
    q = a.spectral
    st = a.settings
    res = {}
    om = SC.cube_texel_solid_angle(Q.FACE)
    m = SC.model_catalogue(st)
    frame = SC.galactic_frame(st.centre_angle_deg)
    lum = (m["rgb"] @ SC.LUMA) * a.scale
    keep = ~SC._bright_set(lum, st.bright_n)
    d = (m["direction"][keep] @ frame.T)
    lum, cls, t, av = lum[keep], AT.TYPE_CLASS[m["kind"][keep]], m["teff"][keep], m["av"][keep]
    f, sc, tc, ma = SC.cube_face_coords(d)
    i = np.clip(((sc / ma) * 0.5 + 0.5) * Q.FACE, 0, Q.FACE - 1).astype(int)
    j = np.clip(((tc / ma) * 0.5 + 0.5) * Q.FACE, 0, Q.FACE - 1).astype(int)
    uc, ut, ua = Q.unpack(Q.pack(cls, t, av))
    x = {g: np.concatenate([Q.lookup(uc[s:s + 100000], ut[s:s + 100000], ua[s:s + 100000], g, q["source"]) for s in range(0, len(lum), 100000)]) * lum[:, None] for g in G}
    half = {n: (q[n] / (np.abs(q[n]).reshape(-1, Q.K).max(0) / 1024)).astype("f2").astype(np.float32) * (np.abs(q[n]).reshape(-1, Q.K).max(0) / 1024) for n in ("mean", "diffuse")}
    for block in (128, 32, 8):
        n = Q.FACE // block
        cell = f * n * n + (j // block) * n + i // block
        count = np.bincount(cell, minlength=6 * n * n)
        row = {}
        for g in G:
            b = Q.at_g(q["basis_mean"], g)
            true = np.stack([np.bincount(cell, x[g][:, k], 6 * n * n) for k in range(3)], -1)
            r = {}
            for lab, arr in (("f32", q["mean"]), ("f16", half["mean"])):
                got = np.einsum("fjixyk,kc->fjic", (arr * om[None, :, :, None]).reshape(6, n, block, n, block, Q.K).transpose(0, 1, 3, 2, 4, 5), b).reshape(-1, 3)
                ok = count > 5
                e = np.abs(got[ok, 1] / true[ok, 1] - 1)
                r[lab] = dict(total=float(got[:, 1].sum() / true[:, 1].sum() - 1), p50=float(np.median(e)), p95=float(np.percentile(e, 95)), p99=float(np.percentile(e, 99)),
                              light_weighted=float((np.abs(got[:, 1] - true[:, 1])).sum() / true[:, 1].sum()), duv_p95=float(np.percentile(S.delta_uv(got[ok], true[ok]), 95)))
            row[str(g)] = r
        res[f"mean, {90 / n:.1f} deg cells ({np.median(count):.0f} stars)"] = row
        print(f"mean {90 / n:.1f} deg", {g: (f"tot {r['f16']['total']:+.4f}", f"p95 {r['f16']['p95']:.3f}", f"lw {r['f16']['light_weighted']:.4f}", f"duv {r['f16']['duv_p95']:.4f}") for g, r in row.items()}, flush=True)
    rest = np.einsum("...k,kc->...c", q["mean"], Q.at_g(q["basis_mean"], 1.0))[..., 1]
    res["mean rest total / RGB map"] = float((rest * om).sum() / ((a.mean @ SC.LUMA) * om).sum())
    rd = np.einsum("...k,kc->...c", q["diffuse"], Q.at_g(q["basis_diffuse"], 1.0))[..., 1]
    old = (a.diffuse @ SC.LUMA).reshape(6, 512, 2, 512, 2).mean((2, 4))
    res["diffuse rest total / RGB map"] = float((rd * om).sum() / (old * om).sum())
    e = np.abs(rd / old - 1)
    res["diffuse rest per texel"] = dict(p50=float(np.median(e)), p99=float(np.percentile(e, 99)), max=float(e.max()))
    # diffuse: light integrated over 5.6-degree galactic cells, the cube against the direct mixture of every pixel (its
    # faint-map luminance) plus every candidate of the cell.
    c = np.load(SC.CACHE / f"candidates-{st.key()}.npz")
    h, w = c["faint"].shape[:2]
    P = 16
    b0, l0 = (0.5 - (np.arange(h) + 0.5) / h) * np.pi, (np.arange(w) + 0.5) / w * 2 * np.pi
    l0, b0 = np.meshgrid(l0, b0)
    dg = np.stack([np.cos(b0) * np.cos(l0), np.cos(b0) * np.sin(l0), np.sin(b0)], -1).reshape(-1, 3)
    cell = ((np.arange(h)[:, None] // P) * (w // P) + np.arange(w)[None] // P).reshape(-1)
    nc = (h // P) * (w // P)
    basis = Q.type_basis()
    y1 = Q.at_g(basis, 1.0).reshape(-1, 3)[:, 1].astype(np.float32)
    bg = {g: Q.at_g(basis, g).reshape(-1, 3).astype(np.float32) for g in G}
    fy = (c["faint"] @ SC.LUMA).reshape(-1) * np.repeat(c["omega"], w)
    model = SM.SkyModel(st.galaxy, seed=st.seed)
    true = {g: np.zeros((nc, 3)) for g in G}
    for s in range(0, len(dg), 16384):
        mw = Q.mixture_weights(model, dg[s:s + 16384], st.v_cand)
        k = (fy[s:s + 16384] / np.maximum(mw @ y1, 1e-300))[:, None]
        for g in G:
            v = (mw @ bg[g]) * k
            for z in range(3):
                true[g][:, z] += np.bincount(cell[s:s + 16384], v[:, z], nc)
    mv = c["v"] > st.v_lim
    cc, cl = AT.TYPE_CLASS[c["kind"][mv]], c["rgb"][mv] @ SC.LUMA
    uc, ut, ua = Q.unpack(Q.pack(cc, c["teff"][mv], c["av"][mv]))
    ce = cell[c["pixel"][mv, 0] * w + c["pixel"][mv, 1]]
    for g in G:
        for s in range(0, len(cl), 200000):
            e2 = slice(s, s + 200000)
            o = Q.lookup(uc[e2], ut[e2], ua[e2], g, q["source"]) * cl[e2, None]
            for z in range(3):
                true[g][:, z] += np.bincount(ce[e2], o[:, z], nc)
    dt = SC.cube_directions(Q.FACE).reshape(-1, 3) @ frame
    ct = np.clip(((0.5 - np.arcsin(np.clip(dt[:, 2], -1, 1)) / np.pi) * h).astype(int), 0, h - 1) // P * (w // P) + ((np.arctan2(dt[:, 1], dt[:, 0]) % (2 * np.pi)) / (2 * np.pi) * w).astype(int) % w // P
    flux = (half["diffuse"] * om[None, :, :, None]).reshape(-1, Q.K)
    sums = np.stack([np.bincount(ct, flux[:, k], nc) for k in range(Q.K)], -1)
    area, ra = np.bincount(ct, np.tile(om.reshape(-1), 6), nc), np.bincount(cell, np.repeat(c["omega"], w), nc)
    ok = np.abs(dg.reshape(h, w, 3)[P // 2::P, P // 2::P, 2].reshape(-1)) < 0.97          # cells with enough cube texels
    rows = {}
    for g in G:
        x2 = (sums / area[:, None] * ra[:, None]) @ Q.at_g(q["basis_diffuse"], g)
        t2 = true[g] * a.scale
        ee = np.abs(x2[ok, 1] / t2[ok, 1] - 1)
        rows[str(g)] = dict(total=float(x2[:, 1].sum() / t2[:, 1].sum() - 1), p50=float(np.median(ee)), p95=float(np.percentile(ee, 95)), p99=float(np.percentile(ee, 99)), max=float(ee.max()),
                            duv_p95=float(np.percentile(S.delta_uv(x2[ok], t2[ok]), 95)), duv_max=float(S.delta_uv(x2[ok], t2[ok]).max()))
    res["diffuse, 5.6 deg cells"] = rows
    print("diffuse 5.6 deg", {g: f"tot {r['total']:+.4f} p95 {r['p95']:.3f} max {r['max']:.3f} duv {r['duv_p95']:.4f}" for g, r in rows.items()})
    print({k: v for k, v in res.items() if "rest" in k and "factor" not in k})
    (OUT / "maps.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
