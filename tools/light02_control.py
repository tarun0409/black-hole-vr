"""LIGHT-01/02 section 4: the frozen LIGHT-01/01 configurations.

  record   writes tools/data/light01_freeze/freeze.json: per configuration the RenderConfig, its digest and the SHA-256
           of the scene-linear float32 frame (1024 x 512 equirectangular, one sample, economical lensing) at three film
           states; hashes of every spectral asset; generation parameters; source references.
  verify   renders them again and compares (bit-exact); asset hashes are recomputed from the cache, or from scratch with
           --rebuild (a fresh build of the source and blackbody tables; the population tables take about 2 minutes).
Run from the project venv: python tools/light02_control.py record|verify [--rebuild] [config ...]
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
REC = ROOT / "tools/data/light01_freeze/freeze.json"
STATES = ("cut-14rg", "photon-sphere", "end")
B = dict(sky_model="sky02gs", scene_f32=True)
CONFIGS = {
    "legacy": dict(sky_model="sky02g"),
    "legacy-f32": dict(sky_model="sky02g", scene_f32=True),
    "legacy-uncapped": dict(sky_model="sky02g", scene_f32=True, legacy_g_cap=1e30),
    "spectral-D0": dict(**B),
    "spectral-D1": dict(**B, disk_spectral="D1", disk_t_peak=2.9e4),
    "spectral-D2": dict(**B, disk_spectral="D2", disk_t_peak=2.9e4),
    "spectral-D3": dict(**B, disk_spectral="D3", disk_t_peak=2.9e4, disk_fcol=1.7),
    "spectral-D2-16k": dict(**B, disk_spectral="D2", disk_t_peak=1.64e4),
    "spectral-D2-70k": dict(**B, disk_spectral="D2", disk_t_peak=7.0e4),
    "spectral-D2-capped": dict(**B, disk_spectral="D2", disk_t_peak=2.9e4, spectral_g_cap=4.0),
    "spectral-D2-radiometric": dict(sky_model="sky02s", scene_f32=True, disk_spectral="D2", disk_t_peak=2.9e4),
}


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def config(name):
    from cosmic_engine.offline import PRESETS
    return replace(PRESETS["D09-S1-R3"], width=1024, height=512, spatial_samples=1, shutter_degrees=0.0, field_reuse="exact",
                   lens_footprint="point-strip", lens_disk="line-emission-exact", **CONFIGS[name])


def frames(name):
    from cosmic_engine.offline import OfflineRenderer, Shot
    import light01_frequency as F
    r = OfflineRenderer(config(name), "RTX 3050")
    out = {}
    try:
        for state in STATES:
            t = F.film_states()[state][0]
            shot = Shot(state, t - 1, t + 1, 0.0, 0.0)
            r.render(t, shot)
            out[state] = sha(r.scene_linear(t, shot))
    finally:
        r.close()
    return out


def assets(rebuild=False):
    from cosmic_engine import sky_catalogue as SC, spectral as S, spectral_gpu as SG
    a = SC.build(SC.preset("sky02gs"))
    source = SG.source_table((64, 33, 256))[0] if rebuild else a.spectral["source"]
    bb = SG.blackbody_table()[0] if rebuild else SG.cached("blackbody-v1", lambda: SG.blackbody_table()[0])
    return dict(source_table=sha(source), blackbody_table=sha(bb), population_diffuse=sha(a.spectral["diffuse"]),
                population_mean=sha(a.spectral["mean"]), records_packed=sha(a.rgb[..., 3]), bright_packed=sha(a.bright[1][..., 3]),
                disk_profile=sha(SG.temperature_profile()[0]), cie_md5=hashlib.md5(S.CIE_TABLE.read_bytes()).hexdigest(),
                galaxy=[list(map(float, g)) for g in a.spectral["galaxy"]], cache_key=SC.preset("sky02gs").key())


def main(mode, args):
    rebuild = "--rebuild" in args
    names = [a for a in args if not a.startswith("--")] or list(CONFIGS)
    if mode == "record":
        from cosmic_engine import spectral_gpu as SG
        rec = dict(baseline_commit="d1006fc", renderer_required="RTX 3050", states=list(STATES), assets=assets(),
                   parameters=dict(T_RANGE=SG.T_RANGE, A_RANGE=SG.A_RANGE, G_RANGE=SG.G_RANGE, SOURCE_SHAPE=[64, 33, 256],
                                   POP_SHAPE=[256, 128, 64], BB_RANGE=SG.BB_RANGE, BB_SAMPLES=SG.BB_SAMPLES, extinction="CCM89 + O'Donnell 1994, R_V 3.1",
                                   source_spectrum="blackbody", profile="Page-Thorne, zero torque at 6"),
                   references="docs/LIGHT-01-01.md section 2", configs={})
        for n in names:
            c = config(n)
            rec["configs"][n] = dict(settings=asdict(c), digest=c.digest(), frames=frames(n))
            print(n, c.digest(), {k: v[:12] for k, v in rec["configs"][n]["frames"].items()}, flush=True)
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_bytes((json.dumps(rec, indent=1) + "\n").encode())
        return 0
    rec = json.loads(REC.read_text())
    bad = []
    now = json.loads(json.dumps(assets(rebuild)))
    bad += [f"asset {k}" for k, v in rec["assets"].items() if now[k] != v]
    for n in names:
        c, want = config(n), rec["configs"][n]
        if c.digest() != want["digest"]:
            bad.append(f"{n} digest")
        got = frames(n)
        bad += [f"{n} {k}" for k in STATES if got[k] != want["frames"][k]]
    print("LIGHT-01/01 freeze: " + ("reproduced exactly" if not bad else "DIFFERS: " + ", ".join(bad)), flush=True)
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
