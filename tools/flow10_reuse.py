"""DISK-01/10 field reuse: R0 exact regeneration, R1 one field at the exposure midpoint, R2
fields at the exposure ends with the broad and intermittent channels interpolated linearly,
R3 adaptive (one field per stratum, ceil(d / bound) strata, d = the inner disk edge's predicted
displacement over the exposure in field texels).

field  The 4096² O-BE-wide field itself, at the sub-frame times of a 60 FPS 180° exposure
       (4 midpoints; 16 in the strong-field case), for seeds 42, 137 and 917 on the film
       clock (14 r_g and photon-sphere frames) and the diagnostic clock (disk time = video
       time). Errors per channel over the annulus: max, p99.9, p99, mean, and the location
       of the worst texel (radius, azimuth). Channel scales: tracer sd 0.19; intermittent
       channel annulus mean.
image  Final frames through the production renderer (S0 in space, so only the field
       changes): native 4K crops of the 14 r_g and close-disk film frames, the photon-sphere
       film frame (16 samples) and the diagnostic clock at 14 r_g. Display-code and
       scene-linear differences against R0, worst pixel, fine-band energy retention, time.
       A 180° exposure near 80 s (the film's largest disk advance per exposure) is added.
       Each mode first renders the previous film frame, then the timed frame, so the field
       cache never carries a field into the timed frame (as in a real sequence).

Run from the project venv: python tools/flow10_reuse.py field|image
"""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow05_metrics import blur, luminance  # noqa: E402
from flow05_render import CROPS  # noqa: E402
from flow06_display import record, sheet  # noqa: E402
from flow07_morph import VERTEX  # noqa: E402
from flow08_profile import context  # noqa: E402
from cosmic_engine.flow import FlowField, FlowSettings  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, representative_shots  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/10/reuse"
FALL, TIMELINE = RadialInfall(60), InfallTimeline(300)
EXPOSURE = 0.5 / 60.0   # 180° at 60 FPS, video seconds


def disk_time(t, clock):
    return t if clock == "diagnostic" else TIMELINE.proper_time_at(t, FALL) / 4.0


def field_study():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(FALL, TIMELINE)
    cases = {"film-14rg": (shots["cut-14rg"].start + 0.5, "film", 4),
             "film-photon-sphere": (shots["photon-sphere"].start + 0.5, "film", 16),
             "diagnostic": (40.0, "diagnostic", 4)}
    ctx = context()
    results = {}
    for seed in (42, 137, 917):
        flow = FlowField(ctx, VERTEX, FlowSettings(field="O-BE-wide", mapping="E", size=4096, seed=seed), 6.0, 18.0)
        mask = flow.annulus_mask()
        side = flow.settings.size
        centres = (np.arange(side) + 0.5) / side - 0.5
        for label, (t, clock, n) in cases.items():
            times = [t + ((k + 0.5) / n - 0.5) * EXPOSURE for k in range(n)]
            edges = (t - 0.5 * EXPOSURE, t + 0.5 * EXPOSURE)

            def field(at):
                flow.update(disk_time(at, clock), force=True, tiles=4)
                return flow.read_split(0)[mask]
            mid, start, end = field(t), field(edges[0]), field(edges[1])
            scale = (0.19, float(np.maximum(mid[:, 1], 0).mean()))
            worst = {"R1": [0.0, 0.0], "R2": [0.0, 0.0]}
            stats = {"R1": [[], []], "R2": [[], []]}
            where = {}
            for k, at in enumerate(times):
                exact = field(at)
                w = (at - edges[0]) / (edges[1] - edges[0])
                for mode, approx in (("R1", mid), ("R2", (1 - w) * start + w * end)):
                    error = np.abs(approx - exact)
                    for c in range(2):
                        e = error[:, c]
                        stats[mode][c].append(np.percentile(e, [50, 99, 99.9]).tolist() + [float(e.max())])
                        if e.max() > worst[mode][c]:
                            worst[mode][c] = float(e.max())
                            index = np.flatnonzero(mask)[int(e.argmax())]
                            iy, ix = divmod(index, side)
                            x, y = centres[ix] * flow.extent, centres[iy] * flow.extent
                            where[f"{mode}/ch{c}"] = {"r": float(np.hypot(x, y)), "phi_deg": float(np.degrees(np.arctan2(y, x))),
                                                      "exact": float(exact[int(e.argmax()), c]),
                                                      "approx": float(approx[int(e.argmax()), c])}
                del exact
            disk_span = disk_time(edges[1], clock) - disk_time(edges[0], clock)
            entry = {"film_seconds": t, "clock": clock, "samples": n, "disk_seconds_per_exposure": disk_span,
                     "channel_scale": scale, "worst_location": where}
            for mode in ("R1", "R2"):
                for c, name in enumerate(("broad", "intermittent")):
                    arr = np.array(stats[mode][c])
                    entry[f"{mode}/{name}"] = {"p50_p99_p999_max_worst_sample": arr.max(axis=0).tolist(),
                                               "max_over_scale": float(arr[:, 3].max() / scale[c]),
                                               "p999_over_scale": float(arr[:, 2].max() / scale[c])}
            results[f"{seed}/{label}"] = entry
            print(seed, label, {m: (round(entry[f"{m}/broad"]["max_over_scale"], 4), round(entry[f"{m}/intermittent"]["max_over_scale"], 4))
                                 for m in ("R1", "R2")}, "disk dt", round(disk_span, 5), flush=True)
            del mid, start, end
        flow.release()
    ctx.release()
    record(OUT / "field.json", results)


