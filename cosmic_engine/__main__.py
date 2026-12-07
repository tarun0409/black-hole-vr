import argparse

from .plasma import PLASMA_OPTIONS, VOLUME_EXPERIMENTS, resolve_plasma
from .preview_options import add_scene_arguments, parse_resolution


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Cosmic Engine shader preview.")
    parser.add_argument("--size", type=parse_resolution, default=(1280, 720), metavar="WIDTHxHEIGHT")
    parser.add_argument("--no-vsync", action="store_true", help="Disable refresh synchronization.")
    add_scene_arguments(parser)
    args = parser.parse_args()
    if not 0 <= args.seed <= 0xFFFFFFFF:
        parser.error("--seed must be between 0 and 4294967295")
    if not 20 <= args.fov <= 120:
        parser.error("--fov must be between 20 and 120 degrees")
    for flag, value, low, high in (
        ("--exposure", args.exposure, -8, 8),
        ("--disk-luminosity", args.disk_luminosity, 0, 20),
        ("--disk-outer-radius", args.disk_outer_radius, 8, 40),
        ("--disk-inclination", args.disk_inclination, 0, 85),
        ("--fall-rate", args.fall_rate, 0.1, 30),
        ("--preview-speed", args.preview_speed, 0.1, 60),
        ("--bloom", args.bloom, 0, 1),
        ("--audio-volume", args.audio_volume, 0, 1),
    ):
        if not low <= value <= high:
            parser.error(f"{flag} must be between {low} and {high}")
    if args.narration_dir is not None:
        args.narration = True
    if args.narration:
        if args.scene != "infall":
            parser.error("--narration requires --scene infall")
        if args.video_minutes is None:
            args.video_minutes = 5.0
    if args.video_minutes is not None:
        if args.scene != "infall":
            parser.error("--video-minutes requires --scene infall")
        if not 5 <= args.video_minutes <= 10:
            parser.error("--video-minutes must be between 5 and 10")
    elif args.preview_speed != 1.0:
        parser.error("--preview-speed requires --video-minutes")
    if args.fall_start is not None and (args.scene != "infall" or not 3 <= args.fall_start <= 150):
        parser.error("--fall-start requires --scene infall and a radius between 3 and 150")
    if args.audio and args.scene != "infall":
        parser.error("--audio requires --scene infall")
    if args.look == "cinematic" and args.scene not in ("black-hole", "infall"):
        parser.error("--look cinematic requires --scene black-hole or infall")
    plasma_overrides = {field: getattr(args, f"plasma_{field}") for field in PLASMA_OPTIONS}
    if args.disk_experiment != "off" and ((args.disk_experiment in VOLUME_EXPERIMENTS) != (args.disk_preset != "legacy")):
        parser.error("Surface experiments require legacy; volume experiments require conservative or cinematic")
    if args.disk_color != "neutral" and args.disk_experiment != "thermal-shift":
        parser.error("--disk-color gold requires --disk-experiment thermal-shift")
    try:
        resolve_plasma(args.disk_preset, plasma_overrides)
    except argparse.ArgumentTypeError as error:
        parser.error(str(error))
    if args.disk_preset != "legacy" and args.scene not in ("black-hole", "infall"):
        parser.error("--disk-preset requires --scene black-hole or infall")

    from .preview import run_preview

    run_preview(
        args.size, vsync=not args.no_vsync, scene=args.scene, seed=args.seed, fov=args.fov,
        pan=args.pan, exposure=args.exposure, disk_luminosity=args.disk_luminosity,
        disk_outer_radius=args.disk_outer_radius, disk_inclination=args.disk_inclination,
        lensing=args.lensing, fall_rate=args.fall_rate,
        video_minutes=args.video_minutes, preview_speed=args.preview_speed,
        look=args.look, bloom=args.bloom, fall_start=args.fall_start, audio=args.audio,
        audio_volume=args.audio_volume,
        narration=args.narration, narration_dir=args.narration_dir,
        disk_preset=args.disk_preset, plasma_overrides=plasma_overrides,
        disk_experiment=args.disk_experiment, disk_color=args.disk_color,
    )


if __name__ == "__main__":
    main()
