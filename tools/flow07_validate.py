"""DISK-01/07 temporal and five-minute validation of morphology candidates.

short: comoving 60 Hz exact-patch continuity (shimmer, abrupt change, interpolation error)
       and a global reset scan. fields: the iteration 04-06 five-minute statistics.
Run from the project venv: python tools/flow07_validate.py <stage>
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from flow04_stats import (RADII, band_profile, comoving_correlation, diagnostics, e_folding, fold_band,  # noqa: E402
                          omega, pattern_speed, polar_sample, ring_sample, shift_rings)
from flow05_intrinsic import diversity, patch, spectrum  # noqa: E402
from flow06_display import record, sheet  # noqa: E402
from flow07_morph import OUT, VERTEX, Patches, context  # noqa: E402

from cosmic_engine.flow import FlowField, FlowSettings  # noqa: E402


def short(fields=("F2", "O"), fps=60, seconds=3.0):
    """Follow 1 x 1 r_g patches in their comoving frame at 60 Hz with exact field samples."""
    directory = OUT / "temporal"
    directory.mkdir(parents=True, exist_ok=True)
    ctx = context()
    results = {}
    for field in fields:
        patches = Patches(ctx, FlowSettings(field=field), side=384)
        entry = {}
        for r, start in ((7.0, 40.0), (12.0, 40.0), (7.0, 280.0)):
            w = omega(r)
            frames, lagrange = [], []
            for i in range(int(seconds * fps) + 1):
                t = start + i / fps
                angle = w * (t - start)
                frames.append(patches.sample((r * np.cos(angle), r * np.sin(angle)), 1.0, t, angle))
                lagrange.append(patches.sample((r, 0.0), 1.0, t, 0.0, start))
            frames, lagrange = np.array(frames), np.array(lagrange)
            l_step = np.abs(np.diff(lagrange, axis=0))
            l_mid = np.abs(lagrange[1:-1] - 0.5 * (lagrange[:-2] + lagrange[2:]))
            l_frame = l_step.mean(axis=(1, 2))
            step = np.abs(np.diff(frames, axis=0))
            midpoint = np.abs(frames[1:-1] - 0.5 * (frames[:-2] + frames[2:]))
            per_frame = step.mean(axis=(1, 2))
            # Second difference relative to first: large values mean flicker, not motion.
            entry[f"r{r:g}-t{start:g}"] = {
                "lagrangian_step_over_sd_p50_p99_p999": (np.percentile(l_step, [50, 99, 99.9]) / 0.19).tolist(),
                "lagrangian_midpoint_over_sd_p50_p99_p999": (np.percentile(l_mid, [50, 99, 99.9]) / 0.19).tolist(),
                "lagrangian_per_frame_step_max_over_median": float(l_frame.max() / np.median(l_frame)),
                "lagrangian_correlation_after_0.5s_1s_2s": [float(np.corrcoef(lagrange[0].ravel(), lagrange[k].ravel())[0, 1])
                                                            for k in (fps // 2, fps, 2 * fps)],
                "comoving_step_over_sd_p50_p99_p999": (np.percentile(step, [50, 99, 99.9]) / 0.19).tolist(),
                "midpoint_error_over_sd_p50_p99_p999": (np.percentile(midpoint, [50, 99, 99.9]) / 0.19).tolist(),
                "midpoint_over_step_p99": float(np.percentile(midpoint, 99) / max(np.percentile(step, 99), 1e-9)),
                "per_frame_mean_step_max_over_median": float(per_frame.max() / np.median(per_frame)),
                "correlation_after_1s": float(np.corrcoef(frames[0].ravel(), frames[fps].ravel())[0, 1]),
                "correlation_after_2s": float(np.corrcoef(frames[0].ravel(), frames[2 * fps].ravel())[0, 1]),
            }
            if r == 7.0 and start == 40.0:
                strip = [(f"{field} | r=7 Lagrangian | t+{i / fps:.2f}s",
                          Image.fromarray(np.uint8(255 * np.clip(lagrange[i].T[::-1], 0, 1))))
                         for i in (0, 15, 30, 45, 60, 90)]
                sheet(directory / f"{field}-comoving-r7.jpg", strip, columns=6, width=256)
        results[field] = entry
        patches.release()
    ctx.release()
    record(directory / "short.json", results)
    return results


def run_field(name, seed, size, settings=None):
    """Iteration 04-06 five-minute statistics with the production generator (texture based)."""
    directory = OUT / "fields" / f"{name}-{seed}-{size}"
    if (directory / "metrics.json").exists():
        return
    ctx = context()
    directory.mkdir(parents=True, exist_ok=True)
    flow = FlowField(ctx, VERTEX, settings or FlowSettings(field=name, size=size, seed=seed), 6, 18)
    mask = flow.annulus_mask()
    tracks, snapshots, series = [], {}, []
    for t in range(301):
        flow.update(float(t))
        raw = flow.read()
        tracks.append([ring_sample(raw, r, 2048) for r in RADII])
        values = raw[mask]
        series.append([t, float(values.mean()), float(values.var()),
                       float(((values < 0.03) | (values > 0.97)).mean()), float(np.percentile(values, 99.9))])
        if t % 30 == 0:
            crop, scale = patch(raw, flow.extent)
            freq, power, fractions = spectrum(crop, scale)
            profile = band_profile(raw)
            folded = {k: fold_band(profile["r"], profile[k]) for k in ("variance", "radial_gradient")}
            snapshots[t] = {"rings": [diagnostics(polar_sample(raw, r), r) for r in RADII],
                            "diversity": diversity(raw, flow.extent, scale),
                            "cycles_per_rg": freq, "power": power, "power_fraction": fractions,
                            "band_locked_modulation": folded}
            if t in (0, 120, 300):
                Image.fromarray(np.rint(255 * crop[::-1]).astype("u1")).save(directory / f"native-{t}.png")
                Image.fromarray(np.rint(255 * raw[::-1]).astype("u1")).resize((480, 480), Image.Resampling.LANCZOS).save(directory / f"disk-{t}.png")
    last_hash = sha256(raw.tobytes()).hexdigest()
    flow.update(49.125)
    flow.update(300.)
    if sha256(flow.read().tobytes()).hexdigest() != last_hash:
        raise RuntimeError("Random-access replay changed the tracer")
    tracks = np.asarray(tracks)
    speeds = pattern_speed(tracks, 1.)
    temporal = {}
    for i, r in enumerate(RADII):
        lags = list(range(1, 26))
        c = comoving_correlation(tracks[:, i], omega(r), lags)
        temporal[r] = {"pattern_omega": speeds[i], "expected_omega": omega(r), "lags_s": lags,
                       "correlation": c, "comoving_time_s": e_folding(lags, c)}
    r = 6.4
    ring = []
    for i in range(121):
        flow.update(290 + i / 60)
        ring.append(shift_rings(ring_sample(flow.read(), r, 4096), -omega(r) * i / 60))
    ring = np.array(ring)
    midpoint = np.abs(ring[1::2] - .5 * (ring[:-2:2] + ring[2::2]))
    steps = np.abs(np.diff(ring, axis=0))
    record(directory / "metrics.json", {"field": name, "seed": seed, "texture_side": size,
           "renderer": ctx.info["GL_RENDERER"], "disk_radii_rg": [6, 18], "last_random_access_sha256": last_hash,
           "morph": {k: v for k, v in flow.morph.items()},
           "times_mean_variance_saturated_p999": series, "snapshots": snapshots, "temporal": temporal,
           "inner_ring_comoving": {"radius": r, "samples": 121, "fps": 60,
                                   "midpoint_error_p50_p95_p99": np.percentile(midpoint, [50, 95, 99]).tolist(),
                                   "frame_delta_p50_p95_p99": np.percentile(steps, [50, 95, 99]).tolist()}})
    flow.release()
    ctx.release()
    print("field", name, seed, size, flush=True)


def fields():
    for seed in (42, 137, 917):
        for name in ("O", "F2"):
            run_field(name, seed, 2048)
    run_field("O", 42, 4096)
    panels = []
    for directory in sorted((OUT / "fields").iterdir()):
        for t in (0, 120, 300):
            panels.append((f"{directory.name} | {t}s", Image.open(directory / f"disk-{t}.png")))
    sheet(OUT / "fields" / "field-evolution.jpg", panels, columns=3, width=260)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("short", "fields"))
    args = parser.parse_args()
    if args.stage == "short":
        print(json.dumps(short(), indent=1))
    else:
        fields()


if __name__ == "__main__":
    main()
