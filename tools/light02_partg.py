"""LIGHT-01/02 section 22: the disk footprint in the renderer. Frames at the 8K pitch (512 x 512, 24 degrees), one image
order at a time, against 8 x 8 supersampling of the same model: D0 (the accepted material: the geometry's own error), D5 with
the field filtered (centre g; g per part) and D5 filtered as radiance (disk_radiance_filter). 1 and 2 x 2 spatial samples.
Run from the project venv: python tools/light02_partg.py
"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/footprint/partg"
MODELS = {"D0": ("D0-legacy", {}), "field, centre g": ("D5field-16k", {}), "field, part g": ("D5field-16k", dict(disk_part_g=True)), "radiance, part g": ("D5-16k", {})}


def job(state, yaw, view, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light02_render import CONFIGS
    import light01_frequency as F
    L = np.array([0.2126, 0.7152, 0.0722])
    t = F.film_states()[state][0]
    shot = Shot(state, t - 1, t + 1, float(yaw), 0.0)
    im = {}

    def render(name, n, kw):
        r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], **{**dict(width=512, height=512, projection="perspective", fov=24.0, spatial_samples=n, shutter_degrees=0.0, field_reuse="exact",
                                    lens_footprint="point-strip", lens_disk="line-emission-exact", ring_view=view), **CONFIGS[name], **kw}), "RTX 3050")
        r.render(t, shot); x = r.scene_linear(t, shot).astype(float) @ L
        r.close()
        return x
    refs = {"D0": render("D0-legacy", 8, {}), "D5": render("D5-16k", 8, {})}
    res = {}
    for lab, (name, kw) in MODELS.items():
        ref = refs["D0" if lab == "D0" else "D5"]
        m = ref > 0.02 * ref.max()
        if m.sum() < 50:
            continue
        for n in (1, 2):
            x = render(name, n, kw)
            e = np.abs(x[m] / ref[m] - 1)
            res[f"{lab} | {n}x{n}"] = dict(pixels=int(m.sum()), p50=float(np.median(e)), p90=float(np.percentile(e, 90)), p99=float(np.percentile(e, 99)), light=float(x[m].sum() / ref[m].sum() - 1))
    Path(out).write_text(json.dumps(res))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for state, yaw in (("cut-14rg", 0), ("photon-sphere", 40), ("end", 60)):
        for view in ("order-1", "order-2", "order-3"):
            p = OUT / f"{state}-{view}.json"
            if not p.exists():
                q = subprocess.run([sys.executable, __file__, "job", state, str(yaw), view, str(p)], capture_output=True, text=True)
                if not p.exists():
                    print("FAILED", p.name, q.stderr[-1500:], flush=True); continue
            res[f"{state} {view}"] = d = json.loads(p.read_text())
            for k, v in d.items():
                print(state, view, k, *(f"{a} {b:.3f}" for a, b in v.items() if a != "pixels"), flush=True)
    (OUT.parent / "partg.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    job(*sys.argv[2:]) if len(sys.argv) > 1 else main()
