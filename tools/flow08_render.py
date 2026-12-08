"""DISK-01/08 integrated RTX captures, reusing the iteration 07 capture code.

The V7 display is held fixed (Cr or E emission, P3 amber, T2, -0.5 EV). Cases:
  V7, O (reference, 4096²), O-fast (exact replica), the radiative split E with
  dissipation share f, and track B morphology candidates.

Run from the project venv: python tools/flow08_render.py quick|stills|stages|radiative --cases ...
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import flow07_render as r7  # noqa: E402
from flow05_render import open_view, read_rgb, render_probes  # noqa: E402
from flow05_metrics import luminance, srgb_to_linear  # noqa: E402
from flow06_display import encode, record, sheet  # noqa: E402
from flow06_render import poses, set_pose  # noqa: E402

OUT = TOOLS.parent / "renders/refinements/DISK-01/08"
r7.OUT = OUT
case = r7.case


def split(share, size=4096, *extra):
    """Candidate O split into broad thermal and intermittent parts, mapping E with share f."""
    return case("O-E", size, "--disk-flow-mapping", "E", "--disk-flow-detail-gain", str(share), *extra)


def morph(field, overrides, size=4096, *extra):
    return case(field, size, "--disk-flow-morph", json.dumps([list(item) for item in overrides]), *extra)


CASES = {
    "V7": case("F2"), "O": case("O", 4096), "O-fast": case("O-fast", 4096),
    "E25": split(0.25), "E40": split(0.40), "E55": split(0.55),
    "E40-T4": split(0.40, 4096, "--disk-flow-temperature-exponent", "0.25"),
    # C3 exposure checks (presentation only; T2 and the palette unchanged; later flags win).
    "O-1.5EV": case("O-fast", 4096, "--exposure", "-1.5"), "O-2EV": case("O-fast", 4096, "--exposure", "-2.0"),
    "E40-1.5EV": split(0.40, 4096, "--exposure", "-1.5"), "E40-2EV": split(0.40, 4096, "--exposure", "-2.0"),
    "E55-2EV": split(0.55, 4096, "--exposure", "-2.0"),
    # C3: physical thermalized response T ~ F^1/4, and the artistic P5 ember palette.
    "O-P5": case("O-fast", 4096, "--disk-flow-palette", "ember"),
    "E40-T4-P5": split(0.40, 4096, "--disk-flow-temperature-exponent", "0.25", "--disk-flow-palette", "ember"),
    "E40-T4-P5-1EV": split(0.40, 4096, "--disk-flow-temperature-exponent", "0.25", "--disk-flow-palette", "ember",
                           "--exposure", "-1.0"),
    "E55-T4-P5-1EV": split(0.55, 4096, "--disk-flow-temperature-exponent", "0.25", "--disk-flow-palette", "ember",
                           "--exposure", "-1.0"),
    # Track B candidates (V7 display), and the combined candidate (B morphology, E emission).
    "O-B": case("O-B", 4096), "O-Bm": morph("O-fast", (("shape", 0, 1, 0.30), ("life", 0, 0, 0.35))),
    "O-B12": case("O-B12", 4096),
    "BE40-T4": case("O-BE", 4096, "--disk-flow-mapping", "E", "--disk-flow-detail-gain", "0.40",
                    "--disk-flow-temperature-exponent", "0.25"),
    "BE40-T4-P5": case("O-BE", 4096, "--disk-flow-mapping", "E", "--disk-flow-detail-gain", "0.40",
                       "--disk-flow-temperature-exponent", "0.25", "--disk-flow-palette", "ember"),
    "BE40-T4-P2": case("O-BE", 4096, "--disk-flow-mapping", "E", "--disk-flow-detail-gain", "0.40",
                       "--disk-flow-temperature-exponent", "0.25", "--disk-flow-palette", "warm"),
    "BE40-T4-P4": case("O-BE", 4096, "--disk-flow-mapping", "E", "--disk-flow-detail-gain", "0.40",
                       "--disk-flow-temperature-exponent", "0.25", "--disk-flow-palette", "blackbody"),
    "O-2k": case("O", 2048), "O-fast-2k": case("O-fast", 2048), "O-B-2k": case("O-B", 2048),
    "BE40-T4-2k": case("O-BE", 2048, "--disk-flow-mapping", "E", "--disk-flow-detail-gain", "0.40",
                       "--disk-flow-temperature-exponent", "0.25"),
}
r7.CASES.clear()
r7.CASES.update(CASES)


def radiative(names, views=("close-disk", "cut-14rg", "face-on")):
    """E stages on native 4K crops: broad tracer, intermittent channel, thermal and intermittent
    luminance (exact decomposition: emitted Y is linear in the modulation), combined HDR, final."""
    items = poses()
    size = r7.SIZES["4k"]
    directory = OUT / "radiative"
    directory.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in names:
        view = open_view(items["close-disk"], CASES[name] + ["--disk-flow-diagnostics"], r7.SIZES["720p"])
        frame = view.ctx.simple_framebuffer(size, components=4)
        results[name] = {}
        for key in views:
            set_pose(view, items[key], size, name)
            parts = {}
            for part in (0, 1, 2):
                view.flow.split_part = part
                frame.use()
                view.render_frame(size)
                code = read_rgb(frame)
                hdr, first, _ = render_probes(view, size)
                parts[part] = (code, hdr, first)
            view.flow.split_part = 0
            box = r7.native_box(key, size)

            def crop(a):
                return a[box[1]:box[3], box[0]:box[2]]
            code, hdr, first = parts[0]
            field = view.flow.read_split(0)
            # The broad and intermittent channels at the crop's first-hit disk points.
            radius = crop(first[..., 3])
            hdr_y = {part: luminance(crop(parts[part][1])[..., :3]) for part in parts}
            covered = radius > 0

            def gray(values, low, high):
                return Image.fromarray(np.uint8(255 * np.clip((values - low) / (high - low), 0, 1)))
            panels = {"exact-O-tracer": gray(crop(first[..., 1]), 0, 1),
                      "thermal-Y": gray(np.log2(np.maximum(hdr_y[1], 1e-6)), -6, 5),
                      "intermittent-Y": gray(np.log2(np.maximum(hdr_y[2], 1e-6)), -6, 5),
                      "combined-hdr": gray(np.log2(np.maximum(hdr_y[0], 1e-6)), -6, 5),
                      "display": Image.fromarray(encode(luminance(srgb_to_linear(crop(code))))),
                      "final": Image.fromarray(crop(code))}
            for stage, image in panels.items():
                image.save(directory / f"{name}-{key}-{stage}.png")
            y0, y1, y2 = (hdr_y[p][covered] for p in (0, 1, 2))
            display = luminance(crop(code).astype("f4"))[covered]
            results[name][key] = {
                "intermittent_share_of_hdr_luminance": float(y2.sum() / max(y0.sum(), 1e-12)),
                "decomposition_residual": float(np.abs(y1 + y2 - y0).sum() / max(y0.sum(), 1e-12)),
                "hdr_p50_p90_p99": np.percentile(y0, [50, 90, 99]).tolist(),
                "hdr_top1_share": float(np.sort(y0)[::-1][:max(1, len(y0) // 100)].sum() / max(y0.sum(), 1e-12)),
                "display_code_p10_p50_p90_p99": np.percentile(display, [10, 50, 90, 99]).tolist(),
                "clipped_channel_fraction": float((crop(code)[covered] >= 255).any(axis=-1).mean()),
                "field_channel_means": [float(field[..., 0].mean()), float(field[..., 1].mean())],
            }
        frame.release()
        view.wnd.close()
        print("radiative", name, json.dumps(results[name], indent=None)[:400], flush=True)
    record(directory / "radiative.json", results)
    labels = ("exact-O-tracer", "thermal-Y", "intermittent-Y", "combined-hdr", "display", "final")
    for key in views:
        entries = [(f"{name} | {key} | {stage}", Image.open(directory / f"{name}-{key}-{stage}.png"))
                   for name in names for stage in labels]
        sheet(OUT / f"radiative-{key}.jpg", entries, columns=len(labels), width=320)
    return results


def vr(names, views=("close-disk", "cut-14rg"), size=(7680, 3840)):
    """8K VR check: a monoscopic 7680x3840 equirectangular frame from the same camera, cropped
    where the native 4K perspective crop looks (matched by ray direction), with angular pixel
    sizes and the GPU time of the equirectangular frame (scene, display; field excluded)."""
    from math import atan2, asin, degrees, pi, sqrt
    from statistics import median
    from flow05_render import CROPS
    items = poses()
    directory = OUT / "vr"
    directory.mkdir(parents=True, exist_ok=True)
    results, entries = {}, []
    for name in names:
        perspective = open_view(items["close-disk"], CASES[name], r7.SIZES["720p"])
        frame4 = perspective.ctx.simple_framebuffer(r7.SIZES["4k"], components=4)
        panorama = open_view(items["close-disk"], CASES[name] + ["--projection", "equirectangular"], r7.SIZES["720p"])
        frame8 = panorama.ctx.simple_framebuffer(size, components=4)
        results[name] = {}
        for key in views:
            set_pose(perspective, items[key], r7.SIZES["4k"], name)
            frame4.use()
            perspective.render_frame(r7.SIZES["4k"])
            crop4 = Image.fromarray(read_rgb(frame4)).crop(r7.native_box(key, r7.SIZES["4k"]))
            tan_half = float(perspective.program["tan_half_fov"].value)
            set_pose(panorama, items[key], size, name)
            frame8.use()
            panorama.render_frame(size)
            image8 = Image.fromarray(read_rgb(frame8))
            cx, cy = CROPS.get(key, CROPS["close-disk"])
            w4, h4 = r7.SIZES["4k"]
            px, py = (2 * cx - 1) * w4 / h4 * tan_half, (1 - 2 * cy) * tan_half
            norm = sqrt(1 + px * px + py * py)
            azimuth, elevation = atan2(px, 1.0), asin(py / norm)
            x8 = (azimuth / (2 * pi) + 0.5) * size[0]
            y8 = size[1] - (elevation / pi + 0.5) * size[1]
            crop8 = image8.crop((round(x8) - 256, round(y8) - 180, round(x8) + 256, round(y8) + 180))
            pixel_4k = degrees(2 * tan_half / h4) / (1 + px * px + py * py) ** 0.5   # approximate at the crop
            pixel_8k = 360.0 / size[0]
            # The 4K crop resampled to the 8K VR angular pixel size, for a like-for-like look.
            factor = pixel_4k / pixel_8k
            small = crop4.resize((max(1, round(512 * factor)), max(1, round(360 * factor))), Image.LANCZOS)
            crop8.save(directory / f"{name}-{key}-equirect8k.png")
            crop4.save(directory / f"{name}-{key}-perspective4k.png")
            small.resize((512, 360), Image.NEAREST).save(directory / f"{name}-{key}-4k-at-8kvr-scale.png")
            entries += [(f"{name} | {key} | 4K perspective native", crop4),
                        (f"{name} | {key} | 4K resampled to 8K-VR pixel", small.resize((512, 360), Image.NEAREST)),
                        (f"{name} | {key} | 8K equirect native", crop8)]
            results[name][key] = {"pixel_deg_4k_perspective": pixel_4k, "pixel_deg_8k_equirect": pixel_8k,
                                  "angular_ratio": pixel_8k / pixel_4k, "tan_half_fov": tan_half}
        scene = panorama.display.targets[0][0]

        def full():
            frame8.use()
            panorama.render_frame(size)
        gpu = []
        for _ in range(5):
            query = panorama.ctx.query(time=True)
            with query:
                full()
            panorama.ctx.finish()
            gpu.append(query.elapsed / 1e6)
        results[name]["equirect_8k_frame_gpu_ms_median_incl_cached_field"] = median(gpu[1:])
        results[name]["renderer"] = panorama.ctx.info["GL_RENDERER"]
        for item in (frame4, frame8):
            item.release()
        perspective.wnd.close()
        panorama.wnd.close()
        print("vr", name, json.dumps(results[name])[:300], flush=True)
    record(directory / "vr.json", results)
    sheet(OUT / "vr-8k-check.jpg", entries, columns=3, width=512)


def timing(names=("V7", "O-2k", "O-fast-2k", "O-B-2k", "BE40-T4-2k", "O", "O-fast", "O-B", "BE40-T4"),
           sizes=("720p", "4k"), samples=7):
    """RTX 3050 GL_TIME_ELAPSED medians, synchronized after every sample (watchdog-safe), at the
    close-up pose: records and index, field pass, mips, scene, display and the total frame."""
    from statistics import median
    pose = poses()["close-disk"]
    folder = OUT / "timing"
    folder.mkdir(parents=True, exist_ok=True)

    def measure(ctx, draw):
        draw()
        ctx.finish()
        values = []
        for _ in range(samples):
            query = ctx.query(time=True)
            with query:
                draw()
            ctx.finish()
            values.append(query.elapsed / 1e6)
        return {"median_ms": median(values), "samples_ms": values}
    results = {}
    for name in names:
        results[name] = {}
        for tag in sizes:
            size = r7.SIZES[tag]
            view = open_view(pose, CASES[name], size)
            frame = view.ctx.simple_framebuffer(size, components=4)
            frame.use()
            view.render_frame(size)
            field = view.flow
            scene = view.display.targets[0][0]
            time = pose["shader_time"]

            def prepare():
                if field.index is not None:
                    field.prepared = None
                    field.prepare(time)

            def generate():
                if field.index is not None:
                    field._bind_index()
                field.framebuffer.use()
                field.program["flow_time"].value = time
                field.quad.render(vertices=3)

            def scene_only():
                scene.use()
                field.bind(view.program)
                view.triangle.render(vertices=3)

            def total():
                field.prepared = None
                frame.use()
                field.update(time, force=True)
                view.render_frame(size)
            phases = {"records_and_index": prepare, "field": generate, "mips": field.texture.build_mipmaps,
                      "scene": scene_only, "display": lambda: view.display.present_scene(frame), "total": total}
            results[name][tag] = {phase: measure(view.ctx, draw) for phase, draw in phases.items()
                                  if not (phase == "records_and_index" and field.index is None)}
            results[name][tag]["renderer"] = view.ctx.info["GL_RENDERER"]
            results[name][tag]["field_side"] = field.settings.size
            results[name][tag]["field_texture_mib_with_mips"] = sum(
                2 * field.components * (field.settings.size >> i) ** 2 for i in range(field.settings.size.bit_length())) / 2 ** 20
            frame.release()
            view.wnd.close()
            print(name, tag, {k: round(v["median_ms"], 2) for k, v in results[name][tag].items() if isinstance(v, dict)},
                  flush=True)
    record(folder / "timing.json", results)


REQUIRED = ("O", "O-fast", "O-B", "E40-T4", "BE40-T4", "BE40-T4-P5")
PRESENTATION = ("BE40-T4-P2", "BE40-T4", "BE40-T4-P4", "BE40-T4-P5")


def sheets():
    """Matched comparison sheets from the stills: native 4K crops and 720p full frames."""
    def entry(name, key, tag):
        return (f"{name} | {key} | {tag}", Image.open(OUT / "stills" / name / f"{key}-{tag}.png"))
    sheet(OUT / "required-native.jpg", [entry(n, k, "native") for k in r7.VIEWS for n in REQUIRED],
          columns=len(REQUIRED), width=400)
    sheet(OUT / "required-720p.jpg", [entry(n, k, "720p") for k in r7.VIEWS for n in REQUIRED],
          columns=len(REQUIRED), width=400)
    sheet(OUT / "presentation-native.jpg", [entry(n, k, "native") for k in ("close-disk", "cut-14rg", "face-on", "distant")
                                            for n in PRESENTATION], columns=len(PRESENTATION), width=420)
    sheet(OUT / "presentation-720p.jpg", [entry(n, k, "720p") for k in ("close-disk", "face-on", "edge-on", "distant")
                                          for n in PRESENTATION], columns=len(PRESENTATION), width=420)
    # 4K full frames, downscaled for the sheet (the PNGs are in stills/).
    sheet(OUT / "required-4k.jpg", [(f"{n} | {k} | 4K", Image.open(OUT / "stills" / n / f"{k}-4k.png").resize((960, 540), Image.LANCZOS))
                                    for k in ("close-disk", "cut-14rg", "face-on") for n in ("O", "O-B", "BE40-T4", "BE40-T4-P5")],
          columns=4, width=480)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("quick", "stills", "stages", "radiative", "vr", "timing", "sheets"))
    parser.add_argument("--cases", nargs="*", default=list(CASES))
    parser.add_argument("--views", nargs="*", default=["close-disk", "cut-14rg"])
    parser.add_argument("--tag", default="quick")
    args = parser.parse_args()
    if args.stage == "quick":
        r7.stills(args.cases, views=args.views, sizes=("4k",))
        entries = [(f"{name} | {key}", Image.open(OUT / "stills" / name / f"{key}-native.png"))
                   for key in args.views for name in args.cases]
        sheet(OUT / f"{args.tag}-native.jpg", entries, columns=len(args.cases), width=420)
    elif args.stage == "stages":
        r7.stages(args.cases)
    elif args.stage == "radiative":
        radiative(args.cases)
    elif args.stage == "vr":
        vr(args.cases)
    elif args.stage == "timing":
        timing()
    elif args.stage == "sheets":
        sheets()
    else:
        r7.stills(args.cases)


if __name__ == "__main__":
    main()
