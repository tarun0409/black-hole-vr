"""SKY-01/02 section 18: spectral readiness of the diffuse (unresolved) populations. CPU only.

The unresolved map stores one collapsed RGB per texel. Under a frequency shift g = nu_obs / nu_em a blackbody of
temperature T becomes exactly a blackbody of temperature gT (I_nu -> g^3 I_nu(nu/g)), so the shifted light of a
population mixture is sum_i a_i B(nu; g T_i), with a_i the dilution (solid-angle) factors. How well can a compact
per-texel record reproduce that?
  true         every type of SKY-01's population (sky_model.TYPES), each with its own temperature spread (5 quadrature
               points of its log-normal), weighted by its share of the faint-map light at the texel
  one-T        the current information content: the collapsed colour, read as the blackbody whose chromaticity is
               nearest (the best any single-colour shift can do), shifted to g T_eff
  three-bin    a compact record: luminance in three temperature bins (< 4,500 K, 4,500-7,500 K, > 7,500 K) and each
               bin's luminance-weighted temperature (6 numbers)
  five-bin     the same with bins split at 4,000, 5,000, 7,000 and 15,000 K (10 numbers)
Texels: the galactic plane toward the centre, the anticentre, |b| = 30 degrees and the pole, from the sky02 generator's
faint integral run per type on a coarse grid (64 x 128 directions, 80 shells; dust included in the weights, not in the
spectral shapes: reddening is a separate, known transform of each population and is outside this comparison).
Errors at g = 0.3 ... 3: chromaticity (CIE xy distance) and luminance ratio against the true mixture.
Run from the project venv: python tools/sky02_spectral.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_model as SM  # noqa: E402
from cosmic_engine.flow import cie_xyz_matching  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/02/spectral"
G = (0.3, 0.5, 0.8, 1.25, 2.0, 3.0)
WL = np.arange(360.0, 831.0, 1.0)
CMF = cie_xyz_matching(WL)


def planck_xyz(t):
    """Absolute (common arbitrary units) XYZ of unit-area blackbodies at temperatures t."""
    m = WL * 1e-9
    t = np.atleast_1d(np.asarray(t, float))[:, None]
    rad = 1.0 / (m[None, :] ** 5 * np.expm1(np.minimum(1.438776877e-2 / (m[None, :] * t), 700.0)))
    return rad @ CMF


def xy(xyz):
    return xyz[..., :2] / xyz.sum(-1, keepdims=True)


TGRID = np.geomspace(1500, 80000, 4000)
XY_GRID = xy(planck_xyz(TGRID))


def t_of_colour(xyz):
    return float(TGRID[np.argmin(np.linalg.norm(XY_GRID - xy(xyz), axis=1))])


def type_weights(shape=(64, 128)):
    """Faint-map luminance share of each type, per texel (sky02's faint integral, one type at a time)."""
    maps = []
    for t in SM.TYPES:
        m = SM.SkyModel(seed=7, types=(t,))
        _, faint, extra = SM.generate_v2(m, v_cand=12.0, shape=shape, n_shell=80)
        maps.append(faint @ np.array([0.2126, 0.7152, 0.0722]))
    return np.stack(maps, -1), extra


def components(t):
    """Five-point Gauss-Hermite quadrature of a type's log-normal temperature spread."""
    x, w = np.polynomial.hermite_e.hermegauss(5)
    return t.teff * 10 ** (t.log_teff_sigma * x), w / w.sum()


def mixture(weights):
    """Temperatures and rest-frame luminance (Y) weights of the true mixture."""
    temps, lum = [], []
    for t, wt in zip(SM.TYPES, weights):
        tt, ww = components(t)
        temps += list(tt); lum += list(wt * ww)
    return np.array(temps), np.array(lum)


def shifted(temps, lum, g):
    """XYZ of the mixture shifted by g: sum of blackbodies at g T with each member's dilution from its rest Y."""
    y0 = planck_xyz(temps)[:, 1]
    return ((lum / y0)[:, None] * planck_xyz(g * temps)).sum(0)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w, extra = type_weights()
    h, wd = w.shape[:2]
    # Texels by galactic coordinates (the generator's grid is galactic: row = latitude, column = longitude).
    lat = (0.5 - (np.arange(h) + 0.5) / h) * 180
    lon = (np.arange(wd) + 0.5) / wd * 360
    pick = {"centre (b 0, l 0)": (0, 0), "anticentre (b 0, l 180)": (0, 180), "b 30, l 90": (30, 90), "pole (b 85)": (85, 0)}
    result = {}
    for name, (b, l) in pick.items():
        i, j = int(np.argmin(np.abs(lat - b))), int(np.argmin(np.abs(lon - l)))
        weights = w[i, j] / w[i, j].sum()
        temps, lum = mixture(weights)
        rest = shifted(temps, lum, 1.0)
        teff = t_of_colour(rest)
        def binned(edges):
            tb, lb = [], []
            for lo, hi in zip(edges[:-1], edges[1:]):
                m = (temps >= lo) & (temps < hi)
                if lum[m].sum() > 0:
                    lb.append(lum[m].sum()); tb.append(np.exp((lum[m] * np.log(temps[m])).sum() / lum[m].sum()))
            return np.array(tb), np.array(lb)
        tb, lb = binned((0, 4500, 7500, 1e9))
        t5, l5 = binned((0, 4000, 5000, 7000, 15000, 1e9))
        rows = {}
        for g in G:
            true = shifted(temps, lum, g)
            one = shifted(np.array([teff]), np.array([lum.sum()]), g)
            three = shifted(tb, lb, g)
            five = shifted(t5, l5, g)
            rows[f"{g:g}"] = dict(one_T_dxy=float(np.linalg.norm(xy(one) - xy(true))), one_T_Y_ratio=float(one[1] / true[1]),
                                  three_bin_dxy=float(np.linalg.norm(xy(three) - xy(true))), three_bin_Y_ratio=float(three[1] / true[1]),
                                  five_bin_dxy=float(np.linalg.norm(xy(five) - xy(true))), five_bin_Y_ratio=float(five[1] / true[1]))
        result[name] = dict(type_light_share={t.name: round(float(x), 4) for t, x in zip(SM.TYPES, weights)},
                            colour_temperature=teff, bins=dict(T=tb.tolist(), share=(lb / lb.sum()).tolist()), errors=rows)
        print(name, f"T_colour {teff:.0f}", json.dumps({g: {k: round(v, 4) for k, v in r.items()} for g, r in rows.items()}), flush=True)
    result["notes"] = ("CIE xy distance: 0.005 is about a just-noticeable difference for saturated hues, less near white; "
                       "luminance ratios are method / true at the same g.")
    (OUT / "spectral.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