def fine_energy(gray):
    band = blur(gray, 0.5) - blur(gray, 2.0)
    return float((band ** 2).mean())


def image_study():
    OUT.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(FALL, TIMELINE)
    size = (3840, 2160)
    cases = {"film-14rg": ("cut-14rg", "film"), "film-close-disk": ("close-disk", "film"),
             "film-photon-sphere": ("photon-sphere", "film"), "diagnostic-14rg": ("cut-14rg", "diagnostic"),
             "film-80s": ("mid-approach", "film")}
    # The film's largest per-exposure disk advance is near 80 s (2.3 inner-edge texels).
    from cosmic_engine.offline import Shot
    shots = {**shots, "mid-approach": Shot("mid-approach", 79.5, 83.5)}
    results = {}
    entries = []
    for label, (view, clock) in cases.items():
        shot = shots[view]
        t = shot.start + 0.5
        images, linears, seconds, metas = {}, {}, {}, {}
        for mode in ("exact", "midpoint", "endpoints", "adaptive"):
            config = replace(PRESETS["D09"], projection="perspective", width=size[0], height=size[1],
                             field_reuse=mode, clock=clock)
            r = OfflineRenderer(config, "RTX 3050")
            r.render(t - 1.0 / config.fps, shot)  # warm-up: the previous frame (compilation, allocation)
            began = time.perf_counter()
            rgb, meta = r.render(t, shot)
            r.ctx.finish()
            seconds[mode] = time.perf_counter() - began
            images[mode], linears[mode] = rgb, r.scene_linear(t, shot)
            metas[mode] = meta
            samples = meta["temporal_samples"]
            r.close()
        cx, cy = CROPS.get("close-disk" if view != "photon-sphere" else "close-disk")
        x, y = round(size[0] * cx), round(size[1] * cy)
        box = (slice(y - 180, y + 180), slice(x - 256, x + 256))
        entry = {"film_seconds": t, "clock": clock, "temporal_samples": samples, "seconds": seconds}
        ref_gray = luminance(images["exact"].astype("f4"))
        for mode in ("midpoint", "endpoints", "adaptive"):
            gray = luminance(images[mode].astype("f4"))
            d = np.abs(gray - ref_gray)
            iy, ix = np.unravel_index(int(d.argmax()), d.shape)
            lin = np.abs(luminance(linears[mode]) - luminance(linears["exact"])) / max(luminance(linears["exact"]).mean(), 1e-12)
            entry[mode] = {"field_updates": metas[mode].get("field_times") and len(metas[mode]["field_times"]),
                           "display_mean_p99_max": [float(d.mean()), float(np.percentile(d, 99)), float(d.max())],
                           "display_share_above_2": float((d > 2).mean()),
                           "linear_p99_max_over_mean": [float(np.percentile(lin, 99)), float(lin.max())],
                           "worst_pixel": [int(ix), int(iy)],
                           "crop_fine_energy_ratio": fine_energy(gray[box]) / max(fine_energy(ref_gray[box]), 1e-12)}
        for mode in ("exact", "midpoint", "endpoints", "adaptive"):
            Image.fromarray(images[mode][box]).save(OUT / f"{label}-{mode}.png")
            entries.append((f"{label} | {mode}", Image.open(OUT / f"{label}-{mode}.png")))
        for mode in ("midpoint", "endpoints", "adaptive"):
            diff = np.abs(luminance(images[mode][box].astype("f4")) - luminance(images["exact"][box].astype("f4")))
            Image.fromarray(np.uint8(np.clip(diff * 16, 0, 255))).save(OUT / f"{label}-{mode}-diff.png")
            entries.append((f"|{mode} - exact| x16", Image.open(OUT / f"{label}-{mode}-diff.png")))
        results[label] = entry
        print(label, {m: (entry[m]["display_mean_p99_max"], entry[m]["field_updates"]) for m in ("midpoint", "endpoints", "adaptive")}, seconds, flush=True)
    record(OUT / "image.json", results)
    sheet(OUT.parent / "reuse.jpg", entries, columns=7, width=300)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("field", "image"))
    {"field": field_study, "image": image_study}[parser.parse_args().stage]()
