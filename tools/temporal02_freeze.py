"""TEMPORAL-01/02 section 3: freeze TEMPORAL-01/01. record|verify tools/data/temporal02_freeze/temporal01.json.

Recorded: the production schedule and R3 strata of every film frame (from OfflineRenderer itself); every reference window's
record (frame times, exposure grid, production sample and field times, crops, masks per region, digests) and SHA-256 of
its saved middle-frame arrays (reference, production, exact-field rules, joint reference, components, masks); the residual
maps; the single-star, capacity, spatial, shutter, survey, observer, resume and teardown records; the encoder candidates
and the decoded-frame hashes of the four native 8K source masters.
verify: re-renders the production crops of three windows' middle frames through the crop sampler and compares them bit
for bit with the saved arrays; re-hashes every recorded file.
Run from the project venv: python tools/temporal02_freeze.py record|verify"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
REC = ROOT / "tools/data/temporal02_freeze/temporal01.json"
BASE = ROOT / "renders/refinements/TEMPORAL-01/01"
sha = lambda b: hashlib.sha256(b).hexdigest()


def file_hashes():
    out = {}
    for pattern in ("windows/*/window.json", "windows/*/*.npy", "figures/*-production-residual.png", "figures/*-temporal-residual-d1.png",
                    "figures/*-production-vs-joint.png", "stars/*.json", "spatial/*.json", "shutter/*.json", "survey/*.json",
                    "observer/*.json", "resume/resume.json", "regression/gl-teardown-*.json", "regression/context-*.json",
                    "encode/*/encode.json", "encode/*/analyse.json", "encode/*/source.json", "cost/*.json", "summary.json"):
        for p in sorted(BASE.glob(pattern)):
            out[p.relative_to(BASE).as_posix()] = sha(p.read_bytes())
    return out


def master_hashes():
    out = {}
    for m in sorted(BASE.glob("encode/*/master.mkv")):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(m), "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-"], capture_output=True, check=True).stdout
        out[m.parent.name] = {"decoded_sha256": sha(raw), "frames": len(raw) // (7680 * 3840 * 6), "file_bytes": m.stat().st_size}
    return out


def schedule():
    from dataclasses import replace
    from cosmic_engine import offline as O
    r = O.OfflineRenderer(replace(O.PRESETS["I6-REF"], width=256, height=128), require_renderer="RTX 3050")
    try:
        film = O.Shot("film", 0.0, O.FILM_SECONDS)
        n, m, shifts = [], [], []
        for i in range(18000):
            times, shift = r.exposure_times(i / 60.0, film)
            n.append(len(times))
            m.append(len(r.field_updates(times)))
            shifts.append(shift)
        return {"samples_sha256": sha(np.array(n, np.int8).tobytes()), "strata_sha256": sha(np.array(m, np.int8).tobytes()),
                "samples_counts": {str(k): n.count(k) for k in sorted(set(n))}, "strata_counts": {str(k): m.count(k) for k in sorted(set(m))},
                "shifted_frames": [i for i, s in enumerate(shifts) if s != 0.0], "strong_time": r.strong_time,
                "digest_I6_REF": O.PRESETS["I6-REF"].digest()}
    finally:
        r.close()


def run_record():
    import temporal01_encode as E
    windows = {}
    for w in sorted(BASE.glob("windows/*/window.json")):
        rec = json.loads(w.read_text())
        windows[w.parent.name] = [{"index": f["index"], "t": f["t"], "state": f["state"], "crops": f["crops"],
                                   "grid_times": f["grid_times"], "production": f["production"],
                                   "masks": {reg: r["masks"] for reg, r in f["regions"].items()}} for f in rec["frames"]]
    return {"schedule": schedule(), "windows": windows, "files": file_hashes(), "masters": master_hashes(),
            "encoder_candidates": E.candidates(), "spatial_offsets_2x2": [[-0.25, -0.25], [0.25, -0.25], [-0.25, 0.25], [0.25, 0.25]]}


def verify_renders(rec):
    """Re-render the production crops of three middle frames; compare bit for bit with the saved arrays."""
    import temporal01 as T1
    s = T1.CropSampler()
    bad = []
    try:
        for name in ("distant", "photon-sphere", "horizon"):
            frames = rec["windows"][name]
            mid = frames[len(frames) // 2]
            regions = list(mid["crops"])
            flat = [tuple(c) for reg in regions for c in mid["crops"][reg]]
            prod, _ = s.production(mid["t"], flat)
            k = 0
            for reg in regions:
                n = len(mid["crops"][reg])
                img = np.concatenate(prod[k:k + n], axis=1).astype(np.float32)
                k += n
                saved = np.load(BASE / "windows" / name / f"{mid['index']}-{reg}-prod.npy")
                same = bool((img == saved).all())
                print(name, reg, "identical" if same else f"max diff {np.abs(img - saved).max()}", flush=True)
                if not same:
                    bad.append(f"{name}/{reg}")
    finally:
        s.close()
    return bad


def main(mode):
    if mode == "record":
        REC.parent.mkdir(parents=True, exist_ok=True)
        REC.write_text(json.dumps(run_record(), indent=1))
        print("recorded", REC)
        return 0
    rec = json.loads(REC.read_text())
    bad = [k for k, v in rec["files"].items() if not (BASE / k).exists() or sha((BASE / k).read_bytes()) != v]
    bad += [f"master {k}" for k, v in master_hashes().items() if rec["masters"].get(k, {}).get("decoded_sha256") != v["decoded_sha256"]]
    sched = schedule()
    bad += [f"schedule {k}" for k in sched if sched[k] != rec["schedule"][k]]
    bad += verify_renders(rec)
    print("verify:", "exact" if not bad else f"{len(bad)} differences", bad[:20])
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "verify"))
