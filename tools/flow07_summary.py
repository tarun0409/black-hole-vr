"""DISK-01/07 summaries and the independent-review bundle. Run: python tools/flow07_summary.py"""

import json
from pathlib import Path
import sys
from zipfile import ZIP_DEFLATED, ZipFile

import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from flow06_display import record  # noqa: E402
from flow07_morph import OUT  # noqa: E402

ROOT = TOOLS.parent
BUNDLE = OUT / "review-bundle"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def field_summary():
    rows = {}
    for directory in sorted((OUT / "fields").iterdir()):
        if not (directory / "metrics.json").exists():
            continue
        m = load(directory / "metrics.json")
        series = np.array(m["times_mean_variance_saturated_p999"])
        snaps = list(m["snapshots"].values())
        coherence = [s["diversity"]["coherence"]["mean"] for s in snaps]
        alignment = [s["diversity"]["alignment"]["mean"] for s in snaps]
        local_cv = [s["diversity"]["coherence"]["cv"] for s in snaps]
        regional_cv = [s["diversity"]["sd"]["cv"] for s in snaps]
        rows[directory.name] = {
            "mean_range": [float(series[:, 1].min()), float(series[:, 1].max())],
            "variance_range": [float(series[:, 2].min()), float(series[:, 2].max())],
            "saturated_fraction_range": [float(series[:, 3].min()), float(series[:, 3].max())],
            "p999_range": [float(series[:, 4].min()), float(series[:, 4].max())],
            "coherence_range": [min(coherence), max(coherence)], "alignment_mean": float(np.mean(alignment)),
            "local_coherence_cv_range": [min(local_cv), max(local_cv)],
            "regional_contrast_cv_mean": float(np.mean(regional_cv)),
            "coherence_by_snapshot": dict(zip(m["snapshots"], coherence)),
            "pattern_speed": {r: [v["pattern_omega"], v["expected_omega"]] for r, v in m["temporal"].items()},
            "comoving_time_s": {r: v["comoving_time_s"] for r, v in m["temporal"].items()},
            # Same definitions as iteration 06 (flow06_summary.py), over the 0/30/120/210/300 s snapshots.
            "band_modulation_radial_gradient": float(np.ptp(np.mean(
                [s["band_locked_modulation"]["radial_gradient"][0] for t, s in m["snapshots"].items()
                 if int(t) in (0, 30, 120, 210, 300)], axis=0))),
            "power_above_5": float(np.mean([s["power_fraction"][">5 cycles/r_g"] for s in snaps])),
            "mean_first_last_minute": [float(series[series[:, 0] <= 60, 1].mean()),
                                       float(series[series[:, 0] >= 240, 1].mean())],
            "inner_ring": m["inner_ring_comoving"],
            "replay_sha256": m["last_random_access_sha256"],
        }
    return rows


def timing_summary():
    rows = {}
    for path in sorted((OUT / "timing").glob("*.json")):
        data = load(path)
        rows[path.stem] = {k: v["gpu_median_ms"] for k, v in data.items() if isinstance(v, dict) and "gpu_median_ms" in v}
        rows[path.stem]["field_mib_with_mips"] = data["field_r16f_bytes"] / 2 ** 20
    return rows


def motion_summary():
    rows = {}
    for path in sorted((OUT / "motion").glob("*.json")):
        data = load(path)
        rows[path.stem] = {k: data[k] for k in ("fps", "frames", "tile_p95_delta_median_p95_max",
                                                 "max_tile_delta_median_p95_max", "scene_mean_min_max_code",
                                                 "end_to_end_fps", "magnified_native_4k_window")}
    return rows


def summary():
    BUNDLE.mkdir(parents=True, exist_ok=True)
    record(BUNDLE / "field-summary.json", field_summary())
    record(BUNDLE / "timing-summary.json", timing_summary())
    record(BUNDLE / "motion-summary.json", motion_summary())


SELECTED = [
    "README.md", "V7-vs-O-native.jpg", "V7-vs-O-720p.jpg", "V7-vs-O-4k.jpg", "stages-cut-14rg.jpg",
    "stages-face-on.jpg", "stages-intermediate.jpg", "stages-close-disk.jpg", "exact-patches.jpg",
    "first-pass.jpg", "ablation-native.jpg", "disruption-strength.jpg", "presentation.jpg",
    "presentation-native.jpg", "temporal-lagrangian.jpg", "field-evolution.jpg",
    "field-summary.json", "timing-summary.json", "motion-summary.json", "metrics-summary.json",
]


def bundle():
    with ZipFile(OUT / "independent-review.zip", "w", compression=ZIP_DEFLATED) as archive:
        archive.write(ROOT / "docs/DISK-01-07.md", "DISK-01-07.md")
        for name in SELECTED:
            if (BUNDLE / name).exists():
                archive.write(BUNDLE / name, name)
            else:
                print("missing", name)
        for clip in sorted((OUT / "motion").glob("*.mp4")):
            archive.write(clip, "motion/" + clip.name)
        for name in ("V7", "O"):
            for key in ("close-disk", "cut-14rg", "face-on", "intermediate"):
                path = OUT / "stills" / name / f"{key}-native.png"
                archive.write(path, f"native/{name}-{key}-native.png")


if __name__ == "__main__":
    summary()
    bundle()
