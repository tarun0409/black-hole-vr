"""SKY-01/03 section 11: HDR headroom before the half-float scene target.

The offline renderer writes each sample's scene radiance (after exposure) to the display's RGBA16F target (maximum
finite value 65,504; this driver clamps rather than producing Inf) and accumulates samples in float32. Maxima are
therefore invisible in the stored frames once clipped. Here the scene target is replaced by an RGBA32F one (same
size, same passes) and the frame is rendered with one spatial sample and shutter 0, so the accumulated value is the
single sample's own scene value: its maximum is the quantity that must stay below 65,504.
Configuration: 7680 x 3840 equirectangular (the 8K pitch), D09-S1-R3 economical lensing, sky02g (gain 2.83), the
production frequency factors (g^3 with the cap at g = 4). States: 60, 14 r_g, photon-sphere vicinity, horizon,
1 r_g, film end. Per state: maxima of the complete frame and of the sky alone (ring view "sky"); the location of the
sky maximum (angle from the hole); headroom = 65504 / max. The analytic worst case for the brightest catalogue star
(peak = F / (2 pi sigma^2), sigma = 0.62 px, times magnification, gain and g^3) is reported beside it.
Run from the project venv: python tools/sky03_hdr.py
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/03/hdr"
STATES = ("60", "14", "photon-sphere", "horizon", "interior", "end")
F16_MAX = 65504.0


def render(state, view, out):
    import moderngl
    import sky02_galaxy_path as GP
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = GP.film_time(state)
    cfg = replace(PRESETS["D09-S1-R3"], width=7680, height=3840, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact",
                  lens_footprint="point-strip", lens_disk="line-emission-exact", sky_model="sky02g", ring_view=view)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        tex = r.ctx.texture(r.size, 4, dtype="f4")
        tex.filter = (moderngl.NEAREST, moderngl.NEAREST)
        fbo = r.ctx.framebuffer(color_attachments=[tex])
        r.scene, r.scene_texture = fbo, tex                  # float32 scene target (diagnostic)
        shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)
        lin = r.scene_linear(t, shot)                        # one sample: the scene value itself
        lum = lin.max(-1)
        y, x = np.unravel_index(int(lum.argmax()), lum.shape)
        h, w = lum.shape
        lon = ((x + 0.5) / w - 0.5) * 2 * np.pi; lat = (0.5 - (y + 0.5) / h) * np.pi
        d = np.array([np.cos(lat) * np.sin(lon), np.sin(lat), -np.cos(lat) * np.cos(lon)])
        res = dict(max=float(lum.max()), p99999=float(np.percentile(lum, 99.999)), over_f16=int((lum > F16_MAX).sum()),
                   over_f16_tenth=int((lum > 0.1 * F16_MAX).sum()), deg_from_hole_of_max=float(np.degrees(np.arccos(np.clip(-d[2], -1, 1)))),
                   finite=bool(np.isfinite(lin).all()))
        Path(out).write_text(json.dumps(res))
        fbo.release(); tex.release()
    finally:
        r.close()


def analytic():
    from cosmic_engine import sky_catalogue as SC
    a = SC.build(SC.preset("sky02g"))
    f = float(a.pos.reshape(-1, 4)[:, 3].max())
    sigma = 0.62 * 2 * np.pi / 7680
    peak = f / (2 * np.pi * sigma ** 2) * 2 ** -0.5          # D09 exposure -0.5 EV
    out = dict(brightest_flux=f, unlensed_peak_scene=peak, with_gain=peak * 2.83)
    for mu in (1.0, 7.0):
        for g3 in (1.0, 8.0, 64.0):
            out[f"mu {mu:g}, g^3 {g3:g}: headroom"] = F16_MAX / (peak * 2.83 * mu * g3)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = dict(analytic=analytic())
    for state in STATES:
        for view in ("off", "sky"):
            p = OUT / f"{state}-{view}.json"
            if not p.exists():
                subprocess.run([sys.executable, __file__, "--render", state, view, str(p)], check=True)
            e = json.loads(p.read_text())
            e["headroom"] = F16_MAX / max(e["max"], 1e-30)
            result[f"{state} {'complete' if view == 'off' else 'sky'}"] = e
            print(state, view, json.dumps(e), flush=True)
    (OUT / "hdr.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main()
