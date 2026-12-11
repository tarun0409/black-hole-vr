"""LIGHT-01/02 shared render sets (sections 18-21, 24): one process per configuration, float32 scene, one sample, shutter 0,
economical lensing; scene-linear arrays (float16), presented frames and metadata under renders/refinements/LIGHT-01/02/views.

Views are (film state, yaw, pitch, kind): crop = 1024 x 1024 at 48 degrees (the 8K pixel pitch), wide = 1024 x 1024 at 90
degrees (ordinary viewing scale), overview = 2048 x 1024 equirectangular.
Run from the project venv: python tools/light02_render.py <set> [<set> ...]
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/02/views"
TEMPS = {"16k": 16434.0, "29k": 29225.0, "70k": 70222.0}                 # scenarios C, B, A
BASE = dict(sky_model="sky02ga", scene_f32=True)


def material(model, temp, **kw):
    return dict(BASE, disk_spectral=model, disk_t_peak=TEMPS[temp], **kw)


CONFIGS = {"D0-legacy": dict(sky_model="sky02g", scene_f32=True), "D0": dict(BASE), "01-D2-29k": dict(sky_model="sky02gs", scene_f32=True, disk_spectral="D2", disk_t_peak=2.9e4)}
for t in TEMPS:
    CONFIGS |= {f"D1-{t}": material("D1", t), f"D2-{t}": material("D2", t), f"D3-{t}": material("D3", t, disk_fcol=-1.0),
                f"D2L-{t}": material("D2", t, disk_limb=True), f"D5-{t}": material("D2", t, disk_limb=True, disk_flux_power=2.0),
                f"D5h-{t}": material("D2", t, disk_limb=True, disk_flux_power=1.5)}
for inc in (0, 45, 68, 85):
    for m, kw in (("D0", {}), ("D2L-29k", dict(disk_limb=True)), ("D2-29k", {}), ("D5-29k", dict(disk_limb=True, disk_flux_power=2.0))):
        c = dict(BASE) if m == "D0" else material("D2", "29k", **kw)
        CONFIGS[f"inc{inc}-{m}"] = dict(c, disk_inclination=float(inc))
    CONFIGS[f"inc{inc}-D2-g1"] = dict(material("D2", "29k", disk_g_mode=1), disk_inclination=float(inc))
CONFIGS["D5-29k-partg"] = material("D2", "29k", disk_limb=True, disk_flux_power=2.0, disk_part_g=True)
for t in ("16k", "29k"):                                                # the recommended candidates: the material filtered as radiance
    CONFIGS[f"D5r-{t}"] = material("D2", t, disk_limb=True, disk_flux_power=2.0, disk_part_g=True, disk_radiance_filter=True)
CONFIGS["D2r-16k"] = material("D2", "16k", disk_radiance_filter=True)
CLOSE = ("close-disk", 0, -38)
MAT_VIEWS = [("cut-14rg", 0, 0, "crop"), (*CLOSE, "crop"), ("cut-14rg", 0, -15, "wide"), ("photon-sphere", 48, 4, "crop")]
SKY_VIEWS = [(s, 0, 0, "overview") for s in ("distant", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior", "end")]
SETS = {
    "materials": (["D0-legacy", "D0"] + [f"{m}-{t}" for t in TEMPS for m in ("D1", "D2", "D3", "D2L", "D5h", "D5")], MAT_VIEWS),
    "sky": (["D0-legacy", "01-D2-29k", "D2-29k", "D5-29k", "D5-16k"], SKY_VIEWS),
    "inclination": ([c for c in CONFIGS if c.startswith("inc")], [("cut-14rg", 0, 0, "overview"), ("cut-14rg", 0, 0, "crop")]),
}
KINDS = {"crop": ("perspective", 1024, 1024, 48.0), "wide": ("perspective", 1024, 1024, 90.0), "overview": ("equirectangular", 2048, 1024, 65.0)}


def stem(name, v):
    return f"{name}__{v[0]}_y{v[1]:g}_p{v[2]:g}__{v[3]}"


def job(name, which):
    from PIL import Image
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    from light01_compare import present
    st = F.film_states()
    for kind, (proj, w, h, fov) in KINDS.items():
        todo = [v for v in SETS[which][1] if v[3] == kind and not (OUT / (stem(name, v) + ".json")).exists()]
        if not todo:
            continue
        r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], width=w, height=h, projection=proj, fov=fov, spatial_samples=1, shutter_degrees=0.0,
                                    field_reuse="exact", lens_footprint="point-strip", lens_disk="line-emission-exact", **CONFIGS[name]), "RTX 3050")
        try:
            for v in todo:
                t = st[v[0]][0]
                shot = Shot(v[0], t - 1, t + 1, float(v[1]), float(v[2]))
                r.render(t, shot)
                lin = r.scene_linear(t, shot)
                al = np.frombuffer(r.accum.read(alignment=1), np.float32)[3::4]
                p = OUT / stem(name, v)
                Image.fromarray(present(r, 0.16)).save(f"{p}.png")
                Image.fromarray(present(r, 0.0)).save(f"{p}-nobloom.png")
                np.save(f"{p}.npy", lin.astype(np.float16))
                Path(f"{p}.json").write_text(json.dumps(dict(config=name, view=v, film_seconds=t, observer_radius=st[v[0]][1], settings=CONFIGS[name], finite=bool(np.isfinite(lin).all()),
                                                             max=float(lin.max()), min=float(lin.min()), out_of_domain=int((al > 1000).sum()), renderer=r.renderer)))
        finally:
            r.close()


def main(sets):
    OUT.mkdir(parents=True, exist_ok=True)
    for which in sets:
        for name in SETS[which][0]:
            q = subprocess.run([sys.executable, __file__, "job", name, which], capture_output=True, text=True)
            print(which, name, "ok" if q.returncode == 0 else "FAILED " + q.stderr[-1500:], flush=True)


if __name__ == "__main__":
    job(sys.argv[2], sys.argv[3]) if sys.argv[1] == "job" else main(sys.argv[1:])
