"""LIGHT-01/01 section 25: performance and memory of the spectral path on the RTX 3050.

Frames: D09-S1-R3 economical lensing (point-strip, line-emission-exact) with the production shutter, sample schedule and
adaptive field reuse, equirectangular 7680 x 3840 (native 8K) at 14 r_g (4 temporal samples), the photon-sphere vicinity
(16) and the film end (16); one process per measurement, warm time (the frame rendered again in the same process,
end-to-end including readback; scene_s is the synchronised scene-pass part).
Configurations, each isolating one change against the accepted sky02g + D0 on the half-float target:
  accepted          sky02g, D0, f16
  f32               sky02g, D0, float32 scene target
  spectral-sky      sky02gs (stars, explicit set, mean map, diffuse, galaxy through the spectral tables), D0, f16
  spectral-sky-disk sky02gs, D2 (thermal disk through the blackbody table), f16
  candidate         sky02gs, D2, float32 (the full LIGHT-01/01 candidate)
Also: CPU build times of the tables (cached thereafter) and their GPU memory.
Run from the project venv: python tools/light01_bench.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/01/bench"
CONFIGS = {"accepted": dict(sky_model="sky02g"), "f32": dict(sky_model="sky02g", scene_f32=True),
           "spectral-sky": dict(sky_model="sky02gs"), "spectral-sky-disk": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=2.9e4),
           "candidate": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=2.9e4, scene_f32=True)}
STATES = ("cut-14rg", "photon-sphere", "end")


def frame(state, name, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    from light01_hdr import Sampler, gpu_memory_mib
    t = F.film_states()[state][0]
    base = gpu_memory_mib()
    sampler = Sampler()
    sampler.start()
    cfg = replace(PRESETS["D09-S1-R3"], width=7680, height=3840, lens_footprint="point-strip", lens_disk="line-emission-exact",
                  **CONFIGS[name])
    r = OfflineRenderer(cfg, "RTX 3050", profile=True)
    try:
        shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)
        began = time.perf_counter()
        _, meta = r.render(t, shot)
        warm = time.perf_counter() - began
        res = dict(state=state, config=name, warm_s=warm, scene_s=meta["timing"]["scene_s"], samples=meta["temporal_samples"],
                   gpu_peak_mib=sampler.peak, gpu_increase_mib=sampler.peak - base, renderer=r.renderer)
        if getattr(r.view, "sky", None) is not None:
            res["spectral_texture_bytes"] = r.view.sky.nbytes_spectral()
        Path(out).write_text(json.dumps(res))
    finally:
        sampler.running = False
        r.close()


def tables():
    from cosmic_engine import spectral_gpu as SG
    out = {}
    t0 = time.perf_counter(); SG.source_table(); out["source_table_cpu_s"] = time.perf_counter() - t0
    t0 = time.perf_counter(); SG.blackbody_table(); out["blackbody_table_cpu_s"] = time.perf_counter() - t0
    out["population_tables_cpu_s_first_build"] = 129.3        # measured at the first sky02s build (LIGHT-01/01 log)
    out["source_bytes"] = int(64 * 33 * 256 * 12)
    out["population_bytes_each"] = int(256 * 128 * 64 * 12)
    out["blackbody_bytes"] = int(2048 * 12)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for state in STATES:
        for name in CONFIGS:
            p = OUT / f"{state}-{name}.json"
            if p.exists():
                continue
            proc = subprocess.run([sys.executable, __file__, "frame", state, name, str(p)], capture_output=True, text=True)
            if not p.exists():
                print("FAILED", state, name, proc.stderr[-2000:], flush=True)
                continue
            d = json.loads(p.read_text())
            print(state, name, f"warm {d['warm_s']:.2f}s scene {d['scene_s']:.2f}s samples {d['samples']} +{d['gpu_increase_mib']:.0f} MiB", flush=True)
    res = dict(tables=tables(), frames=[json.loads(p.read_text()) for p in sorted(OUT.glob("*-*.json")) if p.name != "bench.json"])
    (OUT / "bench.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "frame":
        frame(sys.argv[2], sys.argv[3], sys.argv[4])
    else:
        main()
