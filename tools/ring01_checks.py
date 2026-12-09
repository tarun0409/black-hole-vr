"""RING-01/01 regression, determinism and VR checks for the maintained I2 configurations (tools/lens03_checks.py).

baseline     production (both lens modes off) against the DISK-01/10 archive frame 10888: pixel-identical
previous     the previous reference (point sky, disk off) against the LENS-01/02 archive frame 10888
replay-economical / replay-final   point-strip with line-emission / line-emission-x through the CLI: two runs,
             a single frame and a resumed segment identical; digests distinct
seam-economical / seam-final       yaw 0 against 180 degrees, rolled
regression   the nine legacy presets and the accepted D09 stills
Run from the project venv: python tools/ring01_checks.py [stage ...]
"""
import sys

import lens03_checks as checks
from lens02_gpu import ROOT

checks.CHECKS = ROOT / "renders/refinements/RING-01/01/checks"
ECONOMICAL = ("lens_footprint=point-strip", "lens_disk=line-emission")
FINAL = ("lens_footprint=point-strip", "lens_disk=line-emission-x")


def run(stage):
    if stage in ("baseline", "regression"):
        getattr(checks, stage)()
    elif stage == "previous":
        checks.lens_point()
    else:
        kind, which = stage.split("-")
        checks.CANDIDATE = ECONOMICAL if which == "economical" else FINAL
        before = checks.record

        def record(name, data):
            before(f"{name}-{which}", data)
        checks.record = record
        try:
            getattr(checks, kind)()
        finally:
            checks.record = before


if __name__ == "__main__":
    for name in sys.argv[1:] or ("baseline", "previous", "replay-economical", "replay-final", "seam-economical", "seam-final", "regression"):
        run(name)
