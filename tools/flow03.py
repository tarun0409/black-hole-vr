"""Standalone DISK-01/03 experiment. Run from the project venv on the RTX desktop."""

import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
import math
from pathlib import Path
import random
from time import perf_counter

import moderngl
import numpy as np
from PIL import Image, ImageDraw

from refinement import measure


ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).with_suffix("")
SHADERS = ROOT / "cosmic_engine/shaders"
BASE = ROOT / "renders/refinements/BASELINE/01/accepted-source/cosmic_engine/shaders"
METHODS = ("legacy", "A-strands", "B-shear", "C-curl", "D-advected")
CHANNELS = ("density", "emissivity", "gold", "false-density")
HZ = 30


def sources():
    # Take the material texture directly from the frozen source so the control
    # cannot accidentally pick up an experimental production shader branch.
    disk = (BASE / "black_hole.frag").read_text()
    start = disk.index("// Trace the texture backward")
    end = disk.index("// The profile peaks", start)
    body = disk[start:end].replace("inner_radius", "radii.x").replace("elapsed_time", "field_time")
    tracer = "float legacy_tracer(vec2 point, float radius, float pixel_width) {\n" + body
    tracer += "return plasma * filament;\n}"
    field = (HERE / "field.frag").read_text().replace("// LEGACY_TRACER", tracer)
    return ((SHADERS / "preview.vert").read_text(),
            "#version 330 core\n" + (BASE / "universe.glsl").read_text() + "\n" + field,
            (HERE / "display.frag").read_text())


class Flow:
    def __init__(self, ctx, args, method, stack):
        self.ctx = ctx
        self.side = args.size
        self.method = method
        self.frame = 0
        self.front = 0
        def own(obj):
            stack.callback(obj.release)
            return obj

        vert, field, display = sources()
        self.gen = own(ctx.program(vertex_shader=vert, fragment_shader=field))
        self.show = own(ctx.program(vertex_shader=vert, fragment_shader=display))
        self.gen_quad = own(ctx.vertex_array(self.gen, []))
        self.show_quad = own(ctx.vertex_array(self.show, []))
        self.radii = (args.inner, args.outer)
        self.gen["radii"].value = self.radii
        self.gen["side"].value = args.size
        self.gen["method"].value = METHODS.index(method)
        rng = random.Random(args.seed)
        self.gen["key"].value = tuple(rng.uniform(-30, 30) for _ in range(3))
        self.show["radii"].value = self.radii
        self.show["falloff"].value = args.falloff
        self.show["sample_field"].value = True
        self.states = []
        self.buffers = []
        for _ in range(2 if method == "D-advected" else 1):
            tex = own(ctx.texture((args.size, args.size), 1, dtype="f2"))
            tex.repeat_x = tex.repeat_y = False
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            self.states.append(tex)
            self.buffers.append(own(ctx.framebuffer([tex])))
        self.dummy = own(ctx.texture((1, 1), 1, data=b"\x00"))
        self.generate(0)

    def generate(self, frame, *, advance=False):
        dest = 1 - self.front if advance else self.front
        (self.states[self.front] if advance else self.dummy).use(0)
        self.buffers[dest].use()
        self.gen["field_time"].value = frame / HZ
        self.gen["step_size"].value = 1 / HZ if advance else 0
        self.gen_quad.render(vertices=3)
        self.front = dest
        self.frame = frame

    def seek(self, frame):
        if self.method != "D-advected":
            self.generate(frame)
            return
        if frame < self.frame:
            self.generate(0)
        for tick in range(self.frame + 1, frame + 1):
            self.generate(tick, advance=True)

    def draw(self, target, channel):
        target.use()
        self.ctx.viewport = (0, 0, *target.size)
        self.states[self.front].use(0)
        self.show["output_size"].value = target.size
        self.show["channel"].value = CHANNELS.index(channel)
        self.show_quad.render(vertices=3)


def check_device(ctx):
    renderer = ctx.info["GL_RENDERER"]
    print(f"GL_RENDERER = {renderer}", flush=True)
    if "RTX 3050" not in renderer:
        raise SystemExit("This session cannot capture the RTX review. Run the command in desktop PowerShell.")


