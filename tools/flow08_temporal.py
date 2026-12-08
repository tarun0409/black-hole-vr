"""DISK-01/08 temporal sampling: projected motion, high-rate references and shutter integration.

motion     projected displacement per video frame on native 4K crops (phase correlation
           between renders 1/240 s apart), and its component across the local structure
           orientation (motion along a streak is invisible; across it, it strobes).
reference  a 480 Hz render of the magnified close-up (960x540 window of 4K, disk time
           advancing with video time as in the review clips). From it: point-sampled 30 and
           60 FPS, and 180 and 360 degree shutters (box exposure of 4 or 8 sub-frames at 60
           FPS, 8 or 16 at 30 FPS), averaged in linear light. Measures: sub-frame variation
           that a point sample cannot represent (point minus shutter), local tile deltas,
           and the high-temporal-frequency share of each sequence. MP4s are written.

Exposure integration here averages linear radiance over the shutter interval of disk
time only, at a fixed camera; it is a camera model, independent of the approximate
disk clock (disk time = video time in these clips) and of light-travel time. A 360 degree
equirectangular frame can be integrated the same way (it is a per-pixel time average).

Run from the project venv: python tools/flow08_temporal.py motion|reference --cases O-fast
"""

import argparse
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import flow08_render  # noqa: E402,F401  (registers the iteration 08 cases)
from flow05_metrics import blur, luminance, srgb_to_linear  # noqa: E402
from flow05_render import open_view, read_rgb  # noqa: E402
from flow06_display import encode, record, sheet  # noqa: E402
from flow06_render import cut, poses, set_pose, video_sink  # noqa: E402
from flow07_motion import window  # noqa: E402
from flow08_render import CASES, OUT  # noqa: E402

SIZE = (3840, 2160)


