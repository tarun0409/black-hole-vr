"""JOURNEY-01/01 section 8: is the accepted thermal-material spectral basis valid for the cooler outer disk?

The renderer reconstructs a texel's (or a filtered mixture's) visible response at the observed temperature T_obs = g T_0(r)
from four stored responses f_k = Y(T_k x^(1/4)) / Y(T_k) at nodes T_k = 3,500, 6,000, 16,000 K and the hot limit
(cosmic_engine/disk_material.py, interpolated in ln f along s = 1 / (1 + T / 3,000 K)), and takes its colour from the
blackbody whose visible slope d ln Y / d ln T equals the mixture's (slope table down to 1/T = 1/1,200 K).
This tool measures that reconstruction against the exact mixture spectrum, over T_obs from 600 K to 60,000 K:
  single texel (x = 1) and a D5-like mixture (x log-normal with the material's 0.15 dex temperature scatter, bounded by
  q/(1 + q/10)), luminance error (Y) and chromaticity error (Delta u'v'), and flags the observed temperatures where the slope
  table saturates (T below 1,200 K) or the luminance floor is reached.
Also: the blackbody chromaticity (x, y) and visible luminance per unit area from 1,500 K to 30,000 K (the outer disk's thermal
colours come from these), and the sRGB gamut position of each.
Output: renders/refinements/JOURNEY-01/01/spectral/spectral.json. Run from the project venv: python tools/journey01_spectral.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import spectral as S  # noqa: E402
from cosmic_engine import disk_material as DM  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/01/spectral"
LAM = S.grid(1.0)
M_SRGB = np.array([[3.2406, -1.5372, -0.4986], [-0.9689, 1.8758, 0.0415], [0.0557, -0.2040, 1.0570]])


def xyz_of(spec):
    return S.xyz(LAM, spec)


def uv(xyz):
    x, y, z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
    d = x + 15 * y + 3 * z
    return np.stack([4 * x / d, 9 * y / d], -1)


def mixture_x(n=20000, seed=1):
    rng = np.random.default_rng(seed)
    ln_x = rng.normal(0.0, 4 * 0.15 * math.log(10), n)
    q = np.exp(ln_x)
    q = q / (1 + q / 10.0)
    return q / q.mean()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    temps = np.geomspace(600.0, 60000.0, 61)
    xs = mixture_x()
    rows = []
    for label, x in (("texel", np.array([1.0])), ("mixture", xs)):
        f = np.stack([DM.luminance(t * x ** 0.25) / DM.luminance(np.array([t])) for t in DM.NODES], -1).mean(0)
        for t in temps:
            exact_spec = S.planck_lam(LAM, (t * x ** 0.25)[:, None]).mean(0)
            exact_xyz = xyz_of(exact_spec[None])[0]
            ref_y = xyz_of(S.planck_lam(LAM, np.array([[t]])))[0, 1]
            y_ratio, t_col = DM.reconstruct(f, float(t))
            col_xyz = xyz_of(S.planck_lam(LAM, np.array([[float(t_col)]])))[0]
            duv = float(np.linalg.norm(uv(col_xyz[None])[0] - uv(exact_xyz[None])[0]))
            rows.append({"case": label, "T_obs": float(t), "luminance_error": float(y_ratio * ref_y / exact_xyz[1] - 1),
                         "duv": duv, "colour_T": float(t_col), "slope_table_saturated": bool(t < 1.0 / DM.INV_T_MAX)})
    bb = []
    for t in np.geomspace(1500, 30000, 25):
        c = xyz_of(S.planck_lam(LAM, np.array([[t]])))[0]
        rgb = M_SRGB @ (c / c[1])
        bb.append({"T": float(t), "x": float(c[0] / c.sum()), "y": float(c[1] / c.sum()), "Y_cd_m2": float(DM.luminance(np.array([t]))[0]),
                   "linear_srgb_at_Y1": rgb.tolist(), "in_srgb_gamut": bool((rgb >= 0).all())})
    def worst(case, lo, hi, key):
        v = [abs(r[key]) for r in rows if r["case"] == case and lo <= r["T_obs"] <= hi]
        return max(v) if v else None
    summary = {f"{case}_{lo}_{hi}": {"max_abs_luminance_error": worst(case, lo, hi, "luminance_error"), "max_duv": worst(case, lo, hi, "duv")}
               for case in ("texel", "mixture") for lo, hi in ((600, 1200), (1200, 2500), (2500, 3500), (3500, 60000))}
    (OUT / "spectral.json").write_bytes(json.dumps({"nodes_K": DM.NODES, "slope_table_min_T": 1 / DM.INV_T_MAX, "rows": rows,
                                                    "summary": summary, "blackbody": bb}, indent=1).encode())
    for k, v in summary.items():
        print(k, {a: round(b, 4) for a, b in v.items()})
    for b in bb[::4]:
        print(f"T {b['T']:7.0f}  x {b['x']:.3f} y {b['y']:.3f}  Y {b['Y_cd_m2']:.3e}  in sRGB {b['in_srgb_gamut']}")


if __name__ == "__main__":
    main()
