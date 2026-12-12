"""TEMPORAL-01/01 sections 19-22: native 8K real-motion encoding and the production workflow (docs/TEMPORAL-01-01.md).

  source WINDOW     render the window's frames once through the production path (OfflineRenderer, I6-REF, 7680 x 3840)
                    into a lossless 10-bit RGB master (FFV1, gbrp10le: round(code16 * 1023 / 65535)); per-frame metadata,
                    timing and peak memory; for the middle frame also the sizes of other intermediates (scene-linear half
                    float, 16-bit PNG)
  encode WINDOW     every candidate from the same master (one encoder at a time), with wall time and peak working set and
                    peak committed memory of the encoder process
  analyse WINDOW    decode every candidate to 10-bit RGB and compare with the master by region: spatial and temporal residual,
                    disk detail retention, small-star peaks and colour, near-black error and levels
  stream WINDOW     workflow A: the same frames rendered and streamed to hevc-light10 at once (render_segment), with memory
Run from the project venv: python tools/temporal01_encode.py STEP WINDOW"""
from __future__ import annotations

import ctypes
import json
import subprocess
import sys
import threading
import time as clock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01 as T1  # noqa: E402
from cosmic_engine import media, offline as O  # noqa: E402

OUT = T1.OUT / "encode"
W, H = 7680, 3840
SOURCES = {"distant": 360, "close-disk": 12262, "photon-sphere": 13682, "interior": 17421}
FRAMES = 24
ANALYSE_FRAMES = 8          # consecutive frames compared per candidate (decode and compare cost about 25 s per 8K frame)
WEIGHTS = np.array([0.2126, 0.7152, 0.0722], np.float32)
TAGS = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
TO_YUV = "scale=out_color_matrix=bt709:out_range=tv"


def candidates():
    light = "log-level=error:frame-threads=1:rc-lookahead=8:bframes=3"
    x265 = lambda params, pix, crf=None, rate=None, profile="main10": (["-c:v", "libx265", "-preset", "medium"] + (["-crf", str(crf)] if crf is not None else ["-b:v", rate])
                                                                     + ["-profile:v", profile, "-tag:v", "hvc1", "-x265-params", params, "-pix_fmt", pix])
    return {
        "8bit-crf16": x265("log-level=error", "yuv420p", 16, profile="main"),              # media.CODECS hevc-master
        "master10-crf16": x265("log-level=error", "yuv420p10le", 16),                      # hevc-master10
        "light10-crf16": x265(light, "yuv420p10le", 16),                                   # hevc-light10 (production development encoder)
        "light10-crf12": x265(light, "yuv420p10le", 12),
        "light10-crf20": x265(light, "yuv420p10le", 20),
        "light10-120M": x265(light, "yuv420p10le", rate="120M"),
        "light10-240M": x265(light, "yuv420p10le", rate="240M"),
        "light444-crf16": x265(light, "yuv444p10le", 16, profile="main444-10"),             # 4:4:4 diagnostic (no chroma subsampling)
    }


# conversion-only references: no encoder, the frames converted to Y'CbCr and back
CONVERSIONS = {"yuv420p10-only": "yuv420p10le", "yuv444p10-only": "yuv444p10le"}


def peak_memory(handle):
    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(f"v{k}", ctypes.c_size_t) for k in range(8)]
    c = Counters()
    c.cb = ctypes.sizeof(c)
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(handle)), ctypes.byref(c), c.cb)
    return {"peak_working_set_gib": c.v0 / 2 ** 30, "peak_committed_gib": c.v7 / 2 ** 30,
            "working_set_gib": c.v1 / 2 ** 30, "committed_gib": c.v6 / 2 ** 30}


def own_memory():
    return peak_memory(ctypes.windll.kernel32.GetCurrentProcess())


def free_disk_gib():
    import shutil
    return shutil.disk_usage(ROOT).free / 2 ** 30


def vram_sampler(stop, samples):
    while not stop.is_set():
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5).stdout
            samples.append(int(out.strip().splitlines()[0]))
        except Exception:
            pass
        stop.wait(1.0)


