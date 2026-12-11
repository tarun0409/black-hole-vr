"""CINEMA-01/02: the few scene-linear frames CINEMA-01/01 did not store: I5-C at two states, I5-B nearly edge-on (a diagnostic
disk orientation, 85 degrees), 8K frames at the horizon and close to the disk. Run: python tools/cinema02_frames.py"""
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/CINEMA-01/02/frames"
JOBS = {"I5-C-cut-14rg": ("I5-C", "cut-14rg", {}), "I5-C-close-disk": ("I5-C", "close-disk", {}), "edge-on-cut-14rg": ("I5-B", "cut-14rg", dict(disk_inclination=85.0)),
        "8k-horizon": ("I5-B", "horizon", dict(width=7680, height=3840)), "8k-close-disk": ("I5-B", "close-disk", dict(width=7680, height=3840))}


def job(n):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    preset, s, k = JOBS[n]
    r = OfflineRenderer(replace(PRESETS[preset], **{**dict(width=3840, height=1920, shutter_degrees=0.0, field_reuse="exact", disk_edge_exact=True), **k}), "RTX 3050")
    t = F.film_states()[s][0]; shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
    r.render(t, shot); x = r.scene_linear(t, shot); r.close()
    assert np.isfinite(x).all() and x.max() < 65000
    np.save(OUT / f"{n}.npy", x.astype(np.float16)); print("OK", n, x.max())


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) > 1:
        job(sys.argv[2])
    else:
        for n in JOBS:
            if not (OUT / f"{n}.npy").exists():
                q = subprocess.run([sys.executable, __file__, "job", n], capture_output=True, text=True); print([l for l in q.stdout.splitlines() if l.startswith("OK")] or q.stderr[-900:], flush=True)
