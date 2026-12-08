"""DISK-01/10 production-path segments through cosmic_engine.offline (film clock).

perspective  1920x1080 perspective clips of every representative shot (2 s; the schedule
             ramp 4 s), D09 (S0, exact field) against D09-S1-R3, streamed to H.264 CRF 14.
equirect     One 8K (7680x3840) monoscopic equirectangular segment per call (one shot and
             preset per process, for host memory): 2 s streamed to the tagged HEVC master
             and the tagged 3840x1920 H.264 compatibility preview. Board memory (nvidia-smi)
             and process and system memory are sampled during the run.
compare      Labelled side-by-side clips: perspective full frames, and native 1920x1080
             crops of the 8K masters around the camera's forward direction and the seam.
reel         Concatenates each preset's 8K segments into one tagged review reel per codec.
stability    Temporal fine-band change between consecutive frames (glitter in motion), from the
             perspective clips and native crops of the 8K masters (decoded; compression included).
report       segments.json: per-segment timing, schedule, field updates and FFprobe facts.

Run from the project venv:
python tools/flow10_segments.py perspective|equirect SHOT PRESET|compare|reel|stability|report
"""

import argparse
from dataclasses import replace
import ctypes
import json
from pathlib import Path
import subprocess
import sys
import threading
import time

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
from cosmic_engine import media  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, film_time_at_radius, frame_range, render_segment, representative_shots  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/10/segments"
FALL, TIMELINE = RadialInfall(60), InfallTimeline(300)
PAIR = ("D09", "D09-S1-R3")
LABELS = {"D09": "D09 point-sampled (S0)", "D09-S1-R3": "D09-S1-R3 (2x2, adaptive field)"}
EQUIRECT_SHOTS = ("distant", "cut-14rg", "ramp", "photon-sphere", "late", "interior-aft")
FONT = "C\\:/Windows/Fonts/arial.ttf"


def shots():
    return representative_shots(FALL, TIMELINE)


def frames_for(shot, fps, seconds=2.0):
    every = frame_range(shot, fps)
    if shot.name == "ramp":
        if seconds > 2.0:
            return every
        # Both schedule steps (4 -> 8 at 2 s, 8 -> 16 at 1 s before 5 r_g) inside 2 s.
        strong = film_time_at_radius(5.0, FALL, TIMELINE)
        first = int(round((strong - 2.5) * fps))
        return range(first, first + int(seconds * fps))
    return range(every.start, min(every.stop, every.start + int(seconds * fps)))


def perspective():
    for name, shot in shots().items():
        for preset in PAIR:
            config = replace(PRESETS[preset], projection="perspective", width=1920, height=1080)
            frames = frames_for(shot, config.fps, 4.0 if name == "ramp" else 2.0)
            middle = frames.start + len(frames) // 2
            began = time.perf_counter()
            result = render_segment(config, shot, frames, OUT / "perspective" / name / preset, "RTX 3050",
                                    encode="h264-review", stills=(middle,))
            print(name, preset, result, round(time.perf_counter() - began, 1), flush=True)


