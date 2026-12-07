"""DISK-01/05 experimental renderer integration: matched stills, stage probes and timings.

RTX 3050 only. Each worker process renders one variant at one size for the
review presets in configs/phase5-baseline.toml, using the same pose setup as
tools/refinement.py. Comparison images are never normalized per image."""

import argparse
import json
from math import radians
from pathlib import Path
import subprocess
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from flow05_metrics import DetailAnalyzer, interior, luminance, relative_contrast, srgb_to_linear  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/05"
CONFIG = ROOT / "configs/phase5-baseline.toml"
PRESETS = ("distant", "intermediate", "close-disk", "edge-on", "face-on")
SIZES = {"720p": (1280, 720), "4k": (3840, 2160)}
# Native-resolution inspection crops (normalized centre, top-left origin), 512 x 360 at 4K.
CROPS = {"distant": (0.555, 0.52), "intermediate": (0.51, 0.61), "close-disk": (0.435, 0.82),
         "edge-on": (0.76, 0.55), "face-on": (0.65, 0.57)}
SUPERSAMPLE = 3  # odd, so each block centre is the native pixel centre
SWEEP_EV = (-2, -1, 0, 1, 2)
KNEE = 0.37


def flow(field, mapping="A", **extra):
    args = ["--disk-flow", field, "--disk-flow-mapping", mapping]
    for key, value in extra.items():
        args += [f"--disk-flow-{key.replace('_', '-')}", str(value)]
    return args


VARIANTS = {
    "V0-legacy": [],
    "V1-F-A": flow("F"),
    "L-Fshort-A": flow("F-short"), "L-F040-A": flow("F-0.40"), "L-F048-A": flow("F-0.48"),
    "L-Flong-A": flow("F-long"),
    "V2-F-B": flow("F", "B"), "V2-F-C": flow("F", "C"), "V2-F-D": flow("F", "D"),
}
# Display-only experiments (V4) on a chosen field and mapping; emission is unchanged.
DISPLAY = {"ev-1": ["--exposure", "-1"], "ev-2": ["--exposure", "-2"], "loglin": ["--tone-curve", "log-linear"]}
# Mapping C on every lifetime, then display experiments on F with mapping C.
for label, field in (("Fshort", "F-short"), ("F040", "F-0.40"), ("F048", "F-0.48"), ("Flong", "F-long")):
    VARIANTS[f"L-{label}-C"] = flow(field, "C")
for label, display_args in DISPLAY.items():
    VARIANTS[f"V4-F-C-{label}"] = VARIANTS["V2-F-C"] + display_args
# Restrained C: half the effective-temperature exponent, so colour follows density subtly.
VARIANTS["V2-F-Cr"] = flow("F", "C", temperature_exponent=0.125)
VARIANTS["V4-F-Cr-ev-1"] = VARIANTS["V2-F-Cr"] + DISPLAY["ev-1"]
for label, field in (("Fshort", "F-short"), ("F048", "F-0.48"), ("Flong", "F-long")):
    VARIANTS[f"V5-{label}-Cr-ev-1"] = flow(field, "C", temperature_exponent=0.125) + DISPLAY["ev-1"]
# F2 multi-scale field (flow_multiscale.glsl) with the restrained mapping.
VARIANTS["V6-F2-Cr"] = flow("F2", "C", temperature_exponent=0.125)
VARIANTS["V6-F2-Cr-ev-1"] = VARIANTS["V6-F2-Cr"] + DISPLAY["ev-1"]
VARIANTS["V6-F2-A"] = flow("F2", "A")
VARIANTS["V4-legacy-loglin"] = DISPLAY["loglin"]
VARIANTS["V4-legacy-ev-1"] = DISPLAY["ev-1"]


def font(size):
    try:
        return ImageFont.truetype("segoeui.ttf", size)
    except OSError:
        return ImageFont.load_default()


def read_rgb(frame) -> np.ndarray:
    data = frame.read(components=3, alignment=1)
    return np.frombuffer(data, np.uint8).reshape(frame.size[1], frame.size[0], 3)[::-1].copy()


