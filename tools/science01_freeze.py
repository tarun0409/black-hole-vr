"""SCIENCE-01/01 section 2: freeze the I8 control. record|verify tools/data/science01_freeze/i8.json. Recorded before any engine change of I9.

  start      revision, dirty files, engine source hash, study tool hashes, environment, GPU strings
  presets    digest and full configuration of every preset; I8-DEV's production digest (7680 x 3840) apart from the diagnostic size's
  resolved   the scene arguments, the schedule (27,000 frames: times, radii, generator times, samples, exposure as one hash, and its ends)
  frames     linear and final hashes of I8-DEV at 2048 x 1024 at 190, 14, 2 and 1.25 r_g and the last stored frame, from the preset itself
             and from the /04 study path (record only: they must agree)
verify re-renders the preset's frames and recomputes the rest; it never rewrites the record."""
import hashlib
import json
import platform
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
FILE = ROOT / "tools/data/science01_freeze/i8.json"
RADII = {"outer-190rg": 190.0, "inner-14rg": 14.0, "horizon-2rg": 2.0, "interior-1.25rg": 1.25}
WIDTH = 2048


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def frames(make):
    from cosmic_engine import offline as O
    from journey04_state import sha
    r, gl = make()
    out = {}
    try:
        shot = O.Shot("journey", 0.0, 450.0)
        for n in (*RADII, "last-frame"):
            t = 26999 / 60 if n == "last-frame" else O.film_time_at_radius(RADII[n], r.fall, r.timeline)
            final, meta = r.render(t, shot)
            out[n] = {"t": t, "temporal_samples": meta["temporal_samples"], "generator_times": [s["disk_time"] for s in meta["sample_states"]], "linear": sha(r.scene_linear(0, None)), "final": sha(final)}
            print(n, round(t, 4), out[n]["linear"][:16], out[n]["final"][:16], flush=True)
        info = {k: r.ctx.info[k] for k in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}
    finally:
        r.close()
    return out, info


def preset():
    from cosmic_engine import offline as O
    return O.OfflineRenderer(replace(O.PRESETS["I8-DEV"], width=WIDTH, height=WIDTH // 2), require_renderer="RTX 3050"), None


def study():
    from journey04_state import Study
    return Study("crop", width=WIDTH).r, None


def schedule():
    from cosmic_engine import offline as O
    from cosmic_engine.infall import RadialInfall
    from cosmic_engine.journey import SCHEDULES, PacedTimeline, exposure_curve
    c = O.PRESETS["I8-DEV"]
    tl, fall, ev = PacedTimeline(*SCHEDULES[c.journey]), RadialInfall(c.fall_start), exposure_curve(c.exposure_curve)
    h, rows = hashlib.sha256(), {}
    n = round(tl.duration * c.fps)
    for k in range(n):
        t = k / c.fps
        tau = tl.proper_time_at(t, fall)
        row = (t, tl.radius_at(t), tau, tau / 4 * c.material_clock_scale, ev(fall.radius_at_time(tau)))
        h.update(repr(row).encode())
        if k in (0, 13500, 24975, n - 1):
            rows[k] = row
    return {"frames": n, "sha256": h.hexdigest(), "sample_rows_t_r_tau_generator_ev": rows, "clock_scale": c.material_clock_scale}


def state():
    from cosmic_engine import offline as O
    c = O.PRESETS["I8-DEV"]
    return json.loads(json.dumps({"presets": {n: {"digest": p.digest(), "config": asdict(p)} for n, p in O.PRESETS.items()},
                                  "i8": {"production_digest_7680x3840": c.digest(), "size": [c.width, c.height], "diagnostic_digest_2048x1024": replace(c, width=WIDTH, height=WIDTH // 2).digest(), "scene_args": c.scene_args()},
                                  "schedule": schedule()}))


def main(mode):
    if mode == "record":
        if FILE.exists():
            raise SystemExit("already recorded: a freeze is not refreshed")
        from journey04_state import source_hash, study_config
        from cosmic_engine import offline as O
        import moderngl
        import numpy as np
        rec = {"start": {"revision": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "dirty": git("status", "--short").splitlines(), "engine_source_16": source_hash(),
                         "tools_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "tools").glob("journey04_*.py"))},
                         "python": platform.python_version(), "numpy": np.__version__, "moderngl": moderngl.__version__, "platform": platform.platform()}, **state()}
        rec["study_differs_only_in_name"] = asdict(study_config("crop", 7680)) == {**asdict(O.PRESETS["I8-DEV"]), "name": "I7-DEV"}
        rec["frames"], rec["gl"] = frames(preset)
        other, _ = frames(study)
        rec["study_path_identical"] = other == rec["frames"]
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", rec["i8"]["production_digest_7680x3840"], "study path identical", rec["study_path_identical"], "differs only in name", rec["study_differs_only_in_name"])
        return
    rec, new = json.loads(FILE.read_text()), state()
    bad = [f"preset {n}" for n, v in rec["presets"].items() if new["presets"].get(n, {}).get("digest") != v["digest"]]
    bad += [f"{n}.{k}" for n, v in rec["presets"].items() for k, x in v["config"].items() if new["presets"].get(n, {}).get("config", {}).get(k) != x]
    bad += [k for k in ("i8", "schedule") if new[k] != rec[k]]
    got, info = frames(preset)
    bad += [f"frame {n}" for n in rec["frames"] if json.loads(json.dumps(got[n])) != rec["frames"][n]]
    bad += ["driver differs: frames may too"] if info != rec["gl"] else []
    print("verify:", "exact" if not bad else "DIFFERENT", bad)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1])
