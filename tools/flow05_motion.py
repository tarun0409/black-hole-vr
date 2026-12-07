"""DISK-01/05 motion samples: deterministic 30 FPS MP4s and labelled frame sheets.

Every frame is rendered at a fixed disk time (and, for the approach, a fixed
observer radius) computed from the frame index, never from the wall clock.
Each sample renders the legacy disk and the candidate at identical timestamps,
side by side, plus a sequential-frame contact sheet as a fallback for reviewers
who cannot play video."""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image, ImageDraw

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(TOOLS))
from flow05_render import CONFIG, OUT, VARIANTS, font, open_view, read_rgb  # noqa: E402
from video import Mp4Writer  # noqa: E402

FPS = 30


def schedules():
    """Name -> (preset, list of (disk time, observer radius or None), description)."""
    from cosmic_engine.infall import RadialInfall, InfallTimeline
    fall, timeline = RadialInfall(60.0), InfallTimeline(300.0)
    approach = []
    for frame in range(10 * FPS):
        playback = 150.0 + frame / FPS
        tau = timeline.proper_time_at(playback, fall)
        approach.append((tau / 4.0, fall.radius_at_time(tau)))
    return {
        "stationary-intermediate": ("intermediate", [(20.0 + f / FPS, None) for f in range(10 * FPS)],
                                    "Observer held at 30 r_g; disk time 20-30 s at 1:1"),
        "close-up": ("close-disk", [(40.0 + f / FPS, None) for f in range(10 * FPS)],
                     "Observer held at 14 r_g; disk time 40-50 s at 1:1"),
        "approach-cut-150s": ("intermediate", approach,
                              "Five-minute cut, video 2:30-2:40 at true pace (r 22.9 to about 20 r_g)"),
        "late-face-on": ("face-on", [(290.0 + f / FPS, None) for f in range(10 * FPS)],
                         "Stationary face-on camera; disk time 290-300 s at 1:1"),
    }


def render_sequence(pose, extra, size, steps):
    view = open_view(pose, extra, size)
    frames = []
    try:
        frame = view.ctx.simple_framebuffer(size, components=4)
        frame.use()
        for time, radius in steps:
            if radius is not None:
                view.program["observer_radius"].value = radius
            view.set_animation_time(time)
            view.render_frame(size)
            frames.append(read_rgb(frame))
        frame.release()
    finally:
        view.wnd.close()
    return frames


def standalone(out: Path, seconds=10, start=120.0, panel=720):
    """F and F2 face-on fields side by side at 30 FPS, through the iteration 03 diagnostic display."""
    from importlib.resources import files
    import moderngl
    from cosmic_engine.flow import FlowField, FlowSettings

    ctx = moderngl.create_standalone_context(require=330)
    vertex = files("cosmic_engine").joinpath("shaders", "preview.vert").read_text(encoding="utf-8")
    show = ctx.program(vertex_shader=vertex, fragment_shader=(TOOLS / "flow03/display.frag").read_text())
    quad = ctx.vertex_array(show, [])
    show["radii"].value = (6.0, 18.0)
    show["falloff"].value = 0.35
    show["sample_field"].value = True
    show["output_size"].value = (panel, panel)
    target = ctx.simple_framebuffer((panel, panel), components=4)
    fields = {name: FlowField(ctx, vertex, FlowSettings(field=name, size=2048), 6.0, 18.0) for name in ("F", "F2")}
    out.mkdir(parents=True, exist_ok=True)
    for channel, label in ((0, "density"), (2, "gold")):
        path = out / f"standalone-F-vs-F2-{label}-{int(start)}s.mp4"
        with Mp4Writer(path, (2 * panel, panel), FPS) as writer:
            for frame in range(seconds * FPS):
                time = start + frame / FPS
                canvas = Image.new("RGB", (2 * panel, panel))
                draw = ImageDraw.Draw(canvas)
                for index, (name, flow) in enumerate(fields.items()):
                    flow.update(time)
                    target.use()
                    flow.texture.use(0)
                    show["channel"].value = channel
                    quad.render(vertices=3)
                    canvas.paste(Image.fromarray(read_rgb(target)), (index * panel, 0))
                    draw.text((index * panel + 10, 8), f"{name} | t = {time:7.3f} s", fill="white", font=font(18))
                writer.write(canvas)
        print(path.name, flush=True)


