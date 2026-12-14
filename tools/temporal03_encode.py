"""TEMPORAL-01/03 sections 12-16: native 8K encoder memory, keyframe pulse and GOP/batch architecture.

Sources: the lossless 7680 x 3840 masters of TEMPORAL-01/02 (distant and close-disk, 180 frames of I6-REF each; not
re-rendered) and, once rendered, the I7-DEV production-trial masters (source name trial-<passage>).
Every encode runs alone (one ffmpeg process), sampled every 0.5 s for: the encoder's committed memory and working set
(peaks from the process counters), machine-wide commit charge and limit, available physical memory, page-file usage, free
space on the output drive and the output's size. Abort thresholds (the encoder is killed and the run recorded as aborted):
commit charge above 90% of the commit limit, or free space below 15 GiB. Available physical memory is recorded (minimum)
but does not stop an encode: Windows pages before commit fails (a 0.75 and then 0.25 GiB floor stopped encodes that commit
could hold; the aborted records are kept in encode/distant/aborted-*.json).

  encode SOURCE NAME [NAME...]   candidates from CANDIDATES (x265 10-bit 4:2:0, BT.709 limited, left chroma siting)
  analyse SOURCE NAME [NAME...]  every decoded frame against the master (10-bit R'G'B' codes): luma RMS and p99, the
                                 frame-to-frame residual change d1, regional measures every 15 frames (TEMPORAL-01/02 masks),
                                 packets and key frames; summary: keyframe pulses (into the key frame and its RMS),
                                 bitrate, memory, throughput
  summary SOURCE
Run from the project venv: python tools/temporal03_encode.py encode|analyse|summary SOURCE [NAMES]"""
from __future__ import annotations

import ctypes
import json
import shutil
import subprocess
import sys
import time as clock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01_encode as E1  # noqa: E402
import temporal02_encode as E2  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/03/encode"
OLD = ROOT / "renders/refinements/TEMPORAL-01/02/encode"
W, H = 7680, 3840
VF = E2.VF
FT1 = "frame-threads=1"     # decoded pictures are identical for frame threads 1-3 and pools 8 (TEMPORAL-01/03); 12.8 GiB
GOP60 = f"keyint=60:min-keyint=60:no-open-gop=1:scenecut=0:{FT1}"


def x265(crf=None, rate=None, params="", light=False, extra=()):
    return E2.x265(crf, rate, params, light) + list(extra)


# One variable at a time against std-crf12 (x265 defaults at preset medium) and std-crf12-gop60 (closed 60-frame GOPs).
CANDIDATES = {
    # Section 12: memory. Defaults on this 16-thread CPU: one pool of 16 threads; frame-threads chosen by x265 (logged).
    "std-crf12": x265(12),
    "ft1": x265(12, params="frame-threads=1"), "ft2": x265(12, params="frame-threads=2"), "ft3": x265(12, params="frame-threads=3"),
    "pools8": x265(12, params="pools=8"),
    "la10": x265(12, params="rc-lookahead=10"),
    "ref2": x265(12, params="ref=2"),
    "bf2": x265(12, params="bframes=2"),
    "light-crf12": x265(12, light=True),
    "ft1-pools8": x265(12, params="frame-threads=1:pools=8"),
    "ft1-crf8": x265(8, params="frame-threads=1"),               # the high-quality reference, at the memory of ft1
    "ft1-240M": x265(rate="240M", params="frame-threads=1"),
    # Section 14 (all with frame-threads=1: the default 4 frame threads exceed this machine's commit envelope): keyframe pulse at matched GOP (closed, 60 frames, aligned with the 60-frame lossless segments).
    "gop60": x265(12, params=GOP60),
    "gop60-ip16": x265(12, params=GOP60 + ":ipratio=1.6"),
    "gop60-ip12": x265(12, params=GOP60 + ":ipratio=1.2"),
    "gop60-pb12": x265(12, params=GOP60 + ":pbratio=1.2"),
    "gop60-crf10": x265(10, params=GOP60),
    "gop120": x265(12, params=f"keyint=120:min-keyint=120:no-open-gop=1:scenecut=0:{FT1}"),
    "gop180": x265(12, params=f"keyint=180:min-keyint=180:no-open-gop=1:scenecut=0:{FT1}"),
    "gop60-300M": x265(rate="300M", params=GOP60 + ":vbv-maxrate=450000:vbv-bufsize=900000"),
    "gop60-crf8": x265(8, params=GOP60),
}