def open_view(pose, extra, size):
    import moderngl_window
    from cosmic_engine.camera import Camera
    from cosmic_engine.preview import ShaderPreview
    from refinement import RENDER_OPTIONS

    window_args = ["--window", "pyglet", "--size", "64x64", "--hidden", "true", "--vsync", "false"]
    for option in RENDER_OPTIONS:
        if option in pose:
            window_args += ["--" + option.replace("_", "-"), str(pose[option])]
    view = moderngl_window.create_window_config_instance(ShaderPreview, args=window_args + extra)
    renderer = view.ctx.info["GL_RENDERER"]
    if "RTX 3050" not in renderer:
        view.wnd.close()
        raise SystemExit(f"Active renderer is {renderer}; this study requires the RTX 3050.")
    view.camera = Camera(tuple(pose["position"]), radians(pose["yaw"]), radians(pose["pitch"]))
    view.update_camera(0.0)
    if pose["scene"] == "infall":
        view.program["observer_radius"].value = pose["observer_radius"]
    view.set_animation_time(pose["shader_time"])
    view.program["resolution"].value = size
    return view


def warm(context, draw, seconds=1.0):
    began = perf_counter()
    while perf_counter() - began < seconds:
        draw()
        context.finish()


def render_probes(view, size, attachments=(0, 1, 2)):
    """One diagnostic pass: linear HDR plus the two flow probes, top-down float arrays."""
    context = view.ctx
    textures = [context.texture(size, 4, dtype="f4") for _ in range(3)]
    target = context.framebuffer(textures)
    previous = context.fbo
    view.flow.update(view.animation_time)
    view.flow.bind(view.program)
    view.program["resolution"].value = size
    target.use()
    view.triangle.render(vertices=3)
    arrays = [np.frombuffer(target.read(components=4, dtype="f4", attachment=i), np.float32)
              .reshape(size[1], size[0], 4)[::-1].copy() if i in attachments else None for i in range(3)]
    if previous is not None:
        previous.use()
    target.release()
    for texture in textures:
        texture.release()
    return arrays


def graded_peak(hdr: np.ndarray) -> np.ndarray:
    """Peak channel entering the cinematic tone curve, bloom omitted (mirrors cinematic.frag)."""
    lum = luminance(hdr)
    t = np.clip((lum - 0.015) / (0.55 - 0.015), 0, 1)
    t = t * t * (3 - 2 * t)
    grade = (1 - t)[..., None] * np.array([0.88, 0.96, 1.08]) + t[..., None] * np.array([1.035, 1.01, 0.96])
    return (hdr * grade * 0.82).max(axis=2)


def tone_slope(peak: np.ndarray, curve: str = "phase5") -> np.ndarray:
    """d log(mapped) / d log(peak) of the cinematic tone curve: relative-contrast transfer."""
    if curve == "log-linear":
        # Mirrors tone_map_log_linear in cinematic.frag.
        knee, slope = 0.20, 0.42
        u = np.log(np.maximum(peak, 1e-9) / knee)
        limit = np.log(1 / knee)
        v = slope * u + (1 - slope) * (1 - np.exp(-u / (1 - slope))) * (1 - slope)
        dv = slope + (1 - slope) * np.exp(-u / (1 - slope))
        return np.where(peak > knee, dv / np.cosh(v / limit) ** 2, 1.0)
    shoulder = np.maximum(0.0, peak - KNEE)
    mapped = np.minimum(peak, KNEE) + shoulder / (1 + shoulder / (1 - KNEE))
    derivative = np.where(peak > KNEE, 1 / (1 + shoulder / (1 - KNEE)) ** 2, 1.0)
    return derivative * peak / np.maximum(mapped, 1e-9)


