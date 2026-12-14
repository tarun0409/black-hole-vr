"""TEMPORAL-01/02 sections 14-17: standard 10-bit x265 on longer native 8K motion, GOP and batch boundaries.

  source WINDOW    180 production frames (3 s) of I6-REF at 7680 x 3840, rendered once by cosmic_engine.production into
                   lossless FFV1 segments of 60 frames (the workflow's own render stage: memory, VRAM, timing recorded)
  encode WINDOW    candidates from the joined masters, one encoder at a time (peak working set and committed memory):
                     std-crf16/13/12   x265 defaults, CRF, 10-bit 4:2:0, continuous (x265 default GOP)
                     std-crf8          higher-quality reference
                     light-crf12       the TEMPORAL-01/01 light settings (control)
                     std-240M          average bitrate 240 Mbit/s
                     std-crf12-gop60   closed GOPs of 60 frames, no scene cuts
                     std-crf12-batch60 three 60-frame batches encoded separately and joined without re-encoding
                   all with left chroma siting signalled and used (out_chroma_loc=left, chromaloc=0), BT.709 limited range
  analyse WINDOW   every decoded frame against the master (10-bit R'G'B' codes): luma RMS and p99 per frame (pulses at
                   GOP and batch boundaries), frame-to-frame residual; for 12 frames also regional measures (disk detail,
                   star peaks and saturation, near-black); packet sizes and key frames
Run from the project venv: python tools/temporal02_encode.py source|encode|analyse WINDOW"""
from __future__ import annotations

import json
import subprocess
import sys
import time as clock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01_encode as E1  # noqa: E402
from cosmic_engine import production as P  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/02/encode"
SOURCES = {"distant": 360, "close-disk": 12262}
N = 180
W, H = 7680, 3840
VF = "scale=out_color_matrix=bt709:out_range=tv:out_chroma_loc=left,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"


def plan(window):
    return P.Plan("I6-REF", SOURCES[window], SOURCES[window] + N, str(OUT / window / "production"), segment_frames=60, batch_segments=3,
                  reserve_gib=20.0, pagefile_gib=12.0)


def source(window):
    import threading
    pl = plan(window)
    stop, vram = threading.Event(), []
    th = threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True)
    th.start()
    began = clock.perf_counter()
    try:
        made = P.run(pl, stop_after="render")
    finally:
        stop.set()
    rec = {"made": made, "wall_s": clock.perf_counter() - began, "renderer_process_memory": E1.own_memory(),
           "vram_mib_peak": max(vram) if vram else None, "segments": {f"{a}-{b}": P.read_json(pl.seg_path((a, b), "json")) for a, b in pl.segments()}}
    for s in rec["segments"].values():
        s.pop("hashes", None)
        s.pop("times", None)
    (OUT / window / "source.json").write_text(json.dumps(rec, indent=1))
    print(json.dumps({k: v for k, v in rec.items() if k != "segments"}, indent=1))


def x265(crf=None, rate=None, params="", light=False):
    base = "log-level=error:chromaloc=0"
    if light:
        base += ":frame-threads=1:rc-lookahead=8:bframes=3"
    if params:
        base += ":" + params
    rc = ["-crf", str(crf)] if crf is not None else ["-b:v", rate]
    return ["-c:v", "libx265", "-preset", "medium", *rc, "-profile:v", "main10", "-tag:v", "hvc1", "-x265-params", base, "-pix_fmt", "yuv420p10le"]


CANDIDATES = {"std-crf16": x265(16), "std-crf13": x265(13), "std-crf12": x265(12), "std-crf8": x265(8), "light-crf12": x265(12, light=True),
              "std-240M": x265(rate="240M"), "std-crf12-gop60": x265(12, params="keyint=60:min-keyint=60:no-open-gop=1:scenecut=0")}


def concat_list(window):
    pl = plan(window)
    lst = OUT / window / "masters.txt"
    lst.write_text("".join(f"file '{pl.seg_path(s, 'mkv').resolve().as_posix()}'\n" for s in pl.segments()), encoding="utf-8")
    return lst, pl