class PerfInfo(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_ulong), ("CommitTotal", ctypes.c_size_t), ("CommitLimit", ctypes.c_size_t), ("CommitPeak", ctypes.c_size_t),
                ("PhysicalTotal", ctypes.c_size_t), ("PhysicalAvailable", ctypes.c_size_t), ("SystemCache", ctypes.c_size_t),
                ("KernelTotal", ctypes.c_size_t), ("KernelPaged", ctypes.c_size_t), ("KernelNonpaged", ctypes.c_size_t),
                ("PageSize", ctypes.c_size_t), ("HandleCount", ctypes.c_ulong), ("ProcessCount", ctypes.c_ulong), ("ThreadCount", ctypes.c_ulong)]


def machine():
    p = PerfInfo()
    p.cb = ctypes.sizeof(p)
    ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p), p.cb)
    g = p.PageSize / 2 ** 30
    return {"commit_gib": p.CommitTotal * g, "commit_limit_gib": p.CommitLimit * g, "available_gib": p.PhysicalAvailable * g,
            "physical_gib": p.PhysicalTotal * g}


def pagefile_mib():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-CimInstance Win32_PageFileUsage | Measure-Object CurrentUsage,AllocatedBaseSize -Sum | ForEach-Object Sum) -join ','"],
                         capture_output=True, text=True).stdout.strip()
    try:
        used, alloc = (int(float(x)) for x in out.split(","))
        return {"pagefile_used_mib": used, "pagefile_allocated_mib": alloc}
    except ValueError:
        return {}


def run_encoder(cmd, out, frames):
    before = {**machine(), **pagefile_mib(), "free_gib": shutil.disk_usage(out.parent).free / 2 ** 30}
    began = clock.perf_counter()
    p = subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, errors="replace")
    worst = {"commit_gib": 0.0, "available_gib": 1e9, "free_gib": 1e9, "out_gib": 0.0}
    aborted = None
    while p.poll() is None:
        m = machine()
        free = shutil.disk_usage(out.parent).free / 2 ** 30
        worst["commit_gib"] = max(worst["commit_gib"], m["commit_gib"])
        worst["available_gib"] = min(worst["available_gib"], m["available_gib"])
        worst["free_gib"] = min(worst["free_gib"], free)
        worst["out_gib"] = max(worst["out_gib"], out.stat().st_size / 2 ** 30 if out.exists() else 0.0)
        reason = ("commit above 90% of the limit" if m["commit_gib"] > 0.9 * m["commit_limit_gib"] else
                  "free space below 15 GiB" if free < 15.0 else None)     # physical memory is recorded, not a stop condition
        if reason:
            aborted = reason
            peak = E1.peak_memory(p._handle)
            p.kill()
            p.wait()
            break
        clock.sleep(0.5)
    else:
        peak = E1.peak_memory(p._handle)
    err = p.stderr.read() if p.stderr else ""
    rec = {"encode_s": clock.perf_counter() - began, "frames": frames, **{k: peak[k] for k in ("peak_working_set_gib", "peak_committed_gib")},
           "machine_before": before, "machine_worst": worst, "machine_after": {**machine(), **pagefile_mib()},
           "commit_limit_gib": before["commit_limit_gib"], "aborted": aborted, "returncode": p.returncode, "stderr_tail": err[-2000:]}
    if not aborted and p.returncode:
        raise RuntimeError(f"encoder failed {p.returncode}: {err[-500:]}")
    return rec


def master_list(source):
    """The concat list of a source's lossless segments (TEMPORAL-01/02 masters or the I7-DEV trial)."""
    if source in ("distant", "close-disk"):
        return OLD / source / "masters.txt"
    lst = OUT / source / "masters.txt"
    masters = ROOT / "renders/refinements/TEMPORAL-01/03/trial" / source.removeprefix("trial-") / "masters"
    lst.parent.mkdir(parents=True, exist_ok=True)
    lst.write_text("".join(f"file '{m.resolve().as_posix()}'\n" for m in sorted(masters.glob("seg_*.mkv"))), encoding="utf-8")
    return lst


