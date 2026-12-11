"""LIGHT-01/03 sections 5, 7: the consolidated material in the renderer. 512 x 512, 24 degrees (the 8K pitch), one image
order at a time, against 8 x 8 supersampling of the same model: light, pixel brightness and pixel colour.
Run from the project venv: python tools/light03_filter.py"""
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/03/filter"
V1 = dict(disk_radiance_version=1, disk_flux_limit=0.0)
MODELS = {"I5-B": {}, "I5-C": dict(disk_t_peak=16434.0), "D2 B": dict(disk_flux_power=1.0, disk_flux_limit=0.0), "D1 B": dict(disk_spectral="D1", disk_flux_power=1.0, disk_flux_limit=0.0),
          "I5-B f_col": dict(disk_spectral="D3", disk_fcol=-1.0), "D5 02 B": V1, "D5 02 C": dict(V1, disk_t_peak=16434.0), "D5 unbounded C": dict(disk_flux_limit=0.0, disk_t_peak=16434.0)}
VIEWS = [("cut-14rg", 0, "order-1"), ("cut-14rg", 0, "order-2"), ("photon-sphere", 40, "order-1"), ("photon-sphere", 40, "order-2"), ("end", 60, "order-1"), ("end", 60, "order-2")]


def job(model, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import spectral as S
    import light01_frequency as F
    L, res = S.SRGB_TO_XYZ[1], {}
    for state, yaw, view in VIEWS:
        t = F.film_states()[state][0]
        shot = Shot(state, t - 1, t + 1, float(yaw), 0.0)
        im = {}
        for n in (1, 2, 8):
            r = OfflineRenderer(replace(PRESETS["I5-B"], **{**dict(width=512, height=512, projection="perspective", fov=24.0, spatial_samples=n, shutter_degrees=0.0, field_reuse="exact", ring_view=view), **MODELS[model]}), "RTX 3050")
            r.render(t, shot); im[n] = r.scene_linear(t, shot).astype(np.float32)
            r.close()
        np.save(OUT / f"{model.replace(' ', '_')}-{state}-{view}.npy", im[2])
        ref = im[8].astype(float)
        y = ref @ L
        m = y > 0.02 * y.max()
        for n in (1, 2):
            x = im[n].astype(float); e = np.abs((x @ L)[m] / y[m] - 1)
            lit = m & (x @ L > 0.2 * y)
            du = S.delta_uv(x[lit] @ S.SRGB_TO_XYZ.T, ref[lit] @ S.SRGB_TO_XYZ.T)
            res[f"{state} {view} {n}x{n}"] = dict(light=float((x @ L)[m].sum() / y[m].sum() - 1), p50=float(np.median(e)), p90=float(np.percentile(e, 90)), duv_p50=float(np.median(du)), duv_p95=float(np.percentile(du, 95)), finite=bool(np.isfinite(x).all()))
    Path(out).write_text(json.dumps(res))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for m in MODELS:
        p = OUT / f"{m.replace(' ', '_')}.json"
        if not p.exists():
            q = subprocess.run([sys.executable, __file__, "job", m, str(p)], capture_output=True, text=True)
            if not p.exists():
                print("FAILED", m, q.stderr[-2500:], flush=True); continue
        res[m] = json.loads(p.read_text())
        for k, v in res[m].items():
            print(m, "|", k, " ".join(f"{a} {b:+.4f}" for a, b in v.items() if a != "finite"), "" if v["finite"] else "NONFINITE", flush=True)
    (OUT / "filter.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    job(*sys.argv[2:]) if len(sys.argv) > 1 else main()
