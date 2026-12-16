"""JOURNEY-01/04 section 1: freeze the JOURNEY-01/03 WORKING candidate. record|verify tools/data/journey04_freeze/journey03.json.

Recorded before any source change of JOURNEY-01/04:
  start        git revision, tree hash, dirty files, GPU strings, driver
  presets      digest and full configuration of every preset
  working      WORKING of tools/journey03_layers.py on I7-DEV as a full configuration, the scene arguments it resolves to, and its digest;
               the same with D3 at 4096 cells (C200-D3)
  schedule     every output frame's time, radius, proper time, disk time, temporal samples and exposure (27,000 rows: hash and a sample),
               from the renderer's own methods
  controls     WORKING at 2048 x 1024 on real frames of the schedule: scene-linear and final SHA-256, field times, and the SHA-256 of
               the inner field and map and of every outer domain's field and map
  source, artifacts   SHA-256 of cosmic_engine/ and the JOURNEY-01/03 tools and tests; of every file of renders/refinements/JOURNEY-01/03
verify: recomputes all of it, bit for bit. Run: python tools/journey04_freeze.py record|verify"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from journey03_freeze import file_hash, sha  # noqa: E402

REC = ROOT / "tools/data/journey04_freeze/journey03.json"
ART = ROOT / "renders/refinements/JOURNEY-01/03"
OUT = ROOT / "renders/refinements/JOURNEY-01/04/freeze"
FRAMES = (0, 3600, 7200, 14400, 22980, 24975, 26400, 26999)     # 0, 60, 120, 240, 383, 416.25, 440 s and the last stored frame


def working(**changes):
    from cosmic_engine import offline as O
    from journey03_layers import WORKING
    return replace(O.PRESETS["I7-DEV"], **{**WORKING, **changes})


def schedule(r):
    """One row per stored frame, from the renderer's timeline, sample schedule and exposure function."""
    n = round(r.config.video_minutes * 60 * r.config.fps)
    rows = []
    for k in range(n):
        st = r.state(k / r.config.fps)
        rows.append([k / r.config.fps, st["observer_radius"], st["proper_time"], st["disk_time"], r.samples_at(k / r.config.fps), r.exposure_at(st["observer_radius"])])
    return np.array(rows)


def controls():
    from cosmic_engine import offline as O
    cfg = working(width=2048, height=1024)
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    out = {"gl": {k: r.ctx.info[k] for k in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}, "frames": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    try:
        rows = schedule(r)
        out["schedule"] = {"frames": len(rows), "sha256": sha(rows.tobytes()), "columns": ["t", "radius", "proper_time", "disk_time", "temporal_samples", "exposure_ev"],
                           "every_1800": rows[::1800].tolist(), "last": rows[-1].tolist()}
        shot = O.Shot("journey", 0.0, cfg.video_minutes * 60)
        for k in FRAMES:
            rgb, meta = r.render(k / cfg.fps, shot)
            lin = r.scene_linear(0, None)
            np.save(OUT / f"frame-{k:05d}-final.npy", rgb)
            out["frames"][str(k)] = {
                "t": k / cfg.fps, "radius": r.state(k / cfg.fps)["observer_radius"], "exposure_shift_s": meta["exposure_shift_s"], "temporal_samples": meta["temporal_samples"],
                "field_time": r.flow.time, "domain_time": r.flow.extra.time, "scene_linear_sha256": sha(np.ascontiguousarray(lin).tobytes()), "final_sha256": sha(np.ascontiguousarray(rgb).tobytes()),
                "inner_field_sha256": sha(r.flow.texture.read(alignment=1)), "inner_map_sha256": sha(r.flow.radiance.map.read(alignment=1)),
                "domains": [[sha(f.texture.read(alignment=1)), sha(m.map.read(alignment=1))] for f, m in zip(r.flow.extra.fields, r.flow.extra.materials)]}
            print("frame", k, out["frames"][str(k)]["final_sha256"][:16], flush=True)
    finally:
        r.close()
    return out


def record_data():
    from cosmic_engine import offline as O
    git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    two = {"WORKING": working(), "WORKING-D3": working(disk_domain_sizes="4096,2048,4096")}
    files = sorted([*ROOT.glob("cosmic_engine/**/*.py"), *ROOT.glob("cosmic_engine/shaders/*"), *ROOT.glob("tools/journey03_*.py"), ROOT / "tools/journey02_layers.py", ROOT / "tests/test_journey03.py"])
    driver = subprocess.run(["nvidia-smi", "--query-gpu=driver_version,name", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
    return {"start": {"revision": git("rev-parse", "HEAD"), "tree": git("rev-parse", "HEAD^{tree}"), "dirty": git("status", "--short").splitlines(), "driver": driver},
            "presets": {n: {"digest": c.digest(), "config": asdict(c)} for n, c in O.PRESETS.items()},
            "working": {n: {"digest": c.digest(), "config": asdict(c), "scene_args": c.scene_args()} for n, c in two.items()},
            "source": {p.relative_to(ROOT).as_posix(): file_hash(p) for p in files if p.is_file()},
            "artifacts": {p.relative_to(ART).as_posix(): file_hash(p) for p in sorted(ART.rglob("*")) if p.is_file()}, "controls": controls()}


def main(mode):
    new = record_data()
    if mode == "record":
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_bytes(json.dumps(new, indent=1).encode())
        print("recorded", len(new["artifacts"]), "artifacts", len(new["source"]), "sources", new["start"])
        return 0
    rec = json.loads(REC.read_text())
    bad = [f"preset {n}" for n, v in rec["presets"].items() if new["presets"].get(n, {}).get("digest") != v["digest"]]
    for n, v in rec["working"].items():
        bad += [f"{n} {k}" for k in ("digest", "scene_args") if new["working"][n][k] != v[k]]
    bad += [f"artifact {k}" for k, v in rec["artifacts"].items() if new["artifacts"].get(k) != v]
    a, b = rec["controls"], json.loads(json.dumps(new["controls"]))
    if a["schedule"] != b["schedule"]:
        bad.append("schedule")
    bad += [f"frame {k} {q}" for k, v in a["frames"].items() for q in v if b["frames"][k][q] != v[q]]
    print("source files changed since the freeze (information):", [k for k, v in rec["source"].items() if new["source"].get(k) != v])
    print("verify:", "exact" if not bad else f"{len(bad)} differences", bad[:20])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "verify"))
