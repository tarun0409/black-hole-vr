"""DISK-01/10 production performance on the RTX 3050.

phases     Per-phase wall times with a GPU synchronization after every phase (OfflineRenderer
           profile mode), for D09 and D09-S1-R3 at 1280x720 and 1920x1080 perspective and
           7680x3840 equirectangular, at the 14 r_g frame (4 samples) and the photon-sphere frame
           (16 samples). The first frame of each run is a warm-up at the previous film frame.
           Also measured: unsynchronized render throughput, and the PNG write of an 8K frame
           (the resumable per-frame mode).
encoders   Encoder capability on real content (the 8K HEVC master of the 14 r_g segment, decoded
           by FFmpeg): libx265 and libx264 at 8K and 4K, SVT-AV1 at 8K, and attempts with the
           hardware encoders (NVENC, Media Foundation). Decode alone is timed and reported.
streamed   Encoder throughput through the production path (frames piped via media.Encoder).
estimate   Five- and ten-minute film estimates from a per-frame cost model (fixed + per field
           update + per scene pass) fitted to the profiled phases, checked against the measured
           segment wall times; the field-update and pass counts come from the schedule and the R3
           rule for every frame of the film.
events     Windows System-log display-driver events (nvlddmkm, TDR 4101) since a given time.

Run from the project venv: python tools/flow10_performance.py phases|encoders|estimate|events
"""

import argparse
from dataclasses import replace
import io
import json
from pathlib import Path
import re
import subprocess
import sys
import time

import numpy as np

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow06_display import record  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot, representative_shots  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/10/performance"
SEGMENTS = ROOT / "renders/refinements/DISK-01/10/segments"
SIZES = {"720p": ("perspective", 1280, 720), "1080p": ("perspective", 1920, 1080),
         "8K-equirect": ("equirectangular", 7680, 3840)}
VIEWS = ("cut-14rg", "photon-sphere")
PHASES = ("field_s", "scene_s", "accumulate_s", "display_s", "readback_s")


def phases(frames=10):
    OUT.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(RadialInfall(60), InfallTimeline(300))
    results = {}
    for size_name, (projection, width, height) in SIZES.items():
        for preset in ("D09", "D09-S1-R3"):
            config = replace(PRESETS[preset], projection=projection, width=width, height=height)
            for view in VIEWS:
                shot = shots[view]
                t0 = shot.start + 0.5
                entry = {}
                for profile in (True, False):
                    r = OfflineRenderer(config, "RTX 3050", profile=profile)
                    r.render(t0 - 1 / 60, shot)
                    rows, walls = [], []
                    for k in range(frames):
                        began = time.perf_counter()
                        rgb, meta = r.render(t0 + k / 60, shot)
                        walls.append(time.perf_counter() - began)
                        rows.append(meta["timing"])
                    if profile:
                        entry["synchronized"] = {p: float(np.mean([row[p] for row in rows])) for p in PHASES}
                        entry["synchronized"]["field_updates"] = float(np.mean([row["field_updates"] for row in rows]))
                        entry["synchronized"]["frame_s"] = float(np.mean(walls))
                        entry["temporal_samples"] = meta["temporal_samples"]
                        entry["passes"] = meta["temporal_samples"] * config.spatial_samples ** 2
                        entry["renderer"] = meta["renderer"]
                        if size_name == "8K-equirect" and preset == "D09-S1-R3" and view == "cut-14rg":
                            from PIL import Image
                            began = time.perf_counter()
                            buffer = io.BytesIO()
                            Image.fromarray(rgb).save(buffer, format="PNG", compress_level=1)
                            entry["png_write_s"] = time.perf_counter() - began
                            entry["png_mib"] = buffer.tell() / 2 ** 20
                    else:
                        entry["unsynchronized_frame_s"] = float(np.mean(walls))
                        entry["unsynchronized_frame_s_max"] = float(np.max(walls))
                    r.close()
                key = f"{size_name}/{preset}/{view}"
                results[key] = entry
                print(key, json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in entry.items()
                                       if k != "synchronized"}), {p: round(v, 4) for p, v in entry["synchronized"].items()},
                      flush=True)
    record(OUT / "phases.json", results)


