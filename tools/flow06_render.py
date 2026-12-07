"""Controlled DISK-01/06 RTX captures. Run from the project venv, python tools/flow06_render.py all."""

import argparse
from contextlib import contextmanager
from math import radians
import subprocess
from time import perf_counter

import numpy as np
from PIL import Image

from cosmic_engine.camera import Camera
from cosmic_engine.infall import InfallTimeline, RadialInfall
from flow05_metrics import DetailAnalyzer, luminance
from flow05_render import CONFIG, CROPS, PRESETS, SIZES, VARIANTS, flow, open_view, read_rgb, render_probes, warm
from flow06_display import (BUNDLE, OUT, PRIOR, encode, exposure_for_radius,
                            record, replay, sheet)
from refinement import measure, read_presets, source_identity
from video import Mp4Writer, ffmpeg_executable

F2 = VARIANTS["V6-F2-Cr-ev-1"]
T2 = ["--tone-curve", "wide-shoulder"]
T3 = ["--tone-curve", "photographic"]
WARM = ["--disk-flow-palette", "warm"]
CASES = {"legacy": [], "legacy-ev-1": ["--exposure", "-1"], "V5": VARIANTS["V4-F-Cr-ev-1"],
         "V6": F2, "T0": VARIANTS["V6-F2-Cr"], "T2": F2 + T2, "T3": F2 + T3, "T4": F2,
         "P1": F2 + ["--disk-flow-palette", "neutral"], "P2": F2 + WARM,
         "P3": F2 + ["--disk-flow-palette", "amber"], "warm-shoulder": F2 + WARM + T2}
for label, change in (("temp-zero", {"temperature_exponent": 0}), ("temp-half", {"temperature_exponent": .0625}),
                      ("sigma-low", {"sigma": .40}), ("flux-low", {"flux_exponent": 2 / 3})):
    params = {"temperature_exponent": .125, **change}
    CASES[label] = flow("F2", "C", **params) + ["--exposure", "-1"]

FINE = flow("F2-fine", "C", temperature_exponent=.125) + ["--exposure", "-1"]
CASES.update({"fine-only": FINE, "fine-warm-shoulder": FINE + WARM + T2,
              "warm-photo": F2 + WARM + T3, "amber-shoulder": F2 + ["--disk-flow-palette", "amber"] + T2})
CASES["fine-amber-shoulder"] = FINE + ["--disk-flow-palette", "amber"] + T2
# P4: blackbody chromaticity at an assumed peak effective temperature (default 1e7 K,
# the X-ray binary regime of a Chandra-designated source), and a cool 1.5e4 K contrast case.
BLACKBODY = ["--disk-flow-palette", "blackbody"]
CASES.update({"P4-xray": F2 + BLACKBODY, "P4-cool": F2 + BLACKBODY + ["--disk-flow-blackbody-peak", "15000"],
              "P4-xray-shoulder": F2 + BLACKBODY + T2,
              # Labelled exposure alternatives for the shoulder candidate (later flag wins).
              "amber-shoulder-ev-0.5": CASES["amber-shoulder"] + ["--exposure", "-0.5"],
              "amber-shoulder-ev0": CASES["amber-shoulder"] + ["--exposure", "0"],
              # Controlled integration at the candidate's exposure: legacy and the F2-fine increment.
              "legacy-ev-0.5": ["--exposure", "-0.5"],
              "fine-amber-shoulder-ev-0.5": CASES["fine-amber-shoulder"] + ["--exposure", "-0.5"]})
CANDIDATE = "amber-shoulder-ev-0.5"
EXTRA_SHEETS = ("P4-xray", "legacy-ev-0.5", CANDIDATE, "fine-amber-shoulder-ev-0.5")
PRIMARY = ("legacy", "legacy-ev-1", "V5", "V6", "T2", "P2", "warm-shoulder", "fine-only",
           "fine-warm-shoulder", "amber-shoulder", "fine-amber-shoulder")
FALL, TIMELINE = RadialInfall(60), InfallTimeline(300)