def encode(source, names, frames=180):
    folder = OUT / source
    folder.mkdir(parents=True, exist_ok=True)
    lst = master_list(source)
    rec_path = folder / "encode.json"
    res = json.loads(rec_path.read_text()) if rec_path.exists() else {}
    for name in names:
        n = frames
        base = name
        if "@" in name:                              # NAME@FRAMES: the first FRAMES frames (batch-size series)
            base, n = name.split("@")[0], int(name.split("@")[1])
        if name in res:
            continue
        out = folder / f"{name}.mp4"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-frames:v", str(n),
               "-vf", VF, *CANDIDATES[base], "-r", "60", str(out)]
        r = run_encoder(cmd, out, n)
        r.update(command=[str(c) for c in cmd], bytes=out.stat().st_size if out.exists() else 0)
        r["mbps"] = r["bytes"] * 8 / (n / 60) / 1e6
        r["s_per_frame"] = r["encode_s"] / n
        res[name] = r
        print(source, name, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()
                                         if k in ("encode_s", "peak_committed_gib", "peak_working_set_gib", "mbps", "aborted")}), flush=True)
        rec_path.write_bytes(json.dumps(res, indent=1).encode())


def raw_frames(inputs, vf=None):
    """10-bit R'G'B' frames from ffmpeg as (G, B, R) uint16 planes, through a localhost TCP socket: a Windows anonymous pipe
    read from Python moved about 70 MB/s (2.3 s per 8K frame), the socket about 630 MB/s (0.28 s)."""
    import socket
    size = W * H * 6
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)
    port = srv.getsockname()[1]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", *inputs] + (["-vf", vf] if vf else []) + \
          ["-f", "rawvideo", "-pix_fmt", "gbrp10le", f"tcp://127.0.0.1:{port}"]
    p = subprocess.Popen(cmd)
    srv.settimeout(120)
    conn, _ = srv.accept()
    conn.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 8 << 20)
    try:
        while True:
            buf = bytearray(size)
            mv, got = memoryview(buf), 0
            while got < size:
                k = conn.recv_into(mv[got:], min(size - got, 1 << 20))   # bounded, default socket buffer: large receives and enlarged buffers failed with WSAENOBUFS under memory pressure
                if not k:
                    break
                got += k
            if got < size:
                break
            yield tuple(np.frombuffer(buf, np.uint16).reshape(3, H, W))
    finally:
        conn.close()
        srv.close()
        p.kill() if p.poll() is None else None
        p.wait()


def planes_of(path):
    """Decoded 10-bit R'G'B' of a delivery (BT.709 limited range, left chroma), one frame at a time, as G, B, R planes."""
    return raw_frames(["-i", str(path)], "scale=in_color_matrix=bt709:in_range=tv:in_chroma_loc=left")


def master_cache(source, n=180):
    """Decode a source's lossless master once: luma of every frame in 1/64-code steps (uint16, memory-mapped on disk; the
    quantisation adds at most 1/128 code, about 0.005 code RMS) and the full 10-bit R'G'B' of every 15th frame (regional
    measures). Each candidate's analysis then decodes only the candidate."""
    folder = OUT / source / "cache"
    lum_path = folder / "luma64.u16"
    done = folder / "complete"
    if done.exists():
        return np.memmap(lum_path, np.uint16, "r", shape=(n, H, W)), folder
    folder.mkdir(parents=True, exist_ok=True)
    lum = np.memmap(lum_path, np.uint16, "w+", shape=(n, H, W))
    k = -1
    wr, wg, wb = (np.float32(w * 64.0) for w in E1.WEIGHTS)
    for k, (g_, b_, r_) in enumerate(raw_frames(["-f", "concat", "-safe", "0", "-i", str(master_list(source))])):
        if k >= n:
            break
        y = r_.astype(np.float32)
        y *= wr
        y += wg * g_
        y += wb * b_
        lum[k] = np.round(y).astype(np.uint16)
        if k % 15 == 0:
            np.save(folder / f"rgb-{k:03d}.npy", np.stack([r_, g_, b_], -1))
    lum.flush()
    del lum
    if k + 1 < n:
        raise RuntimeError(f"master of {source} has {k + 1} frames, expected {n}")
    done.write_text("ok", encoding="utf-8")
    return np.memmap(lum_path, np.uint16, "r", shape=(n, H, W)), folder


