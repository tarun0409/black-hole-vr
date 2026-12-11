"""LIGHT-01/03 section 10 (CPU): targeted checks of the spectral tables and maps. Run: python tools/light03_spectral.py"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import atmospheres as AT, sky_catalogue as SC, spectral as S, spectral_sky as Q  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/03"


def main():
    res = {}
    rng = np.random.default_rng(0)
    table = Q.source_table()
    wl, teff, _ = AT.library()
    st = SC.preset("sky02ga")
    m = np.load(SC.CACHE / f"model-{st.key()}.npz")
    cls, y = AT.TYPE_CLASS[m["kind"]], m["rgb"] @ SC.LUMA
    t = AT.spectral_teff(cls, m["teff"])
    # 1. hot stars in extreme redshift: the emitted band is g x 360-830 nm
    n = 1500
    c, T, av, g = rng.integers(0, 3, n), np.exp(rng.uniform(np.log(2e4), np.log(5e4), n)), rng.uniform(0, 6, n), np.exp(rng.uniform(np.log(0.25), np.log(0.5), n))
    ref = np.concatenate([AT.source_xyz(c[i:i + 100], T[i:i + 100], av[i:i + 100], g[i:i + 100], Q.LAW, S.grid(1.0)) for i in range(0, n, 100)])
    rest = np.concatenate([AT.source_xyz(c[i:i + 100], T[i:i + 100], av[i:i + 100], 1.0, Q.LAW, S.grid(1.0)) for i in range(0, n, 100)])[:, 1]
    ref = ref / rest[:, None]                            # the table is per unit reddened rest luminance
    got = Q.lookup(c, T, av, g, table)
    e = np.abs(got[:, 1] / ref[:, 1] - 1)
    res["hot stars, g 0.25-0.5"] = dict(p50=float(np.median(e)), p95=float(np.percentile(e, 95)), max=float(e.max()), duv_p95=float(np.percentile(S.delta_uv(got, ref), 95)),
                                        shortest_emitted_nm=float(0.25 * 360), library_from_nm=float(wl[0]), film_lowest_g=0.36, shortest_in_film_nm=0.36 * 360)
    # 2. library temperature limits
    res["library"] = dict(T=[float(teff[0]), float(teff[-1])], table_T=list(Q.T_RANGE), stars_above=int((t > teff[-1]).sum()), light_above=float(y[t > teff[-1]].sum() / y.sum()), hottest=float(t.max()),
                          stars_below=int((t < teff[0]).sum()), coolest=float(t.min()), coolest_raw=float(m["teff"].min()), A_V_max=float(m["av"].max()))
    # 3. packing, every star
    uc, ut, ua = Q.unpack(Q.pack(cls, m["teff"], m["av"]))
    ok = m["av"] <= Q.A_MAX
    res["packing (all stars)"] = dict(class_errors=int((uc != cls).sum()), T_rel_max=float(np.abs(ut / t - 1).max()), A_V_max_error=float(np.abs(ua - m["av"])[ok].max()), A_V_clipped=int((~ok).sum()))
    # 4. normalisation: every column is 1 at g = 1, A_V = 0
    cc, tt = np.meshgrid(np.arange(3), Q.T_NODES, indexing="ij")
    rest = Q.lookup(cc.ravel(), tt.ravel(), 0.0, 1.0, table)[:, 1]
    comp = Q.lookup(np.array([3, 4, 5]), 5000.0, 0.0, 1.0, table)[:, 1]
    res["normalisation"] = dict(max_error=float(np.abs(rest - 1).max()), composites=float(np.abs(comp - 1).max()))
    # 5. positivity of the reconstructed maps, and 6. explicit stars through the mean map's basis
    a = SC.build(st)
    q = a.spectral
    for name in ("mean", "diffuse"):
        co = q[name].reshape(-1, Q.K)
        pick = rng.choice(len(co), 200000, replace=False)
        row = {}
        for gg in (0.36, 0.5, 0.7, 1.0, 1.5, 2.0, 4.0, 8.2):
            x = co[pick] @ Q.at_g(q["basis_" + name], gg)
            rgb = S.to_srgb(x)
            lit = np.abs(co[pick]).max(1) > 0
            row[str(gg)] = dict(negative_Y=float((x[lit, 1] < 0).mean()), negative_light=float(-x[x[:, 1] < 0, 1].sum() / x[:, 1].sum()), negative_X_or_Z=float(((x[lit, 0] < 0) | (x[lit, 2] < 0)).mean()),
                                out_of_gamut=float((rgb[lit].min(1) < 0).mean()))
        res[f"positivity, {name} map"] = row
    lum = y * a.scale
    b = SC._bright_set(lum, st.bright_n)
    bm = q["basis_mean"]
    P = np.linalg.pinv(bm.reshape(Q.K, -1).T / (w := np.exp(np.log(np.maximum((lum[b] @ Q.star_spectra(cls[b], t[b], m["av"][b]).reshape(b.sum(), -1)).reshape(-1, 3)[:, 1], 1e-30))).repeat(3))[:, None])
    row = {}
    sp = Q.star_spectra(cls[b], t[b], m["av"][b])
    co = (sp.reshape(b.sum(), -1) / w) @ P.T
    for gg in (0.4, 0.5, 1.0, 2.0, 4.0, 8.2):
        x = co @ Q.at_g(bm, gg)
        r = Q.lookup(cls[b], t[b], m["av"][b], gg, table)
        row[str(gg)] = dict(total=float((lum[b] @ x[:, 1]) / (lum[b] @ r[:, 1]) - 1), per_star_light_weighted=float((lum[b] * np.abs(x[:, 1] - r[:, 1])).sum() / (lum[b] @ r[:, 1])))
    res["explicit stars represented by the mean-map basis"] = row
    (OUT / "spectral.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k, json.dumps(v))


if __name__ == "__main__":
    main()
