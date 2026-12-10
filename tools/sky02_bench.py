"""SKY-01/02 section 20: cost and memory of the sky02 additions.

  sky only   catalogue-sky GPU time (best of 3, after a warm-up) at 4096 and 8192 equirectangular, all components, for
             the control (sky01 assets and shaders) and sky02 assets with the shader features switched on one at a time:
             base (accounting v2 assets only), + SKY_GALAXY_V2, + SKY_BRIGHT, + SKY_GAIN (all = the sky02 shaders)
  memory     texture bytes of the sky02 assets (records, cells, cubes, bright index); asset build from the cache
  frames     8K equirectangular economical frames (D09-S1-R3, point-strip + line-emission-exact, production shutter and
             schedule), s0, sky01, sky02 and sky02g at 14 r_g and the photon-sphere vicinity, warm
One process per measurement. Run from the project venv: python tools/sky02_bench.py
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/02/bench"
FEATURES = {"sky01 control": None, "sky02 base": "", "+ galaxy v2": "#define SKY_GALAXY_V2\n",
            "+ bright hybrid": "#define SKY_GALAXY_V2\n#define SKY_BRIGHT\n",
            "+ gain (all)": "#define SKY_PARENT_PSF\n#define SKY_GALAXY_V2\n#define SKY_BRIGHT\n#define SKY_GAIN\n"}


def sky_only():
    from cosmic_engine import sky_catalogue as SC
    import sky01_gpu as G
    from ring03_bench import gpu_memory_mib
    out = {}
    began = time.perf_counter(); a2 = SC.build(SC.preset("sky02")); out["asset_build_from_cache_s"] = time.perf_counter() - began
    a1 = SC.build(SC.preset("sky01"))
    out["texture_bytes"] = dict(star_records=int(a2.pos.nbytes + a2.rgb.nbytes), cells=int(a2.cells.nbytes),
                                diffuse_cube_f16_with_mips=int(a2.diffuse.size // 3 * 4 * 2 * 4 / 3),
                                mean_cube_f16_with_mips=int(a2.mean.size // 3 * 4 * 2 * 4 / 3))
    for name, defines in FEATURES.items():
        idle = gpu_memory_mib()
        try:
            sky = G.CatalogueSky(a1 if defines is None else a2, (4096, 2048), **({} if defines is None else dict(defines=defines)))
        except Exception as e:                                   # a feature subset the shaders cannot compile
            out[name] = dict(error=str(e)[:200]); continue
        try:
            row = dict(gpu_mib_after_upload_minus_idle=gpu_memory_mib() - idle)
            if defines is not None:
                tex = (a2.textures if hasattr(a2, "textures") else {})
                # Base level only (mip chains add a third); cube maps have six faces.
                row["uploaded_texture_bytes"] = {k: int(t.width * t.height * t.components * int(t.dtype[1:]) * (6 if "Cube" in type(t).__name__ else 1))
                                                 for k, t in tex.items() if hasattr(t, "width")}
            for w in (4096, 8192):
                sky.resize((w, w // 2))
                sky.render(0)
                row[f"gpu_ms_{w}"] = 1e3 * min(sky.render(0)[1] for _ in range(3))
            out[name] = row
            print(name, json.dumps(row), flush=True)
        finally:
            sky.close()
    (OUT / "sky-only.json").write_text(json.dumps(out, indent=1))


def frame(name, sky):
    from dataclasses import replace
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


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    subprocess.run([sys.executable, __file__, "--sky-only"], check=True)
    for name in ("cut-14rg", "photon-sphere"):
        for sky in ("s0", "sky01", "sky02", "sky02g"):
            if not (OUT / f"frame-{name}-{sky}.json").exists():
                subprocess.run([sys.executable, __file__, "--frame", name, sky], check=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--frame":
        frame(sys.argv[2], sys.argv[3])
    elif len(sys.argv) > 1 and sys.argv[1] == "--sky-only":
        sky_only()
    else:
        main()
