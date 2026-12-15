"""JOURNEY-01/01 section 4: freeze the I7 reference. record|verify tools/data/journey01_freeze/i7.json.

Recorded: the digest and full configuration of every preset (I7-DEV, I6-REF and all earlier ones), the film schedule, the
current trajectory (fall_start, film length, proper-time and material-clock spans), and matched controls of I7-DEV and
I6-REF at 2048 x 1024 (equirectangular, the actual display pipeline) at six film states: 60 r_g (film start), 30 r_g,
14 r_g, the photon sphere, the horizon and the interior (1 r_g):
  scene-linear   SHA-256 of the accumulated float32 radiance, and its luminance mean / p99 / max
  display-linear SHA-256 of the 16-bit display codes decoded to relative light (sRGB delivery inverse)
  final          SHA-256 of the 16-bit display codes as rendered
The arrays are saved under renders/refinements/JOURNEY-01/01/freeze/ for later matched comparisons.
verify: recomputes every digest and schedule and re-renders all controls, bit for bit.
Run from the project venv: python tools/journey01_freeze.py record|verify"""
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
REC = ROOT / "tools/data/journey01_freeze/i7.json"
OUT = ROOT / "renders/refinements/JOURNEY-01/01/freeze"
W, H = 2048, 1024
STATES = {"start-60rg": 60.0, "30rg": 30.0, "14rg": 14.0, "photon-sphere": 3.0, "horizon": 2.0, "interior-1rg": 1.0}
L = np.array([0.2126, 0.7152, 0.0722])
sha = lambda a: hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def film_time(radius):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    cfg = O.PRESETS["I7-DEV"]
    return O.film_time_at_radius(radius, RadialInfall(cfg.fall_start), InfallTimeline(cfg.video_minutes * 60.0))


def controls(preset):
    from cosmic_engine import offline as O, delivery as D
    r = O.OfflineRenderer(replace(O.PRESETS[preset], width=W, height=H), require_renderer="RTX 3050")
    out = {}
    try:
        renderer = r.renderer
        for name, radius in STATES.items():
            t = film_time(radius)
            rgb, meta = r.render(t, O.Shot("film", 0.0, O.FILM_SECONDS))
            lin = r.scene_linear(t, None)
            disp = D.decode(rgb.astype(np.float64) / 65535.0, "srgb").astype(np.float32)
            OUT.mkdir(parents=True, exist_ok=True)
            np.save(OUT / f"{preset}-{name}-display.npy", rgb)
            np.save(OUT / f"{preset}-{name}-linear.npy", lin)
            y = lin.astype(np.float64) @ L
            out[name] = {"film_seconds": t, "observer_radius": radius, "meta_keys": sorted(meta), "scene_linear_sha256": sha(lin),
                         "display_linear_sha256": sha(disp), "final_sha256": sha(rgb),
                         "scene_luma_mean": float(y.mean()), "scene_luma_p99": float(np.percentile(y, 99)), "scene_luma_max": float(y.max())}
            print(preset, name, round(t, 3), out[name]["final_sha256"][:16], flush=True)
    finally:
        r.close()
    return out, renderer


def record_data():
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    import temporal02_freeze as F2
    cfg = O.PRESETS["I7-DEV"]
    fall, tl = RadialInfall(cfg.fall_start), InfallTimeline(cfg.video_minutes * 60.0)
    tau = tl.proper_time_at(cfg.video_minutes * 60.0, fall) - tl.proper_time_at(0.0, fall)
    rec = {"presets": {n: {"digest": c.digest(), "config": asdict(c)} for n, c in O.PRESETS.items()},
           "trajectory": {"fall_start": cfg.fall_start, "film_seconds": cfg.video_minutes * 60.0, "proper_time_M": tau,
                          "material_time_M": tau / 4.0, "disk_outer_radius": cfg.disk_outer_radius},
           "schedule": F2.schedule(), "states": STATES, "size": [W, H], "controls": {}}
    for preset in ("I7-DEV", "I6-REF"):
        rec["controls"][preset], rec["gl_renderer"] = controls(preset)
    return rec


def main(mode):
    if mode == "record":
        rec = record_data()
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", REC)
        return 0
    rec = json.loads(REC.read_text())
    new = record_data()
    bad = [f"digest {n}" for n, v in rec["presets"].items() if new["presets"].get(n, {}).get("digest") != v["digest"]]
    from cosmic_engine.offline import LIGHT_DEFAULTS
    for n, v in rec["presets"].items():
        cfg = new["presets"].get(n, {}).get("config", {})
        if any(cfg.get(k) != x for k, x in v["config"].items()):
            bad.append(f"config {n}")
        # fields added after the record must sit at their defaults (the digest excludes them only then)
        added = [k for k in cfg if k not in v["config"] and (k not in LIGHT_DEFAULTS or cfg[k] != LIGHT_DEFAULTS[k])]
        if added:
            bad.append(f"config {n} new fields {added}")
    bad += [f"trajectory {k}" for k in rec["trajectory"] if rec["trajectory"][k] != new["trajectory"][k]]
    bad += [f"schedule {k}" for k in rec["schedule"] if rec["schedule"][k] != new["schedule"][k]]
    for preset, states in rec["controls"].items():
        for name, v in states.items():
            for key in ("scene_linear_sha256", "display_linear_sha256", "final_sha256"):
                if new["controls"][preset][name][key] != v[key]:
                    bad.append(f"{preset} {name} {key}")
    print("verify:", "exact" if not bad else f"{len(bad)} differences", bad[:20])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "verify"))
