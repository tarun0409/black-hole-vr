"""TEMPORAL-01/03 sections 17-21: native 7680 x 3840 production trial of I7-DEV through cosmic_engine.production, with
recovery and integrity tests on the real workflow.

Passages (I7-DEV, actual refinement and exact field; lossless checkpoints of 60 frames):
  distant  frames 360-600 (4 s from film second 6, 60 -> ~58 r_g): delivery batches of 2 segments (boundary at 480);
           its first 180 frames are the frames of TEMPORAL-01/02's I6-REF "distant" masters (matched comparison)
  strong   frames 13622-13742 (2 s around the photon sphere, 13682): batches of 1 segment (boundary at 13682)
Steps (one renderer or encoder process at a time; each is a command):
  render-distant   rendering killed during the third segment (after 10 of its frames), then resumed: only the
                   interrupted and later segments are rendered; per-frame stage timing from the frame logs
  manifests        a finished segment's manifest deleted, another's corrupted: rebuilt from frame logs without
                   rendering; another configuration on the same directory is refused, nothing overwritten
  render-strong    uninterrupted
  verify-cost      per segment: full decode-and-hash against the file-hash check (section 20)
  deliver NAME GOP the encode and assembly stages (x265 CRF 12, closed GOP of GOP frames): for distant the encoder is
                   killed mid-way through its second batch first, and the batch encoded again from masters;
                   assembled films are checked (frames, timestamps, colour tags, chroma siting, spherical boxes)
  corrupt          a byte of a delivered batch flipped: refused, re-encoded from masters only, film identical
  bounded          a copy of the distant masters under bounded retention: masters deleted only after the content
                   check; then a delivery deleted: its segments re-rendered from provenance and compared with the
                   original frame hashes (deterministic re-rendering on this machine and driver)
Results: renders/refinements/TEMPORAL-01/03/trial/trial.json
Run from the project venv: python tools/temporal03_trial.py STEP [args]"""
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

OUT = ROOT / "renders/refinements/TEMPORAL-01/03/trial"
REC = OUT / "trial.json"
PASSAGES = {"distant": (360, 600, 2), "strong": (13622, 13742, 1)}


def plan(name, base=None, **kw):
    first, stop, per_batch = PASSAGES[base or name]
    return replace(P.Plan("I7-DEV", first, stop, str(OUT / name), segment_frames=60, batch_segments=per_batch, gop_frames=60,
                          crf=12.0, reserve_gib=20.0, pagefile_gib=12.0), **kw)


def record(key, value):
    rec = json.loads(REC.read_text()) if REC.exists() else {}
    rec[key] = value
    REC.parent.mkdir(parents=True, exist_ok=True)
    REC.write_bytes(json.dumps(rec, indent=1, default=str).encode())
    print(key, json.dumps(value, default=str)[:1500], flush=True)


def child(argv):
    name, kw, stop_after = argv[0], json.loads(argv[1]), argv[2]
    base = kw.pop("_base", None)
    made = P.run(plan(name, base, **kw), stop_after=None if stop_after == "-" else stop_after)
    print("MADE", json.dumps(made, default=str), flush=True)


def spawn(name, kw=None, stop_after=None):
    return subprocess.Popen([sys.executable, __file__, "child", name, json.dumps(kw or {}), stop_after or "-"],
                            stdout=subprocess.PIPE, text=True)


def finish(p):
    out = p.communicate()[0]
    made = [ln[5:] for ln in out.splitlines() if ln.startswith("MADE ")]
    return {"exit": p.returncode, "made": json.loads(made[-1]) if made else None}


def kill_tree(p):
    subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True)
    p.wait()


def wait_for(cond, p, timeout=7200):
    began = clock.time()
    while clock.time() - began < timeout and p.poll() is None:
        if cond():
            return True
        clock.sleep(0.2)
    return False


def frame_stats(pl):
    out = {}
    for seg in pl.segments():
        log = P.frame_log(pl, seg)
        man = P.read_json(pl.seg_path(seg, "json")) or {}
        if not log:
            continue
        keys = sorted({k for e in log for k in e.get("timing", {})})
        out[f"{seg[0]}-{seg[1]}"] = {"frames": len(log), "render_s_mean": sum(e.get("render_s", 0) for e in log) / len(log),
                                     "write_s_mean": sum(e.get("write_s", 0) for e in log) / len(log),
                                     "pack_hash_s_mean": sum(e.get("pack_hash_s", 0) for e in log) / len(log),
                                     "timing_mean": {k: sum(e["timing"].get(k, 0) for e in log) / len(log) for k in keys},
                                     "samples": sorted({e.get("samples") for e in log}), "verify_s": man.get("verify_s"),
                                     "render_s": man.get("render_s"), "master_bytes": man.get("master_bytes"),
                                     "writer_memory": man.get("writer_memory")}
    return out


