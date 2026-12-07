"""Summarise measured data for the independent DISK-01/06 review."""

import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

import numpy as np
from PIL import Image

from flow05_metrics import interior, luminance
from flow06_display import BUNDLE, OUT, PRIOR, record, sheet
from flow06_render import CASES, PRIMARY
from summarize_flow04 import chart
from video import ffmpeg_executable


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def field_results():
    rows, profiles, evolution = {}, [], []
    for path in sorted((OUT / "fields").glob("*/metrics.json")):
        j = load(path)
        snaps = [s for t, s in j["snapshots"].items() if int(t) in (0, 30, 120, 210, 300)]
        time = np.array(j["times_mean_variance"])
        lengths = [[s["rings"][1][key] for s in snaps if s["rings"][1][key] is not None]
                   for key in ("radial_e_length_rg", "azimuthal_e_length_rg")]
        rows[path.parent.name] = {
            "mean_min_max": [time[:, 1].min(), time[:, 1].max()],
            "variance_min_max": [time[:, 2].min(), time[:, 2].max()],
            "mean_first_last_minute": [time[time[:, 0] <= 60, 1].mean(), time[time[:, 0] >= 240, 1].mean()],
            "coherence": np.mean([s["diversity"]["coherence"]["mean"] for s in snaps]),
            "orbital_alignment": np.mean([s["diversity"]["alignment"]["mean"] for s in snaps]),
            "regional_contrast_cv": np.mean([s["diversity"]["sd"]["cv"] for s in snaps]),
            "power_above_5": np.mean([s["power_fraction"][">5 cycles/r_g"] for s in snaps]),
            "radial_and_azimuthal_rg_at_12": [float(np.mean(v)) if v else None for v in lengths],
            "resolved_correlation_length_counts": [len(v) for v in lengths],
            "band_modulation_radial_gradient": np.ptp(np.mean([s["band_locked_modulation"]["radial_gradient"][0]
                                                               for s in snaps], axis=0)),
            "midpoint_error_p95": j["inner_ring_comoving"]["midpoint_error_p50_p95_p99"][1],
            "pattern_speed": [v["pattern_omega"] for v in j["temporal"].values()],
            "comoving_seconds": [v["comoving_time_s"] for v in j["temporal"].values()]}
        if j["texture_side"] == 2048 and j["ablation"] is None and j["field"] in ("F", "F2", "F2-fine"):
            if j["seed"] == 42:
                evolution.append((j["field"], [(int(t), s["diversity"]["coherence"]["mean"])
                                               for t, s in j["snapshots"].items()]))
            if j["field"] == "F2":
                profiles.append((f"seed {j['seed']}", time[:, [0, 2]].tolist()))
    chart(BUNDLE / "five-minute-variance.png", "F2 tracer variance over five minutes", "2048² | sampled every disk second",
          profiles, "Disk time (s)", "Annular variance")
    chart(BUNDLE / "five-minute-coherence.png", "Directional coherence over five minutes", "48 matched patches | seed 42",
          evolution, "Disk time (s)", "Mean structure tensor coherence")
    return rows


def stars_and_highlights():
    result = {}
    for preset in ("distant", "intermediate", "close-disk", "face-on", "edge-on"):
        folder = PRIOR / "stages/720p/V6-F2-Cr-ev-1" / f"{preset}-stages"
        with np.load(folder / "probes-f16.npz") as src:
            bg = interior(src["first"][..., 3] <= 0, 8)
            hit = (src["first"][..., 3] > 0) & src["covered"]
            hdr = luminance(src["hdr"].astype("f4"))
        ref = luminance(np.asarray(Image.open(OUT / "stills/V6" / f"{preset}.png"), "f4"))
        # Fixed positions of isolated bright peaks in the control sky. Require both
        # a local maximum and a real contrast margin above surrounding sky.
        def neighbours(y, distance):
            return [np.roll(y, (dy, dx), (0, 1)) for dy, dx in ((distance, 0), (-distance, 0),
                     (0, distance), (0, -distance))]
        peaks = bg & (ref > 32) & (ref > np.maximum.reduce(neighbours(ref, 1)))
        peaks &= ref - np.mean(neighbours(ref, 3), axis=0) > 12
        peaks[[0, 1, 2, -3, -2, -1], :] = False
        peaks[:, [0, 1, 2, -3, -2, -1]] = False
        bright = hit & (hdr >= np.percentile(hdr[hit], 75)) if hit.any() else hit
        data = {"control_star_like_peaks": int(peaks.sum()), "variants": {}}
        for name in CASES:
            path = OUT / "stills" / name / (preset + ".png")
            if not path.exists():
                continue
            rgb = np.asarray(Image.open(path), "f4")
            y = luminance(rgb)
            sky_contrast = (y - np.mean(neighbours(y, 3), axis=0))[peaks]
            data["variants"][name] = {
                "scene_mean_code": float(y.mean()),
                "star_like_peaks_retained": int(((sky_contrast > 12) & (y[peaks] > 32)).sum()),
                "median_peak_contrast_code": float(np.median(sky_contrast)) if peaks.any() else None,
                "bright_quartile_y_p10_p50_p90": np.percentile(y[bright], [10, 50, 90]).tolist() if bright.any() else None,
                "disk_any_channel_255": float((rgb[hit].max(axis=1) >= 255).mean()) if hit.any() else None,
                "disk_all_channels_255": float((rgb[hit].min(axis=1) >= 255).mean()) if hit.any() else None}
        result[preset] = data
    return result


