"""LIGHT-01/01 section 19: point-source flux under spectral transport, in the renderer.

One catalogue star (sky_solo) is rendered through the full lensing pipeline (ring view "stars": the star kernels only) with
the spectral sky (sky02gs) and with frequency factors off (sky02g-geo: geometry only, identical records, the accepted
lens magnification and PSF). For a point source the observed flux is mu x (the source's rest flux transported to g):
  F_obs(nu) = mu g^3 F_em(nu / g),   and for a blackbody F_em ~ B_nu(T), so g^3 B_nu(nu / g; T) = B_nu(nu; g T):
the spectral factor is Y_table(T, A, g) = source_xyz(T, A, g) / Y(T, A, 1), with no further g^3, and mu is unchanged by
the frequency transport (it is already the observer-frame Jacobian, aberration included). So per pixel,
spectral / geometry = Y_table(T, A, g(pixel)), g(pixel) = 1 / (1 + sqrt(2/r) cos alpha). This checks that the renderer
applies exactly that factor (no double magnification, no extra aberration or g^3) at every image of the star.
States: photon sphere (forward, yaw 48) and the film end (forward): 2048 x 1024 equirectangular, float32.
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/01/pointsource"


def render(sky, state, yaw, index, w=2048, h=1024):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    t = F.film_states()[state][0]
    cfg = replace(PRESETS["D09-S1-R3"], width=w, height=h, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact",
                  lens_footprint="point-strip", lens_disk="line-emission-exact", scene_f32=True, sky_model=sky, ring_view="stars")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        r.view.sky.solo = int(index)
        shot = Shot(state, t - 1, t + 1, float(yaw), 0.0)
        r.render(t, shot)
        return r.scene_linear(t, shot), F.film_states()[state][1]
    finally:
        r.close()


def main():
    from cosmic_engine import sky_catalogue as SC, spectral as S, spectral_gpu as SG
    import light01_frequency as F
    a = SC.build(SC.preset("sky02gs"))
    pos = a.pos.reshape(-1, 4)
    code = a.rgb.reshape(-1, 4)[:, 3]
    # Bright, non-explicit stars (the solo path evaluates any record directly); one hot and one cool, moderately reddened.
    lum = pos[:, 3]
    t, av = SG.unpack_t_a(code)
    cands = np.nonzero((lum > np.percentile(lum[lum > 0], 99.9)))[0]
    hot = cands[np.argmax(t[cands])]
    cool = cands[np.argmin(np.where(av[cands] > 0.3, t[cands], 1e9))]
    res = {}
    OUT.mkdir(parents=True, exist_ok=True)
    for label, idx in (("hot", hot), ("cool", cool)):
        for state, yaw in (("photon-sphere", 0.0), ("end", 0.0)):
            spec, r_o = render("sky02gs", state, yaw, idx)
            geo, _ = render("sky02g-geo", state, yaw, idx)
            ys, yg = spec @ S.SRGB_TO_XYZ[1], geo @ S.SRGB_TO_XYZ[1]
            mask = yg > yg.max() * 1e-3
            h, w = yg.shape
            d, _, lon, lat = F.equirect(w, h)
            # camera yaw: the overview is camera-relative; the observer's radial is +z in world (toward -z is the hole).
            ay = np.radians(yaw)
            rot = np.array([[np.cos(ay), 0, np.sin(ay)], [0, 1, 0], [-np.sin(ay), 0, np.cos(ay)]])
            world = d @ rot.T
            g = 1.0 / (1.0 + np.sqrt(2.0 / r_o) * world[..., 2])
            expect = S.source_xyz(np.full(mask.sum(), t[idx]), np.full(mask.sum(), av[idx]), g[mask])[:, 1] / S.source_xyz(t[idx], av[idx], 1.0)[1]
            ratio = ys[mask] / yg[mask]
            wts = yg[mask]
            err = ratio / expect - 1
            res[f"{label} {state}"] = dict(record=int(idx), teff=float(t[idx]), av=float(av[idx]), pixels=int(mask.sum()),
                                           g_range=[float(g[mask].min()), float(g[mask].max())],
                                           flux_weighted_abs_err=float(np.sum(np.abs(err) * wts) / wts.sum()),
                                           p99_abs_err=float(np.percentile(np.abs(err), 99)), max_abs_err=float(np.abs(err).max()),
                                           total_flux_ratio=float(ys[mask].sum() / yg[mask].sum()),
                                           total_flux_expected=float(np.sum(expect * wts) / wts.sum()))
            print(label, state, json.dumps(res[f"{label} {state}"]), flush=True)
    (OUT / "pointsource.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
