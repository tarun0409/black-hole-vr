"""SKY-01/02 sections 6 and 19: encoded 360-degree sample for Quest 3 and pre-encoding versus decoded measurements.

Sample: the "intermediate" representative shot (30 r_g, the neighbour galaxy and the galactic band in view), 2 s at the
film's 60 FPS, 7680 x 3840 mono equirectangular, D09-S1-R3 with the economical lensing (point-strip, line-emission-exact)
and the sky02g sky, rendered to PNG by the production CLI (cosmic_engine.offline). Encodings (cosmic_engine.media):
  hevc-master          libx265 medium CRF 16, yuv420p BT.709 limited range, spherical tag (the production master;
                       directly playable on Quest 3)
  hevc-crf24           the same at CRF 24 (a lower, streaming-like rate, for sensitivity)
  h264-preview@3840    libx264 CRF 18 at 3840 x 1920 (the production preview; measured against the Lanczos-downscaled
                       pre-encoding frames)
Measurements on Y' (BT.709 luma of the 8-bit sRGB codes), every 12th frame for spatial metrics, the first 24 frames of the
forward window (central quarter of longitude, middle half of latitude: the hole, the galaxy and the band) for temporal metrics:
  stars           local maxima >= 3 codes above the local background (16 x 16 block median); per contrast bucket: retained (decoded
                  contrast >= 50% of pre-encoding), disappeared (< 1 code), mean peak-contrast ratio
  temporal        star pixels and diffuse pixels: mean |dDecoded - dPre| between consecutive frames, against mean |dPre|
  banding         mean plateau length (runs of equal Y' along rows) in smooth diffuse regions, pre and decoded
  dark            pixels with pre Y' in 1..6: fraction decoded to 0, distinct levels pre and decoded
  range-only      the same metrics for the pre frames passed through 8-bit limited-range quantisation alone (no
                  compression), to separate the pipeline's quantisation from the codec
Run from the project venv: python tools/sky02_encode.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/SKY-01/02/encode"
FRAMES = OUT / "frames"
W, H, FPS, N = 7680, 3840, 60, 120
SETTINGS = ["sky_model=sky02g", "lens_footprint=point-strip", "lens_disk=line-emission-exact"]
YW = np.array([0.2126, 0.7152, 0.0722])
BUCKETS = ((3, 6), (6, 12), (12, 25), (25, 50), (50, 256))


def render():
    from cosmic_engine.offline import InfallTimeline, PRESETS, RadialInfall, frame_range, representative_shots
    cfg = PRESETS["D09-S1-R3"].with_overrides(SETTINGS)
    shot = representative_shots(RadialInfall(cfg.fall_start), InfallTimeline(cfg.video_minutes * 60.0))["intermediate"]
    first = frame_range(shot, cfg.fps)[0]
    subprocess.run([sys.executable, "-m", "cosmic_engine.offline", "--preset", "D09-S1-R3", "--set", *SETTINGS,
                    "--shot", "intermediate", "--frames", str(first), str(first + N), "--out", str(FRAMES),
                    "--require-renderer", "RTX 3050"], check=True, cwd=ROOT)
    return first


def encodings(first):
    from cosmic_engine import media
    out = {}
    media.CODECS.setdefault("hevc-crf24", ("libx265", ["-preset", "medium", "-crf", "24", "-tag:v", "hvc1", "-x265-params", "log-level=error"]))
    for name, codec, scale in (("hevc-master", "hevc-master", None), ("hevc-crf24", "hevc-crf24", None),
                               ("h264-preview-3840x1920", "h264-preview", (3840, 1920))):
        p = OUT / f"{name}.mp4"
        if not p.exists():
            info = media.encode(FRAMES, p, FPS, codec, scale=scale, start_number=first, spherical=True)
            out[name] = info
        out.setdefault(name, {})["bytes"] = p.stat().st_size
        out[name]["mbit_per_s"] = p.stat().st_size * 8 / (N / FPS) / 1e6
    return out


def decode(path, size):
    w, h = size
    proc = subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-"], stdout=subprocess.PIPE)
    try:
        while True:
            buf = proc.stdout.read(w * h * 3)
            if len(buf) < w * h * 3:
                break
            yield np.frombuffer(buf, np.uint8).reshape(h, w, 3)
    finally:
        proc.stdout.close(); proc.wait()


def luma(rgb):
    return rgb.astype(np.float32) @ YW


def range_only(rgb):
    """8-bit limited-range quantisation of Y' and back (no compression); chroma ignored (luma metrics only)."""
    code = np.clip(np.round(16 + luma(rgb) * 219 / 255), 16, 235)
    return ((code - 16) * 255 / 219).astype(np.float32)


def max3(y):
    """3 x 3 maximum filter (wrapping)."""
    m = np.maximum(y, np.maximum(np.roll(y, 1, 0), np.roll(y, -1, 0)))
    return np.maximum(m, np.maximum(np.roll(m, 1, 1), np.roll(m, -1, 1)))


