"""SCIENCE-01/04 section 1: freeze the working combination (I8-DEV + later + fused + shared) beside the earlier freezes.
record|verify tools/data/science04_freeze/combined.json.

`record` runs from a clean checkout of the /03 engine (a separate git worktree at the recorded revision, so no /04 change is in it): the
revision, dirty files, Python, OS, GL renderer and driver; source and shader hashes; the resolved settings and digests; camera, clock,
events and lookbacks; and for stored frames the hashes of the raw RGBA32F accumulation, the flag and the final RGB16 pixels with every
sample's disk time, lookbacks and the later map's state. 16 frames at 2048 x 1024 (4, 8 and 16 main samples) and three at 7680 x 3840
(19,812, 19,813, 24,975). Every frame is compared with SCIENCE-01/03's freeze of the separate path, which it must equal, and the 8K digest
with /03's combined digest 65a8995d90f64873. `verify` renders again with the present engine; it never rewrites the record."""
import hashlib
import json
import platform
import sys
from dataclasses import asdict

from science01_freeze import git
from science03_state import ROOT, brackets, clocks, config, observe, renderer

FILE = ROOT / "tools/data/science04_freeze/combined.json"
EARLIER = ROOT / "tools/data/science03_freeze/later.json"
NATIVE = ("before-eight", "first-eight", "horizon")
SAME = ("linear_rgba32f", "flag", "final", "sample_disk_times", "lookbacks_M", "later_lookbacks_M", "later_held_after_frame", "temporal_samples", "exposure_shift_s")


def state():
    from cosmic_engine.camera import Camera
    from cosmic_engine.offline import PRESETS
    c, fall, tl = clocks()
    w = config("combined")
    frames, crossing = brackets()
    return json.loads(json.dumps({
        "digest_7680x3840": w.digest(), "digest_2048x1024": config("combined", 2048).digest(), "config": asdict(w), "scene_args": w.scene_args(),
        "changes_to_I8-DEV": {k: v for k, v in asdict(w).items() if v != asdict(PRESETS["I8-DEV"])[k]},
        "controls": {"I8-DEV": PRESETS["I8-DEV"].digest(), "pivot": config(delay="pivot").digest(), "later separate": config().digest()},
        "camera": [list(map(float, v)) for v in Camera((0.0, 0.0, 0.0), 0.0, 0.0).basis()], "shot": "0 to 450 s, yaw 0, pitch 0",
        "clock": {"schedule": c.journey, "fps": c.fps, "shutter_degrees": c.shutter_degrees, "frames": 27000, "last_stored_frame": 26999, "last_stored_t": 26999 / 60,
                  "diagnostic_endpoint_t": 450.0, "horizon": {"frame": 24975, "t": 416.25, "radius": tl.radius_at(416.25)}},
        "frames": frames, "crossings_in_frames": crossing}))


def frames(names, width):
    r = renderer(config("combined", width))
    out = {}
    try:
        for n, k in names.items():
            out[n] = json.loads(json.dumps(observe(r, k)))
            print(width, n, k, round(out[n]["observer_radius"], 4), out[n]["temporal_samples"], out[n]["linear_rgba32f"][:16], out[n]["final"][:16], flush=True)
        return out, {k: r.ctx.info[k] for k in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}
    finally:
        r.close()


def against_03(rec):
    old = json.loads(EARLIER.read_text())
    diff = {}
    for size, key in (("2048", "at_2048x1024"), ("7680", "at_7680x3840")):
        for n, v in rec[key].items():
            d = [k for k in SAME if v.get(k) != old[key][n].get(k)]
            if d:
                diff[f"{size} {n}"] = d
    return {"frames_compared": len(rec["at_2048x1024"]) + len(rec["at_7680x3840"]), "different": diff, "digest_8K_is_03_combined": rec["digest_7680x3840"] == "65a8995d90f64873"}


def main(mode):
    new = state()
    if mode == "record":
        if FILE.exists():
            raise SystemExit("already recorded: a freeze is not refreshed")
        import moderngl
        import numpy as np
        files = {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted([*ROOT.glob("cosmic_engine/*.py"), *ROOT.glob("cosmic_engine/shaders/*")])}
        rec = {"start": {"revision": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "dirty": git("status", "--short").splitlines(), "engine_sha256": files,
                         "python": platform.python_version(), "numpy": np.__version__, "moderngl": moderngl.__version__, "platform": platform.platform()}, **new}
        rec["at_2048x1024"], rec["gl"] = frames(new["frames"], 2048)
        rec["at_7680x3840"], _ = frames({n: new["frames"][n] for n in NATIVE}, 7680)
        rec["against_science03_freeze"] = against_03(rec)
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", rec["digest_7680x3840"], rec["against_science03_freeze"])
        return
    rec = json.loads(FILE.read_text())
    bad = [k for k in new if k != "config" and new[k] != rec[k]] + [k for k, v in rec["config"].items() if new["config"].get(k) != v]
    for size, names in (("2048", rec["frames"]), ("7680", {n: rec["frames"][n] for n in NATIVE})):
        want = rec["at_2048x1024" if size == "2048" else "at_7680x3840"]
        got, info = frames(names, int(size))
        bad += [f"{size} {n}" for n in want if got[n] != want[n]] + (["driver differs"] if info != rec["gl"] else [])
    print("verify:", "exact" if not bad else "DIFFERENT", bad)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1])