def main():
    from refinement import read_presets

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant", choices=tuple(VARIANTS), help="candidate variant from flow05_render")
    parser.add_argument("--label")
    parser.add_argument("--standalone", action="store_true", help="F versus F2 field video instead")
    parser.add_argument("--samples", nargs="+", default=None)
    parser.add_argument("--width", type=int, default=960)
    parser.add_argument("--out", type=Path, default=OUT / "motion")
    args = parser.parse_args()
    if args.standalone:
        standalone(args.out)
        return
    args.candidate = VARIANTS[args.variant]
    args.label = args.label or args.variant
    size = (args.width, args.width * 9 // 16 // 2 * 2)
    all_schedules = schedules()
    names = args.samples or list(all_schedules)
    args.out.mkdir(parents=True, exist_ok=True)
    record_path = args.out / "motion.json"
    record = json.loads(record_path.read_text()) if record_path.exists() else {}
    title = font(16)
    for name in names:
        preset, steps, description = all_schedules[name]
        pose = read_presets(CONFIG, [preset])[preset]
        legacy = render_sequence(pose, [], size, steps)
        candidate = render_sequence(pose, args.candidate, size, steps)
        path = args.out / f"{name}-legacy-vs-{args.label}.mp4"
        sheet_frames = []
        with Mp4Writer(path, (2 * size[0], size[1]), FPS) as writer:
            for index, (left, right) in enumerate(zip(legacy, candidate, strict=True)):
                canvas = Image.new("RGB", (2 * size[0], size[1]))
                canvas.paste(Image.fromarray(left), (0, 0))
                canvas.paste(Image.fromarray(right), (size[0], 0))
                draw = ImageDraw.Draw(canvas)
                time, radius = steps[index]
                stamp = f"disk t = {time:7.3f} s" + (f" | r = {radius:5.2f} r_g" if radius else "")
                draw.text((10, 8), f"Legacy | {stamp}", fill="white", font=title)
                draw.text((size[0] + 10, 8), f"{args.label} | {stamp}", fill="white", font=title)
                writer.write(canvas)
                if index % 25 == 0:
                    sheet_frames.append((index, canvas.resize((2 * size[0] // 2, size[1] // 2), Image.Resampling.LANCZOS)))
            info = writer.close()
        columns = 2
        tile_w, tile_h = sheet_frames[0][1].size
        rows = (len(sheet_frames) + columns - 1) // columns
        sheet = Image.new("RGB", (columns * tile_w, rows * (tile_h + 20)), (14, 16, 22))
        draw = ImageDraw.Draw(sheet)
        for k, (index, tile) in enumerate(sheet_frames):
            x, y = (k % columns) * tile_w, (k // columns) * (tile_h + 20)
            sheet.paste(tile, (x, y))
            draw.text((x + 6, y + tile_h + 3), f"frame {index} of {len(steps)} at {FPS} FPS", fill="white", font=font(13))
        sheet.save(args.out / f"{name}-legacy-vs-{args.label}-frames.png")
        # Frame-to-frame change of each half, a brightness and shimmer indicator.
        changes = {label: [float(np.abs(b.astype(np.int16) - a.astype(np.int16)).mean())
                           for a, b in zip(seq[:-1], seq[1:])] for label, seq in (("legacy", legacy), (args.label, candidate))}
        record[f"{name}-{args.label}"] = {
            "video": info, "description": description, "candidate_arguments": args.candidate, "preset": preset,
            "frame_size_each": list(size),
            "mean_abs_frame_change_u8": {k: [float(np.min(v)), float(np.median(v)), float(np.max(v))] for k, v in changes.items()},
            "mean_luma_u8": {label: [float(np.min(m)), float(np.max(m))] for label, m in (
                ("legacy", [f.mean() for f in legacy]), (args.label, [f.mean() for f in candidate]))},
        }
        record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        print(f"{name}: {path.name}", flush=True)


if __name__ == "__main__":
    main()