def source(window):
    out = OUT / window
    out.mkdir(parents=True, exist_ok=True)
    first = SOURCES[window]
    cfg = O.PRESETS["I6-REF"]
    master = out / "master.mkv"
    if master.exists():
        print("exists", master)
        return
    if free_disk_gib() < 8.0:
        raise SystemExit(f"Not rendering {window}: {free_disk_gib():.1f} GiB free (8 needed)")
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    stop, vram = threading.Event(), []
    th = threading.Thread(target=vram_sampler, args=(stop, vram), daemon=True)
    th.start()
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-s", f"{W}x{H}",
           "-framerate", "60", "-i", "-", "-c:v", "ffv1", "-level", "3", "-slices", "24", "-g", "1", str(out / "master.partial.mkv")]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    metas = []
    began = clock.perf_counter()
    free0 = free_disk_gib()
    try:
        for index in range(first, first + FRAMES):
            rgb, meta = r.render(index / 60.0, T1.FILM)
            meta["frame_index"] = index
            code = np.round(rgb.astype(np.float32) * (1023.0 / 65535.0)).astype(np.uint16)
            planes = np.stack([code[..., 1], code[..., 2], code[..., 0]])          # G, B, R planes
            w0 = clock.perf_counter()
            ff.stdin.write(memoryview(np.ascontiguousarray(planes)).cast("B"))
            meta["timing"]["write_s"] = clock.perf_counter() - w0
            if index == first + FRAMES // 2:
                lin = r.scene_linear(index / 60.0, T1.FILM)
                np.save(out / "middle-scene-linear-f16.npy", lin.astype(np.float16))
                from PIL import Image
                Image.fromarray(rgb[..., 1]).save(out / "middle-green-16bit.png")      # one channel: PIL writes 16-bit greyscale
                meta["intermediate_sizes_mb"] = {
                    "raw_uint16_rgb": rgb.nbytes / 1e6, "scene_linear_f16_raw": lin.astype(np.float16).nbytes / 1e6,
                    "png16_one_channel": (out / "middle-green-16bit.png").stat().st_size / 1e6}
                import zlib
                meta["intermediate_sizes_mb"]["scene_linear_f16_zlib1"] = len(zlib.compress(lin.astype(np.float16).tobytes(), 1)) / 1e6
                meta["intermediate_sizes_mb"]["code10_zlib1"] = len(zlib.compress(code.tobytes(), 1)) / 1e6
                (out / "middle-green-16bit.png").unlink()
            metas.append(meta)
            print(index, f"{meta['timing']}", flush=True)
        ff.stdin.close()
        ff.wait()
        (out / "master.partial.mkv").replace(master)
    finally:
        stop.set()
        r.close()
    wall = clock.perf_counter() - began
    (out / "source.json").write_text(json.dumps({"window": window, "frames": [first, first + FRAMES], "digest": cfg.digest(),
                                                 "wall_s": wall, "renderer_memory": own_memory(), "ffv1_memory": peak_memory(ff._handle),
                                                 "vram_mib_peak": max(vram) if vram else None, "vram_samples": len(vram),
                                                 "master_mb": master.stat().st_size / 1e6, "free_disk_gib": [free0, free_disk_gib()],
                                                 "frame_meta": metas}, indent=1))
    print("master", master.stat().st_size / 1e6, "MB", wall, "s")


def encode(window, only=None):
    out = OUT / window
    master = out / "master.mkv"
    res = json.loads((out / "encode.json").read_text()) if (out / "encode.json").exists() else {}
    for name, args in candidates().items():
        if (only and name not in only) or name in res:
            continue
        if free_disk_gib() < 7.0:
            print("Stopping: less than 6 GiB free")
            break
        target = out / f"{name}.mp4"
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(master), "-vf", f"{TO_YUV},{TAGS}", *args, "-r", "60", str(target)]
        began = clock.perf_counter()
        free0 = free_disk_gib()
        p = subprocess.Popen(cmd)
        low = free0
        while p.poll() is None:
            low = min(low, free_disk_gib())
            if low < 2.0:                       # the page file grows with the encoder's commit: never let the disk fill
                p.kill()
                p.wait()
                print("Killed: free disk below 2 GiB")
                break
            clock.sleep(0.5)
        wall = clock.perf_counter() - began
        if p.returncode != 0:
            res[name] = {"failed": p.returncode}
        else:
            res[name] = {"command": cmd, "encode_s": wall, "s_per_frame": wall / FRAMES, **peak_memory(p._handle),
                         "mb": target.stat().st_size / 1e6, "mbps": target.stat().st_size * 8 / (FRAMES / 60.0) / 1e6,
                         "free_disk_gib_min": low, "free_disk_gib_start": free0}
        print(name, json.dumps({k: v for k, v in res[name].items() if k != "command"}), flush=True)
        (out / "encode.json").write_text(json.dumps(res, indent=1))


def frames_of(cmd_input, vf=None):
    """Decode to 10-bit RGB planes, one frame at a time: yields (R, G, B) uint16 arrays."""
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(cmd_input)]
    if vf:
        cmd += ["-vf", vf]
    cmd += ["-f", "rawvideo", "-pix_fmt", "gbrp10le", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=W * H * 6)
    size = W * H * 2 * 3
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


def shift_max(a, k):
    out = a.copy()
    for d in range(1, k + 1):
        for axis in (0, 1):
            out = np.maximum(out, np.roll(a, d, axis))
            out = np.maximum(out, np.roll(a, -d, axis))
    return out


def box(a, k):
    c = np.cumsum(np.cumsum(np.pad(a, ((k + 1, k), (k + 1, k)), mode="edge"), 0), 1)
    n = 2 * k + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / (n * n)


def masks_of(rgb):
    y = rgb.astype(np.float32) @ WEIGHTS
    smooth = box(y, 7)
    disk = smooth > 150.0
    peak = (y >= shift_max(y, 2)) & (y - box(y, 4) > 30.0) & ~shift_max(disk.astype(np.uint8), 8).astype(bool)
    near = shift_max(peak.astype(np.uint8), 3).astype(bool)
    dark = (smooth < 64.0) & ~near & ~disk
    return {"disk": disk, "star_peaks": peak, "near_black": dark, "all": np.ones_like(disk)}


