"""SKY-01/03 section 10: performance of the significant-star candidates, with the production sample schedule.

Candidates (sky02g gain throughout; one process per measurement; warm = the frame rendered again in the same process):
  mean only        capacity 0: SKY-01/01's mean fallback with the sky02 catalogue
  exact 1024       reduced-capacity hybrid
  exact 4096       the accepted quality reference
  exact 16384      deeper explicit set (the capacity study's reference)
  p1 4096 eps 0.1  experiment P1 (significance-gated walk)
  p1 16384 eps 0.1
Frames: D09-S1-R3 economical (point-strip + line-emission-exact), production shutter, schedule and adaptive field reuse
(as SKY-01/02's 8K benchmark), equirectangular at 1920 x 960 (all candidates) and at 7680 x 3840 (mean only, exact
4096, exact 16384), photon-sphere vicinity (16 temporal samples) and 14 r_g (4). Sky-only GPU time (catalogue harness,
8192 x 4096, all components) per candidate, and texture memory.
Run from the project venv: python tools/sky03_bench.py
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
OUT = ROOT / "renders/refinements/SKY-01/03/bench"
CANDS = {"mean only": (0, 0.0), "exact 1024": (1024, 0.0), "exact 4096": (4096, 0.0), "exact 16384": (16384, 0.0),
         "p1 4096 eps 0.1": (4096, 0.1), "p1 16384 eps 0.1": (16384, 0.1)}


def assets(cap, eps):
    from cosmic_engine import sky_catalogue as SC
    sky = "sky02p" if eps > 0 else "sky02g"
    st = replace(SC.preset(sky), bright_n=int(cap), significance=float(eps))
    return sky, SC.build(st)


def frame(state, cand, width, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    from ring03_bench import gpu_memory_mib
    cap, eps = CANDS[cand]
    sky, a = assets(cap, eps)
    t = states()[state]
    cfg = replace(PRESETS["D09-S1-R3"], width=width, height=width // 2, lens_footprint="point-strip", lens_disk="line-emission-exact", sky_model=sky)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        r.view.sky.release()
        r.view.sky = a.upload(r.ctx)
        shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
        r.render(t, shot)
        began = time.perf_counter(); _, meta = r.render(t, shot); warm = time.perf_counter() - began
        Path(out).write_text(json.dumps(dict(warm_s=warm, samples=meta["temporal_samples"], scene_s=meta["timing"]["scene_s"],
                                             gpu_mib=gpu_memory_mib(), renderer=meta["renderer"])))
    finally:
        r.close()


def sky_only(out):
    import sky01_gpu as G
    res = {}
    for cand, (cap, eps) in CANDS.items():
        sky, a = assets(cap, eps)
        defines = G.SKY02_DEFINES + ("#define SKY_SIGNIFICANCE\n" if eps > 0 else "")
        s = G.CatalogueSky(a, (8192, 4096), defines=defines)
        try:
            s.render(0)
            res[cand] = dict(gpu_ms_8192=1e3 * min(s.render(0)[1] for _ in range(3)),
                             texture_bytes={k: int(t.size[0] * t.size[1] * t.components * int(t.dtype[1:]) * (6 if "Cube" in type(t).__name__ else 1))
                                            for k, t in a.textures.items()})
        finally:
            s.close()
        print("sky-only", cand, json.dumps(res[cand])[:300], flush=True)
    Path(out).write_text(json.dumps(res, indent=1))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / "sky-only.json"
    if not p.exists():
        subprocess.run([sys.executable, __file__, "--sky-only", str(p)], check=True)
    result = dict(sky_only=json.loads(p.read_text()))
    jobs = [(s, c, 1920) for s in ("photon-sphere", "cut-14rg") for c in CANDS]
    jobs += [(s, c, 7680) for s in ("photon-sphere", "cut-14rg") for c in ("mean only", "exact 4096", "exact 16384")]
    for state, cand, width in jobs:
        q = OUT / f"frame-{state}-{width}-{cand.replace(' ', '_')}.json"
        if not q.exists():
            subprocess.run([sys.executable, __file__, "--frame", state, cand, str(width), str(q)], check=True)
        e = json.loads(q.read_text())
        result[f"{state} {width} {cand}"] = e
        print(state, width, cand, round(e["warm_s"], 3), e["samples"], flush=True)
    (OUT / "bench.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--frame":
        frame(sys.argv[2], sys.argv[3], int(sys.argv[4]), sys.argv[5])
    elif len(sys.argv) > 1 and sys.argv[1] == "--sky-only":
        sky_only(sys.argv[2])
    else:
        main()
