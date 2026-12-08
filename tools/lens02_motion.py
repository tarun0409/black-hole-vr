"""LENS-01/02 matched motion samples: production D09-S1-R3 (left) and the lens point-star mode (right),
60 FPS film clock, 1920 x 1080 perspective each, 2 s per view, H.264 CRF 12 (visually near-lossless;
the flicker metrics come from lossless frames in lens02_flicker.py). Each side is rendered on its own,
then the two are stacked.
Run from the project venv: python tools/lens02_motion.py
"""
from dataclasses import replace
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from lens02_flicker import BASE, shots
from lens02_gpu import OUT, ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import OfflineRenderer  # noqa: E402

SIZE = (1920, 1080)
SECONDS = 2.0
ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p"]


def side(config, label, view, shot, start, out):
    r = OfflineRenderer(replace(config, projection="perspective", width=SIZE[0], height=SIZE[1]), "RTX 3050")
    encoder = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                "-s", f"{SIZE[0]}x{SIZE[1]}", "-r", "60", "-i", "-", *ENCODE, str(out)],
                               stdin=subprocess.PIPE)
    try:
        for i in range(int(SECONDS * 60)):
            rgb, _ = r.render(start + i / 60.0, shot)
            tile = Image.fromarray(rgb)
            ImageDraw.Draw(tile).text((12, 10), f"{label} | {view} | film {start + i / 60.0:.3f} s", fill="white")
            encoder.stdin.write(np.asarray(tile).tobytes())
    finally:
        encoder.stdin.close()
        encoder.wait()
        r.close()


def run():
    dest = OUT / "motion"
    dest.mkdir(parents=True, exist_ok=True)
    lens = replace(BASE, name="D09-S1-R3-LP", lens_footprint="point")
    for view, shot in shots().items():
        start = shot.start + 0.25
        left, right = dest / f"_{view}-left.mp4", dest / f"_{view}-right.mp4"
        side(BASE, "production D09-S1-R3", view, shot, start, left)
        side(lens, "lens point stars (LENS-01/02)", view, shot, start, right)
        out = dest / f"{view}-production-vs-lens.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(left), "-i", str(right), "-filter_complex", "hstack=2",
                        *ENCODE, str(out)], check=True)
        left.unlink()
        right.unlink()
        print(view, out, flush=True)


if __name__ == "__main__":
    run()
