"""Capture the DISK-01 comparison package on the designated RTX 3050."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parent.parent
REFERENCE = ROOT / "renders/refinements/BASELINE/01/accepted-source"


def main() -> None:
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=ROOT / "renders/refinements/DISK-01/01")
    parser.add_argument("--baseline-source", type=Path, default=REFERENCE)
    args = parser.parse_args()
    if not (args.baseline_source / "cosmic_engine").is_dir():
        parser.error("--baseline-source must point to the accepted Phase 5 checkout")

    tool = [sys.executable, str(ROOT / "tools/refinement.py")]
    for detail in (False, True):
        directory = args.out / ("detail-4k" if detail else "suite-720p")
        common = ["--require-renderer", "RTX 3050"]
        if detail:
            common += ["--preset", "close-disk", "--resolution", "3840", "2160", "--samples", "12"]
        else:
            common += ["--motion-preset", "close-disk"]
        for preset, source in (("before", args.baseline_source), ("conservative", ROOT), ("cinematic", ROOT)):
            options = ["--disk-preset", preset] if preset != "before" else []
            subprocess.run([
                *tool, "capture", "--source", str(source), "--out", str(directory / preset),
                *common, *options,
            ], check=True)
            if preset != "before":
                subprocess.run([
                    *tool, "compare", str(directory / "before"), str(directory / preset),
                    "--out", str(directory / f"paired-{preset}"),
                ], check=True)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.exit(error.returncode)
