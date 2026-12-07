"""DISK-01/07 integrated RTX captures with the V7 display held fixed.

Run from the project venv: python tools/flow07_render.py <stage>
"""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from flow05_render import CROPS, open_view, read_rgb, render_probes  # noqa: E402
from flow06_display import encode, record, sheet  # noqa: E402
from flow06_render import poses, set_pose  # noqa: E402
from flow05_metrics import luminance, srgb_to_linear  # noqa: E402

OUT = TOOLS.parent / "renders/refinements/DISK-01/07"
# The accepted V7 display: Cr emission, amber palette, wide-shoulder curve, -0.5 EV.
V7_DISPLAY = ["--look", "cinematic", "--disk-flow-mapping", "C", "--disk-flow-temperature-exponent", "0.125",
              "--disk-flow-palette", "amber", "--tone-curve", "wide-shoulder", "--exposure", "-0.5"]


def case(field, size=2048, *extra):
    return ["--disk-flow", field, "--disk-flow-size", str(size)] + V7_DISPLAY + list(extra)


def morph(field, overrides, size=4096):
    return case(field, size, "--disk-flow-morph", json.dumps([list(item) for item in overrides]))


LONG_FINE = (("shape", 1, 1, 0.25), ("shape", 1, 0, 0.015), ("deform", 1, 2, 1.0), ("detail", 1, 2, 0.5))
M = (("mix", 2, 0.7),)
N = (("mix", 3, 0.04), ("life", 0, 2, 0.3), ("life", 1, 2, 0.3))
CASES = {
    "V7": case("F2"), "V7-8k": case("F2", 8192),
    "L3-4k": case("L3", 4096), "L3-8k": case("L3", 8192), "L3": case("L3", 4096), "L3-dense": case("L3-dense", 4096),
    "L4": morph("L3", LONG_FINE), "L4-M": morph("L3", LONG_FINE + M),
    "L4-MC": morph("L3", LONG_FINE + M + (("nest", 2, 0.3),)), "L4-MN": morph("L3", LONG_FINE + M + N),
}
C = (("nest", 2, 0.3),)
DENSE = (("rows", 1, 0, 0.018), ("rows", 1, 1, 220.0))
MESO_DETAIL = (("mix", 0, 1.0), ("detail", 0, 1, 0.35), ("detail", 0, 2, 0.5))
CASES.update({"O1": morph("L3", LONG_FINE + M + C + N), "O2": morph("L3", LONG_FINE + M + C + N + DENSE),
              "O3": morph("L3", LONG_FINE + M + C + N + DENSE + MESO_DETAIL)})
O_BASE = LONG_FINE + M + C + N + DENSE + MESO_DETAIL
CASES.update({"O4": morph("L3", O_BASE + (("mix", 0, 1.2), ("mix", 1, 3.5))),
              "O5": morph("L3", O_BASE + (("mix", 0, 1.5), ("mix", 1, 5.0)))})
from flow07_morph import ABLATIONS  # noqa: E402
CASES.update({"O": case("O", 4096)} | {f"O-{name}": morph("O", items) for name, items in ABLATIONS.items() if name != "O"})
CASES.update({"O-N0.08": morph("O", (("mix", 3, 0.08),)), "O-N0.15": morph("O", (("mix", 3, 0.15),))})
CASES["O-2k"] = case("O", 2048)
# Limited presentation comparison on the strongest morphology (later flags win).
CASES["O-P2"] = case("O", 4096, "--disk-flow-palette", "warm")
CASES["O-P4"] = case("O", 4096, "--disk-flow-palette", "blackbody")
CASES["V7-4k"] = case("F2", 4096)
VIEWS = ("close-disk", "cut-14rg", "face-on", "intermediate", "edge-on", "distant", "cut-photon")
SIZES = {"720p": (1280, 720), "4k": (3840, 2160)}


def native(image, key):
    cx, cy = CROPS.get(key, CROPS["close-disk"]) if key in CROPS else CROPS["close-disk"]
    x, y = round(image.width * cx), round(image.height * cy)
    return image.crop((x - 256, y - 180, x + 256, y + 180))


