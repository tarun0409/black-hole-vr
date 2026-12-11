"""LIGHT-01/02 section 26: native 8K frame cost and memory (D09-S1-R3 economical, production schedule, warm, one process
per measurement; the configurations of one state run back to back, the accepted one first and last to expose drift).
Run from the project venv: python tools/light02_bench.py
"""
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/bench"
ORDER = ("accepted", "01", "refined-D2", "refined", "refined-partg", "radiance", "accepted-again")
NAMES = {"accepted": None, "accepted-again": None, "01": "01-D2-29k", "refined-D2": "D2-29k", "refined": "D5-29k", "refined-partg": "D5-29k-partg", "radiance": "D5r-29k"}


def job(state, name, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_hdr import Sampler, gpu_memory_mib
    from light02_render import CONFIGS
    import light01_frequency as F
    base = gpu_memory_mib()
    s = Sampler(); s.start()
    kw = CONFIGS[NAMES[name]] if NAMES[name] else dict(sky_model="sky02g")
    r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], width=7680, height=3840, lens_footprint="point-strip", lens_disk="line-emission-exact", **kw), "RTX 3050", profile=True)
    t = F.film_states()[state][0]
    shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot)
    w = []
    for _ in range(2):
        b = time.perf_counter(); _, m = r.render(t, shot); w.append(time.perf_counter() - b)
    sky = r.view.sky.nbytes_spectral()
    d = dict(state=state, config=name, warm_s=min(w), warm_all=w, scene_s=m["timing"]["scene_s"], samples=m["temporal_samples"], gpu_increase_mib=s.peak - base, sky_table_mib=sum(sky.values()) / 2 ** 20, renderer=r.renderer)
    s.running = False
    r.close()
    Path(out).write_text(json.dumps(d))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        job(*sys.argv[2:])
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        rows = []
        for st in ("cut-14rg", "photon-sphere", "end"):
            for n in ORDER:
                p = OUT / f"{st}-{n}.json"
                if not p.exists():
                    q = subprocess.run([sys.executable, __file__, "job", st, n, str(p)], capture_output=True, text=True)
                    if not p.exists():
                        print("FAILED", st, n, q.stderr[-1500:], flush=True); continue
                d = json.loads(p.read_text()); rows.append(d)
                print(st, n, f"{d['warm_s']:.2f} s, +{d['gpu_increase_mib']:.0f} MiB, sky tables {d['sky_table_mib']:.0f} MiB", flush=True)
        (OUT / "bench.json").write_text(json.dumps(rows, indent=1))
