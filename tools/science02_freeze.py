"""SCIENCE-01/02 section 2: freeze the SCIENCE-01/01 pivot benchmark before any change. record|verify tools/data/science02_freeze/pivot.json.
Recorded from 1912740: revision, dirty files, environment, GPU, engine and study hashes, the resolved configuration (I8-DEV + disk_delay=pivot),
its digests, the four domains' lookbacks at the survey radii and beside 5 r_g, and linear and final hashes at 2048 x 1024 with production sampling."""
import hashlib
import json
import platform
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from science01_freeze import frames, git  # noqa: E402

FILE = ROOT / "tools/data/science02_freeze/pivot.json"
RADII = (300.0, 190.0, 60.0, 30.0, 14.0, 5.0 + 1e-6, 5.0, 5.0 - 1e-6, 3.0, 2.0, 1.25, 0.7503634295124912, 0.75)


def config(**size):
    from cosmic_engine import offline as O
    return replace(O.PRESETS["I8-DEV"], disk_delay="pivot", **size)


def state():
    from cosmic_engine.disk_delay import pivot
    return json.loads(json.dumps({"digest_7680x3840": config().digest(), "digest_2048x1024": config(width=2048, height=1024).digest(), "config": asdict(config()), "scene_args": config().scene_args(),
                                  "lookbacks_M": {repr(r): [float(v) for v in pivot(r)] for r in RADII}}))


def render():
    from cosmic_engine import offline as O
    return O.OfflineRenderer(config(width=2048, height=1024), require_renderer="RTX 3050"), None


def main(mode):
    if mode == "record":
        if FILE.exists():
            raise SystemExit("already recorded: a freeze is not refreshed")
        import numpy as np
        from journey04_state import source_hash
        rec = {"start": {"revision": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "dirty": git("status", "--short").splitlines(), "engine_source_16": source_hash(),
                         "tools_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "tools").glob("science01_*.py"))},
                         "python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform()}, **state()}
        rec["frames"], rec["gl"] = frames(render)
        FILE.parent.mkdir(parents=True, exist_ok=True)
        FILE.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", rec["digest_7680x3840"], rec["start"]["engine_source_16"])
        return
    rec, new = json.loads(FILE.read_text()), state()
    bad = [k for k in new if k != "config" and new[k] != rec[k]] + [k for k, v in rec["config"].items() if new["config"].get(k) != v]
    got, info = frames(render)
    bad += [f"frame {n}" for n in rec["frames"] if json.loads(json.dumps(got[n])) != rec["frames"][n]] + (["driver differs"] if info != rec["gl"] else [])
    print("verify:", "exact" if not bad else "DIFFERENT", bad)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main(sys.argv[1])
