"""TEMPORAL-01/03 section 14 and deliverable: native crop motion comparisons around key frames.

For a source (TEMPORAL-01/02 masters or the I7-DEV trial) and candidate encodes, frames K-2 .. K+2 around a key frame K,
a native-resolution crop (no scaling) of the lossless master and of each decoded candidate, and the candidate's error
against the master (luma, 10-bit codes, shown as |error| x 16 on black). One PNG strip per candidate (rows: master,
candidate, error; columns: frames), 8-bit sRGB-coded display of the 10-bit codes (top 8 bits), plus a short 4:4:4 MP4
loop of the crop (master | candidate | error side by side) at 60 FPS for motion review.
Run from the project venv: python tools/temporal03_crops.py SOURCE KEY X Y SIZE NAME [NAME...]"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import temporal03_encode as E3  # noqa: E402

L = np.array([0.2126, 0.7152, 0.0722], np.float32)


def crops(src, first, count, x, y, size, concat=False, vf_in=""):
    """count frames from index first, cropped (native), as (count, size, size, 3) uint16 10-bit R'G'B'."""
    chain = f"{vf_in + ',' if vf_in else ''}trim=start_frame={first}:end_frame={first + count},crop={size}:{size}:{x}:{y}"
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error"] + (["-f", "concat", "-safe", "0"] if concat else []) + \
          ["-i", str(src), "-vf", chain, "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    g, b, r = np.frombuffer(raw, np.uint16).reshape(-1, 3, size, size).transpose(1, 0, 2, 3)
    return np.stack([r, g, b], -1)


def to8(a):
    return (a >> 2).astype(np.uint8)


def main(source, key, x, y, size, names):
    key, x, y, size = int(key), int(x), int(y), int(size)
    out = E3.OUT / source / "crops"
    out.mkdir(parents=True, exist_ok=True)
    first = max(0, key - 2)
    master = crops(E3.master_list(source), first, 5, x, y, size, concat=True)
    summary = {}
    for name in names:
        path = E3.OUT / source / f"{name}.mp4"
        if not path.exists():
            path = E3.OLD / source / f"{name}.mp4"
        cand = crops(path, first, 5, x, y, size, vf_in="scale=in_color_matrix=bt709:in_range=tv:in_chroma_loc=left")
        err = np.abs((cand.astype(np.float32) - master.astype(np.float32)) @ L)
        heat = np.clip(err * 16, 0, 1023).astype(np.uint16)
        rows = [np.concatenate(list(to8(master)), 1), np.concatenate(list(to8(cand)), 1),
                np.concatenate([np.repeat(to8(h)[..., None], 3, -1) for h in heat], 1)]
        Image.fromarray(np.concatenate(rows, 0)).save(out / f"{name}-key{key}-{x}-{y}.png")
        side = np.concatenate([to8(master), to8(cand), np.repeat(to8(heat)[..., None], 3, -1)], 2)
        p = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                              "-s", f"{side.shape[2]}x{side.shape[1]}", "-framerate", "6", "-i", "-", "-c:v", "libx264", "-crf", "0",
                              "-pix_fmt", "yuv444p", str(out / f"{name}-key{key}-{x}-{y}.mp4")], stdin=subprocess.PIPE)
        p.stdin.write(np.ascontiguousarray(np.tile(side, (4, 1, 1, 1))).tobytes())
        p.stdin.close()
        p.wait()
        summary[name] = {"frames": list(range(first, first + 5)), "rms_per_frame": [float(np.sqrt((e ** 2).mean())) for e in err],
                         "max_per_frame": [float(e.max()) for e in err]}
        print(name, [round(v, 2) for v in summary[name]["rms_per_frame"]], flush=True)
    (out / f"key{key}-{x}-{y}.json").write_bytes(json.dumps(summary, indent=1).encode())


if __name__ == "__main__":
    main(*sys.argv[1:6], sys.argv[6:])
