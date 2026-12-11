"""LIGHT-01/02 section 8 (diagnostic only; the accepted 6-18 r_g geometry is unchanged): what the omitted outer disk
would contribute to visible light, for the scenarios A, B, C.

  intrinsic  fractions of the bolometric and visible luminosity inside r_out, and the half-light radii;
  observed   the film observer: LIGHT-01/01's traced plane crossings (tools/light01_frequency.py distribution,
             480 x 240 directions, every crossing radius up to the sixth) re-evaluated with the first opaque crossing in
             [6, r_out]: luminance integrated over the sphere (B(g T(r)), smooth Page-Thorne profile), sky covered,
             split by radius and image order.
The disk plane is extended with the same temperature law and normalisation (T_max fixed). Crossings beyond the observer's
own side are included exactly as traced. Run: python tools/light02_outer.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light01_frequency as F  # noqa: E402
from light02_scenario import energy, pt_closed  # noqa: E402
from cosmic_engine import spectral as S  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/outer"
T_MAX = {"A": 70222.0, "B": 29225.0, "C": 16434.0}
R_OUT = (18.0, 30.0, 60.0, 100.0, 300.0)
F_MAX = 1.3678110530e-5


def temperature(r, t_max):
    r = np.asarray(r, float)
    f = np.where(r > 6, pt_closed(np.maximum(r, 6.0 + 1e-9)), 0.0)
    return t_max * (np.maximum(f, 0) / F_MAX) ** 0.25


_LT = np.geomspace(50, 3e6, 4000)
_LY = S.xyz(S.grid(1.0), S.planck_lam(S.grid(1.0), _LT[:, None])) * S.KM


def xyz_bb(t):
    """Blackbody surface XYZ (Y in cd m^-2) by log interpolation of a dense table."""
    lt = np.log(np.clip(t, 50, 3e6))
    out = np.stack([np.exp(np.interp(lt, np.log(_LT), np.log(np.maximum(_LY[:, k], 1e-300)))) for k in range(3)], -1)
    return np.where((np.asarray(t) > 60)[..., None], out, 0.0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(intrinsic={}, observed={})
    r = np.concatenate([6 + np.geomspace(1e-5, 12, 2000), np.geomspace(18.001, 1e5, 6000)])
    for n, t in T_MAX.items():
        bol = 4 * np.pi * r * pt_closed(r) * energy(r)
        vis = r * xyz_bb(temperature(r, t))[:, 1]
        cum = lambda q: np.concatenate([[0], np.cumsum(0.5 * (q[1:] + q[:-1]) * np.diff(r))])
        cb, cv = cum(bol), cum(vis)
        res["intrinsic"][n] = dict(bolometric={f"{x:g}": float(np.interp(x, r, cb) / cb[-1]) for x in R_OUT},
                                   luminous={f"{x:g}": float(np.interp(x, r, cv) / cv[-1]) for x in R_OUT},
                                   half_light_bolometric_r=float(np.interp(0.5, cb / cb[-1], r)), half_light_visible_r=float(np.interp(0.5, cv / cv[-1], r)),
                                   T_at={f"{x:g}": float(temperature(x, t)) for x in (9.55, 18, 30, 60, 100, 300)})
        print(n, json.dumps(res["intrinsic"][n]))
    om = F.equirect(480, 240)[1].reshape(-1)
    for state in ("distant", "intermediate", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior", "end"):
        z = np.load(F.OUT / "distribution" / f"{state}.npz")
        cr, cg, esc = z["cross_r"], z["cross_g"], z["escaped"]
        row = {}
        for ro in R_OUT:
            ok = np.isfinite(cr) & (cr >= 6) & (cr <= ro) & np.isfinite(cg)
            k = np.where(ok.any(1), ok.argmax(1), -1)
            i = np.arange(len(k)); hit = k >= 0
            rr, gg = np.where(hit, cr[i, np.maximum(k, 0)], 0), np.where(hit, cg[i, np.maximum(k, 0)], 0)
            e = dict(sphere_covered=float(om[hit].sum() / (4 * np.pi)), sky_visible=float(om[esc & ~hit].sum() / (4 * np.pi)))
            for n, t in T_MAX.items():
                x = xyz_bb(gg * temperature(rr, t)) * om[:, None] * hit[:, None]
                y = x[:, 1]
                inner = rr <= 18
                e[n] = dict(total=float(y.sum()), inside_18=float(y[inner].sum()), order2plus=float(y[k >= 1].sum()),
                            mean_surface=float(y.sum() / max(om[hit].sum(), 1e-9)), xy=[float(v) for v in S.chromaticity(x.sum(0))])
            row[f"{ro:g}"] = e
        base = {n: row["18"][n]["total"] for n in T_MAX}
        for e in row.values():
            for n in T_MAX:
                e[n]["ratio_to_18"] = e[n]["total"] / base[n]
        res["observed"][state] = row
        print(state, " | ".join(f"r{a}: cover {e['sphere_covered']:.3f} sky {e['sky_visible']:.3f} B x{e['B']['ratio_to_18']:.2f} C x{e['C']['ratio_to_18']:.2f} A x{e['A']['ratio_to_18']:.2f}" for a, e in row.items()))
    (OUT / "outer.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