class Monitor:
    """Samples board memory (nvidia-smi), this process's working set and system memory."""

    def __init__(self, period=0.5):
        self.period, self.samples, self.stop = period, [], threading.Event()
        self.thread = threading.Thread(target=self.run, daemon=True)

    @staticmethod
    def host():
        class Status(ctypes.Structure):
            _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong), ("total", ctypes.c_ulonglong),
                        ("available", ctypes.c_ulonglong), ("page_total", ctypes.c_ulonglong),
                        ("page_available", ctypes.c_ulonglong), ("virtual_total", ctypes.c_ulonglong),
                        ("virtual_available", ctypes.c_ulonglong), ("extended", ctypes.c_ulonglong)]

        class Counters(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong), ("peak_working_set", ctypes.c_size_t),
                        ("working_set", ctypes.c_size_t), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t),
                        ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("pagefile", ctypes.c_size_t),
                        ("peak_pagefile", ctypes.c_size_t)]
        status = Status()
        status.length = ctypes.sizeof(Status)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
        counters = Counters()
        counters.cb = ctypes.sizeof(Counters)
        kernel32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
        kernel32.GetCurrentProcess.restype = ctypes.c_void_p       # a 64-bit pseudo-handle
        psapi.GetProcessMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(Counters), ctypes.c_ulong]
        psapi.GetProcessMemoryInfo(kernel32.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
        mib = 1024 ** 2
        return {"system_used_mib": (status.total - status.available) / mib, "system_total_mib": status.total / mib,
                "process_working_set_mib": counters.working_set / mib,
                "process_peak_working_set_mib": counters.peak_working_set / mib}

    def run(self):
        while not self.stop.is_set():
            try:
                used = subprocess.run(["nvidia-smi", "--query-gpu=memory.used,memory.total,temperature.gpu,clocks.sm",
                                       "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=5)
                board = [float(v) for v in used.stdout.strip().split(",")]
            except (OSError, ValueError, subprocess.SubprocessError):
                board = [float("nan")] * 4
            self.samples.append({"t": time.perf_counter(), "board_used_mib": board[0], "board_total_mib": board[1],
                                 "gpu_temperature_c": board[2], "sm_clock_mhz": board[3], **self.host()})
            self.stop.wait(self.period)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.thread.join()

    def summary(self):
        keys = ("board_used_mib", "system_used_mib", "process_working_set_mib", "gpu_temperature_c", "sm_clock_mhz")
        out = {f"max_{k}": max(s[k] for s in self.samples) for k in keys}
        out["min_sm_clock_mhz"] = min(s["sm_clock_mhz"] for s in self.samples)
        out["process_peak_working_set_mib"] = max(s["process_peak_working_set_mib"] for s in self.samples)
        out["board_total_mib"] = self.samples[0]["board_total_mib"]
        out["system_total_mib"] = self.samples[0]["system_total_mib"]
        out["samples"] = len(self.samples)
        return out


def equirect(name, preset):
    shot = shots()[name]
    config = replace(PRESETS[preset], projection="equirectangular", width=7680, height=3840)
    frames = frames_for(shot, config.fps)
    middle = frames.start + len(frames) // 2
    out = OUT / "equirect" / name / preset
    idle = Monitor.host()
    with Monitor() as monitor:
        began = time.perf_counter()
        result = render_segment(config, shot, frames, out, "RTX 3050",
                                encode="hevc-master,h264-preview@3840x1920", stills=(middle,))
        wall = time.perf_counter() - began
    if result["rendered"]:
        (out / "memory.json").write_text(json.dumps({"before": idle, "during": monitor.summary(), "wall_s": wall},
                                                    indent=1), encoding="utf-8")
    print(name, preset, result, round(wall, 1), flush=True)


def label(text):
    return (f"drawtext=fontfile='{FONT}':text='{text}':x=24:y=20:fontsize=34:fontcolor=white:"
            "box=1:boxcolor=black@0.55:boxborderw=8")


def side_by_side(left, right, out, crop=None):
    chain = []
    for index, preset in enumerate(PAIR):
        pre = f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}," if crop else ""
        chain.append(f"[{index}:v]{pre}{label(LABELS[preset])}[v{index}]")
    graph = ";".join(chain) + ";[v0][v1]hstack=inputs=2"
    encoder, arguments = media.CODECS["h264-review"]
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(left), "-i", str(right),
                    "-filter_complex", graph, "-c:v", encoder, *arguments, "-pix_fmt", "yuv420p", str(out)], check=True)


def compare():
    target = OUT / "comparisons"
    target.mkdir(parents=True, exist_ok=True)
    for name in shots():
        folder = OUT / "perspective" / name
        if all((folder / p / "h264-review.mp4").exists() for p in PAIR):
            side_by_side(folder / PAIR[0] / "h264-review.mp4", folder / PAIR[1] / "h264-review.mp4",
                         target / f"perspective-{name}.mp4")
            print("perspective", name, flush=True)
    for name in EQUIRECT_SHOTS:
        folder = OUT / "equirect" / name
        if all((folder / p / "hevc-master.mp4").exists() for p in PAIR):
            for where, crop in (("forward", (2880, 1380, 1920, 1080)), ("seam", (5760, 1380, 1920, 1080))):
                side_by_side(folder / PAIR[0] / "hevc-master.mp4", folder / PAIR[1] / "hevc-master.mp4",
                             target / f"equirect-{name}-{where}-native.mp4", crop)
            print("equirect", name, flush=True)


def reel():
    target = OUT / "reels"
    target.mkdir(parents=True, exist_ok=True)
    for preset in PAIR:
        for codec, file in (("hevc-master", "hevc-master.mp4"), ("h264-preview", "h264-preview-3840x1920.mp4")):
            parts = [OUT / "equirect" / name / preset / file for name in EQUIRECT_SHOTS]
            parts = [p for p in parts if p.exists()]
            if not parts:
                continue
            listing = target / f"{preset}-{codec}.txt"
            listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
            joined = target / f"reel-{preset}-{codec}.untagged.mp4"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
                            "-i", str(listing), "-c", "copy", str(joined)], check=True)
            media.make_spherical(joined, target / f"reel-{preset}-{codec}.mp4")
            joined.unlink()
            listing.unlink()
            print("reel", preset, codec, [p.parent.parent.name for p in parts], flush=True)


