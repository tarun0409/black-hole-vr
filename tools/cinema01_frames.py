"""CINEMA-01/01: the scene-linear frames every presentation study starts from (preset I5-B, economical lensing, float32).
  layers   4K equirectangular at ten film states: the disk and the sky apart (ring_view; their sum is the image)
  full     8K equirectangular at four states
  crossing the preserved crossing-5+ order alone, 4K, at the horizon and the film's end
  cooler   diagnostic only: I5-C at 9,000 K with a 40 r_g disk (a synthetic I8 case)
Saved as half float (no component exceeds 65,504) with the frame's maximum. Run: python tools/cinema01_frames.py"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/CINEMA-01/01/frames"
STATES = ("distant", "intermediate", "cut-14rg", "close-disk", "strong-field", "photon-sphere", "horizon", "late", "interior", "end")
JOBS = {
    **{f"4k-{s}-{v}": dict(state=s, width=3840, height=1920, ring_view=v) for s in STATES for v in ("disk", "sky")},
    **{f"8k-{s}": dict(state=s, width=7680, height=3840) for s in ("distant", "cut-14rg", "photon-sphere", "end")},
    **{f"4k-{s}-order-5": dict(state=s, width=3840, height=1920, ring_view="order-5+") for s in ("horizon", "end")},
    **{f"4k-{s}-order-{k}": dict(state=s, width=3840, height=1920, ring_view=f"order-{k}") for s in ("cut-14rg", "photon-sphere") for k in (2, 3)},
    **{f"4k-{s}-cooler": dict(state=s, width=3840, height=1920, disk_t_peak=9000.0, disk_outer_radius=40.0) for s in ("distant", "cut-14rg")},
}


def job(name):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    k = dict(JOBS[name]); s = k.pop("state")
    t, ro = F.film_states()[s]
    r = OfflineRenderer(replace(PRESETS["I5-B"], shutter_degrees=0.0, field_reuse="exact", **k), "RTX 3050")
    shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot)
    x = r.scene_linear(t, shot)
    r.close()
    np.save(OUT / f"{name}.npy", x.astype(np.float16))
    (OUT / f"{name}.json").write_text(json.dumps(dict(state=s, film_seconds=t, observer_radius=ro, settings=k, max=float(x.max()), min=float(x.min()), finite=bool(np.isfinite(x).all()), renderer=r.renderer)))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        job(sys.argv[2])
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        for n in JOBS:
            if not (OUT / f"{n}.json").exists():
                q = subprocess.run([sys.executable, __file__, "job", n], capture_output=True, text=True)
                print(n, "ok" if (OUT / f"{n}.json").exists() else "FAILED " + q.stderr[-900:], flush=True)