def phase_shift(a, b):
    """Translation of b relative to a (pixels), by phase correlation with a Hann window."""
    w = np.outer(np.hanning(a.shape[0]), np.hanning(a.shape[1]))
    fa, fb = np.fft.fft2((a - a.mean()) * w), np.fft.fft2((b - b.mean()) * w)
    r = fa.conj() * fb
    corr = np.fft.ifft2(r / np.maximum(np.abs(r), 1e-12)).real
    iy, ix = np.unravel_index(np.argmax(corr), corr.shape)

    def refine(c_minus, c0, c_plus):   # parabolic sub-pixel peak
        denominator = c_minus - 2 * c0 + c_plus
        return 0.0 if abs(denominator) < 1e-12 else 0.5 * (c_minus - c_plus) / denominator
    h, w = corr.shape
    fy = refine(corr[(iy - 1) % h, ix], corr[iy, ix], corr[(iy + 1) % h, ix])
    fx = refine(corr[iy, (ix - 1) % w], corr[iy, ix], corr[iy, (ix + 1) % w])
    dy = (iy if iy < h // 2 else iy - h) + fy
    dx = (ix if ix < w // 2 else ix - w) + fx
    return float(dx), float(dy)


def structure_normal(y):
    band = blur(y, 1.0) - blur(y, 6.0)
    gy, gx = np.gradient(band)
    jxx, jyy, jxy = (gx * gx).sum(), (gy * gy).sum(), (gx * gy).sum()
    angle = 0.5 * np.arctan2(2 * jxy, jxx - jyy)   # dominant gradient direction = normal to streaks
    return np.array([np.cos(angle), np.sin(angle)])


def motion(names=("O-fast",), views=(("close-disk", 40.0, False), ("cut-14rg", 48.0, None),
                                     ("intermediate", 40.0, False), ("face-on", 120.0, False))):
    items = poses()
    results = {}
    for name in names:
        view = open_view(items["close-disk"], CASES[name], (960, 540))
        frame = view.ctx.simple_framebuffer(SIZE, components=4)
        results[name] = {}
        for key, start, film in views:
            state = dict(items[key])
            if film is None:   # the film pose: its own shader time
                start = state["shader_time"]
            crops = []
            for k in range(2):
                state["shader_time"] = start + k / 60.0
                set_pose(view, state, SIZE, name)
                frame.use()
                view.render_frame(SIZE)
                image = Image.fromarray(read_rgb(frame)).crop(window(key, SIZE))
                crops.append(luminance(srgb_to_linear(np.asarray(image))))
            # Median over 120x135 tiles that contain disk texture (static shadow edges and stars
            # would otherwise dominate a whole-crop correlation in the slow views).
            shifts, normals = [], []
            for ty in range(4):
                for tx in range(8):
                    a = crops[0][ty * 135:(ty + 1) * 135, tx * 120:(tx + 1) * 120]
                    b = crops[1][ty * 135:(ty + 1) * 135, tx * 120:(tx + 1) * 120]
                    if a.mean() < 0.02 or a.std() < 1e-3:
                        continue
                    shifts.append(phase_shift(a, b))
                    normals.append(structure_normal(a))
            shifts, normals = np.array(shifts), np.array(normals)
            per_frame = np.median(shifts, axis=0)
            across = float(np.median(np.abs((shifts * normals).sum(axis=1))))
            results[name][key] = {
                "shift_px_per_frame_60fps": float(np.hypot(*per_frame)), "shift_px_per_frame_30fps": float(2 * np.hypot(*per_frame)),
                "across_streaks_px_per_frame_60fps": float(across), "across_streaks_px_per_frame_30fps": float(2 * across),
                "tiles": int(len(shifts)), "note": "median sub-pixel phase correlation over disk tiles of native 4K crops 1/60 s apart; disk time = video time"}
            print(name, key, results[name][key], flush=True)
        frame.release()
        view.wnd.close()
    directory = OUT / "temporal"
    directory.mkdir(parents=True, exist_ok=True)
    record(directory / "motion.json", results)


def high_frequency_share(stack, fps):
    """Share of temporal variance above fps/4 (half of Nyquist), per pixel, averaged."""
    spectrum = np.abs(np.fft.rfft(stack - stack.mean(axis=0), axis=0)) ** 2
    freqs = np.fft.rfftfreq(stack.shape[0], 1.0 / fps)
    return float(spectrum[freqs > fps / 4].sum() / max(spectrum[1:].sum(), 1e-30))


def tile_deltas(frames):
    out = []
    for a, b in zip(frames[:-1], frames[1:]):
        diff = np.abs(b - a)
        tiles = diff[:528].reshape(22, 24, 40, 24).mean(axis=(1, 3))
        out.append(float(np.percentile(tiles, 95)))
    return np.percentile(out, [50, 95]).tolist()


def reference(names=("O-fast",), rate=480, seconds=1.0, key="close-disk", start=40.0):
    items = poses()
    directory = OUT / "temporal"
    directory.mkdir(parents=True, exist_ok=True)
    results = {}
    for name in names:
        cache = directory / f"{key}-{name}-{rate}hz.npy"
        view = None if cache.exists() else open_view(items[key], CASES[name], (960, 540))
        frame = None if view is None else view.ctx.simple_framebuffer(SIZE, components=4)
        codes = list(np.load(cache)) if cache.exists() else []
        for i in range(0 if codes else int(rate * seconds)):
            state = {**items[key], "shader_time": start + i / rate}
            set_pose(view, state, SIZE, name)
            frame.use()
            view.render_frame(SIZE)
            code = np.asarray(Image.fromarray(read_rgb(frame)).crop(window(key, SIZE)))
            codes.append(code.copy())
        if view is not None:
            frame.release()
            view.wnd.close()
            np.save(cache, np.stack(codes))

        def linear(i):
            # Averaged in linear light (display-referred: the shutter acts on the final image;
            # integrating scene radiance before the tone curve differs slightly in the shoulder).
            return srgb_to_linear(codes[i]).astype(np.float32)
        results[name] = {}
        for fps in (60, 30):
            step = rate // fps
            sequences = {"point": np.stack([linear(i) for i in range(0, len(codes), step)])}
            for shutter, label in ((0.5, "shutter180"), (1.0, "shutter360")):
                n = max(1, int(round(step * shutter)))
                # Exposure centred on each frame time: sub-frames [i - n/2, i + n/2).
                frames = []
                for i in range(0, len(codes), step):
                    lo = min(max(0, i - n // 2), len(codes) - n)
                    frames.append(np.mean([linear(k) for k in range(lo, lo + n)], axis=0))
                sequences[label] = np.stack(frames)
            count = min(len(s) for s in sequences.values())
            entry = {}
            for label, seq in sequences.items():
                seq = seq[:count]
                y = luminance(seq)
                encoded = encode(y)
                entry[label] = {"tile_p95_delta_code_median_p95": tile_deltas([c.astype("f4") for c in encoded]),
                                "high_temporal_frequency_share": high_frequency_share(y, fps)}
                with video_sink(directory / f"{key}-native-{name}-{fps}-{label}.mp4", (960, 540), fps) as (write, _):
                    for f in seq:
                        write(Image.fromarray(np.uint8(np.clip(255 * (np.clip(f, 0, 1) ** (1 / 2.2)), 0, 255))))
            point, shutter = (luminance(sequences[k][:count]) for k in ("point", "shutter180"))
            error = np.abs(encode(point).astype("f4") - encode(shutter).astype("f4"))
            entry["point_minus_shutter180_code_mean_p99"] = [float(error.mean()), float(np.percentile(error, 99))]
            results[name][str(fps)] = entry
            print(name, fps, json.dumps(entry), flush=True)
        squares = [(f"{name} | sub-frame {i} at {rate} Hz", Image.fromarray(codes[i])) for i in range(0, 16, 2)]
        sheet(directory / f"{key}-{name}-subframes.jpg", squares, width=400)
    record(directory / "reference.json", {"rate_hz": rate, "seconds": seconds, "view": key, "start": start,
                                          "results": results})


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("motion", "reference"))
    parser.add_argument("--cases", nargs="*", default=["O-fast"])
    args = parser.parse_args()
    (motion if args.stage == "motion" else reference)(tuple(args.cases))
