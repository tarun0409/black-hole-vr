"""Capture and compare fixed-pose perspective frames from a selected checkout."""

import argparse
from dataclasses import asdict
from hashlib import sha256
import json
from math import isfinite, radians
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns
import tomllib

ROOT = Path(__file__).resolve().parent.parent
LOCKED = (
    "resolution", "scene", "position", "observer_radius", "fall_start",
    "yaw", "pitch", "fov", "shader_time", "seed", "exposure", "projection",
    "motion",
)
RENDER_OPTIONS = ("scene", "look", "lensing", "seed", "exposure", "bloom",
                  "disk_luminosity", "disk_outer_radius", "disk_inclination", "fov",
                  "disk_preset", "disk_aspect_ratio", "disk_turbulence", "disk_density_slope",
                  "disk_temperature", "disk_temperature_slope", "disk_optical_depth",
                  "disk_experiment", "disk_color", "disk_flow", "disk_flow_mapping", "disk_flow_size",
                  "disk_flow_seed", "disk_flow_lod_bias", "tone_curve")


def process_gpu_memory() -> dict:
    if sys.platform != "win32":
        return {"status": "Windows WDDM counters unavailable on this platform"}
    script = rf"""
$samples = (Get-Counter '\GPU Process Memory(*)\Dedicated Usage','\GPU Process Memory(*)\Shared Usage' -ErrorAction Stop).CounterSamples
$samples | Where-Object {{ $_.InstanceName.StartsWith('pid_{os.getpid()}_') }} |
    Select-Object Path,InstanceName,CookedValue | ConvertTo-Json -Compress
"""
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
            capture_output=True, text=True, check=True, timeout=10, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        counters = json.loads(result.stdout) if result.stdout.strip() else []
    except (OSError, subprocess.SubprocessError, ValueError) as error:
        return {"status": f"WDDM counter query failed: {error}"}
    if not counters:
        return {"status": "WDDM returned no counters for this renderer process"}
    if isinstance(counters, dict):
        counters = [counters]
    totals = {}
    for kind in ("dedicated", "shared"):
        values = [int(row["CookedValue"]) for row in counters if row["Path"].lower().endswith(f"\\{kind} usage")]
        totals[f"{kind}_bytes"] = sum(values) if values else None
    return {"status": "Process allocation snapshot across WDDM adapters", **totals, "counters": counters}


def source_identity(source: Path) -> dict:
    files = {
        path.relative_to(source).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in sorted((source / "cosmic_engine").rglob("*"))
        if path.is_file() and path.suffix in (".py", ".vert", ".frag", ".glsl")
    }
    git = subprocess.run(["git", "-C", str(source), "rev-parse", "HEAD"], capture_output=True, text=True)
    return {"commit": git.stdout.strip() if not git.returncode else None, "renderer_file_sha256": files}


def read_presets(config: Path, names: list[str]) -> dict:
    data = tomllib.loads(config.read_text(encoding="utf-8"))
    presets = data["presets"]
    unknown = set(names) - presets.keys()
    if unknown:
        raise ValueError(f"Unknown presets: {', '.join(sorted(unknown))}")
    resolved = {}
    for name in names or presets:
        if not name or any(not (character.isalnum() or character in "-_") for character in name):
            raise ValueError(f"Invalid preset name: {name!r}")
        pose = {**data["defaults"], "observer_radius": None, **presets[name], "projection": "perspective"}
        if pose["scene"] not in ("infall", "black-hole"):
            raise ValueError(f"{name}: unsupported baseline scene")
        if pose["scene"] == "infall" and (
            pose["observer_radius"] is None or not 0.75 <= pose["observer_radius"] <= pose["fall_start"]
        ):
            raise ValueError(f"{name}: observer radius must be within the simulated fall")
        dimensions = pose["resolution"]
        if len(dimensions) != 2 or any(type(value) is not int or value < 1 for value in dimensions):
            raise ValueError(f"{name}: resolution needs two positive integer dimensions")
        values = (*pose["position"], pose["shader_time"], pose["fov"], pose["yaw"], pose["pitch"], pose["exposure"])
        if (len(pose["position"]) != 3 or not all(isfinite(value) for value in values)
                or pose["shader_time"] < 0 or not 20 <= pose["fov"] <= 120):
            raise ValueError(f"{name}: invalid camera or render timestamp")
        resolved[name] = pose
    return resolved


