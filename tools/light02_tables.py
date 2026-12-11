"""LIGHT-01/02 section 16: the atmosphere source table against the float64 reference over the whole supported domain.

Random points over (class, T, A_V 0-8, g) plus the cell mid-points (worst case of linear interpolation) and the
catalogue's own stars (their packed parameters, weighted by light). The film domain is g 0.36-8.7; the table's is
0.25-12. Reports relative and absolute errors (absolute: per unit rest luminance).
Run from the project venv: python tools/light02_tables.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import atmospheres as AT, sky_catalogue as SC, spectral as S, spectral_sky as Q  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/tables"


def errors(c, t, a, g, rest=None):
    y1 = AT.source_xyz(c, t, a, 1.0, Q.LAW)[:, 1:2]
    ref = AT.source_xyz(c, t, a, g, Q.LAW) / y1
    x = Q.lookup(c, t, a, g)
    return np.abs(x[:, 1] / ref[:, 1] - 1), S.delta_uv(x, ref), np.abs(x[:, 1] - ref[:, 1]), ref[:, 1]


def stat(e, du, ab, y, m, weight=None):
    r = dict(n=int(m.sum()), p50=float(np.median(e[m])), p95=float(np.percentile(e[m], 95)), p99=float(np.percentile(e[m], 99)), max=float(e[m].max()),
             duv_p99=float(np.percentile(du[m], 99)), duv_max=float(du[m].max()), abs_max_where_faint=float(ab[m & (y < 1e-2)].max()) if (m & (y < 1e-2)).any() else None)
    if weight is not None:
        r["light_weighted_mean"] = float((e * y * weight)[m].sum() / (y * weight)[m].sum())
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(5)
    res = {}
    n = 16000
    c = rng.integers(0, 3, n)
    t = AT.spectral_teff(c, np.exp(rng.uniform(np.log(2000), np.log(60000), n)))
    a, g = rng.uniform(0, 8, n), np.exp(rng.uniform(np.log(0.36), np.log(8.7), n))
    q = errors(c, t, a, g)
    for k, m in dict(all=t > 0, cool=t < 4500, hot=t >= 4500, A_6_to_8=a > 6, redshifted=g < 0.6, blueshifted=g > 4).items():
        res["random " + k] = stat(*q, m)
    tn, an, gn = Q.source_nodes()
    i, j, k = rng.integers(0, Q.N_T - 1, n), rng.integers(0, Q.N_A - 1, n), rng.integers(24, 230, n)
    tm = np.sqrt(tn[i] * tn[i + 1])
    ok = tm >= AT.T_FLOOR[c]
    q = errors(c, np.maximum(tm, AT.T_FLOOR[c]), 0.5 * (an[j] + an[j + 1]), np.sqrt(gn[k] * gn[k + 1]))
    res["cell mid-points"] = stat(*q, ok)
    g = np.exp(rng.uniform(np.log(0.25), np.log(12), n))
    res["full table domain"] = stat(*errors(c, t, a, g), t > 0)
    m = SC.model_catalogue(SC.preset("sky02gs"))
    lum = m["rgb"] @ SC.LUMA
    s = rng.choice(len(lum), n, replace=False)
    cls = AT.TYPE_CLASS[m["kind"][s]]
    code = Q.pack(cls, m["teff"][s], m["av"][s])
    uc, ut, ua = Q.unpack(code)
    res["packing"] = dict(class_exact=bool((uc == cls).all()), T_rel_max=float(np.abs(ut / AT.spectral_teff(cls, m["teff"][s]) - 1).max()), A_abs_max=float(np.abs(ua - m["av"][s]).max()))
    g = np.exp(rng.uniform(np.log(0.36), np.log(8.7), n))
    y1 = AT.source_xyz(cls, AT.spectral_teff(cls, m["teff"][s]), m["av"][s], 1.0, Q.LAW)[:, 1:2]
    ref = AT.source_xyz(cls, AT.spectral_teff(cls, m["teff"][s]), m["av"][s], g, Q.LAW) / y1
    x = Q.lookup(uc, ut, ua, g)                                       # packed parameters, as the GPU
    res["catalogue stars, packed"] = stat(np.abs(x[:, 1] / ref[:, 1] - 1), S.delta_uv(x, ref), np.abs(x[:, 1] - ref[:, 1]), ref[:, 1], lum[s] > 0, lum[s])
    allc = AT.TYPE_CLASS[m["kind"]]
    res["catalogue coverage"] = dict(stars=len(lum), floored=int((m["teff"] < AT.T_FLOOR[allc]).sum()), floored_light=float(lum[m["teff"] < AT.T_FLOOR[allc]].sum() / lum.sum()),
                                     below_2000K=int((m["teff"] < 2000).sum()), above_60000K=int((m["teff"] > 60000).sum()), A_above_8=int((m["av"] > 8).sum()), A_max=float(m["av"].max()))
    (OUT / "tables.json").write_text(json.dumps(res, indent=1))
    for k, v in res.items():
        print(k.ljust(24), {a: (f"{b:.2e}" if isinstance(b, float) else b) for a, b in v.items()})


if __name__ == "__main__":
    main()
