"""SCIENCE-01/03 section 1: freeze the compact benchmark of SCIENCE-01/02 before any change. record|verify tools/data/science03_freeze/later.json.

Recorded from d145a22: revision, dirty files, environment, GPU, engine and study hashes; the resolved I8-DEV preset with only disk_delay = later, its
digests at both sizes, scene arguments, camera, events, lookbacks and whether the second map is active; every field in which the /02 studies' named
configuration differs; and for stored frames the hashes of the raw scene-linear accumulation, the boundary flag and the final pixels: 16 at
2048 x 1024 and three at 7680 x 3840 (4, 8 and 16 base times). `verify` renders them again; it never rewrites the record."""
import hashlib
import json
import platform
import sys
from dataclasses import asdict

from science01_freeze import git
from science03_state import ROOT, brackets, clocks, config, observe, renderer

FILE = ROOT / "tools/data/science03_freeze/later.json"
RADII = (300.0, 190.0, 60.0 + 1e-6, 60.0, 60.0 - 1e-6, 45.0, 40.0, 30.0 + 1e-6, 30.0, 30.0 - 1e-6, 14.0, 5.0 + 1e-6, 5.0, 5.0 - 1e-6, 3.0, 2.0, 1.25, 0.75)
NATIVE = ("before-eight", "first-eight", "horizon")


def state():
    from cosmic_engine.camera import Camera
    from cosmic_engine.disk_delay import later, pivot
    from cosmic_engine.offline import PRESETS
    from journey04_state import study_config
    c, fall, tl = clocks()
    study, preset = asdict(study_config("crop", 7680, disk_delay="later")), asdict(c)
    frames, crossing = brackets()
    return json.loads(json.dumps({
        "digest_7680x3840": c.digest(), "digest_2048x1024": config(width=2048).digest(), "config": preset, "scene_args": c.scene_args(),
        "only_change_to_I8-DEV": {k: v for k, v in preset.items() if v != asdict(PRESETS["I8-DEV"])[k]},
        "study_manifest_02": {"digest": study_config("crop", 7680, disk_delay="later").digest(), "differs_in": {k: [study[k], preset[k]] for k in preset if study[k] != preset[k]}},
        "camera": [list(map(float, v)) for v in Camera((0.0, 0.0, 0.0), 0.0, 0.0).basis()], "shot": "0 to 450 s, yaw 0, pitch 0",
        "frames": frames, "crossings_in_frames": crossing, "horizon_event": {"frame": 24975, "t": 416.25, "radius": tl.radius_at(416.25)}, "last_stored_t": 26999 / 60,
        "lookbacks_M": {repr(r): {"domains": [float(v) for v in pivot(r)], "later": later(r), "second_map": later(r) != float(pivot(r)[0])} for r in RADII}}))


def frames(names, width):
    r = renderer(config(width=width))
    out = {}
    try:
        for n, k in names.items():
            out[n] = json.loads(json.dumps(observe(r, k)))
            print(width, n, k, round(out[n]["observer_radius"], 4), out[n]["temporal_samples"], out[n]["linear_rgba32f"][:16], out[n]["final"][:16], flush=True)
        return out, {k: r.ctx.info[k] for k in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}
    finally:
        r.close()


def main(mode):
    new = state()
    if mode == "record":
        if FILE.exists():
            raise SystemExit("already recorded: a freeze is not refreshed")
        import moderngl
        import numpy as np
        from journey04_state import source_hash
        files = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted([*ROOT.glob("cosmic_engine/*.py"), *ROOT.glob("cosmic_engine/shaders/*")])}
        rec = {"start": {"revision": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "dirty": git("status", "--short").splitlines(), "engine_source_16": source_hash(), "engine_sha256": files,
                         "tools_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "tools").glob("science0[123]_*.py"))},
                         "python": platform.python_version(), "numpy": np.__version__, "moderngl": moderngl.__version__, "platform": platform.platform()}, **new}
        rec["at_2048x1024"], rec["gl"] = frames(new["frames"], 2048)
        rec["at_7680x3840"], _ = frames({n: new["frames"][n] for n in NATIVE}, 7680)
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", rec["digest_7680x3840"], rec["start"]["engine_source_16"])
        return
    rec = json.loads(FILE.read_text())
    bad = [k for k in new if k not in ("config", "study_manifest_02") and new[k] != rec[k]] + [k for k, v in rec["config"].items() if new["config"].get(k) != v]
    bad += ["/02 study digest"] if new["study_manifest_02"]["digest"] != rec["study_manifest_02"]["digest"] else []
    for size, names in (("2048", rec["frames"]), ("7680", {n: rec["frames"][n] for n in NATIVE})):
        want = rec["at_2048x1024" if size == "2048" else "at_7680x3840"]
        got, info = frames(names, int(size))
        bad += [f"{size} {n}" for n in want if got[n] != want[n]] + (["driver differs"] if info != rec["gl"] else [])
    print("verify:", "exact" if not bad else "DIFFERENT", bad)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1])