def cut(t):
    tau = TIMELINE.proper_time_at(t, FALL)
    return {"film_seconds": t, "observer_radius": FALL.radius_at_time(tau), "shader_time": tau / 4}


def cut_at_radius(r):
    lo, hi = 0., 300.
    for _ in range(60):
        mid = .5 * (lo + hi)
        if cut(mid)["observer_radius"] > r:
            lo = mid
        else:
            hi = mid
    return cut(.5 * (lo + hi))


def poses():
    items = read_presets(CONFIG, list(PRESETS) + ["near-photon-sphere", "near-horizon", "interior-aft"])
    for label, preset, state in (("cut-start", "distant", cut(0)), ("cut-150", "intermediate", cut(150)),
                                 ("cut-14rg", "close-disk", cut_at_radius(14)),
                                 ("cut-photon", "near-photon-sphere", cut_at_radius(3.1)),
                                 ("cut-horizon", "near-horizon", cut(240)),
                                 ("cut-285-aft", "interior-aft", cut(285))):
        items[label] = {**items[preset], **state}
    return items


def set_pose(view, pose, size, label):
    camera = Camera(tuple(pose["position"]), radians(pose["yaw"]), radians(pose["pitch"]))
    for name, basis in zip(("right", "up", "forward"), camera.basis(), strict=True):
        view.program["camera_" + name].value = basis
    view.program["camera_position"].value = camera.position
    view.program["infalling"].value = pose["scene"] == "infall"
    radius = pose["observer_radius"]
    view.program["observer_radius"].value = radius or 30.
    ev = exposure_for_radius(radius) if label == "T4" and radius is not None else view.argv.exposure
    view.program["exposure"].value = 2 ** ev
    view.program["resolution"].value = size
    view.set_animation_time(pose["shader_time"])
    return ev


def native(image, name):
    cx, cy = CROPS.get(name, CROPS["close-disk"])
    x, y = round(image.width * cx), round(image.height * cy)
    return image.crop((x - 256, y - 180, x + 256, y + 180))


def probes(view, buffer, directory, code, pose):
    hdr, first, path = render_probes(view, buffer.size)
    mask = first[..., 3] > 0
    field = view.flow.settings.field
    archived = "V4-F-Cr-ev-1" if field == "F" else "V6-F2-Cr-ev-1"
    folder = PRIOR / "stages/720p" / archived / "close-disk-stages"
    with np.load(folder / "probes-f16.npz") as src:
        coverage_match = bool(np.array_equal(src["first"][..., 3] > 0, mask))
        exact_error = float(np.max(np.abs(first[..., 1] - src["first"][..., 1])))
        mask &= src["covered"]
        ref = np.log2(np.maximum(src["reference"].astype("f4"), 1e-6))
    if field == "F2-fine":
        w, h = buffer.size
        _, supersampled, _ = render_probes(view, (3 * w, 3 * h), attachments=(1,))
        samples = supersampled.reshape(h, 3, w, 3, 4)
        ref = np.log2(np.maximum(samples[..., 1].mean(axis=(1, 3)), 1e-6))
        view.program["resolution"].value = buffer.size
    y = luminance(hdr[..., :3])
    def gray(values, low, high):
        return Image.fromarray(np.uint8(255 * np.clip((values - low) / (high - low), 0, 1)))
    gray(first[..., 1], 0, 1).save(directory / "exact.png")
    gray(np.log2(np.maximum(first[..., 2], 1e-6)), -4, 4).save(directory / "emitted.png")
    gray(np.log2(np.maximum(y, 1e-6)), -8, 4).save(directory / "hdr.png")
    lcode = luminance(code.astype("f4"))
    # True display luminance after decoding the actual final, encoded as a gray display signal.
    from flow05_metrics import srgb_to_linear
    display_y = luminance(srgb_to_linear(code))
    Image.fromarray(encode(display_y)).save(directory / "luminance.png")
    analysis = DetailAnalyzer(mask, {"tracer": ref})
    highlight = mask & (ref_highlight_mask())
    bright_analysis = DetailAnalyzer(highlight, {"tracer": ref})
    return {"coverage_matches_original": coverage_match, "max_exact_vs_archived_fp16": exact_error,
            "correlation_reference_field": field,
            "disk_pixels": int(mask.sum()), "emitted_y_mean": float(first[..., 2][mask].mean()),
            "hdr_y_p05_p50_p95": np.percentile(y[mask], [5, 50, 95]).tolist(),
            "observed_over_rest_median": float(np.median((path[..., 1] / np.maximum(path[..., 0], 1e-7))[mask])),
            "display_y_p05_p50_p95": np.percentile(display_y[mask], [5, 50, 95]).tolist(),
            "disk_code_bands": analysis.spectrum(lcode, "tracer"),
            "bright_control_quartile_code_bands": bright_analysis.spectrum(lcode, "tracer"),
            "scene_mean_code": float(lcode.mean())}