def preview(args):
    import pyglet
    from pyglet.window import key

    win = pyglet.window.Window(800, 800, caption=args.method, vsync=True,
                               config=pyglet.gl.Config(major_version=3, minor_version=3, double_buffer=True))
    ctx = moderngl.create_context(require=330)
    check_device(ctx)
    with ExitStack() as stack:
        flow = Flow(ctx, args, args.method, stack)
        start = perf_counter()
        end = int(12*HZ)
        paused = False
        frame = round(args.time*HZ)
        origin = frame
        channel = args.channel

        @win.event
        def on_draw():
            nonlocal frame
            if not paused:
                frame = min(end, origin + int((perf_counter()-start)*HZ))
            flow.seek(frame)
            flow.draw(ctx.screen, channel)
            win.set_caption(f"{args.method} | {channel} | {frame/HZ:.2f} s | Space pause, R replay, 1-4 channels")

        @win.event
        def on_key_press(symbol, modifiers):
            nonlocal start, origin, paused, frame, channel
            if symbol == key.SPACE:
                paused = not paused
                start, origin = perf_counter(), frame
            elif symbol == key.R:
                start, origin, frame, paused = perf_counter(), 0, 0, False
            elif symbol in (key._1, key._2, key._3, key._4):
                channel = CHANNELS[symbol-key._1]

        pyglet.app.run()