def stills(names, views=VIEWS, sizes=("720p", "4k")):
    items = poses()
    for name in names:
        directory = OUT / "stills" / name
        directory.mkdir(parents=True, exist_ok=True)
        view = open_view(items["close-disk"], CASES[name], SIZES["720p"])
        manifest = {"renderer": view.ctx.info["GL_RENDERER"], "args": CASES[name], "captures": {}}
        if (directory / "manifest.json").exists():  # keep earlier captures of the same case
            previous = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            if previous.get("args") == CASES[name]:
                manifest["captures"] = previous.get("captures", {})
        if view.flow is not None:
            began = perf_counter()
            view.flow.update(1234.5, force=True)
            view.ctx.finish()
            manifest["field_generation_s_single"] = perf_counter() - began
        for tag in sizes:
            size = SIZES[tag]
            frame = view.ctx.simple_framebuffer(size, components=4)
            for key in views:
                set_pose(view, items[key], size, name)
                frame.use()
                view.render_frame(size)
                pic = Image.fromarray(read_rgb(frame))
                pic.save(directory / f"{key}-{tag}.png")
                if tag == "4k":
                    native(pic, key).save(directory / f"{key}-native.png")
                manifest["captures"][f"{tag}/{key}"] = {"pose": items[key], "framebuffer": size}
            frame.release()
        view.wnd.close()
        record(directory / "manifest.json", manifest)
        print("Captured", name, json.dumps(manifest.get("field_generation_s_single")), flush=True)


def stages(names, views=("close-disk", "cut-14rg", "face-on", "intermediate")):
    """Intrinsic-to-final diagnostics on matched native 4K crops, with per-band detail survival."""
    from flow05_metrics import DetailAnalyzer
    items = poses()
    size = SIZES["4k"]
    directory = OUT / "stages"
    directory.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in names:
        view = open_view(items["close-disk"], CASES[name] + ["--disk-flow-diagnostics"], SIZES["720p"])
        frame = view.ctx.simple_framebuffer(size, components=4)
        results[name] = {}
        for key in views:
            set_pose(view, items[key], size, name)
            frame.use()
            view.render_frame(size)
            code = read_rgb(frame)
            hdr, first, _ = render_probes(view, size)
            box = native_box(key, size)
            def crop(a):
                return a[box[1]:box[3], box[0]:box[2]]
            tracer, emitted, covered = crop(first[..., 1]), crop(first[..., 2]), crop(first[..., 3] > 0)
            hdr_y = luminance(crop(hdr)[..., :3])
            display = luminance(srgb_to_linear(crop(code)))
            def gray(values, low, high):
                return Image.fromarray(np.uint8(255 * np.clip((values - low) / (high - low), 0, 1)))
            panels = {"exact": gray(tracer, 0, 1), "emitted": gray(np.log2(np.maximum(emitted, 1e-6)), -4, 4),
                      "hdr": gray(np.log2(np.maximum(hdr_y, 1e-6)), -6, 5),
                      "display": Image.fromarray(encode(display)), "final": Image.fromarray(crop(code))}
            for stage, image in panels.items():
                image.save(directory / f"{name}-{key}-{stage}.png")
            mask = covered & (tracer > 0)
            analyzer = DetailAnalyzer(mask, {"tracer": tracer})
            results[name][key] = {
                "disk_fraction": float(mask.mean()),
                "tracer": analyzer.spectrum(tracer, "tracer"),
                "log_emitted": analyzer.spectrum(np.log(np.maximum(emitted, 1e-6)), "tracer"),
                "log_hdr": analyzer.spectrum(np.log(np.maximum(hdr_y, 1e-6)), "tracer"),
                "display_code": analyzer.spectrum(luminance(crop(code).astype("f4")), "tracer"),
                "display_code_p10_p50_p90": np.percentile(luminance(crop(code).astype("f4"))[mask], [10, 50, 90]).tolist(),
                "clipped_channel_fraction": float((crop(code)[mask] >= 255).any(axis=-1).mean()),
            }
        frame.release()
        view.wnd.close()
        print("stages", name, flush=True)
    record(directory / "stages.json", results)
    labels = ("exact", "emitted", "hdr", "display", "final")
    for key in views:
        entries = [(f"{name} | {key} | {stage}", Image.open(directory / f"{name}-{key}-{stage}.png"))
                   for name in names for stage in labels]
        sheet(OUT / f"stages-{key}.jpg", entries, columns=len(labels), width=360)
    return results


