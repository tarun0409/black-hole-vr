"""DISK-01/08 summaries and the compact independent-review ZIP.

Run from the project venv: python tools/flow08_summary.py summary|bundle
"""

import argparse
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "renders/refinements/DISK-01/08"
BUNDLE = OUT / "review-bundle"

SELECTED = [
    # matched comparisons
    "required-native.jpg", "required-720p.jpg", "required-4k.jpg", "presentation-native.jpg", "presentation-720p.jpg",
    "trackB-native.jpg", "morphology-patches.jpg", "exposure-native.jpg", "ember-native.jpg", "vr-8k-check.jpg",
    # radiative and survival diagnostics
    "radiative-close-disk.jpg", "radiative-cut-14rg.jpg", "radiative-face-on.jpg",
    "stages-close-disk.jpg", "stages-cut-14rg.jpg", "stages-face-on.jpg", "stages-intermediate.jpg",
    "components/components-r10-t48.png", "temporal/close-disk-O-fast-subframes.jpg", "fields/field-evolution.jpg",
]
JSON = [
    "profile/timing.json", "profile/counts.json", "profile/static.json", "profile/stability.json",
    "profile/no-envelope-equivalence.json", "equivalence/fields.json", "equivalence/wide.json",
    "equivalence/renewal.json", "equivalence/replay.json", "raster/raster-2048.json",
    "components/components.json", "morphology/population.json", "morphology/patches.json",
    "radiative/radiative.json", "temporal/motion.json", "temporal/reference.json", "timing/timing.json",
    "vr/vr.json", "fields/intermittent-O-BE.json", "stages/stages.json",
]
CLIPS = [
    "motion/close-disk-40-native-O-fast-60.mp4", "motion/close-disk-40-native-O-B-60.mp4",
    "motion/close-disk-40-native-BE40-T4-60.mp4", "motion/close-disk-40-O-fast-30.mp4",
    "motion/close-disk-40-O-B-30.mp4", "motion/close-disk-40-BE40-T4-30.mp4",
    "motion/face-on-290-O-fast-60.mp4", "motion/face-on-290-O-B-60.mp4", "motion/face-on-290-BE40-T4-60.mp4",
    "motion/cut-150-150-O-fast-30.mp4", "motion/cut-150-150-O-B-30.mp4", "motion/cut-150-150-BE40-T4-30.mp4",
    "motion/face-on-120-native-O-B-30.mp4", "motion/face-on-120-native-BE40-T4-30.mp4",
    "temporal/close-disk-native-O-fast-60-point.mp4", "temporal/close-disk-native-O-fast-60-shutter180.mp4",
    "temporal/close-disk-native-O-fast-30-point.mp4", "temporal/close-disk-native-O-fast-30-shutter180.mp4",
    "temporal/close-disk-native-BE40-T4-60-point.mp4", "temporal/close-disk-native-BE40-T4-60-shutter180.mp4",
]


def summary():
    """Field statistics of the five-minute runs, motion measures, in one JSON."""
    fields = {}
    for directory in sorted((OUT / "fields").glob("*-*-*")):
        path = directory / "metrics.json"
        if not path.exists():
            continue
        m = json.loads(path.read_text(encoding="utf-8"))
        series = m["times_mean_variance_saturated_p999"]
        means = [row[1] for row in series]
        variances = [row[2] for row in series]
        snaps = m["snapshots"]
        coherence = [s["diversity"].get("coherence", s["diversity"].get("coherence_weighted")) for s in snaps.values()
                     if isinstance(s.get("diversity"), dict)]
        fields[directory.name] = {
            "mean_min_max": [min(means), max(means)], "variance_min_max": [min(variances), max(variances)],
            "saturated_max": max(row[3] for row in series),
            "pattern_omega_over_expected": {r: v["pattern_omega"] / v["expected_omega"] for r, v in m["temporal"].items()},
            "comoving_time_s": {r: v["comoving_time_s"] for r, v in m["temporal"].items()},
            "band_locked_modulation": [s["band_locked_modulation"] for s in list(snaps.values())[:1]],
            "coherence_values": coherence,
            "inner_ring": m["inner_ring_comoving"],
        }
    motion = {}
    for path in sorted((OUT / "motion").glob("*.json")):
        m = json.loads(path.read_text(encoding="utf-8"))
        motion[path.stem] = {"tile_p95_delta_median_p95_max": m["tile_p95_delta_median_p95_max"],
                             "scene_mean_min_max_code": m["scene_mean_min_max_code"],
                             "end_to_end_fps": m["end_to_end_fps"]}
    (OUT / "fields-summary.json").write_text(json.dumps(fields, indent=1, default=str), encoding="utf-8")
    (OUT / "motion-summary.json").write_text(json.dumps(motion, indent=1), encoding="utf-8")
    print(json.dumps({k: {"mean": v["mean_min_max"], "omega": v["pattern_omega_over_expected"]} for k, v in fields.items()},
                     indent=1, default=str)[:3000])


def bundle():
    archive = OUT / "independent-review.zip"
    missing = []
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(BUNDLE / "README.md", "README.md")
        z.write(ROOT / "docs/DISK-01-08.md", "DISK-01-08.md")
        for name in SELECTED + JSON + CLIPS + ["fields-summary.json", "motion-summary.json"]:
            path = OUT / name
            if path.exists():
                z.write(path, name)
            else:
                missing.append(name)
        for path in sorted((OUT / "stills").glob("*/*-native.png")):
            if path.parent.name in ("O", "O-B", "BE40-T4", "BE40-T4-P5", "E40-T4"):
                z.write(path, f"native/{path.parent.name}/{path.name}")
    size = archive.stat().st_size / 2 ** 20
    print(f"{archive} {size:.1f} MiB, {len(zipfile.ZipFile(archive).namelist())} files; missing: {missing}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("summary", "bundle"))
    {"summary": summary, "bundle": bundle}[parser.parse_args().stage]()
