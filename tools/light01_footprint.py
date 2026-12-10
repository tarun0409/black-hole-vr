"""LIGHT-01/01 section 18: frequency across a pixel's footprint.

The renderer shifts each disk crossing's emission with the centre ray's g. The lens-aware integration (line-emission)
evaluates the emission at parts of the footprint but still with the centre g. The spectrum is nonlinear in g T, so this
can bias pixels whose footprint spans a range of g (higher-order images near the critical curve, the inner edge).
Here 8K pixels (2 pi / 7680 rad) of the direct and higher-order images are supersampled (12 x 12 sub-rays, traced with the
independent float64 tracer) and the reference (mean over sub-rays of B(g T(r)) for the first annulus crossing, zero
elsewhere) is compared with:
  centre     B(g_c T(r_c)) times the covered fraction (one ray's spectrum for the whole pixel);
  parts      mean over sub-rays of B(g_c T(r_k)) (per-part emission, centre g: what line-emission does);
  mean-T     B(g_c <T>) times the covered fraction (temperature averaged before the nonlinear transform).
Thermal disk D2 with the Page-Thorne profile at T_max 29,000 K (the recommended scenario) and 10,000 K (a cooler stress
case); the D09 field is omitted (a separate nonlinearity, already per part). States: photon sphere and film end.
Output: renders/refinements/LIGHT-01/01/footprint/footprint.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light01_geodesic as G  # noqa: E402
import light01_frequency as F  # noqa: E402
from cosmic_engine import spectral as S  # noqa: E402
from cosmic_engine import spectral_gpu as SG  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/01/footprint"
PIX = 2 * np.pi / 7680
SUB = 12


def pick_pixels(state, n_per_order=60, seed=4):
    z = np.load(F.OUT / "distribution" / f"{state}.npz")
    w, h = 480, 240
    d, omega, lon, lat = F.equirect(w, h)
    cr = z["cross_r"]
    ann = np.isfinite(cr) & (cr >= 6) & (cr <= 18)
    first = np.where(ann.any(1), ann.argmax(1), 99)
    rng = np.random.default_rng(seed)
    picks = []
    for order in (0, 1, 2):
        idx = np.nonzero(first == order)[0]
        if idx.size:
            for i in rng.choice(idx, min(n_per_order, idx.size), replace=False):
                picks.append((order + 1, float(lon.reshape(-1)[i]), float(lat.reshape(-1)[i])))
    return picks


def sub_rays(lon, lat):
    k = (np.arange(SUB) + 0.5) / SUB - 0.5
    du, dv = np.meshgrid(k * PIX, k * PIX)
    lo, la = lon + du.reshape(-1), lat + dv.reshape(-1)
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)


def main():
    prof, rr = SG.temperature_profile()
    lam = S.grid(2.0)
    res = {}
    for state in ("photon-sphere", "end"):
        t, r_o = F.film_states()[state]
        picks = pick_pixels(state)
        rays = np.concatenate([sub_rays(lo, la) for _, lo, la in picks])
        centres = np.array([[np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)] for _, lo, la in picks])
        tr = G.trace(r_o, rays, F.N_D, "raindrop", max_crossings=6)
        tc = G.trace(r_o, centres, F.N_D, "raindrop", max_crossings=6)

        def first_hit(cr, cg):
            ann = np.isfinite(cr) & (cr >= 6) & (cr <= 18)
            k = np.where(ann.any(1), ann.argmax(1), -1)
            rows = np.arange(cr.shape[0])
            return np.where(k >= 0, cr[rows, np.maximum(k, 0)], np.nan), np.where(k >= 0, cg[rows, np.maximum(k, 0)], np.nan)
        r_s, g_s = first_hit(tr["cross_r"], tr["cross_g"])
        r_c, g_c = first_hit(tc["cross_r"], tc["cross_g"])
        for t_max in (2.9e4, 1.0e4):
            temp = lambda r: t_max * np.interp(r, rr, prof, left=0.0, right=0.0)
            rows = []
            for p, (order, lo, la) in enumerate(picks):
                sl = slice(p * SUB * SUB, (p + 1) * SUB * SUB)
                hit = np.isfinite(r_s[sl])
                if not hit.any() or not np.isfinite(r_c[p]):
                    continue
                cov = hit.mean()
                ts = temp(r_s[sl][hit])
                gs = g_s[sl][hit]
                ref = S.xyz(lam, S.planck_lam(lam, np.maximum(gs * ts, 1.0)[:, None])).sum(0) / (SUB * SUB)
                centre = S.xyz(lam, S.planck_lam(lam, max(g_c[p] * temp(r_c[p]), 1.0))) * cov
                parts = S.xyz(lam, S.planck_lam(lam, np.maximum(g_c[p] * ts, 1.0)[:, None])).sum(0) / (SUB * SUB)
                mean_t = S.xyz(lam, S.planck_lam(lam, max(g_c[p] * ts.mean(), 1.0))) * cov
                rows.append(dict(order=order, g_spread=float(gs.max() / gs.min()), g_centre=float(g_c[p]), coverage=float(cov),
                                 centre=(float(centre[1] / ref[1] - 1), float(S.delta_uv(centre, ref))),
                                 parts=(float(parts[1] / ref[1] - 1), float(S.delta_uv(parts, ref))),
                                 mean_t=(float(mean_t[1] / ref[1] - 1), float(S.delta_uv(mean_t, ref)))))
            summary = {}
            for order in (1, 2, 3):
                sel = [r for r in rows if r["order"] == order]
                if not sel:
                    continue
                full = [r for r in sel if r["coverage"] >= 0.999]
                summary[f"order{order}"] = dict(
                    pixels=len(sel), fully_covered=len(full),
                    g_spread_max=max(r["g_spread"] for r in sel), g_spread_median=float(np.median([r["g_spread"] for r in sel])),
                    **{f"{m}_abs_dY_max": max(abs(r[m][0]) for r in full) if full else None for m in ("centre", "parts", "mean_t")},
                    **{f"{m}_abs_dY_p90": float(np.percentile([abs(r[m][0]) for r in full], 90)) if full else None for m in ("centre", "parts", "mean_t")},
                    **{f"{m}_duv_max": max(r[m][1] for r in full) if full else None for m in ("centre", "parts", "mean_t")})
            res[f"{state} T{t_max:.0f}"] = dict(observer_radius=r_o, summary=summary, rows=rows)
            print(state, t_max, json.dumps(summary, indent=None)[:1500], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "footprint.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