def timing(names=("V7", "V7-4k", "O-2k", "O"), sizes=("720p", "4k")):
    """GPU timer medians with the iteration 06 methodology (1 s warm-up, 12 samples per phase)."""
    from flow05_render import warm
    from statistics import median

    def measure(view, draw, frame, samples):
        """GL_TIME_ELAPSED median like refinement.measure, but synchronized after every sample:
        queuing several one-second O generations would exceed the Windows GPU watchdog."""
        queries = [view.ctx.query(time=True) for _ in range(samples)]
        for query in queries:
            with query:
                draw()
            view.ctx.finish()
        gpu_ns = [query.elapsed for query in queries]
        return {"samples": samples, "gpu_median_ms": median(gpu_ns) / 1e6, "gpu_query_ns": gpu_ns,
                "synchronized_per_sample": True, "framebuffer_size": list(frame.size)}
    pose = poses()["close-disk"]
    folder = OUT / "timing"
    folder.mkdir(parents=True, exist_ok=True)
    for name in names:
        for tag in sizes:
            size = SIZES[tag]
            path = folder / f"{name}-{tag}.json"
            if path.exists():
                continue
            view = open_view(pose, CASES[name], size)
            frame = view.ctx.simple_framebuffer(size, components=4)
            frame.use()
            view.render_frame(size)
            field = view.flow
            scene = view.display.targets[0][0]
            def scene_only():
                scene.use()
                field.bind(view.program)
                view.triangle.render(vertices=3)
            def total():
                frame.use()
                field.update(pose["shader_time"], force=True)
                view.render_frame(size)
            def generate():
                field.framebuffer.use()
                field.quad.render(vertices=3)
            phases = {"field": generate, "mips": field.texture.build_mipmaps, "scene": scene_only,
                      "display": lambda: view.display.present_scene(frame), "total": total}
            stats = {"renderer": view.ctx.info["GL_RENDERER"], "pose": pose, "size": size, "args": CASES[name],
                     "field_r16f_bytes": sum(2 * (field.settings.size >> i) ** 2
                                             for i in range(field.settings.size.bit_length()))}
            for phase, draw in phases.items():
                warm(view.ctx, draw)
                stats[phase] = measure(view, draw, frame, 12)
            record(path, stats)
            frame.release()
            view.wnd.close()
            print("timed", name, tag, {k: round(v["gpu_median_ms"], 2) for k, v in stats.items()
                                       if isinstance(v, dict) and "gpu_median_ms" in v}, flush=True)


def native_box(key, size):
    cx, cy = CROPS.get(key, CROPS["close-disk"])
    x, y = round(size[0] * cx), round(size[1] * cy)
    return (x - 256, y - 180, x + 256, y + 180)


def native_sheet(names, key, path):
    entries = [(f"{name} | {key} | native 4K", Image.open(OUT / "stills" / name / f"{key}-native.png")) for name in names]
    sheet(path, entries, columns=2, width=512)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("quick", "stills", "stages", "timing"))
    parser.add_argument("--cases", nargs="*", default=list(CASES))
    parser.add_argument("--views", nargs="*", default=["close-disk", "face-on"])
    parser.add_argument("--tag", default="quick")
    args = parser.parse_args()
    if args.stage == "quick":
        stills(args.cases, views=args.views, sizes=("4k",))
        entries = [(f"{name} | {key}", Image.open(OUT / "stills" / name / f"{key}-native.png"))
                   for key in args.views for name in args.cases]
        sheet(OUT / f"{args.tag}-native.jpg", entries, columns=len(args.cases), width=420)
    elif args.stage == "timing":
        timing()
    elif args.stage == "stages":
        stages(args.cases)
    else:
        stills(args.cases)


if __name__ == "__main__":
    main()