def decode():
    results = {}
    binary = OUT / "device-probe/inspect.exe"
    montage = []
    with TemporaryDirectory(dir=OUT) as tmp:
        for path in sorted((OUT / "motion").glob("*.mp4")):
            stats = load(path.with_suffix(".json"))
            first = Path(tmp) / "first.ppm"
            if binary.exists():
                times = Path(tmp) / "times.txt"
                subprocess.run([str(binary), "--inspect", str(path), str(first), str(times)], check=True)
                stamps = np.loadtxt(times) * 1e-7
            else:
                ff = Path(ffmpeg_executable())
                probe = ff.with_name("ffprobe" + ff.suffix)
                cmd = [str(probe), "-v", "error", "-select_streams", "v:0", "-show_entries",
                       "frame=best_effort_timestamp_time", "-of", "json", str(path)]
                frames = json.loads(subprocess.check_output(cmd))["frames"]
                stamps = np.array([float(f["best_effort_timestamp_time"]) for f in frames])
                subprocess.run([str(ff), "-loglevel", "error", "-y", "-i", str(path), "-frames:v", "1", str(first)], check=True)
            if len(stamps) != stats["frames"] or np.max(np.abs(np.diff(stamps) - 1 / stats["fps"])) > .00011:
                raise ValueError(f"Decoded frame count or timing mismatch for {path}")
            changes = np.array(stats["delta_mean_tile_p95_tile_max"])
            results[path.stem] = {"decoded_frames": len(stamps), "fps": stats["fps"],
                                  "frame_step_min_max_ms": [1000*np.diff(stamps).min(), 1000*np.diff(stamps).max()],
                                  "tile_p95_delta_median_p95_max": np.percentile(changes[:, 1], [50, 95, 100]).tolist(),
                                  "max_tile_delta_median_p95_max": np.percentile(changes[:, 2], [50, 95, 100]).tolist(),
                                  "scene_mean_min_max_code": [min(stats["mean_luma_by_frame"]), max(stats["mean_luma_by_frame"])],
                                  "measurement": "local deltas before encoding", "encoded_fps": stats["end_to_end_fps"]}
            if path.stem.endswith("-30") and ("close-disk" in path.stem or "cut-150" in path.stem):
                montage.append((path.stem, Image.open(first).copy()))
    sheet(BUNDLE / "decoded-motion.jpg", montage, width=360)
    return results


def summary():
    BUNDLE.mkdir(parents=True, exist_ok=True)
    field = field_results()
    record(BUNDLE / "field-summary.json", field)
    record(BUNDLE / "scene-summary.json", stars_and_highlights())
    record(BUNDLE / "motion-summary.json", decode())
    times = {}
    for path in sorted((OUT / "timing").glob("*.json")):
        data = load(path)
        values = {k: v["gpu_median_ms"] for k, v in data.items() if isinstance(v, dict) and "gpu_median_ms" in v}
        if any(x is None for x in values.values()):
            raise ValueError(f"Invalid timer query in {path}")
        values["memory"] = data["total"]["memory"]
        values["board_mib"] = data["board_used_mib_before_context_and_after_draw"]
        times[path.stem] = values
    record(BUNDLE / "timing-summary.json", times)


def bundle():
    root = Path(__file__).resolve().parents[1]
    selected = ["README.md",
                "integration-cut-14rg.jpg", "integration-cut-14rg-native.jpg", "integration-face-on.jpg",
                "integration-intermediate.jpg", "film-timeline.jpg",
                "material-V6.png", "material-amber-shoulder-ev-0.5.png", "material-temp-zero.png",
                "material-P4-xray.png", "material-control.jpg",
                "close-display.jpg", "full-scene-display.jpg", "measured-curves.png", "measured-contrast.png",
                "field-evolution.jpg", "five-minute-coherence.png", "five-minute-variance.png", "inner-renewal.png",
                "close-disk-native.jpg",
                "field-summary.json", "scene-summary.json", "motion-summary.json", "timing-summary.json"]
    clips = ["close-disk-40-V6-30.mp4", "close-disk-40-amber-shoulder-ev-0.5-30.mp4",
             "close-disk-40-amber-shoulder-ev-0.5-60.mp4", "face-on-290-amber-shoulder-ev-0.5-60.mp4",
             "cut-150-150-V6-30.mp4", "cut-150-150-amber-shoulder-ev-0.5-30.mp4", "cut-150-150-T4-30.mp4"]
    with ZipFile(OUT / "independent-review.zip", "w", compression=ZIP_DEFLATED) as archive:
        archive.write(root / "docs/DISK-01-06.md", "DISK-01-06.md")
        for file in selected:
            archive.write(BUNDLE / file, file)
        for file in clips:
            archive.write(OUT / "motion" / file, "motion/" + file)
        for name in ("legacy", "V6", "fine-only", "amber-shoulder-ev-0.5", "fine-amber-shoulder-ev-0.5", "P4-xray"):
            archive.write(OUT / "stills" / name / "cut-14rg-native.png", f"native/{name}-cut-14rg-native.png")


if __name__ == "__main__":
    summary()
    bundle()
