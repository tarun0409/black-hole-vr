import argparse
from pathlib import Path
import re

from .plasma import DISK_EXPERIMENTS, PLASMA_OPTIONS, PLASMA_PRESETS


def add_scene_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--scene", choices=("universe", "black-hole", "infall", "waves"), default="universe")
    parser.add_argument("--seed", type=int, default=42, help="Starfield seed (0 through 4294967295).")
    parser.add_argument("--fov", type=float, default=65.0, help="Vertical field of view in degrees.")
    parser.add_argument("--pan", action="store_true", help="Continuously turn the camera to the right.")
    parser.add_argument("--exposure", type=float, default=0.0, help="Black hole exposure in stops.")
    parser.add_argument("--disk-luminosity", type=float, default=1.0, help="Disk brightness multiplier.")
    parser.add_argument("--disk-outer-radius", type=float, default=18.0, help="Disk outer radius in gravitational radii.")
    parser.add_argument("--disk-inclination", type=float, default=68.0, help="Disk inclination in degrees (0 is face-on at reset).")
    parser.add_argument("--disk-preset", choices=("legacy", *PLASMA_PRESETS), default="legacy",
                        help="Keep the accepted disk or preview an experimental plasma disk.")
    parser.add_argument("--disk-experiment", choices=DISK_EXPERIMENTS, default="off",
                        help="Apply one isolated DISK-01 experiment.")
    parser.add_argument("--disk-color", choices=("neutral", "gold"), default="neutral",
                        help="Local color balance for the thermal-shift experiment.")
    parser.add_argument("--disk-diagnostics", action="store_true", help=argparse.SUPPRESS)
    for field, (flag, _, _, help_text) in PLASMA_OPTIONS.items():
        parser.add_argument(flag, dest=f"plasma_{field}", type=float, help=help_text)
    parser.add_argument("--lensing", choices=("off", "fast", "schwarzschild"), default="fast",
                        help="Ray tracing mode for the black hole scene.")
    parser.add_argument("--fall-rate", type=float, default=4.0,
                        help="Infall proper-time units per playback second.")
    parser.add_argument("--video-minutes", type=float,
                        help="Enable the cinematic infall timeline (5–10 minutes, project target 5).")
    parser.add_argument("--preview-speed", type=float, default=1.0,
                        help="Playback multiplier for the cinematic timeline.")
    parser.add_argument("--look", choices=("auto", "baseline", "cinematic"), default="auto",
                        help="Display transform. Auto uses the cinematic look for timed infall.")
    parser.add_argument("--bloom", type=float, default=0.16, help="Cinematic bloom intensity (0 through 1).")
    parser.add_argument("--fall-start", type=float, help="Initial infall radius in gravitational radii.")
    parser.add_argument("--audio", action="store_true", help="Play the procedural infall score.")
    parser.add_argument("--audio-volume", type=float, default=0.8, help="Score volume from 0 to 1.")
    parser.add_argument("--narration", action="store_true", help="Enable Waypoint's five calls on the infall timeline.")
    parser.add_argument("--narration-dir", type=Path, help="Read any available Rao WAV takes from this directory.")
    parser.add_argument("--projection", choices=("perspective", "equirectangular"), default="perspective")


def parse_resolution(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"([0-9]{1,9})[xX]([0-9]{1,9})", value)
    if match:
        width, height = map(int, match.groups())
        if width > 0 and height > 0:
            return width, height
    raise argparse.ArgumentTypeError("expected positive dimensions in WIDTHxHEIGHT format")


def timing_label(frame_count: int, elapsed_seconds: float) -> str:
    mean_seconds = elapsed_seconds / frame_count
    return f"{1 / mean_seconds:.1f} FPS | {1000 * mean_seconds:.2f} ms/frame"
