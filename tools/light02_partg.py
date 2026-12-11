"""LIGHT-01/02 section 22: the per-part g in the renderer. One-sample frames at the 8K pitch (1024 x 1024, 48 degrees) with
the centre ray's g and with the per-part g, against 8 x 8 supersampling, per image order (ring views), bloom-free linear.
Run from the project venv: python tools/light02_partg.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/footprint"


def main():
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light02_render import CONFIGS
    import light01_frequency as F
    L = np.array([0.2126, 0.7152, 0.0722])
    res = {}
    for state, yaw, pitch in (("cut-14rg", 0, 0), ("photon-sphere", 40, 0), ("end", 60, 0)):
        t = F.film_states()[state][0]
        shot = Shot(state, t - 1, t + 1, float(yaw), float(pitch))
        for view in ("order-1", "order-2", "order-3"):
            im = {}
            for lab, kw in (("centre", {}), ("part", dict(disk_part_g=True)), ("reference", dict(disk_part_g=True, spatial_samples=8))):
                r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], **{**dict(width=1024, height=1024, projection="perspective", fov=48.0, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact",
                                            lens_footprint="point-strip", lens_disk="line-emission-exact", ring_view=view), **CONFIGS["D5-16k"], **kw}), "RTX 3050")
                r.render(t, shot); im[lab] = r.scene_linear(t, shot).astype(float) @ L
                r.close()
            ref = im["reference"]
            m = ref > 0.02 * ref.max() if ref.max() > 0 else ref > 1
            if m.sum() < 50:
                continue
            q = {"pixels": int(m.sum())}
            for lab in ("centre", "part"):
                e = np.abs(im[lab][m] / ref[m] - 1)
                q[lab] = dict(p50=float(np.median(e)), p90=float(np.percentile(e, 90)), p99=float(np.percentile(e, 99)), flux=float(im[lab][m].sum() / ref[m].sum() - 1))
            q["centre_vs_part_max"] = float(np.abs(im["centre"][m] / np.maximum(im["part"][m], 1e-12) - 1).max())
            res[f"{state} {view}"] = q
            print(state, view, json.dumps(q), flush=True)
    (OUT / "partg.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
