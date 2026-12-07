"""DISK-01/07 deterministic motion samples, V7 against the morphology candidate.

Full-frame 960x540 clips and magnified clips: a 960x540 window cut from a 4K render, so
filament motion is seen at native 4K scale. Local temporal measures are taken on the
rendered 8-bit frames before encoding. Run from the project venv:
python tools/flow07_motion.py [--cases V7 O]
"""

import argparse
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
from flow05_metrics import luminance  # noqa: E402
from flow05_render import CROPS, open_view, read_rgb  # noqa: E402
from flow06_display import record, sheet  # noqa: E402
from flow06_render import cut, poses, set_pose, video_sink  # noqa: E402
from flow07_render import CASES, OUT  # noqa: E402

# (view, start, film clock, fps list, seconds, magnified)
SCHEDULES = (("close-disk", 40, False, (30, 60), 6, False), ("face-on", 120, False, (30,), 6, False),
             ("face-on", 290, False, (60,), 6, False), ("cut-150", 150, True, (30,), 6, False),
             ("close-disk", 40, False, (60,), 4, True), ("face-on", 120, False, (30,), 4, True))


def window(key, size):
    cx, cy = CROPS.get(key, CROPS["close-disk"])
    x, y = round(size[0] * cx), round(size[1] * cy)
    return (x - 480, y - 270, x + 480, y + 270)


def clips(names):
    views = poses()
    directory = OUT / "motion"
    directory.mkdir(parents=True, exist_ok=True)
    for name in names:
        view = open_view(views["close-disk"], CASES[name], (960, 540))
        for key, start, film, rates, seconds, magnified in SCHEDULES:
            size = (3840, 2160) if magnified else (960, 540)
            frame = view.ctx.simple_framebuffer(size, components=4)
            for fps in rates:
                prefix = f"{key}-{start}-{'native-' if magnified else ''}{name}-{fps}"
                if (directory / (prefix + ".json")).exists():
                    continue
                squares, deltas, means = [], [], []
                previous = None
                began = perf_counter()
                with video_sink(directory / (prefix + ".mp4"), (960, 540), fps) as (write, codec):
                    for i in range(seconds * fps):
                        t = start + i / fps
                        state = {**views[key], **(cut(t) if film else {"shader_time": t})}
                        set_pose(view, state, size, name)
                        frame.use()
                        view.render_frame(size)
                        code = read_rgb(frame)
                        image = Image.fromarray(code)
                        if magnified:
                            image = image.crop(window(key, size))
                            code = np.asarray(image)
                        write(image)
                        y = luminance(code.astype("f4"))
                        means.append(float(y.mean()))
                        if previous is not None:
                            diff = np.abs(y - previous)
                            tiles = diff[:528].reshape(22, 24, 40, 24).mean(axis=(1, 3))
                            deltas.append([float(diff.mean()), float(np.percentile(tiles, 95)), float(tiles.max())])
                        previous = y
                        if fps <= i < fps + 6:
                            squares.append((f"{name} | frame {i} | t={t:.3f}", image.copy()))
                wall = perf_counter() - began
                sheet(directory / (prefix + ".jpg"), squares, width=400)
                d = np.array(deltas)
                record(directory / (prefix + ".json"), {
                    "frames": len(means), "fps": fps, "pose": views[key], "args": CASES[name], "film_clock": film,
                    "start_s": start, "magnified_native_4k_window": magnified, "codec": codec,
                    "measurement": "local deltas on rendered 8-bit frames before encoding",
                    "tile_p95_delta_median_p95_max": np.percentile(d[:, 1], [50, 95, 100]).tolist(),
                    "max_tile_delta_median_p95_max": np.percentile(d[:, 2], [50, 95, 100]).tolist(),
                    "scene_mean_min_max_code": [min(means), max(means)],
                    "mean_luma_by_frame": means, "delta_mean_tile_p95_tile_max": deltas,
                    "end_to_end_fps": len(means) / wall, "wall_seconds_including_analysis_encoding": wall})
                print("clip", prefix, flush=True)
            frame.release()
        view.wnd.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", nargs="*", default=["V7", "O"])
    clips(parser.parse_args().cases)


if __name__ == "__main__":
    main()