def run_encoder(cmd, out):
    began = clock.perf_counter()
    p = subprocess.Popen(cmd)
    low = P.free_gib(out.parent)
    while p.poll() is None:
        low = min(low, P.free_gib(out.parent))
        if low < 15.0:
            p.kill()
            p.wait()
            raise P.StorageError("free space below 15 GiB during encoding")
        clock.sleep(0.5)
    if p.returncode:
        raise RuntimeError(f"encoder failed {p.returncode}")
    return {"encode_s": clock.perf_counter() - began, **E1.peak_memory(p._handle), "free_gib_min": low}


def encode(window):
    lst, pl = concat_list(window)
    folder = OUT / window
    res = json.loads((folder / "encode.json").read_text()) if (folder / "encode.json").exists() else {}
    for name, args in CANDIDATES.items():
        if name in res:
            continue
        out = folder / f"{name}.mp4"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-vf", VF, *args, "-r", "60", str(out)]
        res[name] = {"command": cmd, **run_encoder(cmd, out), "bytes": out.stat().st_size, "mbps": out.stat().st_size * 8 / (N / 60) / 1e6}
        print(name, json.dumps({k: v for k, v in res[name].items() if k != "command"}), flush=True)
        (folder / "encode.json").write_text(json.dumps(res, indent=1))
    if "std-crf12-batch60" not in res:
        parts, mem = [], []
        for k, seg in enumerate(pl.segments()):
            out = folder / f"batch60-{k}.mp4"
            cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(pl.seg_path(seg, "mkv")), "-vf", VF, *x265(12), "-r", "60", str(out)]
            mem.append(run_encoder(cmd, out))
            parts.append(out)
        blist = folder / "batch60.txt"
        blist.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
        joined = folder / "std-crf12-batch60.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(blist), "-c", "copy", str(joined)], check=True)
        res["std-crf12-batch60"] = {"parts": mem, "encode_s": sum(m["encode_s"] for m in mem), "peak_committed_gib": max(m["peak_committed_gib"] for m in mem),
                                    "peak_working_set_gib": max(m["peak_working_set_gib"] for m in mem), "bytes": joined.stat().st_size,
                                    "mbps": joined.stat().st_size * 8 / (N / 60) / 1e6}
        (folder / "encode.json").write_text(json.dumps(res, indent=1))
    print("encoded", window)


def packets(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time,size,flags", "-of", "json", str(path)],
                       capture_output=True, text=True, check=True)
    p = sorted(json.loads(r.stdout)["packets"], key=lambda x: float(x["pts_time"]))
    return [int(x["size"]) for x in p], [i for i, x in enumerate(p) if "K" in x["flags"]], [float(x["pts_time"]) for x in p]


