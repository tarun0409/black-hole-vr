import argparse
from pathlib import Path
import re

from .flow import FLOW_FIELDS, FLOW_MAPPINGS, PALETTES
from .plasma import DISK_EXPERIMENTS, PLASMA_OPTIONS, PLASMA_PRESETS

TONE_CURVES = ("phase5", "log-linear", "wide-shoulder", "photographic")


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
    parser.add_argument("--disk-flow", choices=("off", *FLOW_FIELDS), default="off",
                        help="DISK-01/05 experiment: sample a finite-lifetime F field on the legacy disk surface.")
    parser.add_argument("--disk-flow-mapping", choices=FLOW_MAPPINGS, default="A",
                        help="How the experimental tracer becomes emitted light (see docs/DISK-01-05.md).")
    parser.add_argument("--disk-flow-size", type=int, default=2048, help="Experimental field texture side.")
    parser.add_argument("--disk-flow-seed", type=int, default=42, help="Experimental field seed.")
    parser.add_argument("--disk-flow-lod-bias", type=float, default=0.0, help="Mip level offset for field sampling.")
    for name in ("sigma", "flux-exponent", "temperature-exponent", "detail-gain"):
        parser.add_argument(f"--disk-flow-{name}", type=float, help=argparse.SUPPRESS)
    parser.add_argument("--disk-flow-diagnostics", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--disk-flow-anisotropic", action="store_true",
                        help="DISK-01/10 S3: anisotropic disk-footprint filtering (experimental).")
    parser.add_argument("--disk-flow-palette", choices=PALETTES,
                        default="legacy", help="Emitted chromaticity at fixed emitted luminance (DISK-01/06).")
    # DISK-01/07 review tooling: JSON list of morphology parameter overrides.
    parser.add_argument("--disk-flow-morph", default="[]", help=argparse.SUPPRESS)
    parser.add_argument("--disk-flow-blackbody-peak", type=float, default=1.0e7,
                        help="Blackbody palette: assumed effective temperature at the flux peak, in kelvin.")
    for field, (flag, _, _, help_text) in PLASMA_OPTIONS.items():
        parser.add_argument(flag, dest=f"plasma_{field}", type=float, help=help_text)
    parser.add_argument("--lens-footprint", default="off",
                        choices=("off", "point", "finite", "linear", "stars", "diffuse", "point-strip"),
                        help="LENS-01/02: lens-aware pixel footprints (experimental).")
    parser.add_argument("--lens-disk", default="off",
                        choices=("off", "grad", "grad-iso", "line", "line-emission", "grad-smooth", "line-x", "line-emission-x",
                                 "line-emission-exact", "line-emission-x-exact", "line-emission-xg-exact",
                                 "line-emission-xg-fine-exact", "line-emission-xgt-exact", "line-emission-xgt-fine-exact",
                                 "line-emission-xgt4-exact", "line-emission-xgt34-exact", "line-emission-xgt-q-exact",
                                 "line-emission-xgt-qq-exact"),
                        help="LENS-01/03: lensed disk-plane pixel footprints (experimental).")
    parser.add_argument("--sky-model", default="s0", choices=("s0", "sky01", "sky01-geo", "sky02", "sky02-geo", "sky02g", "sky02g-geo", "sky02p", "sky02p-geo",
                                                            "sky02s", "sky02gs", "sky02a", "sky02ga"),
                        help="SKY-01: background universe; s0 is the production sky, sky01 the population-model sky (experimental).")
    # LIGHT-01/01 experimental spectral transport and HDR reference (non-default).
    parser.add_argument("--disk-spectral", default="off", choices=("off", "D1", "D2", "D3"),
                        help="LIGHT-01/01: thermal disk emission models (experimental).")
    parser.add_argument("--disk-t-peak", type=float, default=2.0e4, help=argparse.SUPPRESS)
    parser.add_argument("--disk-fcol", type=float, default=1.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-spec-scale", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--spectral-g-cap", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--legacy-g-cap", type=float, default=4.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-g-mode", type=int, default=0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-flux-power", type=float, default=1.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-limb", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--disk-part-g", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--disk-radiance-filter", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--disk-radiance-version", type=int, choices=(1, 2), default=1, help=argparse.SUPPRESS)
    parser.add_argument("--disk-flux-limit", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-edge-exact", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--disk-extent", type=float, default=0.0, help=argparse.SUPPRESS)          # JOURNEY-01/01
    parser.add_argument("--disk-domain-size", type=int, default=2048, help=argparse.SUPPRESS)
    parser.add_argument("--disk-outer-edge", choices=("taper", "sharp"), default="taper", help=argparse.SUPPRESS)
    parser.add_argument("--disk-domain-sizes", default="", help=argparse.SUPPRESS)                  # JOURNEY-01/02
    parser.add_argument("--disk-domain-prefilter", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-domain-basis", choices=("accepted", "cool"), default="accepted", help=argparse.SUPPRESS)
    parser.add_argument("--disk-domain-scales", default="", help=argparse.SUPPRESS)
    parser.add_argument("--disk-domain-limits", default="", help=argparse.SUPPRESS)
    parser.add_argument("--disk-domain-blend", type=float, default=1.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-outer-smooth", default="", help=argparse.SUPPRESS)                  # JOURNEY-01/03
    parser.add_argument("--disk-domain-crop", default="", help=argparse.SUPPRESS)                   # JOURNEY-01/04
    parser.add_argument("--disk-outer-ramp", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--disk-delay", choices=("", "phase", "pivot", "later", "later-full"), default="", help=argparse.SUPPRESS)           # SCIENCE-01/01
    parser.add_argument("--display", choices=("legacy", "cinema"), default="legacy", help=argparse.SUPPRESS)
    parser.add_argument("--cinema-look", default="C1", help=argparse.SUPPRESS)
    parser.add_argument("--cinema-glare", default="", help=argparse.SUPPRESS)
    parser.add_argument("--cinema-tone", default="", help=argparse.SUPPRESS)
    parser.add_argument("--cinema-exposure", type=float, default=0.0, help=argparse.SUPPRESS)
    parser.add_argument("--delivery", default="", help=argparse.SUPPRESS)
    parser.add_argument("--output-bits", type=int, choices=(8, 10), default=8, help=argparse.SUPPRESS)
    parser.add_argument("--scene-f32", action="store_true", help="LIGHT-01/01: float32 scene-linear target (reference).")
    parser.add_argument("--ring-view", default="off",
                        choices=("off", "normal", "classification", "critical", "order-map", "order-1", "order-2",
                                 "order-3", "order-4", "order-5+", "disk", "sky", "stars", "diffuse"),
                        help="RING-01/01: image-order diagnostic views (non-default).")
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
    parser.add_argument("--tone-curve", choices=TONE_CURVES, default="phase5",
                        help="Cinematic display curve. log-linear is a DISK-01/05 experiment.")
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