def set_time(view, time: float) -> None:
    """Set the disk animation clock; earlier checkouts only have the shader uniform."""
    if hasattr(view, "set_animation_time"):
        view.set_animation_time(time)
    else:
        view.program["elapsed_time"].value = time


def measure(view, draw, frame, samples: int) -> dict:
    for _ in range(5):
        draw()
    view.ctx.finish()

    queries = [view.ctx.query(time=True) for _ in range(samples)]
    submission_ms = []
    started = perf_counter_ns()
    for query in queries:
        before = perf_counter_ns()
        with query:
            draw()
        submission_ms.append((perf_counter_ns() - before) / 1e6)
    view.ctx.finish()
    wall_ms = (perf_counter_ns() - started) / 1e6
    gpu_ns = [query.elapsed for query in queries]
    valid = all(value not in (0, 0xFFFFFFFF, 0xFFFFFFFFFFFFFFFF) for value in gpu_ns)
    memory = process_gpu_memory()
    return {
        "samples": samples, "warmup_frames": 5, "batch_ms": wall_ms,
        "offscreen_fps": 1000 * samples / wall_ms,
        "gpu_median_ms": median(gpu_ns) / 1e6 if valid else None,
        "gpu_query_status": "GL_TIME_ELAPSED" if valid else "driver returned invalid query values",
        "gpu_query_ns": gpu_ns, "cpu_submit_median_ms": median(submission_ms),
        "cpu_submit_ms": submission_ms, "memory": memory, "framebuffer_size": list(frame.size),
    }


