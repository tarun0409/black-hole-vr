"""LIGHT-01/03 sections 3, 17: the frozen LIGHT-01/02 configurations and the final I5 reference.

  record NAME   writes tools/data/light02_freeze/NAME.json: per configuration the RenderConfig, its digest and the SHA-256
                of the scene-linear float32 frame (1024 x 512 equirectangular, one sample, economical lensing) at three
                film states; hashes of every spectral asset, the material's settings and norms, and display transforms.
  verify NAME   renders them again and compares, bit-exact.
NAME: light02 (as accepted at b2763f7) or i5 (the final configurations). Run from the project venv.
"""
from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
DIR = ROOT / "tools/data/light02_freeze"
STATES = ("cut-14rg", "photon-sphere", "end")
SKY = dict(sky_model="sky02ga", scene_f32=True)
FIELD = dict(disk_limb=True, disk_flux_power=2.0, disk_part_g=True)
FINAL = dict(FIELD, disk_radiance_filter=True)
TH = dict(SKY, disk_spectral="D2")
LIGHT02 = {
    "D0-legacy": dict(sky_model="sky02g"),
    "D0-refined-sky": dict(SKY),
    "01-D2": dict(sky_model="sky02gs", scene_f32=True, disk_spectral="D2", disk_t_peak=2.9e4),
    "D2-B": dict(TH, disk_t_peak=29225.0),
    "D5-B": dict(TH, disk_t_peak=29225.0, **FINAL),
    "D5-C": dict(TH, disk_t_peak=16434.0, **FINAL),
    "D5field-B": dict(TH, disk_t_peak=29225.0, **FIELD),
    "D5-B-half-float": dict(TH, disk_t_peak=29225.0, **{**FINAL, "scene_f32": False}),
}


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def configs(name):
    from cosmic_engine.offline import PRESETS
    small = dict(width=1024, height=512, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact")
    if name == "i5":
        return {n: replace(PRESETS[n], **small) for n in ("I5-B", "I5-C")}
    return {n: replace(PRESETS["D09-S1-R3"], **small, lens_footprint="point-strip", lens_disk="line-emission-exact", **c) for n, c in LIGHT02.items()}


def frames(c):
    from cosmic_engine.offline import OfflineRenderer, Shot
    from light02_display import show
    import light01_frequency as F
    r = OfflineRenderer(c, "RTX 3050")
    out = {}
    try:
        for state in STATES:
            t = F.film_states()[state][0]
            shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
            r.render(t, shot)
            x = r.scene_linear(t, shot)
            out[state] = sha(x)
            if state == "cut-14rg":
                out["display (accepted, bloom off)"] = sha(show(r, x.astype(np.float64), 0.0))
        rad = r.flow.radiance
        extra = dict(split_norm=list(map(float, r.flow.split_norm)), flow_parameters=list(map(float, r.flow.settings.parameters)),
                     radiance_norm=None if rad is None else float(np.ravel(rad.norm)[0]), gl_renderer=r.renderer)
    finally:
        r.close()
    return out, extra


def assets():
    from cosmic_engine import atmospheres as AT, sky_catalogue as SC, spectral as S, spectral_gpu as SG, spectral_sky as Q
    a = SC.build(SC.preset("sky02ga"))
    return dict(atmosphere_library=hashlib.sha256(AT.LIBRARY.read_bytes()).hexdigest(), cie_md5=hashlib.md5(S.CIE_TABLE.read_bytes()).hexdigest(),
                **{f"spectral_{k}": sha(v) for k, v in sorted(a.spectral.items()) if isinstance(v, np.ndarray)},
                records_packed=sha(a.rgb[..., 3]), bright_packed=sha(a.bright[1][..., 3]), blackbody_table=sha(SG.cached("blackbody-v1", lambda: SG.blackbody_table()[0])),
                disk_profile=sha(SG.temperature_profile()[0]), sky_key=SC.preset("sky02ga").key(), extinction=Q.LAW, floors=AT.T_FLOOR.tolist(),
                table_shape=[3 * Q.N_T + 3, Q.N_A, Q.N_G], basis_functions=Q.K, map_face=Q.FACE)


def main(mode, name):
    path = DIR / f"{name}.json"
    rec = dict(assets=assets(), states=list(STATES), configs={})
    for n, c in configs(name).items():
        f, extra = frames(c)
        rec["configs"][n] = dict(digest=c.digest(), frames=f, material=extra, settings=asdict(c))
        print(n, c.digest(), {k: v[:10] for k, v in f.items()}, flush=True)
    rec = json.loads(json.dumps(rec))
    if mode == "record":
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((json.dumps(rec, indent=1) + "\n").encode())
        return 0
    want = json.loads(path.read_text())
    bad = [f"asset {k}" for k, v in want["assets"].items() if rec["assets"].get(k) != v]
    for n, w in want["configs"].items():
        bad += [f"{n} {k}" for k in w["frames"] if rec["configs"][n]["frames"][k] != w["frames"][k]]
        bad += [f"{n} digest"] if rec["configs"][n]["digest"] != w["digest"] else []
    print(f"{name} freeze: " + ("reproduced exactly" if not bad else "DIFFERS: " + ", ".join(bad)), flush=True)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