def decoded(video, size, crop=None):
    """Frames of a clip as RGB8 arrays (optionally a crop), decoded by FFmpeg."""
    import numpy as np

    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(video)]
    if crop:
        command += ["-vf", f"crop={crop[2]}:{crop[3]}:{crop[0]}:{crop[1]}"]
        size = crop[2:]
    command += ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    process = subprocess.Popen(command, stdout=subprocess.PIPE)
    count = size[0] * size[1] * 3
    while True:
        data = process.stdout.read(count)
        if len(data) < count:
            break
        yield np.frombuffer(data, np.uint8).reshape(size[1], size[0], 3)
    process.wait()


def flicker(frames):
    """Frame-to-frame change of the fine band (luminance minus a 2-pixel blur), in display codes.

    Glitter from undersampled sub-pixel structure appears as fine-band changes between frames
    even when the image moves slowly; smooth motion changes the fine band much less."""
    import numpy as np

    sys.path.insert(0, str(TOOLS))
    from flow05_metrics import blur, luminance

    previous, rows = None, []
    for rgb in frames:
        gray = luminance(rgb.astype(np.float32))
        band = gray - blur(gray, 2.0)
        if previous is not None:
            d = np.abs(band - previous)
            rows.append([float(d.mean()), float(np.percentile(d, 99)), float((d > 16).mean())])
        previous = band
    rows = np.array(rows)
    return {"fine_change_mean": float(rows[:, 0].mean()), "fine_change_p99": float(rows[:, 1].mean()),
            "share_above_16_codes": float(rows[:, 2].mean()), "pairs": len(rows)}


def stability():
    results = {}
    for name in shots():
        for preset in PAIR:
            video = OUT / "perspective" / name / preset / "h264-review.mp4"
            if video.exists():
                results[f"perspective/{name}/{preset}"] = flicker(decoded(video, (1920, 1080)))
    for name in EQUIRECT_SHOTS:
        for preset in PAIR:
            video = OUT / "equirect" / name / preset / "hevc-master.mp4"
            if video.exists():
                for where, crop in (("forward", (2880, 1380, 1920, 1080)), ("seam", (5760, 1380, 1920, 1080))):
                    results[f"equirect/{name}/{preset}/{where}"] = flicker(decoded(video, (7680, 3840), crop))
    for key, value in results.items():
        print(key, {k: round(v, 4) for k, v in value.items()}, flush=True)
    (OUT / "stability.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


def report():
    results = {}
    for record in sorted(OUT.glob("*/*/*/segment.json")):
        data = json.loads(record.read_text(encoding="utf-8"))
        metas = data["frame_meta"]
        frame_s = [m["timing"]["frame_s"] for m in metas]
        entry = {"frames": data["frames"], "film_seconds": [metas[0]["film_seconds"], metas[-1]["film_seconds"]],
                 "size": [data["config"]["width"], data["config"]["height"]], "projection": data["config"]["projection"],
                 "digest": data["digest"], "codec": data["codec"], "wall_s": data["wall_s"],
                 "frame_s_mean": sum(frame_s) / len(frame_s), "frame_s_max": max(frame_s),
                 "temporal_samples": sorted({m["temporal_samples"] for m in metas}),
                 "schedule_changes": [[m["frame_index"], m["temporal_samples"]] for i, m in enumerate(metas)
                                      if i == 0 or m["temporal_samples"] != metas[i - 1]["temporal_samples"]],
                 "field_updates_per_frame": sorted({m["timing"]["field_updates"] for m in metas}),
                 "encode_blocked_s": sum(m["timing"]["encode_blocked_s"] for m in metas),
                 "renderer": metas[0]["renderer"], "files": {}}
        for video in record.parent.glob("*.mp4"):
            entry["files"][video.name] = media.probe(video)
        memory = record.parent / "memory.json"
        if memory.exists():
            entry["memory"] = json.loads(memory.read_text(encoding="utf-8"))
        key = "/".join(record.parent.relative_to(OUT).parts)
        results[key] = entry
        print(key, round(entry["frame_s_mean"], 3), entry["temporal_samples"], entry["field_updates_per_frame"])
    for video in sorted((OUT / "reels").glob("*.mp4")) if (OUT / "reels").exists() else []:
        results[f"reels/{video.name}"] = {"files": {video.name: media.probe(video)}}
    (OUT / "segments.json").write_text(json.dumps(results, indent=1), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("perspective", "equirect", "compare", "reel", "stability", "report"))
    parser.add_argument("shot", nargs="?")
    parser.add_argument("preset", nargs="?", choices=PAIR)
    args = parser.parse_args()
    if args.stage == "equirect":
        equirect(args.shot, args.preset)
    else:
        {"perspective": perspective, "compare": compare, "reel": reel, "stability": stability,
         "report": report}[args.stage]()