def ffmpeg_benchmark(arguments):
    command = ["ffmpeg", "-hide_banner", "-benchmark", "-y", *arguments]
    began = time.perf_counter()
    result = subprocess.run(command, capture_output=True, text=True)
    wall = time.perf_counter() - began
    log = result.stderr
    rss = re.search(r"maxrss=(\d+)KiB", log)
    error = None
    if result.returncode != 0:
        lines = [line for line in log.splitlines() if line.strip()]
        error = " | ".join(lines[-3:])
    return {"command": command, "wall_s": wall, "returncode": result.returncode,
            "maxrss_mib": int(rss.group(1)) / 1024 if rss else None, "error": error}


def encoders(frames=60):
    OUT.mkdir(parents=True, exist_ok=True)
    source = SEGMENTS / "equirect/cut-14rg/D09-S1-R3/hevc-master.mp4"
    if not source.exists():
        raise SystemExit(f"Missing {source}; render the segment first")
    base = ["-i", str(source), "-frames:v", str(frames)]
    convert = "scale=out_color_matrix=bt709:out_range=tv"
    cases = {
        "decode-only": base + ["-f", "null", "-"],
        "decode+rgb24": base + ["-pix_fmt", "rgb24", "-f", "null", "-"],
        "libx265-medium-crf16-8K": base + ["-vf", convert, "-c:v", "libx265", "-preset", "medium", "-crf", "16",
                                            "-x265-params", "log-level=error", "-pix_fmt", "yuv420p", "-f", "null", "-"],
        "libx265-fast-crf16-8K": base + ["-vf", convert, "-c:v", "libx265", "-preset", "fast", "-crf", "16",
                                          "-x265-params", "log-level=error", "-pix_fmt", "yuv420p", "-f", "null", "-"],
        "libx264-medium-crf18-8K": base + ["-vf", convert, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                                            "-pix_fmt", "yuv420p", "-f", "null", "-"],
        "libx264-medium-crf18-3840x1920": base + ["-vf", "scale=3840:1920:flags=lanczos:" + convert[6:], "-c:v",
                                                   "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                                                   "-f", "null", "-"],
        "libsvtav1-preset8-crf28-8K": base + ["-vf", convert, "-c:v", "libsvtav1", "-preset", "8", "-crf", "28",
                                               "-pix_fmt", "yuv420p", "-f", "null", "-"],
        "hevc_nvenc-8K": base + ["-c:v", "hevc_nvenc", "-pix_fmt", "yuv420p", "-f", "null", "-"],
        "h264_nvenc-3840x1920": base + ["-vf", "scale=3840:1920", "-c:v", "h264_nvenc", "-f", "null", "-"],
        "av1_nvenc-8K": base + ["-c:v", "av1_nvenc", "-f", "null", "-"],
        "hevc_mf-8K": base + ["-c:v", "hevc_mf", "-f", "null", "-"],
        "hevc_mf-3840x1920": base + ["-vf", "scale=3840:1920", "-c:v", "hevc_mf", "-f", "null", "-"],
        "h264_mf-3840x1920": base + ["-vf", "scale=3840:1920", "-c:v", "h264_mf", "-f", "null", "-"],
    }
    results = {"source": str(source.relative_to(ROOT)), "frames": frames}
    for name, arguments in cases.items():
        entry = ffmpeg_benchmark(arguments)
        entry["fps_including_decode"] = frames / entry["wall_s"] if entry["returncode"] == 0 else None
        results[name] = entry
        print(name, entry["returncode"], round(entry["wall_s"], 2), entry["fps_including_decode"], entry["error"], flush=True)
    decode = results["decode+rgb24"]["wall_s"]
    for name, entry in results.items():
        if isinstance(entry, dict) and entry.get("returncode") == 0 and name.startswith(("lib", "hevc", "h264", "av1")):
            entry["encode_fps_estimate"] = frames / max(entry["wall_s"] - decode, 1e-6)
    record(OUT / "encoders.json", results)


def streamed(frames=60):
    """Encoder throughput through the production path: the encoder processes run exactly the
    command media.Encoder builds (raw RGB on stdin, BT.709 conversion, scaling, encoding), fed
    with decoded 8K frames of a real segment by an FFmpeg decoder connected pipe to pipe. (A
    Python reader in between is itself limited to about 0.9 FPS by small pipe reads on Windows,
    so it is left out; Python only writes in production, about 0.1 s per 8K frame.) Encoder
    working sets are polled every second."""
    import threading

    from cosmic_engine import media

    OUT.mkdir(parents=True, exist_ok=True)
    source = SEGMENTS / "equirect/cut-14rg/D09-S1-R3/hevc-master.mp4"
    scratch = OUT / "scratch"
    scratch.mkdir(exist_ok=True)
    results = {"source": str(source.relative_to(ROOT)), "frames": frames}
    for label, codec, scale in (("hevc-master 8K", "hevc-master", None),
                                ("h264-preview 3840x1920", "h264-preview", (3840, 1920)),
                                ("h264-preview 8K", "h264-preview", None)):
        decoder = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(source), "-frames:v",
                                    str(frames), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        probe = media.Encoder.__new__(media.Encoder)
        out = scratch / f"{codec}.mp4"
        command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                   "-s", "7680x3840", "-framerate", "60", "-i", "-"]
        command += media._output_arguments(codec, 60.0, scale) + [str(out)]
        began = time.perf_counter()
        encoder = subprocess.Popen(command, stdin=decoder.stdout)
        decoder.stdout.close()
        peak = {"rss_mib": 0.0}
        stop = threading.Event()

        def watch():
            while not stop.is_set():
                result = subprocess.run(["powershell", "-NoProfile", "-Command",
                                         f"(Get-Process -Id {encoder.pid}).WorkingSet64"], capture_output=True, text=True)
                try:
                    peak["rss_mib"] = max(peak["rss_mib"], int(result.stdout.strip()) / 2 ** 20)
                except ValueError:
                    pass
                stop.wait(1.0)
        thread = threading.Thread(target=watch, daemon=True)
        thread.start()
        encoder.wait()
        wall = time.perf_counter() - began
        stop.set()
        thread.join()
        decoder.wait()
        results[label] = {"frames": frames, "wall_s": wall, "fps": frames / wall, "encoder_peak_rss_mib": peak["rss_mib"],
                          "command": command, "returncode": encoder.returncode}
        print(label, encoder.returncode, round(wall, 2), round(frames / wall, 2), "fps", round(peak["rss_mib"]), "MiB",
              flush=True)
    for path in scratch.glob("*.mp4"):
        path.unlink()
    scratch.rmdir()
    record(OUT / "streamed-encoders.json", results)


