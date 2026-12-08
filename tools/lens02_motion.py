"""LENS-01/02 matched motion samples: production D09-S1-R3 (left) and the lens point-star mode (right),
60 FPS film clock, 1920 x 1080 perspective each, 2 s per view, H.264 CRF 12 (visually near-lossless;
the flicker metrics come from lossless frames in lens02_flicker.py). Each side is rendered on its own,
then the two are stacked.
Run from the project venv: python tools/lens02_motion.py
"""
from dataclasses import replace
import subprocess
import sys
import tempfile
from pathlib import Path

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


def review_clip(view):
    """One second on the flicker-study clock. Full view above a native 960x540 crop."""
    from flow06_render import video_sink

    dest = OUT / "motion"
    dest.mkdir(parents=True, exist_ok=True)
    shot = shots()[view]
    start = shot.start + 0.25
    output = dest / f"{view}-production-vs-lens.mp4"
    temp_output = dest / f"{view}-in-progress.mp4"
    # The largest time-averaged sampling residual selects the horizontal crop.
    residual = np.array(Image.open(OUT / "flicker" / f"{view}-lens-point-flicker-x8.png"))
    x = int(np.clip(np.argmax(np.convolve(residual.mean(0), np.ones(960), mode="valid")), 0, 960))
    y = int(np.argmax(np.convolve(residual[:, x:x+960].mean(1), np.ones(540), mode="valid")))
    with tempfile.TemporaryDirectory() as tmp:
        for mode in ("off", "point"):
            config = replace(BASE, lens_footprint=mode, projection="perspective", width=1920, height=1080)
            renderer = OfflineRenderer(config, "RTX 3050")
            try:
                for i in range(60):
                    t = start + i/60
                    frame, _ = renderer.render(t, shot)
                    image = Image.fromarray(frame)
                    side = Image.new("RGB", (960, 1080))
                    side.paste(image.resize((960, 540), Image.Resampling.LANCZOS))
                    side.paste(image.crop((x, y, x+960, y+540)), (0, 540))
                    draw = ImageDraw.Draw(side)
                    draw.text((5, 5), f"{view} | {mode} | {t:.3f} film s", fill="white", stroke_width=1, stroke_fill="black")
                    draw.text((5, 545), f"native 1080p crop ({x}, {y})", fill="white", stroke_width=1, stroke_fill="black")
                    side.save(Path(tmp) / f"{mode}-{i}.png", compress_level=1)
            finally:
                renderer.close()
        with video_sink(temp_output, (1920,1080), 60) as (write, codec):
            for i in range(60):
                frame = Image.new("RGB", (1920,1080))
                for j, mode in enumerate(("off","point")):
                    with Image.open(Path(tmp) / f"{mode}-{i}.png") as side:
                        frame.paste(side, (960*j,0))
                write(frame)
    temp_output.replace(output)
    print(output, codec, flush=True)


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--review-clip":
        review_clip(sys.argv[2])
    else:
        run()
