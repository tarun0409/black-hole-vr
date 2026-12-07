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


def native_sheet(names, key, path):
    entries = [(f"{name} | {key} | native 4K", Image.open(OUT / "stills" / name / f"{key}-native.png")) for name in names]
    sheet(path, entries, columns=2, width=512)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("quick", "stills"))
    parser.add_argument("--cases", nargs="*", default=list(CASES))
    parser.add_argument("--views", nargs="*", default=["close-disk", "face-on"])
    parser.add_argument("--tag", default="quick")
    args = parser.parse_args()
    if args.stage == "quick":
        stills(args.cases, views=args.views, sizes=("4k",))
        entries = [(f"{name} | {key}", Image.open(OUT / "stills" / name / f"{key}-native.png"))
                   for key in args.views for name in args.cases]
        sheet(OUT / f"{args.tag}-native.jpg", entries, columns=len(args.cases), width=420)
    else:
        stills(args.cases)


if __name__ == "__main__":
    main()