def analyse(window):
    lst, pl = concat_list(window)
    folder = OUT / window
    res = json.loads((folder / "analyse.json").read_text()) if (folder / "analyse.json").exists() else {}
    detail_frames = set(range(0, N, 15))
    skip = {"close-disk": {"std-crf8"}}.get(window, set())     # the high-quality reference is analysed on the distant window only (time)
    for name in list(CANDIDATES) + ["std-crf12-batch60"]:
        if name in res or name in skip or not (folder / f"{name}.mp4").exists():
            continue
        sizes, keys, pts = packets(folder / f"{name}.mp4")
        per = {"luma_rms": [], "luma_p99": [], "d1_rms": []}
        regional = {}
        prev = None
        master = _master_frames(lst)
        for k, (ref, cand) in enumerate(zip(master, E1.frames_of(folder / f"{name}.mp4", "scale=in_color_matrix=bt709:in_range=tv:in_chroma_loc=left"))):
            yr = ref.astype(np.float32) @ E1.WEIGHTS
            yc = cand.astype(np.float32) @ E1.WEIGHTS
            e = yc - yr
            per["luma_rms"].append(float(np.sqrt((e ** 2).mean())))
            per["luma_p99"].append(float(np.percentile(np.abs(e[::4, ::4]), 99)))
            if prev is not None:
                per["d1_rms"].append(float(np.sqrt(((e - prev) ** 2).mean())))
            prev = e
            if k in detail_frames:
                m = E1.masks_of(ref)
                r32, c32 = ref.astype(np.float32), cand.astype(np.float32)
                row = {g: float(np.sqrt((e[mk] ** 2).mean())) for g, mk in m.items() if mk.any()}
                row["disk_detail"] = E1.laplace_energy(yc, m["disk"]) / max(E1.laplace_energy(yr, m["disk"]), 1e-9) if m["disk"].any() else None
                if m["star_peaks"].any():
                    pk = m["star_peaks"]
                    br, bc = E1.box(yr, 4), E1.box(yc, 4)
                    sat = lambda x: (x.max(-1) - x.min(-1)) / np.maximum(x.max(-1), 1.0)
                    row["star_peak"] = float(np.median((yc[pk] - bc[pk]) / np.maximum(yr[pk] - br[pk], 1.0)))
                    row["star_saturation"] = float(np.median(sat(c32[pk]) / np.maximum(sat(r32[pk]), 1e-3)))
                if m["near_black"].any():
                    nb = m["near_black"]
                    row["near_black_levels"] = [int(np.unique(np.round(yc[nb])).size), int(np.unique(np.round(yr[nb])).size)]
                regional[k] = row
        res[name] = {"frames": len(per["luma_rms"]), "packet_bytes": sizes, "keyframes": keys, "pts_steps": sorted({round(b - a, 6) for a, b in zip(pts, pts[1:])}),
                     **per, "regional": regional}
        print(name, "frames", len(per["luma_rms"]), "rms mean", np.mean(per["luma_rms"]).round(3), "keys", keys, flush=True)
        (folder / "analyse.json").write_text(json.dumps(res, indent=1))


def _master_frames(lst):
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 6)
    size = W * H * 6
    try:
        while True:
            buf = p.stdout.read(size)
            if len(buf) < size:
                break
            g, b, r = np.frombuffer(buf, np.uint16).reshape(3, H, W)
            yield np.stack([r, g, b], -1)
    finally:
        p.stdout.close()
        p.wait()


def summary(window):
    """Compact per-candidate figures from encode.json and analyse.json, including GOP and batch-boundary pulses."""
    folder = OUT / window
    enc = json.loads((folder / "encode.json").read_text())
    ana = json.loads((folder / "analyse.json").read_text())
    out = {}
    for name, a in ana.items():
        rms, d1 = np.array(a["luma_rms"]), np.array(a["d1_rms"])
        keys = [k for k in a["keyframes"] if k > 0]
        nonkey = np.array([i for i in range(1, len(rms)) if i not in keys])
        pulse = lambda v, idx: float(np.mean([v[i] for i in idx]) / np.median(v[nonkey[nonkey < len(v)]])) if idx else None
        e = enc.get(name, {})
        reg = {}
        for row in a["regional"].values():
            for g, v in row.items():
                if isinstance(v, (int, float)) and v is not None:
                    reg.setdefault(g, []).append(v)
        out[name] = {"mbps": round(e.get("mbps", 0), 1), "encode_s_per_frame": round(e.get("encode_s", 0) / N, 3),
                     "peak_committed_gib": e.get("peak_committed_gib"), "keyframes": a["keyframes"], "pts_steps": a["pts_steps"],
                     "luma_rms_mean": round(float(rms.mean()), 3), "luma_rms_max": round(float(rms.max()), 3),
                     "luma_p99_mean": round(float(np.mean(a["luma_p99"])), 3), "luma_p99_max": round(float(np.max(a["luma_p99"])), 3),
                     "d1_rms_mean": round(float(d1.mean()), 3), "d1_rms_max": round(float(d1.max()), 3),
                     "keyframe_rms_pulse": pulse(rms, keys), "keyframe_d1_pulse": pulse(d1, [k - 1 for k in keys]),
                     "regional_rms_mean": {g: round(float(np.mean(v)), 3) for g, v in reg.items()}}
    (folder / "summary.json").write_text(json.dumps(out, indent=1))
    for name, r in out.items():
        print(window, name, {k: v for k, v in r.items() if k not in ("keyframes", "regional_rms_mean")})


if __name__ == "__main__":
    {"source": source, "encode": encode, "analyse": analyse, "summary": summary}[sys.argv[1]](sys.argv[2])
