"""SKY-01/01 section 16: cost and memory of the population-model sky.

  build      model generation (CPU, cached thereafter), asset build from the cached model, texture upload
  memory     GPU memory of the sky textures (sizes) and nvidia-smi before/after; host peak working set
  sky only   catalogue-sky GPU time at 4096 and 8192 equirectangular (stars, all components)
  frames     8K equirectangular economical frames (D09-S1-R3, point-strip + line-emission-exact, production shutter and
             schedule), S0 against SKY-01, at 14 r_g (4 samples) and the photon-sphere vicinity (16 samples), warm
One process per measurement. Run from the project venv: python tools/sky01_bench.py
"""
from dataclasses import replace
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/01/bench"


def frame(name, sky):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    from ring03_bench import gpu_memory_mib, peak_working_set_mib
    t = states()[name]
    cfg = replace(PRESETS["D09-S1-R3"], width=7680, height=3840, lens_footprint="point-strip", lens_disk="line-emission-exact", sky_model=sky)
    began = time.perf_counter()
    r = OfflineRenderer(cfg, "RTX 3050")
    init = time.perf_counter() - began
    try:
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        began = time.perf_counter(); r.render(t, shot); cold = time.perf_counter() - began
        began = time.perf_counter(); _, meta = r.render(t, shot); warm = time.perf_counter() - began
        out = dict(init_s=init, cold_s=cold, warm_s=warm, samples=meta["temporal_samples"], scene_s=meta["timing"]["scene_s"],
                   gpu_mib=gpu_memory_mib(), peak_working_set_mib=peak_working_set_mib(), renderer=meta["renderer"])
        (OUT / f"frame-{name}-{sky}.json").write_text(json.dumps(out, indent=1))
        print(name, sky, json.dumps(out), flush=True)
    finally:
        r.close()


def sky_only():
    import numpy as np
    from cosmic_engine import sky_catalogue as SC
    import sky01_gpu as G
    from ring03_bench import gpu_memory_mib
    began = time.perf_counter(); assets = SC.build(); build = time.perf_counter() - began
    idle = gpu_memory_mib()
    sky = G.CatalogueSky(assets, (4096, 2048))
    after = gpu_memory_mib()
    out = dict(asset_build_from_cache_s=build, upload_s=sky.upload_s, gpu_mib_before=idle, gpu_mib_after_upload=after,
               texture_bytes=dict(star_records=int(assets.pos.nbytes + assets.rgb.nbytes), cells=int(assets.cells.nbytes),
                                  diffuse_cube_f16_with_mips=int(assets.diffuse.size // 3 * 4 * 2 * 4 / 3),
                                  mean_cube_f16_with_mips=int(assets.mean.size // 3 * 4 * 2 * 4 / 3)),
               stats=assets.stats)
    try:
        for w in (4096, 8192):
            sky.resize((w, w // 2))
            times = {}
            for comp, name in ((1, "stars"), (0, "all")):
                sky.render(comp)
                ts = [sky.render(comp)[1] for _ in range(3)]
                times[name] = min(ts)
            out[f"gpu_s_{w}"] = times
    finally:
        sky.close()
    (OUT / "sky-only.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out), flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, __file__, "--sky-only"], check=True)
    for name in ("cut-14rg", "photon-sphere"):
        for sky in ("s0", "sky01"):
            if not (OUT / f"frame-{name}-{sky}.json").exists():
                subprocess.run([sys.executable, __file__, "--frame", name, sky], check=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--frame":
        frame(sys.argv[2], sys.argv[3])
    elif len(sys.argv) > 1 and sys.argv[1] == "--sky-only":
        sky_only()
    else:
        main()