def analyse(source, names):
    folder = OUT / source
    lst = master_list(source)
    lum, cache = master_cache(source)
    rec_path = folder / "analyse.json"
    res = json.loads(rec_path.read_text()) if rec_path.exists() else {}
    for name in names:
        path = folder / f"{name}.mp4"
        if not path.exists() and (OLD / source / f"{name}.mp4").exists():
            path = OLD / source / f"{name}.mp4"       # reproduce TEMPORAL-01/02's encodes without re-encoding
        if name in res or not path.exists():
            continue
        sizes, keys, pts = E2.packets(path)
        per = {"luma_rms": [], "luma_p99": [], "d1_rms": []}
        regional, prev = {}, None
        wr, wg, wb = (np.float32(w) for w in E1.WEIGHTS)
        for k, (g_, b_, r_) in enumerate(planes_of(path)):
            if k >= lum.shape[0]:
                break
            yr = lum[k].astype(np.float32)
            yr *= np.float32(1.0 / 64.0)
            yc = r_.astype(np.float32)
            yc *= wr
            yc += wg * g_
            yc += wb * b_
            e = yc - yr
            per["luma_rms"].append(float(np.sqrt((e ** 2).mean())))
            per["luma_p99"].append(float(np.percentile(np.abs(e[::4, ::4]), 99)))
            if prev is not None:
                per["d1_rms"].append(float(np.sqrt(((e - prev) ** 2).mean())))
            prev = e
            if k % 15 == 0:
                cand = np.stack([r_, g_, b_], -1)
                ref = np.load(cache / f"rgb-{k:03d}.npy")
                yr = ref.astype(np.float32) @ E1.WEIGHTS          # full precision for the regional measures
                e = yc - yr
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
                    row["near_black_rms"] = float(np.sqrt((e[nb] ** 2).mean()))
                    row["near_black_mean"] = float(e[nb].mean())
                regional[k] = row
        res[name] = {"file": path.relative_to(ROOT).as_posix(), "frames": len(per["luma_rms"]), "packet_bytes": sizes, "keyframes": keys,
                     "pts_steps": sorted({round(b - a, 6) for a, b in zip(pts, pts[1:])}), **per, "regional": regional}
        print(source, name, "frames", len(per["luma_rms"]), "rms", round(float(np.mean(per["luma_rms"])), 3), "keys", keys, flush=True)
        rec_path.write_bytes(json.dumps(res, indent=1).encode())


def summary(source):
    folder = OUT / source
    enc = json.loads((folder / "encode.json").read_text()) if (folder / "encode.json").exists() else {}
    ana = json.loads((folder / "analyse.json").read_text())
    old_enc = json.loads((OLD / source / "encode.json").read_text()) if (OLD / source / "encode.json").exists() else {}
    out = {}
    for name, a in ana.items():
        rms, d1 = np.array(a["luma_rms"]), np.array(a["d1_rms"])
        keys = [k for k in a["keyframes"] if 0 < k < len(rms)]
        nonkey_d1 = np.array([d1[i] for i in range(len(d1)) if (i + 1) not in keys and i not in keys])
        nonkey_rms = np.array([rms[i] for i in range(1, len(rms)) if i not in keys])
        e = enc.get(name) or old_enc.get(name, {})
        reg = {}
        for row in a["regional"].values():
            for g, v in row.items():
                if isinstance(v, (int, float)):
                    reg.setdefault(g, []).append(v)
        into = [d1[k - 1] for k in keys]
        outof = [d1[k] for k in keys if k < len(d1)]
        out[name] = {"mbps": e.get("mbps"), "s_per_frame": e.get("s_per_frame") or (e.get("encode_s", 0) / max(len(rms), 1)),
                     "peak_committed_gib": e.get("peak_committed_gib"), "peak_working_set_gib": e.get("peak_working_set_gib"),
                     "machine_commit_peak_gib": e.get("machine_worst", {}).get("commit_gib"), "aborted": e.get("aborted"),
                     "keyframes": a["keyframes"], "pts_steps": a["pts_steps"],
                     "luma_rms_mean": float(rms.mean()), "luma_rms_max": float(rms.max()), "luma_p99_mean": float(np.mean(a["luma_p99"])),
                     "d1_rms_median_nonkey": float(np.median(nonkey_d1)) if nonkey_d1.size else None, "d1_rms_max": float(d1.max()),
                     "pulse_into_key": float(np.mean(into) / np.median(nonkey_d1)) if into else None,
                     "pulse_out_of_key": float(np.mean(outof) / np.median(nonkey_d1)) if outof else None,
                     "key_rms_ratio": float(np.mean([rms[k] for k in keys]) / np.median(nonkey_rms)) if keys else None,
                     "regional_mean": {g: float(np.mean(v)) for g, v in reg.items()}}
    (folder / "summary.json").write_bytes(json.dumps(out, indent=1).encode())
    for name, r in out.items():
        print(source, f"{name:16s}", " ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()
                                                if k in ("mbps", "peak_committed_gib", "luma_rms_mean", "d1_rms_median_nonkey", "pulse_into_key", "key_rms_ratio")))


if __name__ == "__main__":
    cmd, src, *names = sys.argv[1:]
    {"encode": lambda: encode(src, names), "analyse": lambda: analyse(src, names), "summary": lambda: summary(src)}[cmd]()
