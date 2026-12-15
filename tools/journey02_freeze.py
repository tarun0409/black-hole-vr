"""JOURNEY-01/02 section 3: freeze JOURNEY-01/01. record|verify tools/data/journey02_freeze/journey01.json.

Recorded:
  presets      digest and full configuration of every preset (I7-DEV b07f80e5d2531d55, I6-REF and all earlier ones)
  candidates   the JOURNEY-01/01 extended candidates as full configurations with digests: r18 (I7-DEV), r60, r200, r400,
               r200-sharp, and the Keplerian-clock variant used by the motion clips
  source       git HEAD and SHA-256 of every source file (cosmic_engine/, shaders, the JOURNEY-01/01 tools and tests)
  artifacts    SHA-256 of every file of renders/refinements/JOURNEY-01/01 (views, crops incl. zoom-join.png, motion clips, radial
               photometry, spectral, reach, inner, clocks, regression) except the review ZIP
  controls     r18 / r200 / r400 at 2048 x 1024 (equirectangular, actual display pipeline) at 60, 30 and 14 r_g: scene-linear and
               final SHA-256, material time, and the SHA-256 of the inner field, inner material map and every outer domain's field
               and material map at that material time
verify: recomputes digests and configurations and re-renders the controls, bit for bit (artifact hashes are re-checked).
Run from the project venv: python tools/journey02_freeze.py record|verify"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
REC = ROOT / "tools/data/journey02_freeze/journey01.json"
ART = ROOT / "renders/refinements/JOURNEY-01/01"
OUT = ROOT / "renders/refinements/JOURNEY-01/02/freeze"
W, H = 2048, 1024
STATES = {"start-60rg": 60.0, "30rg": 30.0, "14rg": 14.0}
CANDIDATES = {"r18": {}, "r60": dict(disk_extent=60.0), "r200": dict(disk_extent=200.0), "r400": dict(disk_extent=400.0),
              "r200-sharp": dict(disk_extent=200.0, disk_outer_edge="sharp"),
              "r200-keplerian": dict(disk_extent=200.0, material_clock_scale=1 / 5.14)}
RENDERED = ("r18", "r200", "r400")
sha = lambda b: hashlib.sha256(b).hexdigest()


def file_hash(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def sources():
    files = sorted([*ROOT.glob("cosmic_engine/**/*.py"), *ROOT.glob("cosmic_engine/shaders/*"), *ROOT.glob("tools/journey01_*.py"),
                    ROOT / "tests/test_journey01.py"])
    return {p.relative_to(ROOT).as_posix(): file_hash(p) for p in files if p.is_file()}


def artifacts():
    return {p.relative_to(ART).as_posix(): file_hash(p) for p in sorted(ART.rglob("*"))
            if p.is_file() and p.name != "independent-review.zip"}


def controls(name):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    cfg = replace(O.PRESETS["I7-DEV"], width=W, height=H, **CANDIDATES[name])
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    out = {}
    try:
        for s, radius in STATES.items():
            t = O.film_time_at_radius(radius, RadialInfall(60.0), InfallTimeline(300.0))
            rgb, _ = r.render(t, O.Shot("film", 0.0, O.FILM_SECONDS))
            lin = r.scene_linear(t, None)
            OUT.mkdir(parents=True, exist_ok=True)
            np.save(OUT / f"{name}-{s}-display.npy", rgb)
            np.save(OUT / f"{name}-{s}-linear.npy", lin)
            rec = {"film_seconds": t, "proper_time": r.state(t)["proper_time"], "material_time": r.flow.time,
                   "scene_linear_sha256": sha(np.ascontiguousarray(lin).tobytes()), "final_sha256": sha(np.ascontiguousarray(rgb).tobytes()),
                   "inner_field_sha256": sha(r.flow.texture.read(alignment=1)),
                   "inner_material_sha256": sha(r.flow.radiance.map.read(alignment=1))}
            extra = r.flow.extra
            if extra is not None:
                rec["domains"] = [{"radii": [f.inner, f.outer] if hasattr(f, "inner") else None,
                                   "field_sha256": sha(f.texture.read(alignment=1)), "material_sha256": sha(m.map.read(alignment=1)),
                                   "time": extra.time} for f, m in zip(extra.fields, extra.materials)]
            out[s] = rec
            print(name, s, rec["final_sha256"][:16], flush=True)
        out["gl_renderer"] = r.renderer
    finally:
        r.close()
    return out


def record_data():
    from cosmic_engine import offline as O
    base = O.PRESETS["I7-DEV"]
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    rec = {"presets": {n: {"digest": c.digest(), "config": asdict(c)} for n, c in O.PRESETS.items()},
           "candidates": {n: {"overrides": o, "digest": replace(base, **o).digest(), "config": asdict(replace(base, **o))}
                          for n, o in CANDIDATES.items()},
           "git_head": head, "source": sources(), "artifacts": artifacts(), "states": STATES, "size": [W, H], "controls": {}}
    for n in RENDERED:   # one renderer process per candidate keeps GL lifetimes separate
        p = subprocess.run([sys.executable, __file__, "child", n], cwd=ROOT, capture_output=True, text=True)
        if p.returncode:
            raise RuntimeError(p.stderr[-3000:])
        rec["controls"][n] = json.loads((OUT / f"{n}-controls.json").read_text())
    return rec


def main(mode):
    if mode == "child":
        n = sys.argv[2]
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{n}-controls.json").write_bytes(json.dumps(controls(n), indent=1).encode())
        return 0
    if mode == "record":
        rec = record_data()
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", REC, len(rec["artifacts"]), "artifacts", len(rec["source"]), "sources")
        return 0
    rec = json.loads(REC.read_text())
    new = record_data()
    bad = [f"digest {n}" for n, v in rec["presets"].items() if new["presets"].get(n, {}).get("digest") != v["digest"]]
    bad += [f"candidate {n}" for n, v in rec["candidates"].items() if new["candidates"][n]["digest"] != v["digest"]]
    bad += [f"artifact {k}" for k, v in rec["artifacts"].items() if new["artifacts"].get(k) != v]
    for n, states in rec["controls"].items():
        for s, v in states.items():
            if s == "gl_renderer":
                continue
            w = new["controls"][n][s]
            for key in ("scene_linear_sha256", "final_sha256", "inner_field_sha256", "inner_material_sha256", "material_time"):
                if w[key] != v[key]:
                    bad.append(f"{n} {s} {key}")
            for k, (a, b) in enumerate(zip(v.get("domains", []), w.get("domains", []))):
                if a["field_sha256"] != b["field_sha256"] or a["material_sha256"] != b["material_sha256"]:
                    bad.append(f"{n} {s} domain {k}")
    changed = sorted(k for k, v in rec["source"].items() if new["source"].get(k) != v)
    print("source files changed since the freeze (information):", len(changed), changed[:12])
    print("verify:", "exact" if not bad else f"{len(bad)} differences", bad[:20])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "verify"))
