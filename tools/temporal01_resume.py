"""TEMPORAL-01/01 section 23: interruption, resume, replay and segment boundaries (docs/TEMPORAL-01-01.md).

At 1024 x 512 through the unchanged production path (render_segment, I6-REF otherwise as preset), 36 photon-sphere frames:
  1. per-frame PNG mode (16-bit), uninterrupted: the lossless master of the test
  2. the same with the renderer process killed after 3 finished frames, a truncated sidecar planted, then resumed
  3. streamed segments of 12 frames (hevc-light10), the middle one killed mid-way and the run resumed; the segments joined
     without re-encoding (concat demuxer) and compared with a single 36-frame encode: frame count, timestamps, per-frame
     packet size and key frames, brightness and error against the master at the boundaries; contiguity check of the
     segment records; a 36-frame audio track muxed against the joined video
Run from the project venv: python tools/temporal01_resume.py [child ARGS]"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import time as clock
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import media, offline as O  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/01/resume"
FIRST, COUNT, SEG = 13670, 36, 12
FILM = O.Shot("film", 0.0, O.FILM_SECONDS)


def cfg():
    return replace(O.PRESETS["I6-REF"], width=1024, height=512)


def child(argv):
    mode, out, first, stop = argv[0], Path(argv[1]), int(argv[2]), int(argv[3])
    O.render_segment(cfg(), FILM, range(first, stop), out, require_renderer="RTX 3050", encode="hevc-light10" if mode == "stream" else None)


def spawn(mode, out, first, stop):
    return subprocess.Popen([sys.executable, __file__, "child", mode, str(out), str(first), str(stop)])


def kill_after(p, condition, timeout=600):
    began = clock.time()
    while p.poll() is None and clock.time() - began < timeout:
        if condition():
            p.kill()
            p.wait()
            return True
        clock.sleep(0.05)
    return False


def file_hash(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sidecar_core(p):
    m = json.loads(Path(p).read_text())
    m.pop("timing", None)
    return m


def decode(path, fmt="gbrp10le"):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-vf", "scale=in_color_matrix=bt709:in_range=tv", "-f", "rawvideo", "-pix_fmt", fmt, "-"],
                         capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint16).reshape(-1, 3, 512, 1024)
    return np.stack([a[:, 2], a[:, 0], a[:, 1]], -1)      # R, G, B


def master_frames(folder, first, count):
    out = []
    for i in range(first, first + count):
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(folder / f"frame_{i:06d}.png"), "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
                             capture_output=True, check=True).stdout
        out.append(np.round(np.frombuffer(raw, np.uint16).reshape(512, 1024, 3).astype(np.float64) * 1023 / 65535))
    return np.stack(out)


def packets(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_packets", "-show_entries", "packet=pts_time,size,flags",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    p = json.loads(r.stdout)["packets"]
    p.sort(key=lambda x: float(x["pts_time"]))
    return p


def check_segments(folders):
    """Contiguity of segment records: no gap, no overlap, frame counts equal to the encoded streams."""
    issues, expected = [], None
    for f in folders:
        rec = json.loads((f / "segment.json").read_text())
        a, b = rec["frames"]
        if expected is not None and a != expected:
            issues.append(f"{f.name}: starts at {a}, expected {expected} ({'gap' if a > expected else 'overlap'})")
        expected = b
        n = len(packets(f / "hevc-light10.mp4"))
        if n != b - a:
            issues.append(f"{f.name}: {n} encoded frames for {b - a}")
        idx = [m["frame_index"] for m in rec["frame_meta"]]
        if idx != list(range(a, b)):
            issues.append(f"{f.name}: frame indices {idx[:3]}... not contiguous")
    return issues


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    res = {"config_digest": cfg().digest(), "frames": [FIRST, FIRST + COUNT]}
    # 1. uninterrupted per-frame run (the master)
    a = OUT / "png-a"
    began = clock.perf_counter()
    O.render_segment(cfg(), FILM, range(FIRST, FIRST + COUNT), a, require_renderer="RTX 3050")
    res["png_uninterrupted_s"] = clock.perf_counter() - began
    # 2. interrupted per-frame run, a truncated sidecar, resumed
    b = OUT / "png-b"
    p = spawn("png", b, FIRST, FIRST + 8)
    killed = kill_after(p, lambda: len(list(b.glob("frame_*.json"))) >= 3)
    done = sorted(x.name for x in b.glob("frame_*.json"))
    nxt = FIRST + len(done)
    (b / f"frame_{nxt:06d}.png").write_bytes((a / f"frame_{nxt:06d}.png").read_bytes()[:1000])
    (b / f"frame_{nxt:06d}.json").write_text((a / f"frame_{nxt:06d}.json").read_text()[:200])
    resumed = O.render_segment(cfg(), FILM, range(FIRST, FIRST + 8), b, require_renderer="RTX 3050")
    same_png = all(file_hash(a / f"frame_{i:06d}.png") == file_hash(b / f"frame_{i:06d}.png") for i in range(FIRST, FIRST + 8))
    same_meta = all(sidecar_core(a / f"frame_{i:06d}.json") == sidecar_core(b / f"frame_{i:06d}.json") for i in range(FIRST, FIRST + 8))
    res["png_resume"] = {"killed": killed, "finished_before_kill": len(done), "planted_truncated_frame": nxt, "resume": resumed,
                         "identical_png": same_png, "identical_sidecars_without_timing": same_meta,
                         "partials_left": [x.name for x in b.glob("*.partial")]}
    print(json.dumps(res["png_resume"]), flush=True)
    # 3. streamed segments, the middle one interrupted, then resumed
    segs = [OUT / f"seg{k}" for k in range(COUNT // SEG)]
    O.render_segment(cfg(), FILM, range(FIRST, FIRST + SEG), segs[0], require_renderer="RTX 3050", encode="hevc-light10")
    p = spawn("stream", segs[1], FIRST + SEG, FIRST + 2 * SEG)
    began = clock.time()
    killed = kill_after(p, lambda: clock.time() - began > 25)
    clock.sleep(3.0)                      # the orphaned encoder sees its input close and exits
    left = sorted(x.name for x in segs[1].glob("*")) if segs[1].exists() else []
    runs = []
    for k, f in enumerate(segs):
        runs.append(O.render_segment(cfg(), FILM, range(FIRST + k * SEG, FIRST + (k + 1) * SEG), f, require_renderer="RTX 3050", encode="hevc-light10"))
    res["stream_resume"] = {"killed_mid_segment": killed, "left_after_kill": left, "runs": runs}
    # an uninterrupted second encode of the middle segment: replay determinism
    again = OUT / "seg1-again"
    O.render_segment(cfg(), FILM, range(FIRST + SEG, FIRST + 2 * SEG), again, require_renderer="RTX 3050", encode="hevc-light10")
    res["stream_resume"]["middle_segment_identical_decoded"] = bool((decode(again / "hevc-light10.mp4") == decode(segs[1] / "hevc-light10.mp4")).all())
    res["stream_resume"]["middle_segment_identical_file"] = file_hash(again / "hevc-light10.mp4") == file_hash(segs[1] / "hevc-light10.mp4")
    res["segment_check"] = check_segments(segs)
    # single encode and join
    single = OUT / "single"
    O.render_segment(cfg(), FILM, range(FIRST, FIRST + COUNT), single, require_renderer="RTX 3050", encode="hevc-light10")
    lst = OUT / "concat.txt"
    lst.write_text("".join(f"file '{(f / 'hevc-light10.mp4').as_posix()}'\n" for f in segs))
    joined = OUT / "joined.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)], check=True)
    pj, ps = packets(joined), packets(single / "hevc-light10.mp4")
    master = master_frames(a, FIRST, COUNT)
    dj, ds = decode(joined).astype(np.float64), decode(single / "hevc-light10.mp4").astype(np.float64)
    w = np.array([0.2126, 0.7152, 0.0722])
    def per_frame(d):
        return {"mean_y": [float((x @ w).mean()) for x in d], "rms_error_vs_master": [float(np.sqrt((((x - m) @ w) ** 2).mean())) for x, m in zip(d, master)]}
    res["join"] = {"frames_joined": len(pj), "frames_single": len(ps),
                   "pts_joined": [float(x["pts_time"]) for x in pj], "pts_steps_unique": sorted({round(float(b_["pts_time"]) - float(a_["pts_time"]), 6) for a_, b_ in zip(pj, pj[1:])}),
                   "keyframes_joined": [i for i, x in enumerate(pj) if "K" in x["flags"]], "keyframes_single": [i for i, x in enumerate(ps) if "K" in x["flags"]],
                   "packet_bytes_joined": [int(x["size"]) for x in pj], "packet_bytes_single": [int(x["size"]) for x in ps],
                   "joined": per_frame(dj), "single": per_frame(ds), "master_mean_y": [float((m @ w).mean()) for m in master],
                   "probe_joined": media.probe(joined), "probe_segment": media.probe(segs[0] / "hevc-light10.mp4")}
    # audio: a tone of exactly the film's frames, muxed against the joined video
    av = OUT / "joined-audio.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(joined), "-f", "lavfi", "-i", f"sine=frequency=440:sample_rate=48000:duration={COUNT / 60.0}",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", str(av)], check=True)
    pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(av)], capture_output=True, text=True, check=True).stdout)
    res["audio"] = {s["codec_type"]: {"duration": float(s.get("duration", "nan")), "start_time": float(s.get("start_time", "nan"))} for s in pr["streams"]}
    (OUT / "resume.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "join"}, indent=1))
    print("join", {k: res["join"][k] for k in ("frames_joined", "frames_single", "pts_steps_unique", "keyframes_joined", "keyframes_single")})


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(sys.argv[2:])
    else:
        main()
