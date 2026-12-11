"""CINEMA-01/01 section 18: light of the disk beyond its outer edge. The disk layer alone (ring_view=disk, float32, one
sample) at three states, without and with disk_edge_exact. A pixel counts as outside when its disk light is below 1e-6 of
the disk's median but not zero. Run: python tools/cinema01_leak.py"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/CINEMA-01/01/leak"


def job(exact):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    r = OfflineRenderer(replace(PRESETS["I5-B"], width=3840, height=1920, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact", ring_view="disk", disk_edge_exact=bool(int(exact))), "RTX 3050")
    for s in ("distant", "cut-14rg", "photon-sphere"):
        t = F.film_states()[s][0]; shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
        r.render(t, shot); np.save(OUT / f"{s}-{exact}.npy", r.scene_linear(t, shot))
    r.close()


if __name__ == "__main__":
    if len(sys.argv) > 1:
        job(sys.argv[2])
    else:
        OUT.mkdir(parents=True, exist_ok=True)
        res = {}
        for e in "01":
            q = subprocess.run([sys.executable, __file__, "job", e], capture_output=True, text=True)
            assert q.returncode == 0, q.stderr[-1500:]
        for s in ("distant", "cut-14rg", "photon-sphere"):
            a, b = (np.load(OUT / f"{s}-{e}.npy").astype(float).max(-1) for e in "01")
            med = np.median(a[a > 0.01]); f = lambda x: (x > 0) & (x < 1e-6 * med)
            row = dict(disk_median=float(med), residue_pixels=int(f(a).sum()), residue_median=float(np.median(a[f(a)])) if f(a).any() else 0.0, residue_max=float(a[f(a)].max()) if f(a).any() else 0.0, residue_pixels_exact=int(f(b).sum()),
                       changed_pixels=int((a != b).sum()), removed_above_1e3=int(((a - b) > 1e-3).sum()), removed_above_1e5=int(((a - b) > 1e-5).sum()), added_max=float((b - a).max()), largest_change=float(np.abs(a - b).max()), largest_relative_change_on_disk=float((np.abs(a - b) / np.maximum(a, 1e-30))[a > 1e-3].max()))
            res[s] = row; print(s, row)
        (OUT / "leak.json").write_text(json.dumps(res, indent=1))
        for p in OUT.glob("*.npy"):
            p.unlink()