def ref_highlight_mask():
    with np.load(PRIOR / "stages/720p/V6-F2-Cr-ev-1/close-disk-stages/probes-f16.npz") as src:
        y = luminance(src["hdr"].astype("f4"))
        mask = (src["first"][..., 3] > 0) & src["covered"]
        return y >= np.percentile(y[mask], 75)


def captures(only=None):
    views = poses()
    for name, extra in CASES.items():
        directory = OUT / "stills" / name
        if only and name not in only:
            continue
        if not only and (directory / "manifest.json").exists():
            continue
        directory.mkdir(parents=True, exist_ok=True)
        has_probe = not name.startswith("legacy")
        view = open_view(views["close-disk"], extra + (["--disk-flow-diagnostics"] if has_probe else []), SIZES["720p"])
        manifest = {"renderer": view.ctx.info["GL_RENDERER"], "args": extra, "captures": {}}
        expanded = name in (*PRIMARY, *EXTRA_SHEETS, "T0", "T3", "T4", "P1", "P3")
        names = list(PRESETS) + [k for k in views if k.startswith("cut-")] if expanded else ["close-disk"]
        for tag, size in SIZES.items():
            frame = view.ctx.simple_framebuffer(size, components=4)
            for key in names:
                if tag == "4k" and key not in ("close-disk", "cut-14rg", "face-on", "intermediate"):
                    continue
                if key in ("edge-on", "face-on") and name == "T4":
                    continue
                ev = set_pose(view, views[key], size, name)
                frame.use()
                view.render_frame(size)
                rgb = read_rgb(frame)
                pic = Image.fromarray(rgb)
                entry = {"pose": views[key], "EV": ev, "framebuffer": frame.size}
                if tag == "4k":
                    native(pic, key).save(directory / f"{key}-native.png")
                else:
                    pic.save(directory / f"{key}.png")
                    if key == "close-disk" and has_probe:
                        entry["stages"] = probes(view, frame, directory, rgb, views[key])
                    control = {"legacy": "V0-legacy", "V5": "V4-F-Cr-ev-1", "V6": "V6-F2-Cr-ev-1"}.get(name)
                    if control and key in PRESETS:
                        prior = np.asarray(Image.open(PRIOR / "stills/720p" / control / (key + ".png")).convert("RGB"))
                        entry["max_code_difference_vs_05"] = int(np.abs(prior.astype("i2") - rgb).max())
                manifest["captures"][f"{tag}/{key}"] = entry
            frame.release()
        view.wnd.close()
        record(directory / "manifest.json", manifest)
        print("Captured", name, flush=True)


