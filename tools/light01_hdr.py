"""LIGHT-01/01 section 8: HDR safety. The scene target before and after (half float, float32, scaled half float).

Each job renders one 7680 x 3840 equirectangular frame (the 8K pitch, forward view) with one sample (spatial 1, shutter
0), so the accumulated value is the stored scene value itself, and reports:
  * the maximum stored RGB and luminance, percentiles, and the count of components above 60,000 (the shader's half-float
    clamp) and 65,504 (the format's finite limit), from the float32 reference target (no clamp in the shader);
  * the explicit clipping flag of the half-float path (alpha = 1 + clipped, accumulated);
  * non-finite and negative values;
  * peak GPU memory (nvidia-smi, sampled every 50 ms; the increase over the idle baseline), and the synchronised frame time.
Configurations: legacy (sky02g, D0, the RGB approximation capped at g = 4) and spectral (sky02gs, D2 at T_max 29,000 K),
on the f16 (production), f32 and scaled-f16 (scene_scale 1/16) targets, plus the legacy approximation uncapped on f32.
Run from the project venv (one process per render): python tools/light01_hdr.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/01/hdr"
STATES = ("cut-14rg", "photon-sphere", "horizon", "late", "interior", "end")
F16_MAX, CLAMP = 65504.0, 60000.0
CONFIGS = {
    "legacy-f16": dict(sky_model="sky02g"),
    "legacy-f32": dict(sky_model="sky02g", scene_f32=True),
    "legacy-uncapped-f32": dict(sky_model="sky02g", scene_f32=True, legacy_g_cap=1e30),
    "spectral-f16": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=2.9e4),
    "spectral-f32": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=2.9e4, scene_f32=True),
    "spectral-f16-scaled": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=2.9e4, scene_scale=1 / 16),
}


def gpu_memory_mib():
    try:
        out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5).stdout
        return float(out.strip().splitlines()[0])
    except Exception:
        return float("nan")


class Sampler(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.peak = 0.0
        self.running = True

    def run(self):
        while self.running:
            self.peak = max(self.peak, gpu_memory_mib())
            time.sleep(0.05)


def job(state, name, out, width=7680, height=3840):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    t = F.film_states()[state][0]
    base = gpu_memory_mib()
    sampler = Sampler()
    sampler.start()
    cfg = replace(PRESETS["D09-S1-R3"], width=width, height=height, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact",
                  lens_footprint="point-strip", lens_disk="line-emission-exact", **CONFIGS[name])
    r = OfflineRenderer(cfg, "RTX 3050", profile=True)
    try:
        shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)                                   # warm-up (shader compile, tables, field)
        began = time.perf_counter()
        _, meta = r.render(t, shot)
        frame_s = time.perf_counter() - began
        acc = np.frombuffer(r.accum.read(alignment=1), np.float32).reshape(height, width, 4)
        rgb = acc[..., :3] * cfg.scene_scale                 # the stored value (scene units x scale) for target headroom
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722])
        mx = rgb.max(-1)
        res = dict(state=state, config=name, renderer=r.renderer, film_seconds=t, frame_s=frame_s, scene_s=meta["timing"]["scene_s"],
                   max_component=float(mx.max()), max_luminance=float(lum.max()),
                   p99_99_component=float(np.percentile(mx, 99.99)), p50_luminance=float(np.median(lum)),
                   components_above_60000=int((rgb > CLAMP).sum()), pixels_above_60000=int((mx > CLAMP).sum()),
                   pixels_above_65504=int((mx > F16_MAX).sum()), clip_flag_pixels=int((acc[..., 3] * cfg.scene_scale > 1.5).sum()),
                   nonfinite=int((~np.isfinite(acc)).sum()), negative_component_pixels=int((rgb < 0).any(-1).sum()),
                   headroom=float(F16_MAX / max(mx.max(), 1e-30)), gpu_baseline_mib=base, gpu_peak_mib=sampler.peak,
                   gpu_increase_mib=sampler.peak - base)
        np.save(Path(out).with_suffix(".npy"), lum[::8, ::8].astype(np.float32))      # a 960 x 480 luminance map
        Path(out).write_text(json.dumps(res))
    finally:
        sampler.running = False
        r.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for state in STATES:
        for name in CONFIGS:
            p = OUT / f"{state}-{name}.json"
            if p.exists():
                continue
            proc = subprocess.run([sys.executable, __file__, "job", state, name, str(p)], capture_output=True, text=True)
            if not p.exists():
                print("FAILED", state, name, proc.stderr[-2000:], flush=True)
                continue
            d = json.loads(p.read_text())
            print(state, name, {k: d[k] for k in ("max_component", "pixels_above_60000", "clip_flag_pixels", "nonfinite", "headroom",
                                                  "frame_s", "gpu_increase_mib")}, flush=True)
    rows = [json.loads(p.read_text()) for p in sorted(OUT.glob("*.json")) if p.name != "summary.json"]
    (OUT / "summary.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "job":
        job(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main()
