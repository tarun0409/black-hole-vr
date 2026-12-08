"""DISK-01/08 deterministic motion samples, with the iteration 07 schedules and measures.

Full-frame 960x540 clips at 30 and 60 FPS, magnified clips (a 960x540 window of a 4K
render, at native scale), face-on late in the five minutes and the film approach.
Local tile deltas and scene brightness are measured on the 8-bit frames before encoding.
Shutter-integrated comparisons are in tools/flow08_temporal.py.
Run from the project venv: python tools/flow08_motion.py --cases O-fast O-B BE40-T4
"""

import argparse
from pathlib import Path
import sys

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import flow07_motion as m7  # noqa: E402
import flow08_render as r8  # noqa: E402

m7.OUT = r8.OUT
m7.CASES = r8.CASES

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", nargs="*", default=["O-fast", "O-B", "BE40-T4"])
    m7.clips(parser.parse_args().cases)