def panels():
    root = OUT / "stills"
    sheet_cases = PRIMARY + EXTRA_SHEETS
    for key, names in (("close-disk", CASES), ("close-disk-native", CASES), ("cut-14rg", sheet_cases),
                       ("intermediate", sheet_cases), ("face-on", sheet_cases), ("edge-on", sheet_cases),
                       ("cut-photon", sheet_cases), ("cut-285-aft", sheet_cases)):
        entries = [(name, Image.open(root / name / (key + ".png"))) for name in names]
        sheet(BUNDLE / (key + ".jpg"), entries, width=512 if "native" in key else 420)
    stages = [("Exact first hit", "exact"), ("Emitted Y | log2 [-4,4]", "emitted"), ("HDR Y | log2 [-8,4]", "hdr"),
              ("Final luminance", "luminance"), ("Final colour", "close-disk")]
    for name in ("V6", "T2", "T3", "temp-zero", "P1", "P2", "P3", "warm-shoulder",
                 "fine-warm-shoulder", "warm-photo", "amber-shoulder", "fine-amber-shoulder",
                 "P4-xray", "P4-cool", "P4-xray-shoulder", "amber-shoulder-ev-0.5", "amber-shoulder-ev0"):
        entries = [(label, Image.open(root / name / (key + ".png"))) for label, key in stages]
        entries.append(("Native 4K | 512 x 360", Image.open(root / name / "close-disk-native.png")))
        # Preserve native crop pixels in its own panel and keep the full frames in the same aspect.
        entries[-1] = (entries[-1][0], entries[-1][1].crop((0, 36, 512, 324)))
        sheet(BUNDLE / f"material-{name}.png", entries, width=512)
    keys = ("cut-start", "cut-150", "cut-14rg", "cut-photon", "cut-horizon", "cut-285-aft")
    sheet(BUNDLE / "film-timeline.jpg", [(f"{name} | {k}", Image.open(root / name / (k + ".png")))
         for k in keys for name in ("legacy", "V5", "V6", CANDIDATE, "T4")], columns=5, width=300)
    # Controlled integration: separate the field change from the display and colour change.
    integration = (("Legacy, accepted 0 EV", "legacy"), ("Legacy, matched -0.5 EV", "legacy-ev-0.5"),
                   ("V5: F, Cr, -1 EV", "V5"), ("V6: F2, Cr, -1 EV", "V6"),
                   ("Improved field, unchanged display (F2-fine)", "fine-only"),
                   ("Original F2, improved display (candidate)", CANDIDATE),
                   ("Improved field + improved display", "fine-amber-shoulder-ev-0.5"),
                   ("P4 blackbody, 1e7 K", "P4-xray"))
    for key in ("cut-14rg", "cut-14rg-native", "face-on", "intermediate"):
        entries = [(label, Image.open(root / name / (key + ".png"))) for label, name in integration]
        sheet(BUNDLE / f"integration-{key}.jpg", entries, width=512 if "native" in key else 420)


def timing():
    pose = poses()["close-disk"]
    folder = OUT / "timing"
    folder.mkdir(exist_ok=True)
    for name in PRIMARY:
        for tag, size in SIZES.items():
            path = folder / f"{name}-{tag}.json"
            if path.exists():
                continue
            def board_mib():
                try:
                    value = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.used",
                                                     "--format=csv,noheader,nounits"], text=True, timeout=5)
                    return int(value.splitlines()[0])
                except (OSError, ValueError, subprocess.SubprocessError):
                    return None
            before_mib = board_mib()
            view = open_view(pose, CASES[name], size)
            frame = view.ctx.simple_framebuffer(size, components=4)
            frame.use()
            view.render_frame(size)
            field = view.flow
            scene = view.display.targets[0][0]
            def scene_only():
                scene.use()
                if field:
                    field.bind(view.program)
                view.triangle.render(vertices=3)
            def total():
                frame.use()
                if field:
                    field.update(pose["shader_time"], force=True)
                view.render_frame(size)
            phases = {"scene": scene_only, "display": lambda: view.display.present_scene(frame), "total": total}
            if field:
                def generate():
                    field.framebuffer.use()
                    field.quad.render(vertices=3)
                phases.update({"field": generate, "mips": field.texture.build_mipmaps})
            stats = {"renderer": view.ctx.info["GL_RENDERER"], "pose": pose, "size": size, "args": CASES[name]}
            stats["board_used_mib_before_context_and_after_draw"] = [before_mib, board_mib()]
            stats["field_r16f_bytes"] = sum(2 * (field.settings.size >> i) ** 2
                                             for i in range(field.settings.size.bit_length())) if field else 0
            for phase, draw in phases.items():
                warm(view.ctx, draw)
                stats[phase] = measure(view, draw, frame, 12)
            record(path, stats)
            frame.release()
            view.wnd.close()