def box(y, k):
    """k x k mean filter (wrapping, k odd)."""
    out = sum(np.roll(y, d, 0) for d in range(-(k // 2), k // 2 + 1)) / k
    return sum(np.roll(out, d, 1) for d in range(-(k // 2), k // 2 + 1)) / k


def local_median(y, b=16):
    """Local background: the median of each b x b block, nearest-upsampled (stars are sparse, so the median ignores them)."""
    h, w = y.shape
    m = np.median(y[: h - h % b, : w - w % b].reshape(h // b, b, w // b, b), axis=(1, 3))
    m = np.repeat(np.repeat(m, b, 0), b, 1)
    return np.pad(m, ((0, h - m.shape[0]), (0, w - m.shape[1])), mode="edge")


def stars(pre, dec):
    c = pre - local_median(pre)
    peaks = (pre == max3(pre)) & (c >= 3)
    ys, xs = np.nonzero(peaks)
    cd = max3(dec)[ys, xs] - local_median(dec)[ys, xs]
    cp = c[ys, xs]
    out = {}
    for lo, hi in BUCKETS:
        m = (cp >= lo) & (cp < hi)
        if m.sum():
            out[f"{lo}-{hi}"] = dict(n=int(m.sum()), retained=float((cd[m] >= 0.5 * cp[m]).mean()),
                                    disappeared=float((cd[m] < 1).mean()), peak_ratio=float(np.mean(cd[m] / cp[m])))
    return out, peaks


def banding(pre, dec, peaks):
    smooth = (box((pre - box(pre, 7)) ** 2, 7) < 1.0) & (pre > 8) & (pre < 120)
    near = peaks.copy()
    for _ in range(4):
        near = max3(near.astype(np.uint8)).astype(bool)
    smooth &= ~near
    def plateau(y):
        q = np.round(y)
        same = (q[:, 1:] == q[:, :-1]) & smooth[:, 1:] & smooth[:, :-1]
        runs = same.sum() / max((smooth[:, 1:] & smooth[:, :-1] & ~same).sum(), 1)
        return float(1 + runs)
    return dict(smooth_fraction=float(smooth.mean()), plateau_pre=plateau(pre), plateau_decoded=plateau(dec))


def dark(pre, dec):
    m = (np.round(pre) >= 1) & (np.round(pre) <= 6)
    return dict(n=int(m.sum()), to_zero=float((np.round(dec[m]) <= 0).mean()),
                levels_pre=int(np.unique(np.round(pre[m])).size), levels_decoded=int(np.unique(np.round(dec[m])).size),
                mean_shift=float((dec[m] - pre[m]).mean()))


def pre_frames(first, size):
    from PIL import Image
    for k in range(N):
        im = Image.open(FRAMES / f"frame_{first + k:06d}.png").convert("RGB")
        if size != (W, H):
            im = im.resize(size, Image.LANCZOS)
        yield np.asarray(im)


def analyse(first, name, size):
    spatial, temporal = [], []
    win = (slice(size[1] // 4, 3 * size[1] // 4), slice(3 * size[0] // 8, 5 * size[0] // 8))     # forward hemisphere centre
    prev = None
    ro = {}
    for k, (p, d) in enumerate(zip(pre_frames(first, size), decode(OUT / f"{name}.mp4", size))):
        yp, yd = luma(p), luma(d)
        if k % 12 == 0:
            s, peaks = stars(yp, yd)
            spatial.append(dict(frame=k, stars=s, banding=banding(yp, yd, peaks), dark=dark(yp, yd)))
            if k == 0:
                yr = range_only(p)
                ro = dict(stars=stars(yp, yr)[0], banding=banding(yp, yr, peaks), dark=dark(yp, yr))
        if k < 24:
            wp, wd = yp[win], yd[win]
            if prev is not None:
                sm = max3(wp - local_median(wp)) >= 3
                dpre, ddec = wp - prev[0], wd - prev[1]
                temporal.append(dict(star_added=float(np.abs(ddec - dpre)[sm].mean()), star_pre=float(np.abs(dpre)[sm].mean()),
                                     diffuse_added=float(np.abs(ddec - dpre)[~sm].mean()), diffuse_pre=float(np.abs(dpre)[~sm].mean())))
            prev = (wp, wd)
    agg = {}
    for lo, hi in BUCKETS:
        key = f"{lo}-{hi}"
        rows = [s["stars"][key] for s in spatial if key in s["stars"]]
        if rows:
            n = sum(r["n"] for r in rows)
            agg[key] = {f: float(sum(r[f] * r["n"] for r in rows) / n) for f in ("retained", "disappeared", "peak_ratio")} | dict(n=n)
    t = {f: float(np.mean([x[f] for x in temporal])) for f in temporal[0]} if temporal else {}
    return dict(stars=agg, banding=spatial[0]["banding"] | dict(plateau_decoded_all=[s["banding"]["plateau_decoded"] for s in spatial]),
                dark=spatial[0]["dark"], temporal=t, range_only_frame0=ro, frames_analysed=len(spatial))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    first = render()
    result = dict(sample=dict(shot="intermediate", first_frame=first, frames=N, fps=FPS, size=[W, H], settings=SETTINGS))
    result["encodings"] = encodings(first)
    for name, size in (("hevc-master", (W, H)), ("hevc-crf24", (W, H)), ("h264-preview-3840x1920", (3840, 1920))):
        result[name] = analyse(first, name, size)
        print(name, json.dumps(result[name]["stars"]), json.dumps(result[name]["temporal"]), flush=True)
        (OUT / "encode.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
