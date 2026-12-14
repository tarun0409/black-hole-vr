"""TEMPORAL-01/03 section 3: freeze TEMPORAL-01/02. record|verify tools/data/temporal03_freeze/temporal02.json.

Recorded: SHA-256 of every TEMPORAL-01/02 artifact under renders/refinements/TEMPORAL-01/02 (window crops and references, the
32-, 64- and 256-sample full-sphere panoramas and bands, exact-field and R3 controls, geometric and hybrid diagnostics with the
pre-fix first-frame reproduction, encoder source masters and deliveries, production recovery runs, context records, logs;
the review ZIP is excluded), the digest of every preset, the production schedule, and the environment (renderer, driver,
library versions, FFmpeg, git commit). Frozen controls are I6-REF and the TEMPORAL-01/01 and 01/02 records; I7-DEV is the
provisional development configuration.
verify: re-hashes every recorded file, recomputes the schedule and preset digests, and re-renders frame 10885 (14 r_g) at
native 7680 x 3840 with I6-REF (against production-10885.npy) and with I7-DEV (against sched-total32-10885.npy), bit for bit.
Run from the project venv: python tools/temporal03_freeze.py record|verify"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
REC = ROOT / "tools/data/temporal03_freeze/temporal02.json"
BASE = ROOT / "renders/refinements/TEMPORAL-01/02"
FRAME = 10885


def file_sha(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def file_hashes():
    return {p.relative_to(BASE).as_posix(): file_sha(p) for p in sorted(BASE.rglob("*"))
            if p.is_file() and p.name != "independent-review.zip"}


def environment(r=None):
    import moderngl
    env = {"python": platform.python_version(), "platform": platform.platform(), "numpy": np.__version__, "moderngl": moderngl.__version__}
    try:
        import glcontext
        env["glcontext"] = getattr(glcontext, "__version__", "unknown")
    except ImportError:
        pass
    env["ffmpeg"] = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    env["git_commit"] = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=ROOT).stdout.strip()
    if r is not None:
        env["gl"] = {k: r.ctx.info.get(k) for k in ("GL_VERSION", "GL_VENDOR", "GL_RENDERER")}
    return env


def digests():
    from cosmic_engine import offline as O
    return {n: c.digest() for n, c in O.PRESETS.items()}


def schedule():
    import temporal02_freeze as F2
    return F2.schedule()


def render_check(name, ref_file):
    from cosmic_engine import offline as O
    r = O.OfflineRenderer(O.PRESETS[name], require_renderer="RTX 3050")
    try:
        rgb, _ = r.render(FRAME / 60.0, O.Shot("film", 0.0, O.FILM_SECONDS))
        env = environment(r)
    finally:
        r.close()
    saved = np.load(BASE / "fullsphere" / ref_file)
    same = rgb.shape == saved.shape and bool((rgb == saved).all())
    print(name, ref_file, "identical" if same else f"max diff {np.abs(rgb.astype(np.float64) - saved).max()}", flush=True)
    return same, env


def main(mode):
    from cosmic_engine import offline as O
    assert replace(O.PRESETS["I7-DEV"], name="I6-REF").digest() == "9b36b2ea94a628da"
    if mode == "record":
        same, env = render_check("I7-DEV", f"sched-total32-{FRAME}.npy")
        assert same, "I7-DEV does not reproduce the TEMPORAL-01/02 preferred candidate"
        rec = {"environment": env, "digests": digests(), "I7-DEV_equivalent_digest": "9b36b2ea94a628da",
               "frozen_controls": ["I6-REF", "TEMPORAL-01/01 records (tools/data/temporal02_freeze)", "TEMPORAL-01/02 artifacts (files)"],
               "provisional": ["I7-DEV"], "schedule": schedule(), "files": file_hashes()}
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_bytes(json.dumps(rec, indent=1).encode())
        print("recorded", REC, len(rec["files"]), "files")
        return 0
    rec = json.loads(REC.read_text())
    bad = [k for k, v in rec["files"].items() if not (BASE / k).exists() or file_sha(BASE / k) != v]
    d = digests()
    bad += [f"digest {k}" for k, v in rec["digests"].items() if d.get(k) != v]
    s = schedule()
    bad += [f"schedule {k}" for k in s if s[k] != rec["schedule"][k]]
    for name, ref in (("I6-REF", f"production-{FRAME}.npy"), ("I7-DEV", f"sched-total32-{FRAME}.npy")):
        if not render_check(name, ref)[0]:
            bad.append(f"render {name}")
    print("verify:", "exact" if not bad else f"{len(bad)} differences", bad[:20])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "verify"))