def render_distant():
    pl = plan("distant")
    seg3 = pl.segments()[2]
    began = clock.time()
    p = spawn("distant", stop_after="render")
    hit = wait_for(lambda: len(P.frame_log(pl, seg3)) >= 10, p)
    kill_tree(p)
    status = P.status(pl)
    partials = sorted(x.name for x in pl.root().rglob("*.partial*"))
    r = finish(spawn("distant", stop_after="render"))
    record("render_distant", {"killed_in_segment": list(seg3), "killed": hit, "status_after_kill": status, "partials_after_kill": partials,
                              "resumed": r, "wall_s": clock.time() - began, "frames": frame_stats(pl),
                              "free_gib_after": P.free_gib(pl.root())})


def manifests():
    pl = plan("distant")
    s0, s1 = pl.segments()[0], pl.segments()[1]
    keep = {s: pl.seg_path(s, "json").read_bytes() for s in (s0, s1)}
    pl.seg_path(s0, "json").unlink()
    pl.seg_path(s1, "json").write_text("{corrupt", encoding="utf-8")
    t0 = clock.time()
    res = {"missing": P.verify_segment(pl, s0), "corrupt": P.verify_segment(pl, s1), "rebuild_s": clock.time() - t0}
    res["rebuilt_hashes_equal"] = all(json.loads(keep[s])["hashes"] == P.read_json(pl.seg_path(s, "json"))["hashes"] for s in (s0, s1))
    other = replace(pl, overrides=("cinema_exposure=0.1",))
    res["other_configuration"] = P.verify_segment(other, s0)
    try:
        P.run(other, stop_after="render")
        res["other_configuration_run"] = "ran (unexpected)"
    except P.IntegrityError as e:
        res["other_configuration_run"] = f"refused: {e}"
    res["masters_unchanged"] = all(P.verify_segment(pl, s, deep=True)[0] for s in pl.segments())
    record("manifests", res)


def render_strong():
    pl = plan("strong")
    began = clock.time()
    r = finish(spawn("strong", stop_after="render"))
    record("render_strong", {"run": r, "wall_s": clock.time() - began, "frames": frame_stats(pl), "free_gib_after": P.free_gib(pl.root())})


def verify_cost():
    res = {}
    for name in ("distant", "strong"):
        pl = plan(name)
        for seg in pl.segments():
            n = seg[1] - seg[0]
            t0 = clock.perf_counter()
            deep = P.verify_segment(pl, seg, deep=True)
            t1 = clock.perf_counter()
            fast = P.verify_segment(pl, seg)
            t2 = clock.perf_counter()
            res[f"{name}:{seg[0]}-{seg[1]}"] = {"deep": deep, "deep_s_per_frame": (t1 - t0) / n, "file": fast, "file_s_per_frame": (t2 - t1) / n,
                                               "master_gb": pl.seg_path(seg, "mkv").stat().st_size / 1e9}
    record("verify_cost", res)


def film_hash(pl):
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(pl.root() / "film.mp4"), "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"],
                         stdout=subprocess.PIPE)
    h = hashlib.sha256()
    for chunk in iter(lambda: p.stdout.read(1 << 24), b""):
        h.update(chunk)
    p.wait()
    return h.hexdigest()


def deliver(name, gop):
    gop = int(gop)
    pl = plan(name, gop_frames=gop)
    res = {"gop": gop}
    if name == "distant":
        b2 = pl.batches()[1]
        partial = pl.batch_path(b2, "mp4").with_name(pl.batch_path(b2, "mp4").stem + ".partial.mp4")
        p = spawn(name, {"gop_frames": gop})
        hit = wait_for(lambda: partial.exists() and partial.stat().st_size > 5e6, p)
        kill_tree(p)
        res["encoder_killed_in_batch"] = [b2[0][0], b2[-1][1]]
        res["killed"] = hit
        res["status_after_kill"] = P.status(pl)
        res["partials_after_kill"] = sorted(x.name for x in pl.root().rglob("*.partial*"))
    began = clock.time()
    r = finish(spawn(name, {"gop_frames": gop}))
    res["run"] = r
    res["wall_s"] = clock.time() - began
    res["batches"] = {f"{b[0][0]}-{b[-1][1]}": {k: v for k, v in (P.read_json(pl.batch_path(b, "json")) or {}).items()
                                                 if k not in ("command",) and not (k == "content")} for b in pl.batches()}
    for b in pl.batches():
        c = (P.read_json(pl.batch_path(b, "json")) or {}).get("content", {})
        res["batches"][f"{b[0][0]}-{b[-1][1]}"]["content_summary"] = {"frames": c.get("frames"), "rms_max": c.get("rms_max"),
                                                                       "p999_max": max(c.get("luma_p999") or [0]), "problems": c.get("problems")}
    res["film"] = P.read_json(pl.root() / "film.json")
    res["film_decoded_sha256"] = film_hash(pl)
    res["deep_batches"] = {f"{b[0][0]}": P.verify_batch(pl, b, deep=True) for b in pl.batches()}
    res["seek"] = seek_check(pl)
    record(f"deliver_{name}", res)


