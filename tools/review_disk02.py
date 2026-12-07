"""Generate isolated DISK-01 iteration 02 comparisons on the RTX 3050."""

import argparse
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parent.parent
PRESETS = ("intermediate", "close-disk", "edge-on", "face-on")
CASES = {
    "legacy": [],
    "i01-conservative": ["--disk-preset", "conservative"],
    "i01-cinematic": ["--disk-preset", "cinematic"],
    "a-density": ["--experiment", "density"],
    "b-emissivity": ["--experiment", "emissivity"],
    "c-edge": ["--experiment", "outer-edge"],
    "d-rotation": ["--experiment", "rotation"],
    "e-neutral": ["--disk-preset", "cinematic", "--experiment", "thermal-shift"],
    "e-gold": ["--disk-preset", "cinematic", "--experiment", "thermal-shift", "--disk-color", "gold"],
}
CROPS = {
    "intermediate": (0.51, 0.61), "close-disk": (0.435, 0.82),
    "edge-on": (0.76, 0.55), "face-on": (0.65, 0.57),
}


def run_capture(output, settings, presets, size, samples, diagnostic=False, source=ROOT) -> None:
    flags = [flag for preset in presets for flag in ("--preset", preset)]
    command = [
        sys.executable, str(ROOT / "tools/refinement.py"), "capture", "--require-renderer", "RTX 3050",
        "--out", str(output), "--source", str(source), "--samples", str(samples), "--resolution", *map(str, size),
        *flags, *settings,
    ]
    if diagnostic:
        command.append("--diagnostics")
    subprocess.run(command, check=True)


def sheet(output: Path, inputs: list[tuple[str, Path]], *, native_crop=None) -> None:
    width, height = (512, 360) if native_crop else (320, 180)
    columns = 3
    rows = (len(inputs) + columns - 1) // columns
    canvas = Image.new("RGB", (columns * width, rows * (height + 23)), (13, 16, 23))
    label = ImageDraw.Draw(canvas)
    for index, (name, path) in enumerate(inputs):
        x, y = index % columns * width, index // columns * (height + 23)
        with Image.open(path) as source:
            if native_crop:
                cx, cy = round(native_crop[0] * source.width), round(native_crop[1] * source.height)
                sample = source.crop((cx - width // 2, cy - height // 2, cx + width // 2, cy + height // 2))
            else:
                sample = source.resize((width, height), Image.Resampling.LANCZOS)
            canvas.paste(sample, (x, y))
        label.text((x + 7, y + height + 6), name, fill="white")
    canvas.save(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "renders/refinements/DISK-01/02")
    args = parser.parse_args()
    accepted = ROOT / "renders/refinements/BASELINE/01/accepted-source"
    previous_bundle = ROOT / "renders/refinements/DISK-01/01/disk-01-iteration-01.bundle"
    if not (accepted / "cosmic_engine").is_dir() or not previous_bundle.is_file():
        parser.error("Expected the accepted Phase 5 checkout and the iteration 01 Git bundle")
    args.out.mkdir(parents=True, exist_ok=False)
    previous = args.out / "iteration-01-source"
    subprocess.run(["git", "clone", "--branch", "disk-01-iteration-01", str(previous_bundle.resolve()),
                    str(previous.resolve())], check=True)
    for label, size, samples in (("720p", (1280, 720), 48), ("4k", (3840, 2160), 12)):
        directory = args.out / label
        for case, settings in CASES.items():
            selected_source = accepted if case == "legacy" else previous if case.startswith("i01-") else ROOT
            run_capture(directory / case, settings, PRESETS, size, samples, source=selected_source)
            if case != "legacy" and label == "720p":
                subprocess.run([
                    sys.executable, str(ROOT / "tools/refinement.py"), "compare",
                    str(directory / "legacy"), str(directory / case), "--out", str(directory / f"paired-{case}")
                ], check=True)
        for preset in PRESETS:
            sheet(directory / f"{preset}-comparison.png",
                  [(case, directory / case / f"{preset}.png") for case in CASES],
                  native_crop=CROPS[preset] if label == "4k" else None)
    diagnostic_dir = args.out / "diagnostics"
    for case in ("i01-conservative", "i01-cinematic", "e-neutral"):
        run_capture(diagnostic_dir / case, CASES[case], ("close-disk", "edge-on"), (1280, 720), 3, diagnostic=True)
        sweep = diagnostic_dir / case / "close-disk-diagnostics"
        sheet(diagnostic_dir / f"{case}-exposure-sweep.png",
              [(f"{ev:+d} EV", sweep / f"final-{ev:+d}ev.png") for ev in (-2, -1, 0, 1, 2)])
    geometry = args.out / "edge-controls"
    base = CASES["i01-cinematic"]
    controls = {
        "thickness-only": [*base, "--aspect-ratio", "0.020"],
        "taper-only": [*base, "--experiment", "volume-taper"],
        "sampling-only": [*base, "--experiment", "volume-sampling"],
    }
    for name, settings in controls.items():
        run_capture(geometry / name, settings, ("edge-on",), (1280, 720), 48)
    sheet(geometry / "edge-on-comparison.png", [
        ("iteration 01", args.out / "720p/i01-cinematic/edge-on.png"),
        *((name, geometry / name / "edge-on.png") for name in controls),
    ])


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
