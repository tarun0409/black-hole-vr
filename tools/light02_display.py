"""LIGHT-01/02 sections 20-21: limited display experiments and the physical disk-to-sky ratio. Presentation only: the
scene-linear spectral frames are inputs and are never changed; every operation is a labelled step after accumulation.

Steps (in this order): exposure, white balance (Bradford adaptation from a stated white to D65), gamut mapping
(desaturation toward equal luminance until no component is negative, instead of clamping channels), then the accepted
tone curve and optionally the accepted bloom.
  none        the D65 presentation as accepted (negative components clamped by the display)
  gamut       the same with explicit gamut mapping
  wb-half     white balance half-way (in mired) between D65 and the disk's mean chromaticity
  wb-disk     the disk's own mean chromaticity shown neutral
  warm        wb-disk, then an artistic warm grade (the neutral shown as a 4,200 K white): NOT a physical disk colour
Luminance is matched between the variants (equal mean Y of the disk layer).
Physical calibration: star light is tied to V = 0 at 2.54e-6 lx (the catalogue's magnitudes), the disk to its blackbody
luminance in cd m^-2; both maps from physical units to scene units are reported with the presentation gain between them.
Run from the project venv: python tools/light02_display.py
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
from cosmic_engine import spectral as S, spectral_gpu as SG  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/display"
BRADFORD = np.array([[0.8951, 0.2664, -0.1614], [-0.7502, 1.7135, 0.0367], [0.0389, -0.0685, 1.0296]])
E_V0 = 2.54e-6          # lx from a V = 0 star outside the atmosphere


def white(xy):
    return np.array([xy[0] / xy[1], 1.0, (1 - xy[0] - xy[1]) / xy[1]])


def adapt(src, dst):
    a, b = BRADFORD @ src, BRADFORD @ dst
    return S.XYZ_TO_SRGB @ np.linalg.inv(BRADFORD) @ np.diag(b / a) @ BRADFORD @ S.SRGB_TO_XYZ


def gamut(rgb):
    y = np.maximum(rgb @ S.SRGB_TO_XYZ[1], 0)[..., None]
    lo = rgb.min(-1, keepdims=True)
    k = np.where(lo < 0, y / np.maximum(y - lo, 1e-30), 1.0)
    return np.maximum(y + k * (rgb - y), 0)


def planck_white(t):
    return white(S.chromaticity(S.xyz(S.grid(), S.planck_lam(S.grid(), t))))


def show(r, lin, bloom):
    from light01_compare import present
    h, w = lin.shape[:2]
    r.accum.write(np.concatenate([lin[::-1], np.ones((h, w, 1))], -1).astype(np.float32).tobytes())
    return present(r, bloom)


def main():
    from PIL import Image
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_sheets import grid
    from light02_render import CONFIGS
    import light01_frequency as F
    OUT.mkdir(parents=True, exist_ok=True)
    res = dict(whites={}, calibration={})
    st = F.film_states()
    lum = S.SRGB_TO_XYZ[1]
    for name in ("D5-29k", "D5-16k", "D2-29k"):
        for tag, (state, yaw, pitch, fov) in dict(crop=("cut-14rg", 0, 0, 48.0), close=("close-disk", 0, -38, 48.0), wide=("photon-sphere", 48, 4, 90.0)).items():
            layers = {}
            for view in ("disk", "sky"):
                cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=1024, projection="perspective", fov=fov, spatial_samples=2, shutter_degrees=0.0, field_reuse="exact",
                              lens_footprint="point-strip", lens_disk="line-emission-exact", ring_view=view, **CONFIGS[name])
                r = OfflineRenderer(cfg, "RTX 3050")
                t = st[state][0]
                shot = Shot(state, t - 1, t + 1, float(yaw), float(pitch))
                r.render(t, shot)
                layers[view] = r.scene_linear(t, shot).astype(float)
                if view == "disk":
                    r.close()
            disk, sky = layers["disk"], layers["sky"]
            xyz = (disk @ S.SRGB_TO_XYZ.T).reshape(-1, 3).sum(0)
            wd = white(S.chromaticity(xyz))
            d65 = white(S.D65_XY)
            dxy, m = S.chromaticity(xyz), {}
            mid = white(0.5 * (np.array(S.D65_XY) + dxy))
            m["none"], m["gamut"] = np.eye(3), np.eye(3)
            m["wb-half"], m["wb-disk"] = adapt(mid, d65), adapt(wd, d65)
            m["warm"] = adapt(d65, planck_white(4200.0)) @ m["wb-disk"]
            y0 = (disk @ lum).mean()
            ims, labels = [], []
            for k, q in m.items():
                x = (disk + sky) @ q.T
                x = x * (y0 / ((disk @ q.T) @ lum).mean())
                if k != "none":
                    x = gamut(x)
                for bloom in (0.16, 0.0):
                    im = Image.fromarray(show(r, x, bloom))
                    im.save(OUT / f"{name}-{tag}-{k}{'' if bloom else '-nobloom'}.png")
                    if bloom:
                        ims.append(im.resize((512, 512))); labels.append(dict(none="accepted D65", gamut="D65, explicit gamut mapping", **{"wb-half": "white balance half-way", "wb-disk": "white balance: disk neutral", "warm": "ARTISTIC warm grade"})[k])
            grid(ims, labels, 5, f"{name} {tag}: display steps on the same scene-linear frame, matched disk luminance").save(OUT / f"sheet-{name}-{tag}.png")
            neg = (disk + sky).min(-1) < 0
            res["whites"][f"{name} {tag}"] = dict(disk_mean_xy=[float(v) for v in dxy], negative_pixels=int(neg.sum()), disk_negative=int((disk.min(-1) < 0).sum()))
            print(name, tag, res["whites"][f"{name} {tag}"], flush=True)
            if tag == "crop":
                # Physical calibration.
                t_peak = CONFIGS[name]["disk_t_peak"]
                unit_disk = 1.0 / SG.disk_scale_auto("D2", t_peak)                       # cd/m2 per scene unit (before exposure)
                unit_sky = E_V0 / (r.view.sky.scale * r.view.sky.gain)                   # the catalogue's V = 0 is flux 1 x scale
                e = 2 ** -0.5
                ratio = unit_disk / unit_sky
                dl, sl = disk @ lum / e * unit_disk, sky @ lum / e * unit_sky
                on = (disk @ lum) > 0.05 * np.percentile(disk @ lum, 99)
                c = dict(disk_cd_m2_per_scene_unit=unit_disk, sky_cd_m2_per_scene_unit=unit_sky, presentation_gain_sky_over_disk=ratio,
                         disk_median_cd_m2=float(np.median(dl[on])), sky_median_cd_m2=float(np.median(sl[~on & (sl > 0)])), sky_p999_cd_m2=float(np.percentile(sl, 99.9)), sky_max_cd_m2=float(sl.max()))
                c["stops_between_medians"] = float(np.log2(c["disk_median_cd_m2"] / c["sky_median_cd_m2"]))
                c["brightest_star_pixel_over_disk_median"] = c["sky_max_cd_m2"] / c["disk_median_cd_m2"]
                res["calibration"][name] = c
                print(name, {k: f"{v:.3g}" for k, v in c.items()}, flush=True)
                lit = disk + sky / ratio                                                # one physical scale for both
                panels = [("C: independent disk and sky scales (ours)", disk + sky), ("B: one physical exposure, set for the disk", lit),
                          ("B: one physical exposure, set for the sky", np.minimum(lit * ratio, 1e7)),
                          ("A: log10 of physical luminance, 1e-5 to 1e11 cd/m2", None)]
                ims = []
                for lab, x in panels:
                    if x is None:
                        v = np.clip((np.log10(np.maximum(dl + sl, 1e-6)) + 5) / 16, 0, 1)
                        ims.append(Image.fromarray((np.stack([v, v, v], -1) * 255).astype(np.uint8)))
                    else:
                        ims.append(Image.fromarray(show(r, gamut(x), 0.0)))
                grid([i.resize((512, 512)) for i in ims], [p[0] for p in panels], 4, f"{name}: disk-to-sky brightness (bloom off)").save(OUT / f"calibration-{name}.png")
            r.close()
    (OUT / "display.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