def capture(args) -> None:
    source = args.source.resolve()
    presets = read_presets(args.config, args.preset)
    if args.motion_preset and args.motion_preset not in presets:
        raise ValueError("--motion-preset must be one of the captured presets")
    if not args.worker:
        args.out.mkdir(parents=True, exist_ok=False)
        manifest = None
        for name in presets:
            command = [
                sys.executable, str(Path(__file__).resolve()), "capture", "--source", str(source),
                "--config", str(args.config.resolve()), "--out", str(args.out.resolve()),
                "--preset", name, "--samples", str(args.samples), "--worker",
            ]
            if args.require_renderer:
                command += ["--require-renderer", args.require_renderer]
            if args.disk_preset:
                command += ["--disk-preset", args.disk_preset]
            if args.experiment:
                command += ["--experiment", args.experiment]
            if args.disk_color:
                command += ["--disk-color", args.disk_color]
            if args.aspect_ratio is not None:
                command += ["--aspect-ratio", str(args.aspect_ratio)]
            if args.diagnostics:
                command.append("--diagnostics")
            if args.resolution:
                command += ["--resolution", *map(str, args.resolution)]
            if args.motion_preset == name:
                command += ["--motion-preset", name]
            subprocess.run(command, check=True)
            partial_path = args.out / f"{name}.json"
            partial = json.loads(partial_path.read_text(encoding="utf-8"))
            if manifest is None:
                manifest = partial
            else:
                manifest["captures"].update(partial["captures"])
            (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            partial_path.unlink()
        return
    if len(presets) != 1:
        raise ValueError("A capture worker requires one preset")

    from PIL import Image

    identity = source_identity(source)
    if not identity["renderer_file_sha256"]:
        raise ValueError(f"No renderer code in {source}")
    sys.path.insert(0, str(source))
    import moderngl
    import moderngl_window
    from cosmic_engine.camera import Camera
    from cosmic_engine.preview import ShaderPreview

    manifest = {
        "source": identity, "python": sys.version, "moderngl": moderngl.__version__,
        "configuration": args.config.name, "captures": {},
        "measurement": "fixed-pose offscreen draw and postprocess in a fresh process per preset; no VSync, swaps, PNG or readback in timed batch",
    }
    for name, pose in presets.items():
        if args.disk_preset:
            pose["disk_preset"] = args.disk_preset
        if args.experiment:
            pose["disk_experiment"] = args.experiment
        if args.disk_color:
            pose["disk_color"] = args.disk_color
        if args.aspect_ratio is not None:
            pose["disk_aspect_ratio"] = args.aspect_ratio
        if args.resolution:
            pose["resolution"] = args.resolution
        if args.motion_preset == name:
            pose["motion"] = {"start_shader_time": 2.8, "fps": 12, "frames": 30}
        window_args = ["--window", "pyglet", "--size", "64x64", "--hidden", "true", "--vsync", "false"]
        if args.diagnostics:
            if pose.get("disk_preset") not in ("conservative", "cinematic") or pose["look"] != "cinematic":
                raise ValueError("Disk diagnostics require a volumetric disk and the cinematic display")
            window_args.append("--disk-diagnostics")
        for option in RENDER_OPTIONS:
            if option in pose:
                window_args.extend(("--" + option.replace("_", "-"), str(pose[option])))
        view = moderngl_window.create_window_config_instance(ShaderPreview, args=window_args)
        frame = None
        try:
            renderer = {key: view.ctx.info[key] for key in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}
            if args.require_renderer and args.require_renderer.lower() not in renderer["GL_RENDERER"].lower():
                raise ValueError(f"Requested {args.require_renderer}; active renderer is {renderer['GL_RENDERER']}. "
                                 "No image or benchmark was captured.")
            view.camera = Camera(tuple(pose["position"]), radians(pose["yaw"]), radians(pose["pitch"]))
            view.update_camera(0.0)
            position = pose["position"]
            proper_time = None
            if pose["scene"] == "infall":
                radius = pose["observer_radius"]
                view.program["observer_radius"].value = radius
                position = [0.0, 0.0, -24.0 + 0.8 * radius]
                from cosmic_engine.infall import RadialInfall

                proper_time = RadialInfall(pose["fall_start"]).time_at_radius(radius)
            set_time(view, pose["shader_time"])
            view.program["resolution"].value = pose["resolution"]
            frame = view.ctx.simple_framebuffer(tuple(pose["resolution"]), components=4)
            frame.use()

            def draw():
                # Current checkouts render through render_frame, which also refreshes
                # the experimental disk field. Earlier baselines lack it.
                if hasattr(view, "render_frame"):
                    view.render_frame(frame.size)
                elif view.display:
                    view.display.draw(view.triangle, frame.size)
                else:
                    view.triangle.render(vertices=3)

            if args.diagnostics:
                from disk_diagnostics import diagnose

                metrics = {"framebuffer_size": list(frame.size),
                           "diagnostics": diagnose(view, frame, draw, args.out / f"{name}-diagnostics")}
                draw()
            else:
                metrics = measure(view, draw, frame, args.samples)
            pixels = frame.read(components=3, alignment=1)
            draw()
            if pixels != frame.read(components=3, alignment=1):
                raise RuntimeError(f"{name}: repeated fixed-pose renders differed")
            image = Image.frombytes("RGB", frame.size, pixels).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            image.save(args.out / f"{name}.png")
            if "motion" in pose:
                motion_dir = args.out / f"{name}-motion"
                motion_dir.mkdir()
                motion = pose["motion"]
                previews = []
                for index in range(motion["frames"]):
                    set_time(view, motion["start_shader_time"] + index / motion["fps"])
                    draw()
                    sample = Image.frombytes("RGB", frame.size, frame.read(components=3, alignment=1))
                    sample = sample.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                    sample.save(motion_dir / f"{index:03d}.png")
                    sample.thumbnail((640, 360))
                    previews.append(sample)
                previews[0].save(args.out / f"{name}-motion.gif", save_all=True, append_images=previews[1:],
                                 loop=0, duration=round(1000 / motion["fps"]))
            manifest["captures"][name] = {
                "configuration": pose, "world_position": position, "proper_time_tg": proper_time,
                "resolved_plasma": asdict(view.plasma) if getattr(view, "plasma", None) else None,
                "renderer": renderer, "rgb_sha256": sha256(image.tobytes()).hexdigest(),
                "png": f"{name}.png", **metrics,
            }
            (args.out / f"{name}.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
            if args.diagnostics:
                print(f"{name}: diagnostic passes saved", flush=True)
            else:
                print(f"{name}: {metrics['gpu_median_ms']} ms GPU, {metrics['offscreen_fps']:.1f} offscreen FPS", flush=True)
        finally:
            if frame is not None:
                frame.release()
            view.wnd.close()


def compare(args) -> None:
    from PIL import Image, ImageChops, ImageDraw, ImageStat

    before = json.loads((args.before / "manifest.json").read_text(encoding="utf-8"))["captures"]
    after = json.loads((args.after / "manifest.json").read_text(encoding="utf-8"))["captures"]
    if before.keys() != after.keys():
        raise ValueError("Baseline and candidate must contain the same presets")
    for name, first in before.items():
        second = after[name]
        mismatch = [key for key in LOCKED if first["configuration"].get(key) != second["configuration"].get(key)]
        if mismatch:
            raise ValueError(f"{name}: capture mismatch in {', '.join(mismatch)}")

    args.out.mkdir(parents=True, exist_ok=False)
    report = {}
    for name, first in before.items():
        second = after[name]
        with Image.open(args.before / first["png"]) as source:
            left = source.convert("RGB")
        with Image.open(args.after / second["png"]) as source:
            right = source.convert("RGB")
        if left.size != right.size or list(left.size) != first["configuration"]["resolution"]:
            raise ValueError(f"{name}: PNG dimensions do not match the capture configuration")
        if any(sha256(image.tobytes()).hexdigest() != entry["rgb_sha256"]
               for image, entry in ((left, first), (right, second))):
            raise ValueError(f"{name}: PNG bytes do not match manifest hashes")
        width, height = left.size
        panel = Image.new("RGB", (width * 2, height + 26), (15, 20, 28))
        panel.paste(left, (0, 26))
        panel.paste(right, (width, 26))
        labels = ImageDraw.Draw(panel)
        labels.text((8, 7), "Baseline", fill="white")
        labels.text((width + 8, 7), "Candidate", fill="white")
        panel.save(args.out / f"{name}.png")
        difference = ImageChops.difference(left, right)
        report[name] = {
            "identical_rgb": first["rgb_sha256"] == second["rgb_sha256"],
            "mean_absolute_rgb_delta_8bit": sum(ImageStat.Stat(difference).mean) / 3,
            "same_driver_and_protocol": all(first[key] == second[key] for key in ("renderer", "samples", "warmup_frames")),
            "changed_options": {
                key: [first["configuration"].get(key), second["configuration"].get(key)]
                for key in first["configuration"].keys() | second["configuration"].keys()
                if first["configuration"].get(key) != second["configuration"].get(key)
            },
            "before": {key: first[key] for key in ("gpu_median_ms", "cpu_submit_median_ms", "offscreen_fps", "memory")},
            "after": {key: second[key] for key in ("gpu_median_ms", "cpu_submit_median_ms", "offscreen_fps", "memory")},
        }
    (args.out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    shot = commands.add_parser("capture")
    shot.add_argument("--source", type=Path, default=ROOT)
    shot.add_argument("--config", type=Path, default=ROOT / "configs" / "phase5-baseline.toml")
    shot.add_argument("--out", type=Path, required=True)
    shot.add_argument("--preset", action="append", default=[])
    shot.add_argument("--samples", type=int, default=48)
    shot.add_argument("--require-renderer", help="Abort unless the active OpenGL renderer contains this name.")
    shot.add_argument("--disk-preset", choices=("conservative", "cinematic"),
                      help="Use this experimental disk preset for every capture.")
    shot.add_argument("--experiment")
    shot.add_argument("--disk-color", choices=("neutral", "gold"))
    shot.add_argument("--aspect-ratio", type=float)
    shot.add_argument("--diagnostics", action="store_true")
    shot.add_argument("--resolution", type=int, nargs=2, metavar=("WIDTH", "HEIGHT"))
    shot.add_argument("--motion-preset", help="Capture a 30-frame fixed-camera motion sample of this preset.")
    shot.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    pair = commands.add_parser("compare")
    pair.add_argument("before", type=Path)
    pair.add_argument("after", type=Path)
    pair.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "capture":
            if args.samples < 3:
                parser.error("--samples must be at least three")
            if args.resolution and not all(value > 0 for value in args.resolution):
                parser.error("--resolution dimensions must be positive")
            capture(args)
        else:
            compare(args)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
