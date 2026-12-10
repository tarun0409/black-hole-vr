"""LIGHT-01/01 sections 16, 17, 21, 23: matched visual comparisons.

For each configuration and view (film state from the actual film clock, camera yaw/pitch), two renders on the float32
scene path (D09-S1-R3 economical lensing: point-strip, line-emission-exact; one sample, shutter 0; exposure -0.5 EV as
D09):
  overview  2048 x 1024 equirectangular (the whole sphere, forward at the centre);
  crop      1024 x 1024 perspective at 48 degrees: the 8K equirectangular pixel pitch (native-resolution crop).
Each is presented twice from the same accumulation, with the accepted bloom (0.16) and without bloom, and the scene-linear
radiance is saved (float16, the overview at 1024 x 512, the crop at full size) for luminance, chromaticity and ratio maps.
Run from the project venv: python tools/light01_compare.py <set> (sets: main, cap, asym, scenario)
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/01/compare"
T_REC = 2.9e4      # the recommended scenario's T_max (M = 1e9 Msun, 3% Eddington)

CONFIGS = {
    # legacy controls
    "S0": dict(sky_model="s0"),
    "sky02": dict(sky_model="sky02"),
    "sky02g": dict(sky_model="sky02g"),
    # spectral candidates
    "sky02gs-D0": dict(sky_model="sky02gs"),
    "sky02gs-D1": dict(sky_model="sky02gs", disk_spectral="D1", disk_t_peak=T_REC),
    "sky02gs-D2": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=T_REC),
    "sky02gs-D3": dict(sky_model="sky02gs", disk_spectral="D3", disk_t_peak=T_REC, disk_fcol=1.7),
    "sky02s-D2": dict(sky_model="sky02s", disk_spectral="D2", disk_t_peak=T_REC),
    # frequency cap (section 21)
    "legacy-uncapped": dict(sky_model="sky02g", legacy_g_cap=1e30),
    "spectral-capped": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=T_REC, spectral_g_cap=4.0),
    # asymmetry decomposition (section 17), D2
    **{f"D2-g{m}": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=T_REC, disk_g_mode=m) for m in range(1, 6)},
    "D0-geo": dict(sky_model="sky02g-geo"),
    # scenario alternatives (section 15)
    "sky02gs-D2-16k": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=1.64e4),
    "sky02gs-D2-70k": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=7.0e4),
}
VIEWS_MAIN = [("distant", 0, 0), ("cut-14rg", 0, 0), ("cut-14rg", 90, 0), ("cut-14rg", 180, 0), ("photon-sphere", 48, 4),
              ("photon-sphere", 180, 0), ("horizon", 0, 0), ("interior", 0, 0), ("interior", 180, 0), ("end", 0, 0), ("end", 180, 0)]
VIEWS_CAP = [("late", 66, 5), ("interior", 0, 0), ("interior", 180, 0), ("end", 0, 0), ("end", 180, 0)]
VIEWS_ASYM = [("cut-14rg", 0, 0), ("photon-sphere", 48, 4), ("horizon", 0, 0)]
SETS = {
    "main": (["S0", "sky02", "sky02g", "sky02gs-D0", "sky02gs-D1", "sky02gs-D2", "sky02gs-D3", "sky02s-D2"], VIEWS_MAIN),
    "cap": (["sky02g", "legacy-uncapped", "spectral-capped", "sky02gs-D2"], VIEWS_CAP),
    "asym": (["sky02gs-D2", "D0-geo", "sky02g"] + [f"D2-g{m}" for m in range(1, 6)], VIEWS_ASYM),
    "scenario": (["sky02gs-D2-16k", "sky02gs-D2", "sky02gs-D2-70k"], [("cut-14rg", 0, 0), ("photon-sphere", 48, 4), ("end", 0, 0)]),
}


def tag(state, yaw, pitch):
    return f"{state}_y{yaw:g}_p{pitch:g}"


def present(r, bloom):
    """Re-present the last accumulation with a given bloom strength; returns top-down RGB8."""
    import moderngl
    disp = r.view.display
    disp.present["bloom_strength"].value = bloom
    r.scene.use()
    r.accum.use(location=0)
    r.copy["weight"].value = 1.0
    r.copy_quad.render(mode=moderngl.TRIANGLES, vertices=3)
    disp.present_scene(r.frame)
    data = r.frame.read(components=3, alignment=1)
    return np.frombuffer(data, np.uint8).reshape(r.size[1], r.size[0], 3)[::-1].copy()


def run_config(name, views, out):
    from PIL import Image
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    states = F.film_states()
    for proj, (w, h), fov in (("equirectangular", (2048, 1024), 65.0), ("perspective", (1024, 1024), 48.0)):
        cfg = replace(PRESETS["D09-S1-R3"], width=w, height=h, projection=proj, fov=fov, spatial_samples=1, shutter_degrees=0.0,
                      field_reuse="exact", lens_footprint="point-strip", lens_disk="line-emission-exact", scene_f32=True,
                      **CONFIGS[name])
        kind = "overview" if proj == "equirectangular" else "crop"
        todo = [v for v in views if not (out / f"{name}__{tag(*v)}__{kind}.png").exists()]
        if not todo:
            continue
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            for state, yaw, pitch in todo:
                t = states[state][0]
                shot = Shot(state, t - 1.0, t + 1.0, float(yaw), float(pitch))
                began = time.perf_counter()
                r.render(t, shot)
                lin = r.scene_linear(t, shot)
                alpha = np.frombuffer(r.accum.read(alignment=1), np.float32).reshape(h, w, 4)[::-1, :, 3]
                base = out / f"{name}__{tag(state, yaw, pitch)}__{kind}"
                Image.fromarray(present(r, 0.16)).save(base.with_suffix(".png"))
                Image.fromarray(present(r, 0.0)).save(base.with_name(base.name + "-nobloom.png"))
                np.save(base.with_suffix(".npy"), (lin[::2, ::2] if kind == "overview" else lin).astype(np.float16))
                meta = dict(config=name, state=state, film_seconds=t, observer_radius=states[state][1], yaw=yaw, pitch=pitch, kind=kind,
                            size=[w, h], seconds=time.perf_counter() - began, finite=bool(np.isfinite(lin).all()),
                            max=float(np.nanmax(lin)), above_65504=int((lin > 65504).sum()), clip_flag=int((alpha > 1.5).sum()),
                            negative_pixels=int((lin < 0).any(-1).sum()), renderer=r.renderer)
                base.with_suffix(".json").write_text(json.dumps(meta))
                print(name, kind, state, yaw, f"{meta['seconds']:.1f}s", "max %.3g" % meta["max"], flush=True)
        finally:
            r.close()


def main(which):
    names, views = SETS[which]
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names:
        proc = subprocess.run([sys.executable, __file__, "config", name, which], capture_output=True, text=True)
        tail = [l for l in proc.stdout.splitlines() if not l.startswith(("GL_", "sky model", "spectral:", "Experimental"))]
        print("\n".join(tail[-30:]), flush=True)
        if proc.returncode:
            print("FAILED", name, proc.stderr[-3000:], flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "config":
        run_config(sys.argv[2], SETS[sys.argv[3]][1], OUT)
    else:
        main(sys.argv[1])