def seek_check(pl):
    """Decode frames at each batch boundary by seeking, against sequential decoding of the same frames."""
    film = pl.root() / "film.mp4"
    cfg = pl.config()
    size = cfg.width * cfg.height * 3
    out = {}
    for b in pl.batches()[1:]:
        k = b[0][0] - pl.first
        seq = subprocess.run(["ffmpeg", "-v", "error", "-i", str(film), "-vf", f"trim=start_frame={k}:end_frame={k + 1}", "-frames:v", "1",
                              "-f", "rawvideo", "-pix_fmt", "yuv420p10le", "-"], capture_output=True).stdout
        sk = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{k / cfg.fps:.6f}", "-i", str(film), "-frames:v", "1", "-f", "rawvideo",
                             "-pix_fmt", "yuv420p10le", "-"], capture_output=True).stdout
        out[str(b[0][0])] = {"bytes": [len(seq), len(sk)], "identical": len(seq) == size and seq == sk}
    return out


def corrupt():
    pl = plan("distant")
    before = json.loads(REC.read_text())["deliver_distant"]["film_decoded_sha256"]
    gop = json.loads(REC.read_text())["deliver_distant"]["gop"]
    pl = replace(pl, gop_frames=gop)
    b = pl.batches()[1]
    path = pl.batch_path(b, "mp4")
    data = bytearray(path.read_bytes())
    data[len(data) // 3] ^= 0x5A
    path.write_bytes(bytes(data))
    res = {"verify_after_corruption": P.verify_batch(pl, b)}
    r = finish(spawn("distant", {"gop_frames": gop}))
    res["rerun"] = r
    res["film_identical"] = film_hash(pl) == before
    res["verify_after"] = P.verify_batch(pl, b, deep=True)
    record("corrupt", res)


def bounded():
    src, dst = plan("distant"), plan("distant-bounded", "distant", retention="bounded")
    gop = json.loads(REC.read_text())["deliver_distant"]["gop"]
    dst = replace(dst, gop_frames=gop)
    if dst.root().exists():
        shutil.rmtree(dst.root())
    (dst.root() / "masters").mkdir(parents=True)
    for f in (src.root() / "masters").iterdir():
        if not f.name.endswith(".partial"):
            shutil.copy2(f, dst.root() / "masters" / f.name)
    res = {"copied_gb": sum(f.stat().st_size for f in (dst.root() / "masters").iterdir()) / 1e9}
    r = finish(spawn("distant-bounded", {"_base": "distant", "retention": "bounded", "gop_frames": gop}))
    res["run"] = r
    res["masters_left"] = sorted(f.name for f in (dst.root() / "masters").glob("*.mkv"))
    res["film_identical_to_keep"] = film_hash(dst) == json.loads(REC.read_text())["deliver_distant"]["film_decoded_sha256"]
    b2 = dst.batches()[1]
    dst.batch_path(b2, "mp4").unlink()
    res["after_delivery_deleted"] = P.status(dst)
    t0 = clock.time()
    r2 = finish(spawn("distant-bounded", {"_base": "distant", "retention": "bounded", "gop_frames": gop}))
    res["rerun"] = r2
    res["rerun_wall_s"] = clock.time() - t0
    same = {}
    for seg in b2:
        orig = P.read_json(src.seg_path(seg, "json"))["hashes"]
        new = [e["sha256"] for e in P.frame_log(dst, seg)]
        same[f"{seg[0]}-{seg[1]}"] = {"frames": len(new), "identical_frame_hashes": orig == new}
    res["rerendered_vs_original"] = same
    res["film_identical_after_rerender"] = film_hash(dst) == json.loads(REC.read_text())["deliver_distant"]["film_decoded_sha256"]
    res["provenance_keys"] = sorted((P.read_json(dst.root() / "provenance.json") or {}).keys())
    record("bounded", res)


if __name__ == "__main__":
    if sys.argv[1] == "child":
        child(sys.argv[2:])
    else:
        {"render-distant": render_distant, "manifests": manifests, "render-strong": render_strong, "verify-cost": verify_cost,
         "deliver": lambda: deliver(*sys.argv[2:4]), "corrupt": corrupt, "bounded": bounded,
         "seek": lambda: record("seek", {n: seek_check(replace(plan(n), gop_frames=60)) for n in ("distant", "strong")})}[sys.argv[1]]()
