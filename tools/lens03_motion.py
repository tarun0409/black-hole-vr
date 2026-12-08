"""LENS-01/03 matched motion samples: the accepted lens-point configuration (left) and the candidate,
lens-point sky with the corrected disk (right). Film clock, 60 FPS, one second per view from the flicker
start, 1920 x 1080 perspective per side shown as the full view above a native 960 x 540 crop at the
candidate's largest time-averaged disk residual (from lens03_flicker.py). H.264 via flow06_render.
Run from the project venv: python tools/lens03_motion.py [view ...]
"""
from dataclasses import replace
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

from lens02_flicker import BASE, shots
from lens02_gpu import ROOT
from lens03_flicker import CANDIDATE

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import OfflineRenderer  # noqa: E402

OUT = ROOT / "renders/refinements/LENS-01/03/motion"
FLICKER = ROOT / "renders/refinements/LENS-01/03/flicker"
SIDES = (("accepted lens-point (LENS-01/02)", replace(BASE, lens_footprint="point")),
         (f"candidate: lens-point + disk {CANDIDATE}", replace(BASE, lens_footprint="point", lens_disk=CANDIDATE)))


def clip(view):
    from flow06_render import video_sink

    OUT.mkdir(parents=True, exist_ok=True)
    shot = shots()[view]
    start = shot.start + 0.25
    residual = np.array(Image.open(FLICKER / f"{view}-lens-point-flicker-x8.png")).astype(np.float32)
    x = int(np.clip(np.argmax(np.convolve(residual.mean(0), np.ones(960), mode="valid")), 0, 960))
    y = int(np.argmax(np.convolve(residual[:, x:x + 960].mean(1), np.ones(540), mode="valid")))
    output = OUT / f"{view}-lens-point-vs-candidate.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        for j, (label, config) in enumerate(SIDES):
            renderer = OfflineRenderer(replace(config, projection="perspective", width=1920, height=1080), "RTX 3050")
            try:
                for i in range(60):
                    t = start + i / 60
                    frame, _ = renderer.render(t, shot)
                    image = Image.fromarray(frame)
                    half = Image.new("RGB", (960, 1080))
                    half.paste(image.resize((960, 540), Image.Resampling.LANCZOS))
                    half.paste(image.crop((x, y, x + 960, y + 540)), (0, 540))
                    pen = ImageDraw.Draw(half)
                    pen.text((5, 5), f"{view} | {label} | {t:.3f} film s", fill="white", stroke_width=1, stroke_fill="black")
                    pen.text((5, 545), f"native 1080p crop ({x}, {y})", fill="white", stroke_width=1, stroke_fill="black")
                    half.save(Path(tmp) / f"{j}-{i}.png", compress_level=1)
            finally:
                renderer.close()
        with video_sink(output, (1920, 1080), 60) as (write, codec):
            for i in range(60):
                frame = Image.new("RGB", (1920, 1080))
                for j in range(2):
                    with Image.open(Path(tmp) / f"{j}-{i}.png") as half:
                        frame.paste(half, (960 * j, 0))
                write(frame)
    print(output, codec, flush=True)


if __name__ == "__main__":
    for name in sys.argv[1:] or list(shots()):
        clip(name)