def stage_analysis(view, frame, size, directory: Path) -> dict:
    """Detail survival from the exact tracer to the final display, on matched pixels."""
    hdr, first, path = render_probes(view, size)
    hdr = hdr[..., :3]
    disk = first[..., 3] > 0
    exact, sampled, emitted = first[..., 1], first[..., 0], first[..., 2]
    rest, observed = path[..., 0], path[..., 1]
    finals = {}
    exposure = view.program["exposure"].value
    for ev in SWEEP_EV:
        view.program["exposure"].value = exposure * 2 ** ev
        view.render_frame(size)
        finals[ev] = read_rgb(frame)
    view.program["exposure"].value = exposure
    bloom = view.display.present["bloom_strength"].value
    view.display.present["bloom_strength"].value = 0.0
    view.render_frame(size)
    no_bloom = read_rgb(frame)
    view.display.present["bloom_strength"].value = bloom
    view.render_frame(size)

    # Area-averaged exact tracer from a 3x3 supersampled pass: the pixel's mean field.
    big = (size[0] * SUPERSAMPLE, size[1] * SUPERSAMPLE)
    _, first_big, _ = render_probes(view, big, attachments=(1,))
    view.program["resolution"].value = size
    blocks = first_big.reshape(size[1], SUPERSAMPLE, size[0], SUPERSAMPLE, 4)
    covered = (blocks[..., 3] > 0).all(axis=(1, 3))
    reference = blocks[..., 1].mean(axis=(1, 3))
    supersampled_texture = blocks[..., 0].mean(axis=(1, 3))

    log = lambda v: np.log2(np.maximum(v, 1e-6))  # noqa: E731
    hdr_lum = luminance(hdr)
    code_luma = luminance(finals[0].astype(np.float64))
    stages = {
        "2a-exact-tracer-at-hit": (exact, "tracer"),
        "2b-texture-tracer-at-hit": (sampled, "tracer"),
        "2r-area-averaged-exact-tracer": (reference, "tracer"),
        "3-local-emissivity": (log(emitted), "log2 radiance"),
        "4-accumulated-rest-radiance": (log(rest), "log2 radiance"),
        "5-observed-radiance": (log(observed), "log2 radiance"),
        "6-linear-hdr": (log(hdr_lum), "log2 radiance"),
        "7a-display-no-bloom": (luminance(no_bloom.astype(np.float64)), "sRGB code luma"),
        "7b-final-display": (code_luma, "sRGB code luma"),
    }
    mask = disk & covered
    report = {"disk_pixels": int(disk.sum()), "analysed_pixels": int(mask.sum()), "stages": {}}
    # Radiance and display stages are compared with the log of the area-averaged
    # tracer: a multiplicative structure is linear in log units, and the display is
    # close to logarithmic. Tracer stages are compared with the tracer itself.
    analyzer = DetailAnalyzer(mask, {"tracer": reference, "log": log(reference)})
    for name, (values, units) in stages.items():
        report["stages"][name] = {"units": units,
                                  "detail": analyzer.spectrum(values, "tracer" if units == "tracer" else "log")}
    for name, values in (("3-local-emissivity", emitted), ("4-accumulated-rest-radiance", rest),
                         ("5-observed-radiance", observed), ("6-linear-hdr", hdr_lum),
                         ("7a-display-no-bloom", luminance(srgb_to_linear(no_bloom))),
                         ("7b-final-display", luminance(srgb_to_linear(finals[0])))):
        report["stages"][name]["contrast"] = relative_contrast(values, mask)
    for name in ("2a-exact-tracer-at-hit", "2b-texture-tracer-at-hit", "2r-area-averaged-exact-tracer"):
        report["stages"][name]["contrast"] = relative_contrast(stages[name][0], mask)
    # Sampling: texture lookup and point-sampled exact tracer against the area average.
    core = interior(mask, 2)
    report["sampling"] = {
        name: {"rms_error_vs_area_average": float(np.sqrt(np.mean((values - reference)[core] ** 2))),
               "correlation_vs_area_average": float(np.corrcoef(values[core], reference[core])[0, 1])}
        for name, values in (("texture_lod", sampled), ("point_exact", exact),
                             ("supersampled_texture", supersampled_texture))}
    peak = graded_peak(hdr)
    curve = "log-linear" if view.display.present["tone_curve"].value == 1 else "phase5"
    slope = tone_slope(peak, curve)
    report["display"] = {
        "tone_curve": curve,
        "fraction_in_tone_shoulder": float((peak[mask] > (0.20 if curve == "log-linear" else KNEE)).mean()),
        "median_log_contrast_transfer": float(np.median(slope[mask])),
        "p10_log_contrast_transfer": float(np.percentile(slope[mask], 10)),
        "exposure_sweep_final_contrast": {
            str(ev): relative_contrast(luminance(srgb_to_linear(img)), mask) for ev, img in finals.items()},
        "exposure_sweep_fine_detail_code_values": {
            str(ev): analyzer.spectrum(luminance(img.astype(np.float64)))[0]["rms"] for ev, img in finals.items()},
    }
    report["lod_median"] = float(np.median(path[..., 3][mask])) if mask.any() else None
    report["observed_over_rest_median"] = float(np.median((observed / np.maximum(rest, 1e-9))[mask])) if mask.any() else None

    directory.mkdir(parents=True, exist_ok=True)
    def gray(values, low, high):
        scaled = np.clip((values - low) / (high - low), 0, 1)
        return Image.fromarray(np.where(disk, scaled * 255, 0).astype(np.uint8))
    gray(exact, 0, 1).save(directory / "2a-exact-tracer.png")
    gray(sampled, 0, 1).save(directory / "2b-texture-tracer.png")
    gray(log(emitted), -4, 4).save(directory / "3-emissivity-log2.png")
    gray(log(observed), -4, 4).save(directory / "5-observed-log2.png")
    Image.fromarray(np.clip((log(hdr_lum) + 8) / 12 * 255, 0, 255).astype(np.uint8)).save(directory / "6-hdr-log2.png")
    Image.fromarray(no_bloom).save(directory / "7a-no-bloom.png")
    Image.fromarray(finals[0]).save(directory / "7b-final.png")
    for ev in SWEEP_EV:
        Image.fromarray(finals[ev]).save(directory / f"final-{ev:+d}ev.png")
    np.savez_compressed(directory / "probes-f16.npz", hdr=hdr.astype(np.float16),
                        first=first.astype(np.float16), path=path.astype(np.float16),
                        reference=reference.astype(np.float16), covered=covered)
    (directory / "stages.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def worker(args) -> None:
    from refinement import measure, read_presets

    size = SIZES[args.size]
    directory = args.out / args.size / args.variant
    directory.mkdir(parents=True, exist_ok=True)
    extra = VARIANTS[args.variant] + (["--disk-flow-diagnostics"] if args.probe else [])
    manifest = {"variant": args.variant, "arguments": VARIANTS[args.variant], "size": list(size), "captures": {}}
    for name, pose in read_presets(CONFIG, list(args.presets)).items():
        view = open_view(pose, extra, size)
        frame = None
        try:
            manifest["renderer"] = view.ctx.info["GL_RENDERER"]
            frame = view.ctx.simple_framebuffer(size, components=4)
            frame.use()
            draw = lambda: view.render_frame(size)  # noqa: E731
            draw()
            image = read_rgb(frame)
            draw()
            if not np.array_equal(image, read_rgb(frame)):
                raise RuntimeError(f"{name}: repeated renders differ")
            Image.fromarray(image).save(directory / f"{name}.png")
            entry = {"pose": pose, "shader_time": pose["shader_time"]}
            if args.samples:
                warm(view.ctx, draw)
                entry["frame_timing"] = measure(view, draw, frame, args.samples)
                if view.flow:
                    regenerate = lambda: view.flow.update(pose["shader_time"], force=True)  # noqa: E731
                    warm(view.ctx, regenerate)
                    entry["field_generation_timing"] = measure(view, regenerate, frame, args.samples)
                    entry["field_texture_bytes_with_mips"] = int(view.flow.settings.size ** 2 * 2 * 4 / 3)
            if args.probe:
                entry["stages"] = stage_analysis(view, frame, size, directory / f"{name}-stages")
            manifest["captures"][name] = entry
            print(f"{args.variant} {args.size} {name} done", flush=True)
        finally:
            if frame is not None:
                frame.release()
            view.wnd.close()
    path = directory / ("probe.json" if args.probe else "manifest.json")
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def run(variants, sizes, out, *, probe=False, samples=12, presets=PRESETS) -> None:
    for size in sizes:
        for variant in variants:
            command = [sys.executable, str(Path(__file__)), "worker", "--variant", variant, "--size", size,
                       "--out", str(out), "--samples", str(samples), "--presets", *presets]
            if probe:
                command.append("--probe")
            subprocess.run(command, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("worker", "stills", "probe"):
        sub = commands.add_parser(name)
        sub.add_argument("--out", type=Path, default=OUT / ("stills" if name != "probe" else "stages"))
        sub.add_argument("--samples", type=int, default=12)
        sub.add_argument("--presets", nargs="+", default=list(PRESETS))
        if name == "worker":
            sub.add_argument("--variant", choices=tuple(VARIANTS), required=True)
            sub.add_argument("--size", choices=tuple(SIZES), required=True)
            sub.add_argument("--probe", action="store_true")
        else:
            sub.add_argument("--variants", nargs="+", default=list(VARIANTS))
            sub.add_argument("--sizes", nargs="+", default=["720p", "4k"] if name == "stills" else ["720p"])
    args = parser.parse_args()
    if args.command == "worker":
        worker(args)
    else:
        run(args.variants, args.sizes, args.out, probe=args.command == "probe",
            samples=args.samples, presets=args.presets)


if __name__ == "__main__":
    main()