def film_counts(config):
    """Per-frame field updates (R3 rule, or the sample count for exact) and scene passes over a film."""
    from types import SimpleNamespace

    r = OfflineRenderer.__new__(OfflineRenderer)
    r.config, r.fall = config, RadialInfall(config.fall_start)
    r.timeline = InfallTimeline(config.video_minutes * 60.0)
    from cosmic_engine.offline import film_time_at_radius
    r.strong_time = film_time_at_radius(config.strong_radius, r.fall, r.timeline)
    r.flow = SimpleNamespace(radii=(6.0, 18.0), texel=2.08 * 18.0 / config.field_size)
    r._shot_start = 0.0
    total = int(round(r.timeline.duration * config.fps))
    whole = Shot("film", 0.0, r.timeline.duration)
    samples, updates = np.zeros(total, int), np.zeros(total, int)
    for index in range(total):
        times, _ = r.exposure_times(index / config.fps, whole)
        samples[index] = len(times)
        updates[index] = len(r.field_updates(times)) if config.field_reuse == "adaptive" else len(times)
    return samples, updates


def estimate():
    phases_data = json.loads((OUT / "phases.json").read_text(encoding="utf-8"))
    segments = json.loads((SEGMENTS / "segments.json").read_text(encoding="utf-8"))
    results = {"model": {}, "check": {}, "films": {}}
    # Model per size: frame = fixed + per_update * U + per_pass * P, least squares over the profiled runs.
    for size_name in SIZES:
        rows, targets = [], []
        for preset in ("D09", "D09-S1-R3"):
            for view in VIEWS:
                entry = phases_data[f"{size_name}/{preset}/{view}"]
                rows.append([1.0, entry["synchronized"]["field_updates"], entry["passes"]])
                targets.append(entry["unsynchronized_frame_s"])
        coefficients, *_ = np.linalg.lstsq(np.array(rows), np.array(targets), rcond=None)
        results["model"][size_name] = dict(zip(("fixed_s", "per_field_update_s", "per_pass_s"), coefficients.tolist()))
    # Check against the measured 8K segment walls (streamed to both encoders).
    model = results["model"]["8K-equirect"]
    for key, entry in segments.items():
        if not key.startswith("equirect/"):
            continue
        metas = json.loads((SEGMENTS / key / "segment.json").read_text(encoding="utf-8"))["frame_meta"]
        passes = [m["temporal_samples"] * len(m["spatial_offsets"]) for m in metas]
        updates = [m["timing"]["field_updates"] for m in metas]
        predicted = sum(model["fixed_s"] + model["per_field_update_s"] * u + model["per_pass_s"] * p
                        for u, p in zip(updates, passes))
        results["check"][key] = {"frames": len(metas), "measured_wall_s": entry["wall_s"], "model_s": predicted,
                                 "measured_frame_s": entry["wall_s"] / len(metas)}
    # Streaming both encoders adds a measured per-frame overhead at 8K (pipe writes, metadata,
    # encoders competing for the CPU): the mean of (measured - model) over the 8K segments.
    checks = results["check"].values()
    overhead = (sum(c["measured_wall_s"] for c in checks) - sum(c["model_s"] for c in checks)) / sum(c["frames"] for c in checks)
    results["streamed_overhead_s_per_frame"] = overhead
    for minutes in (5, 10):
        for preset in ("D09", "D09-S1-R3"):
            config = replace(PRESETS[preset], video_minutes=float(minutes))
            samples, updates = film_counts(config)
            passes = samples * config.spatial_samples ** 2
            entry = {"frames": int(len(samples)), "frames_by_samples": {int(n): int((samples == n).sum()) for n in np.unique(samples)},
                     "field_updates": int(updates.sum()), "passes": int(passes.sum())}
            for size_name, m in results["model"].items():
                seconds = len(samples) * m["fixed_s"] + updates.sum() * m["per_field_update_s"] + passes.sum() * m["per_pass_s"]
                entry[f"{size_name}_hours"] = float(seconds / 3600)
                if size_name == "8K-equirect":
                    entry["8K-equirect_streamed_hours"] = float((seconds + len(samples) * overhead) / 3600)
            results["films"][f"{minutes}min/{preset}"] = entry
            print(minutes, preset, {k: (round(v, 2) if isinstance(v, float) else v) for k, v in entry.items()}, flush=True)
    record(OUT / "estimate.json", results)


def events(since):
    script = ("Get-WinEvent -FilterHashtable @{LogName='System'; StartTime=[datetime]'%s'} -ErrorAction SilentlyContinue | "
              "Where-Object { $_.ProviderName -match 'nvlddmkm|Display' -or $_.Id -eq 4101 } | "
              "Select-Object TimeCreated, Id, ProviderName, Message | ConvertTo-Json" % since)
    result = subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True)
    text = result.stdout.strip()
    found = json.loads(text) if text else []
    found = found if isinstance(found, list) else [found]
    OUT.mkdir(parents=True, exist_ok=True)
    record(OUT / "driver-events.json", {"since": since, "events": found})
    print(len(found), "display driver events since", since)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("phases", "encoders", "streamed", "estimate", "events"))
    parser.add_argument("--since", default=time.strftime("%Y-%m-%dT00:00:00"))
    args = parser.parse_args()
    if args.stage == "events":
        events(args.since)
    else:
        {"phases": phases, "encoders": encoders, "streamed": streamed, "estimate": estimate}[args.stage]()
