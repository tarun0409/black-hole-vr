"""TEMPORAL-01/02 sections 19-22: recovery tests of the storage-aware production workflow (cosmic_engine/production.py).

48 photon-sphere frames of I6-REF at 1024 x 512, segments of 12 frames, delivery batches of 2 segments, closed GOPs of 12:
  A   uninterrupted run: masters, batches, assembled and tagged film (the reference of every other case)
  B   renderer killed during segment 2 (frames written, manifest not): resumed; only segment 2 rendered again
  C   a finished segment's manifest deleted, another's corrupted: rebuilt from the frame logs, nothing rendered
  D   a master truncated: detected, rendered again
  E   a frame record removed (an omitted frame): detected, rendered again
  F   the same output directory with another configuration: refused, nothing overwritten
  G   the delivery encoder killed mid-batch: the batch encoded again from its masters, nothing rendered
  H   bounded retention: masters deleted only after their batch is verified; film identical to A
Every case is compared with A: master frame hashes, batch file hashes, the film's decoded frames. Also the cost of creating a
renderer (per segment) against keeping it.
Run from the project venv: python tools/temporal02_production.py [child ...]"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time as clock
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import production as P  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/02/production"
FIRST, STOP = 13670, 13718


def plan(name, **kw):
    return replace(P.Plan("I6-REF", FIRST, STOP, str(OUT / name), ("width=1024", "height=512"), segment_frames=12, batch_segments=2,
                          gop_frames=12, crf=12.0, reserve_gib=5.0, pagefile_gib=2.0), **kw)


def child(argv):
    p = plan(argv[0], **json.loads(argv[1]) if len(argv) > 1 else {})
    P.run(p, stop_after=argv[2] if len(argv) > 2 and argv[2] != "-" else None)


def spawn(name, kw=None, stop_after=None):
    return subprocess.Popen([sys.executable, __file__, "child", name, json.dumps(kw or {}), stop_after or "-"])


def kill_tree(p):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    p.wait()


def wait_for(cond, p, timeout=900):
    began = clock.time()
    while clock.time() - began < timeout and p.poll() is None:
        if cond():
            return True
        clock.sleep(0.05)
    return False


def film_hash(d: Path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(d / "film.mp4"), "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return hashlib.sha256(raw).hexdigest()


def masters(pl):
    return {f"{a}-{b}": (P.read_json(pl.seg_path((a, b), "json")) or {}).get("hashes") for a, b in pl.segments()}


def batches(pl):
    return {f"{b[0][0]}": (P.read_json(pl.batch_path(b, "json")) or {}).get("sha256") for b in pl.batches()}


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    res = {}
    # A
    a = plan("A")
    t0 = clock.perf_counter()
    made = P.run(a)
    res["A"] = {"wall_s": clock.perf_counter() - t0, "made": {k: v for k, v in made.items() if k != "film"}, "film": made["film"],
                "film_decoded_sha256": film_hash(a.root())}
    ref_m, ref_b, ref_f = masters(a), batches(a), res["A"]["film_decoded_sha256"]
    print("A", json.dumps(res["A"]["film"]["problems"]), flush=True)

    def compare(pl, label):
        return {"masters_identical": masters(pl) == ref_m, "batches_identical": batches(pl) == ref_b,
                "film_identical": (pl.root() / "film.mp4").exists() and film_hash(pl.root()) == ref_f}
    # B: kill during segment 2 (frames being written to the master)
    b = plan("B")
    p = spawn("B")
    seg2 = b.segments()[1]
    killed = wait_for(lambda: len(P.frame_log(b, seg2)) >= 5, p)
    kill_tree(p)
    st = P.status(b)
    made = P.run(b)
    res["B"] = {"killed": killed, "status_after_kill": st, "rerun_made": {k: v for k, v in made.items() if k != "film"}, **compare(b, "B")}
    print("B", res["B"]["rerun_made"], compare(b, "B"), flush=True)
    # C: missing and corrupted manifests (masters intact)
    s0, s1 = b.segments()[0], b.segments()[2]
    for f in list(b.root().glob("delivery/*")) + [b.root() / "film.mp4", b.root() / "film.json"]:
        f.unlink(missing_ok=True)
    b.seg_path(s0, "json").unlink()
    b.seg_path(s1, "json").write_text('{"digest": "trunc', encoding="utf-8")
    made = P.run(b)
    res["C"] = {"rerun_made": {k: v for k, v in made.items() if k != "film"}, "rebuilt": [P.read_json(b.seg_path(s, "json")).get("rebuilt_from_frame_log") for s in (s0, s1)], **compare(b, "C")}
    print("C", res["C"], flush=True)
    # D: truncated master; E: omitted frame record
    d = b.seg_path(b.segments()[3], "mkv")
    d.write_bytes(d.read_bytes()[: d.stat().st_size // 2])
    e = P.read_json(b.seg_path(b.segments()[1], "json"))
    e["hashes"] = e["hashes"][:-1]
    P.write_json_atomic(b.seg_path(b.segments()[1], "json"), e)
    res["DE_detected"] = {"truncated": P.verify_segment(b, b.segments()[3]), "omitted": P.verify_segment(b, b.segments()[1])}
    for f in list(b.root().glob("delivery/*")) + [b.root() / "film.mp4", b.root() / "film.json"]:
        f.unlink(missing_ok=True)
    made = P.run(b)
    res["DE"] = {"rerun_made": {k: v for k, v in made.items() if k != "film"}, **compare(b, "DE")}
    print("DE", res["DE_detected"], res["DE"], flush=True)
    # F: configuration mismatch
    f = replace(b, overrides=b.overrides + ("cinema_exposure=0.1",))
    before = {p_.name: p_.stat().st_mtime for p_ in b.root().rglob("*")}
    for g in list(b.root().glob("delivery/*")):
        g.unlink()
    try:
        P.run(f)
        res["F"] = {"refused": False}
    except P.IntegrityError as err:
        res["F"] = {"refused": True, "message": str(err)}
    res["F"]["masters_untouched"] = all(p_.stat().st_mtime == before.get(p_.name) for p_ in b.root().glob("masters/*"))
    print("F", res["F"], flush=True)
    # G: encoder killed mid-batch
    g = plan("G")
    P.run(g, stop_after="render")
    p = spawn("G")
    hit = wait_for(lambda: any(g.root().glob("delivery/*.partial.mp4")), p)
    clock.sleep(1.0)
    kill_tree(p)
    partials = [x.name for x in g.root().glob("delivery/*.partial*")]
    made = P.run(g)
    res["G"] = {"killed_during_encode": hit, "partials_after_kill": partials, "rerun_made": {k: v for k, v in made.items() if k != "film"}, **compare(g, "G")}
    print("G", res["G"], flush=True)
    # H: bounded retention
    h = plan("H", retention="bounded")
    made = P.run(h)
    res["H"] = {"masters_left": [x.name for x in h.root().glob("masters/*.mkv")], "film_identical": film_hash(h.root()) == ref_f,
                "batches_identical": batches(h) == ref_b, "rerun_after_completion": {k: v for k, v in P.run(h).items() if k != "film"}}
    print("H", res["H"], flush=True)
    # renderer creation cost
    from cosmic_engine.offline import OfflineRenderer, PRESETS
    costs = {}
    for w, hgt in ((1024, 512), (7680, 3840)):
        t0 = clock.perf_counter()
        r = OfflineRenderer(replace(PRESETS["I6-REF"], width=w, height=hgt), require_renderer="RTX 3050")
        made_s = clock.perf_counter() - t0
        t0 = clock.perf_counter()
        r.close()
        costs[f"{w}x{hgt}"] = {"create_s": made_s, "close_s": clock.perf_counter() - t0}
    res["renderer_lifetime"] = costs
    (OUT / "production.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(costs))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(sys.argv[2:])
    else:
        main()