def laplace_energy(y, m):
    lap = 4 * y - np.roll(y, 1, 0) - np.roll(y, -1, 0) - np.roll(y, 1, 1) - np.roll(y, -1, 1)
    return float((lap[m] ** 2).sum())


def analyse(window, only=None):
    out = OUT / window
    master = out / "master.mkv"
    names = [n for n in list(CONVERSIONS) + list(candidates()) if (out / f"{n}.mp4").exists() or n in CONVERSIONS]
    if only:
        names = [n for n in names if n in only]
    res = json.loads((out / "analyse.json").read_text()) if (out / "analyse.json").exists() else {}
    for name in names:
        if name in res:
            continue
        if name in CONVERSIONS:
            dec = frames_of(master, f"{TO_YUV},format={CONVERSIONS[name]},scale=in_color_matrix=bt709:in_range=tv")
        else:
            dec = frames_of(out / f"{name}.mp4", "scale=in_color_matrix=bt709:in_range=tv")
        acc = {}
        prev = None
        count = 0
        for ref, cand in zip(frames_of(master), dec):
            m = masks_of(ref)
            r32, c32 = ref.astype(np.float32), cand.astype(np.float32)
            e = c32 - r32
            ye = e @ WEIGHTS
            yr, yc = r32 @ WEIGHTS, c32 @ WEIGHTS
            row = {}
            for k, mk in m.items():
                if not mk.any():
                    continue
                row[k] = {"rms": float(np.sqrt((ye[mk] ** 2).mean())), "p99": float(np.percentile(np.abs(ye[mk]), 99)),
                          "max_rgb": float(np.abs(e[mk]).max())}
                if prev is not None:
                    d = ye - prev
                    row[k]["temporal_d1_rms"] = float(np.sqrt((d[mk] ** 2).mean()))
            row["disk"]["detail_retention"] = laplace_energy(yc, m["disk"]) / max(laplace_energy(yr, m["disk"]), 1e-9) if m["disk"].any() else None
            if m["star_peaks"].any():
                bg_r, bg_c = box(yr, 4), box(yc, 4)
                pk = m["star_peaks"]
                ratio = (yc[pk] - bg_c[pk]) / np.maximum(yr[pk] - bg_r[pk], 1.0)
                sat = lambda x: (x.max(-1) - x.min(-1)) / np.maximum(x.max(-1), 1.0)
                row["star_peaks"].update({"count": int(pk.sum()), "peak_ratio_median": float(np.median(ratio)), "peak_ratio_p10": float(np.percentile(ratio, 10)),
                                          "saturation_ratio_median": float(np.median(sat(c32[pk]) / np.maximum(sat(r32[pk]), 1e-3)))})
            if m["near_black"].any():
                nb = m["near_black"]
                row["near_black"].update({"levels_ref": int(np.unique(np.round(yr[nb])).size), "levels_cand": int(np.unique(np.round(yc[nb])).size),
                                          "mean_bias": float(ye[nb].mean())})
            for k, v in row.items():
                for kk, vv in v.items():
                    if isinstance(vv, (int, float)) and vv is not None:
                        acc.setdefault(k, {}).setdefault(kk, []).append(vv)
            prev = ye
            count += 1
            if count >= ANALYSE_FRAMES:
                break
        res[name] = {"frames": count, "regions": {k: {kk: float(np.mean(vv)) for kk, vv in v.items()} for k, v in acc.items()}}
        print(name, json.dumps(res[name]), flush=True)
        (out / "analyse.json").write_text(json.dumps(res, indent=1))


def stream(window):
    """Workflow A: render and stream-encode the same frames at once (production render_segment)."""
    out = OUT / window / "stream"
    first = SOURCES[window]
    cfg = O.PRESETS["I6-REF"]
    stop, vram = threading.Event(), []
    th = threading.Thread(target=vram_sampler, args=(stop, vram), daemon=True)
    th.start()
    began = clock.perf_counter()
    free0 = free_disk_gib()
    renderer = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    encoders = []
    original = media.Encoder

    class Tracked(original):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            encoders.append(self)
    media.Encoder = Tracked
    try:
        result = O.render_segment(cfg, T1.FILM, range(first, first + FRAMES), out, renderer=renderer, encode="hevc-light10")
    finally:
        media.Encoder = original
        stop.set()
        renderer.close()
    rec = {"result": result, "wall_s": clock.perf_counter() - began, "renderer_memory": own_memory(),
           "encoder_memory": [peak_memory(e.process._handle) for e in encoders], "vram_mib_peak": max(vram) if vram else None,
           "free_disk_gib": [free0, free_disk_gib()]}
    (OUT / window / "stream.json").write_text(json.dumps(rec, indent=1))
    print(json.dumps(rec, indent=1))


if __name__ == "__main__":
    step, window = sys.argv[1], sys.argv[2]
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else None
    {"source": lambda: source(window), "encode": lambda: encode(window, only), "analyse": lambda: analyse(window, only),
     "stream": lambda: stream(window)}[step]()
