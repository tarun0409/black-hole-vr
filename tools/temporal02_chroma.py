"""TEMPORAL-01/02 section 17: chroma siting, matrix, range and tags of the delivery conversion, measured.
A synthetic 10-bit R'G'B' pattern (one-pixel colour stripes, stars on black, a smooth ramp) is converted and encoded LOSSLESSLY
(x265 lossless, so only the conversion and 4:2:0 subsampling act) with (a) the current production filter (siting left to the
scaler's default, nothing signalled) and (b) the proposed one (scale out_chroma_loc=left, x265 chromaloc=0). Each file is
decoded with the stream's own signalling and with left and centre forced; the error against the source shows which siting
the samples really have, and whether the signalled one matches. Matrix, range, primaries and transfer are read back.
Run from the project venv: python tools/temporal02_chroma.py"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/chroma"
W, H = 256, 128
TAGS = "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"


def pattern():
    img = np.zeros((H, W, 3), np.uint16)
    x = np.arange(W)
    img[: H // 3, :, 0] = np.where(x % 4 < 1, 900, 100)            # one-pixel red stripes, period 4
    img[: H // 3, :, 2] = np.where(x % 4 == 2, 900, 100)            # blue stripes, offset
    rng = np.random.default_rng(7)
    ys, xs = rng.integers(H // 3, 2 * H // 3, 60), rng.integers(0, W, 60)
    for yy, xx, c in zip(ys, xs, rng.integers(0, 3, 60)):
        img[yy, xx, c] = 1000; img[yy, xx, (c + 1) % 3] = 300       # saturated single-pixel stars on black
    img[2 * H // 3:, :, :] = (np.linspace(0, 1023, W)[None, :, None] * np.array([1.0, 0.6, 0.3])).astype(np.uint16)
    return img


def run(cmd, inp=None):
    return subprocess.run(cmd, input=inp, capture_output=True, check=True).stdout


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    src = pattern()
    planes = np.stack([src[..., 1], src[..., 2], src[..., 0]]).astype("<u2").tobytes()
    variants = {"current": "scale=out_color_matrix=bt709:out_range=tv," + TAGS,
                "proposed": "scale=out_color_matrix=bt709:out_range=tv:out_chroma_loc=left," + TAGS}
    res = {}
    for name, vf in variants.items():
        f = OUT / f"{name}.mp4"
        params = "log-level=error:lossless=1" + (":chromaloc=0" if name == "proposed" else "")
        run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-s", f"{W}x{H}", "-i", "-", "-vf", vf,
             "-c:v", "libx265", "-x265-params", params, "-pix_fmt", "yuv420p10le", str(f)], planes)
        probe = json.loads(run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(f)]))["streams"][0]
        row = {k: probe.get(k) for k in ("chroma_location", "color_range", "color_space", "color_primaries", "color_transfer", "pix_fmt")}
        for dec, opt in (("as signalled", ""), ("forced left", ":in_chroma_loc=left"), ("forced centre", ":in_chroma_loc=center")):
            raw = run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"scale=in_color_matrix=bt709:in_range=tv{opt}", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-"])
            g, b, r = np.frombuffer(raw, "<u2").reshape(3, H, W).astype(np.float64)
            d = np.stack([r, g, b], -1) - src
            row[f"rms_{dec}"] = float(np.sqrt((d ** 2).mean()))
            row[f"stripes_rms_{dec}"] = float(np.sqrt((d[: H // 3] ** 2).mean()))
            row[f"ramp_max_{dec}"] = float(np.abs(d[2 * H // 3:]).max())
        res[name] = row
        print(name, json.dumps(row), flush=True)
    (OUT / "chroma.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
