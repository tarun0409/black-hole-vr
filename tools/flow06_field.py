"""Five-minute intrinsic validation with the production F/F2 generator and iteration 04/05 statistics."""

from hashlib import sha256
from importlib.resources import files

import moderngl
import numpy as np
from PIL import Image

from cosmic_engine.flow import FlowField, FlowSettings
from flow04_stats import (RADII, band_profile, comoving_correlation, diagnostics, e_folding, fold_band,
                          omega, pattern_speed, polar_sample, ring_sample, shift_rings)
from flow05_intrinsic import diversity, patch, spectrum
from flow06_display import BUNDLE, OUT, record, sheet


def run_field(name, seed, size, ablation=None):
    directory = OUT / "fields" / f"{name}-{seed}-{size}-{ablation or 'control'}"
    if (directory / "metrics.json").exists():
        return
    ctx = moderngl.create_standalone_context(require=330)
    if "RTX 3050" not in ctx.info["GL_RENDERER"]:
        ctx.release()
        raise SystemExit("RTX 3050 context required for field validation")
    directory.mkdir(parents=True, exist_ok=True)
    vertex = files("cosmic_engine").joinpath("shaders/preview.vert").read_text(encoding="utf-8")
    settings = FlowSettings(field=name, size=size, seed=seed, ablation=ablation)
    flow = FlowField(ctx, vertex, settings, 6, 18)
    mask = flow.annulus_mask()
    tracks, snapshots, series = [], {}, []
    long_run = ablation is None and size == 2048
    times = range(301) if long_run else (0, 30, 120, 210, 300)
    for t in times:
        flow.update(float(t))
        raw = flow.read()
        tracks.append([ring_sample(raw, r, 2048) for r in RADII])
        values = raw[mask]
        series.append([t, float(values.mean()), float(values.var())])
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
    temporal = {}
    if long_run:
        tracks = np.asarray(tracks)
        speeds = pattern_speed(tracks, 1.)
        for i, r in enumerate(RADII):
            lags = list(range(1, 26))
            c = comoving_correlation(tracks[:, i], omega(r), lags)
            temporal[r] = {"pattern_omega": speeds[i], "expected_omega": omega(r), "lags_s": lags,
                           "correlation": c, "comoving_time_s": e_folding(lags, c)}
    # Sub-second inner-ring test after 290 s. Compare true intermediate samples to
    # linear interpolation of the 30 Hz endpoints in the orbiting reference frame.
    r = 6.4
    ring = []
    for i in range(121):
        flow.update(290 + i / 60)
        ring.append(shift_rings(ring_sample(flow.read(), r, 4096), -omega(r) * i / 60))
    ring = np.array(ring)
    midpoint = np.abs(ring[1::2] - .5 * (ring[:-2:2] + ring[2::2]))
    steps = np.abs(np.diff(ring, axis=0))
    record(directory / "metrics.json", {"field": name, "ablation": ablation, "seed": seed, "texture_side": size,
           "renderer": ctx.info["GL_RENDERER"], "disk_radii_rg": [6, 18], "last_random_access_sha256": last_hash,
           "times_mean_variance": series, "snapshots": snapshots, "temporal": temporal,
           "inner_ring_comoving": {"radius": r, "samples": 121, "fps": 60,
                                   "midpoint_error_p50_p95_p99": np.percentile(midpoint, [50, 95, 99]).tolist(),
                                   "frame_delta_p50_p95_p99": np.percentile(steps, [50, 95, 99]).tolist()}})
    flow.release()
    ctx.release()


def study():
    for seed in (42, 137, 917):
        for name in ("F2", "F", "F-short", "F-long", "F2-fine"):
            run_field(name, seed, 2048)
    for name in ("F", "F2", "F2-fine"):
        run_field(name, 42, 4096)
    for ablation in ("single", "lifetime", "amplitude", "offset", "intermittency", "saturation"):
        run_field("F2", 42, 2048, ablation)
    panels = []
    for directory in sorted((OUT / "fields").iterdir()):
        for t in (0, 120, 300):
            panels.append((f"{directory.name} | {t}s", Image.open(directory / f"disk-{t}.png")))
    sheet(BUNDLE / "field-evolution.jpg", panels, columns=3, width=260)