@contextmanager
def video_sink(path, size, fps):
    try:
        ffmpeg_executable()
    except FileNotFoundError:
        binary = OUT / "device-probe/flow06_mf.exe"
        if not binary.is_file():
            raise FileNotFoundError("Install FFmpeg or build tools/flow06_mf.cpp as documented")
        with subprocess.Popen([str(binary), str(path), *map(str, size), str(fps)], stdin=subprocess.PIPE) as process:
            try:
                yield lambda image: process.stdin.write(image.tobytes("raw", "BGRX", 0, -1)), "Windows MF H.264 20 Mbps"
            finally:
                process.stdin.close()
            if process.wait():
                raise RuntimeError(f"Media Foundation failed encoding {path}")
    else:
        with Mp4Writer(path, size, fps) as writer:
            yield writer.write, "FFmpeg libx264 CRF14"


def motion(candidate):
    views = poses()
    schedules = (("close-disk", 40, False), ("face-on", 120, False), ("intermediate", 20, False),
                 ("cut-150", 150, True), ("face-on", 290, False))
    directory = OUT / "motion"
    directory.mkdir(exist_ok=True)
    size = (960, 540)
    for name in dict.fromkeys(("V5", "V6", candidate, "T4")):
        view = open_view(views["close-disk"], CASES[name], size)
        frame = view.ctx.simple_framebuffer(size, components=4)
        for key, start, film in schedules:
            if name == "T4" and not film:
                continue
            for fps in ((30, 60) if key == "close-disk" or start == 290 else (30,)):
                prefix = f"{key}-{start}-{name}-{fps}"
                if (directory / (prefix + ".json")).exists():
                    continue
                squares, deltas, means = [], [], []
                previous = None
                began = perf_counter()
                with video_sink(directory / (prefix + ".mp4"), size, fps) as (write, codec):
                    for i in range(4 * fps):
                        t = start + i / fps
                        state = {**views[key], **(cut(t) if film else {"shader_time": t})}
                        set_pose(view, state, size, name)
                        frame.use()
                        view.render_frame(size)
                        code = read_rgb(frame)
                        image = Image.fromarray(code)
                        write(image)
                        y = luminance(code.astype("f4"))
                        means.append(float(y.mean()))
                        if previous is not None:
                            diff = np.abs(y - previous)
                            tiles = diff[:528].reshape(22, 24, 40, 24).mean(axis=(1, 3))
                            deltas.append([float(diff.mean()), float(np.percentile(tiles, 95)), float(tiles.max())])
                        previous = y
                        if fps <= i < fps + 6:
                            squares.append((f"{name} | frame {i} | t={t:.3f}", image.copy()))
                wall = perf_counter() - began
                sheet(directory / (prefix + ".jpg"), squares, width=400)
                record(directory / (prefix + ".json"), {"frames": len(means), "fps": fps, "pose": views[key],
                       "args": CASES[name], "film_clock": film, "start_s": start, "codec": codec,
                       "mean_luma_by_frame": means, "delta_mean_tile_p95_tile_max": deltas,
                       "end_to_end_fps": len(means) / wall, "wall_seconds_including_analysis_encoding": wall})
        frame.release()
        view.wnd.close()


def main():
    from flow06_field import study
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("all", "display", "stills", "panels", "fields", "motion", "timing"))
    parser.add_argument("--candidate", choices=CASES, default=CANDIDATE)
    args = parser.parse_args()
    BUNDLE.mkdir(parents=True, exist_ok=True)
    jobs = {"display": replay, "stills": captures, "panels": panels, "fields": study,
            "motion": lambda: motion(args.candidate), "timing": timing}
    record(OUT / "source.json", source_identity(CONFIG.parents[1]))
    for key, task in jobs.items():
        if args.stage in ("all", key):
            task()


if __name__ == "__main__":
    main()