def pixels(target):
    return Image.frombytes("RGB", target.size, target.read(components=3, alignment=1)).transpose(
        Image.Transpose.FLIP_TOP_BOTTOM)


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def review(args):
    ctx = moderngl.create_standalone_context(require=330)
    check_device(ctx)
    if args.size > ctx.info["GL_MAX_TEXTURE_SIZE"]:
        raise ValueError("Texture exceeds device limit")
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    tick = round(args.time * HZ)
    manifest = {
        "renderer": ctx.info["GL_RENDERER"], "version": ctx.info["GL_VERSION"],
        "seed": args.seed, "time_s": tick/HZ, "dt_s": 1/HZ, "texture_side": args.size,
        "radii_rg": [args.inner, args.outer], "density_falloff": args.falloff,
        "projection": "orthographic face-on", "half_extent_rg": 1.04*args.outer,
        "display": "fixed linear diagnostic values into UNORM8; no exposure or grade",
        "source_sha256": {k: sha256(v.encode()).hexdigest() for k,v in zip(
            ("vertex", "field", "display"), sources(), strict=True)},
        "driver_script_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "cases": {},
    }
    sheet = Image.new("RGB", (4*260, len(METHODS)*290), (17, 19, 23))
    table = ["# DISK-01 / 03 · RTX measurements", "",
             f"{args.size} × {args.size}, t = {tick/HZ:g} s, seed {args.seed}. Times are median GPU milliseconds.",
             "Update measures one new state. Display samples an existing texture. FPS is display-only offscreen throughput.", "",
             "| Field | Init ms | Update ms | Display ms | Display FPS | Sample delta ms | Field MiB |",
             "| --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    labels = ImageDraw.Draw(sheet)
    n = args.size
    crop_side = min(512, n//4)
    # Anchor the crop halfway through the annulus on a fixed meridian.
    radius_px = (args.inner+args.outer)/2 / (2.08*args.outer) * n
    cx, cy = int(n/2 + radius_px*0.8), int(n/2 - radius_px*0.6)
    half = crop_side//2
    box = (cx-half, cy-half, cx+half, cy+half)
    manifest["crop_box_px"] = box
    for row, method in enumerate(METHODS):
        print(f"Capturing {method}...", flush=True)
        directory = out / method
        directory.mkdir()
        with ExitStack() as stack:
            flow = Flow(ctx, args, method, stack)
            target = ctx.simple_framebuffer((n, n), components=4)
            stack.callback(target.release)
            def bench(draw):
                return measure(flow, draw, target, args.samples)

            init = bench(lambda: flow.generate(0))
            flow.seek(tick)
            def update():
                if method == "D-advected":
                    flow.generate(flow.frame+1, advance=True)
                else:
                    flow.generate(tick+1)
            advance = bench(update)
            flow.seek(tick)
            render = bench(lambda: flow.draw(target, "density"))
            flow.show["sample_field"].value = False
            flat = bench(lambda: flow.draw(target, "density"))
            flow.show["sample_field"].value = True
            sampled_ms, flat_ms = render["gpu_median_ms"], flat["gpu_median_ms"]
            delta_ms = sampled_ms - flat_ms if sampled_ms is not None and flat_ms is not None else None
            heights = {}
            for channel in CHANNELS:
                flow.draw(target, channel)
                im = pixels(target)
                im.save(directory / f"{channel}.png")
                if channel == "density":
                    patch = im.crop(box)
                    patch.save(directory / "native-crop.png")
                    a = np.asarray(patch)[:,:,0].astype(float)/255
                    heights = {"crop_sd": float(a.std()), "crop_mean_abs_dx": float(np.abs(np.diff(a)).mean())}
            # Repeat from t=0, guarding deterministic playback including D's history.
            flow.generate(0)
            flow.seek(tick)
            flow.draw(target, "density")
            with Image.open(directory / "density.png") as saved:
                if pixels(target).tobytes() != saved.tobytes():
                    raise ValueError(f"{method} replay differs from saved density")
            for col, label in enumerate(("density", "native-crop", "false-density", "gold")):
                with Image.open(directory / f"{label}.png") as im:
                    sheet.paste(im.resize((256,256), Image.Resampling.LANCZOS), (col*260,row*290))
                labels.text((col*260+4,row*290+262), f"{method} | {label}", fill="white")
            # Same clip for each control to make shear and diffusion comparable.
            movie = ctx.simple_framebuffer((min(n,512),)*2, components=4)
            stack.callback(movie.release)
            frames = []
            for f in range(tick,tick+46,2):
                flow.seek(f)
                flow.draw(movie, "density")
                frames.append(pixels(movie).convert("L"))
            frames[0].save(directory / "motion.gif",save_all=True,append_images=frames[1:],duration=67,loop=0)
            manifest["cases"][method] = {
                "generation": init, "update": advance, "display": render, "repeat_pixel_identical": True,
                "display_without_fetch": flat, "estimated_sample_delta_ms": delta_ms,
                "field_texture_bytes": len(flow.states)*2*n*n, "format": "R16F",
                "motion_frames_30hz": list(range(tick,tick+46,2)), **heights,
                "png_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in directory.glob("*.png")},
            }
            write_json(out/"manifest.json", manifest)
            timings = (init["gpu_median_ms"], advance["gpu_median_ms"], sampled_ms,
                       render["offscreen_fps"], delta_ms, len(flow.states)*2*n*n/2**20)
            cells = ["unavailable" if v is None else f"{v:.3f}" for v in timings]
            table.append("| " + " | ".join([method, *cells]) + " |")
    sheet.save(out/"contact-sheet.png")
    # C traces back to continuous initial data. D transports that same tracer
    # on a grid. Track edge loss on a native crop alongside the actual images.
    same_flow = {}
    for name in ("C-curl", "D-advected"):
        with Image.open(out/name/"native-crop.png") as crop:
            same_flow[name] = np.asarray(crop.convert("L"), dtype=float)/255
    diff = same_flow["C-curl"] - same_flow["D-advected"]
    manifest["C_D_crop_mean_abs_difference"] = float(np.abs(diff).mean())
    manifest["contact_sheet_sha256"] = sha256((out/"contact-sheet.png").read_bytes()).hexdigest()
    write_json(out/"manifest.json", manifest)
    table += ["", "Sample delta subtracts the no-fetch control. Query variability can exceed the delta.",
              "Field MiB counts owned R16F state only. The manifest includes WDDM allocation snapshots,",
              "CPU submission, raw GPU queries, hashes and crop statistics for the C/D diffusion comparison."]
    (out/"measurements.md").write_text("\n".join(table)+"\n", encoding="utf-8")
    print(f"Review evidence: {out.resolve()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("review","preview","compile"))
    parser.add_argument("--method", choices=METHODS, default="A-strands")
    parser.add_argument("--channel", choices=CHANNELS, default="density")
    parser.add_argument("--size", type=int, default=2048, help="Square field and capture resolution")
    parser.add_argument("--inner", type=float, default=6)
    parser.add_argument("--outer", type=float, default=18)
    parser.add_argument("--falloff", type=float, default=0.35)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--time", type=float, default=3, help="Seconds on the 30 Hz clock, 0 through 12")
    parser.add_argument("--samples", type=int, default=12)
    parser.add_argument("--out", type=Path, default=ROOT/"renders/refinements/DISK-01/03")
    args = parser.parse_args()
    if not (0 < args.inner < args.outer and math.isfinite(args.outer) and
            0 <= args.falloff <= 4 and 0 <= args.time <= 12 and 256 <= args.size <= 4096
            and 1 <= args.samples <= 120 and math.isclose(args.time*HZ, round(args.time*HZ), abs_tol=1e-6)):
        parser.error("Use finite ordered positive radii, falloff 0–4, size 256–4096, 1–120 samples and a 30 Hz timestamp in [0,12].")
    if args.action == "compile":
        ctx = moderngl.create_standalone_context(require=330)
        vert, field, display = sources()
        for frag in (field, display):
            ctx.program(vertex_shader=vert, fragment_shader=frag).release()
        print("GLSL programs linked. Compile only.")
    elif args.action == "preview":
        preview(args)
    else:
        review(args)


if __name__ == "__main__":
    main()
