"""JOURNEY-01/03 sections 17-25: chronological previews, storyboards, continuous passages, temporal checks and 8K timings (RTX 3050).

Working composition: C200, Keplerian clock, 300 r_g, presentation B (sky gain x 0.5, journey.exposure_path), schedule B-7.5min.
  grid            the fall once, as N whole-sphere frames 2048 x 1024 at fixed radii (point samples in time): a frame at a radius is the
                  same physical state under every schedule, so each schedule's preview is a selection of these frames
  preview NAME    eight times faster preview of a schedule from the grid: forward, left, right, up, down, rear and the panorama
  story NAME      16 chronological tiles of a schedule (forward / left / right / rear + panorama)
  clip PASSAGE [NAME]  continuous 60 fps passage, whole sphere, with views, at the working composition (or candidate NAME)
  sampling        sky-free and full frames at the accepted temporal samples against 32 / 64 at the schedule's own clock rates
  boundary        64 against 32 boundary samples, and k = 4 against 2, on the same states
  native          crops of native 8K frames
  perf NAME       native 8K frames from 400 r_g to the end: stage times, peak VRAM, commit
Output: renders/refinements/JOURNEY-01/03/film/. Run: python tools/journey03_film.py COMMAND ..."""
import json
import math
import subprocess
import sys
import threading
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine.cinema import view  # noqa: E402
from cosmic_engine.infall import RadialInfall  # noqa: E402
from cosmic_engine.journey import SCHEDULES, PacedTimeline, exposure_path  # noqa: E402
from journey02_retarded import LEGACY  # noqa: E402
from journey03_layers import CANDIDATES  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/film"
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
WORK, GAIN, DAY = "B-7.5min", 0.5, 4925.5 / 86400
POINT = dict(width=2048, height=1024, temporal_samples=1, strong_samples=1, shutter_degrees=0.0, boundary_total=0)
NG = 1350


class Journey:
    def __init__(self, name="C200", schedule=WORK, start=300.0, **changes):
        from cosmic_engine import offline as O
        dur, beats = SCHEDULES[schedule]
        if start != 300.0:
            beats = ((0.0, start), *beats[1:])
        cfg = replace(O.PRESETS["I7-DEV"], **{**dict(width=4096, height=2048, video_minutes=dur / 60, fall_start=start, material_clock_scale=1 / LEGACY), **CANDIDATES[name], **changes})
        self.O, self.cfg, self.tl = O, cfg, PacedTimeline(dur, beats)
        self.r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
        self.r.timeline = self.tl
        self.r.strong_time = O.film_time_at_radius(cfg.strong_radius, self.r.fall, self.tl)
        self.shot = O.Shot("journey", 0.0, dur)
        self.look = self.r.view.display.look
        self.r.view.sky.gain *= GAIN

    def time_at(self, radius):
        return self.O.film_time_at_radius(radius, self.r.fall, self.tl)

    def frame(self, t):
        st = self.r.state(t)
        self.r.view.display.look = replace(self.look, exposure_ev=exposure_path(st["observer_radius"]))
        rgb, meta = self.r.render(t, self.shot)
        return (rgb >> 8).astype(np.uint8) if rgb.dtype == np.uint16 else rgb, st, meta


def label(im, text):
    im = Image.fromarray(im)
    ImageDraw.Draw(im).text((6, 4), text, fill=(255, 255, 0))
    return np.asarray(im)


def sheet(img, head, h=360):
    """Forward (100 deg), four sides, rear and the panorama: 1280 x 720."""
    f = label(view(img, 0, 0, fov=74, size=h, aspect=16 / 9), head)                       # 640 x 360, 106 deg wide
    s = h // 2
    side = [label(view(img, yaw, pitch, fov=90, size=s, aspect=16 / 9), n) for n, yaw, pitch in (("left", -90, 0), ("right", 90, 0), ("up", 0, 90), ("down", 0, -90))]
    right = np.concatenate([np.concatenate(side[:2], 1), np.concatenate(side[2:], 1)], 0)
    pano = np.asarray(Image.fromarray(img).resize((720, 360), Image.LANCZOS))
    rear = label(view(img, 180, 0, fov=76, size=360, aspect=560 / 360), "rear")
    return np.concatenate([np.concatenate([f, right], 1), np.concatenate([label(pano, "whole sphere"), rear], 1)], 0)


def encoder(path, fps, size=(1280, 720)):
    return subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}", "-framerate", str(fps), "-i", "-",
                             "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", str(path)], stdin=subprocess.PIPE)


def grid_radii():
    """NG radii at equal steps of the mean playback fraction over the schedules."""
    u = np.linspace(0, 1, 4001)
    lnr = np.linspace(math.log(300.0), math.log(0.75), 8001)
    f = np.mean([np.interp(-lnr, -np.log([PacedTimeline(d, b).radius_at(d * x) for x in u]), u) for d, b in SCHEDULES.values()], 0)
    return np.exp(np.interp(np.linspace(0, 1, NG), f, lnr))


def grid():
    folder = OUT / "grid"
    folder.mkdir(parents=True, exist_ok=True)
    radii = grid_radii()
    blocks = []
    j = Journey(**POINT)
    t0 = time.perf_counter()
    try:
        for k, R in enumerate(radii):
            img, st, _ = j.frame(j.time_at(float(R)) if 0 < k < NG - 1 else (0.0 if k == 0 else j.tl.duration))
            Image.fromarray(img).save(folder / f"{k:04d}.jpg", quality=93)
            blocks.append((img.astype(np.float32) @ L).reshape(32, 32, 64, 32).mean((1, 3)))
            if k % 50 == 0:
                print("grid", k, round(st["observer_radius"], 2), round((time.perf_counter() - t0) / (k + 1), 2), "s/frame", flush=True)
    finally:
        j.r.close()
    np.savez(OUT / "grid-blocks.npz", radius=radii, blocks=np.stack(blocks))


def from_grid(tl, t, radii):
    R = tl.radius_at(t)
    k = int(np.argmin(np.abs(np.log(radii / R))))
    return np.asarray(Image.open(OUT / "grid" / f"{k:04d}.jpg")), R


def head(name, t, R):
    day = RadialInfall(300.0).time_at_radius(R) * DAY
    return f"{name}  {int(t) // 60}:{int(t) % 60:02d}  r = {R:.2f} r_g  day {day:.1f}"


def preview(name, speed=8, fps=24):
    dur, beats = SCHEDULES[name]
    tl, radii = PacedTimeline(dur, beats), grid_radii()
    ff = encoder(OUT / f"preview-{name}-x{speed}.mp4", fps)
    for k in range(int(dur * fps / speed)):
        t = k * speed / fps
        img, R = from_grid(tl, t, radii)
        ff.stdin.write(sheet(img, head(name, t, R)).tobytes())
    ff.stdin.close()
    ff.wait()
    print("preview", name, flush=True)


def story(name):
    dur, beats = SCHEDULES[name]
    tl, radii = PacedTimeline(dur, beats), grid_radii()
    rows = []
    for t in np.linspace(0, dur, 16):
        img, R = from_grid(tl, float(t), radii)
        a = label(view(img, 0, 0, fov=74, size=160, aspect=16 / 9), head(name, t, R))
        rows.append(np.concatenate([a] + [label(view(img, y, 0, fov=90, size=160), n) for n, y in (("left", -90), ("right", 90), ("rear", 180))]
                                   + [np.asarray(Image.fromarray(img).resize((320, 160), Image.LANCZOS))], 1))
    half = len(rows) // 2
    Image.fromarray(np.concatenate([np.concatenate(rows[:half], 0), np.concatenate(rows[half:], 0)], 1)).save(OUT / f"storyboard-{name}.png")
    print("story", name, flush=True)


# passage: centre radius, frames, size
PASSAGES = {"establishing": (292.0, 120, 4096), "distant-approach": (170.0, 120, 4096), "landscape": (80.0, 120, 4096), "transition-150": (190.0, 120, 4096), "close-disk": (12.0, 120, 4096),
            "photon-sphere": (3.1, 90, 2048), "horizon": (2.02, 120, 2048), "ending": (0.80, 90, 2048)}


def clip(passage, name="C200"):
    R, n, w = PASSAGES[passage]
    j = Journey(name, width=w, height=w // 2)
    tag = f"clip-{passage}-{name}"
    ff = encoder(OUT / f"{tag}.mp4", 60)
    faces = {"forward": (0, 0), "left": (-90, 0), "right": (90, 0), "rear": (180, 0), "up": (0, 90), "down": (0, -90)}
    ys, means, rec = {f: [] for f in faces}, [], []
    seam = []
    try:
        mid = j.time_at(R)
        first = min(max(mid - n / 120, 0.0), j.tl.duration - n / 60)
        for k in range(n):
            t = first + k / 60
            img, st, meta = j.frame(t)
            ff.stdin.write(sheet(img, head(WORK, t, st["observer_radius"])).tobytes())
            for f, (yaw, pitch) in faces.items():
                ys[f].append(view(img, yaw, pitch, fov=90, size=360).astype(np.float32) @ L)
            y = img.astype(np.float32) @ L
            means.append(float(y.mean()))
            inner = np.abs(y[:, 1] - y[:, 0]).mean()
            seam.append([float(np.abs(y[:, 0] - y[:, -1]).mean()), float(inner), float(y[0].std()), float(y[-1].std())])
            rec.append([t, st["observer_radius"], st["proper_time"], exposure_path(st["observer_radius"])])
    finally:
        j.r.close()
        ff.stdin.close()
        ff.wait()
    out = {"schedule": WORK, "candidate": name, "digest": j.cfg.digest(), "size": [w, w // 2], "frames": n, "first_last": [rec[0], rec[-1]],
           "mean_code_max_step": float(np.abs(np.diff(means)).max()), "mean_code_max_second_difference": float(np.abs(np.diff(means, 2)).max()),
           "seam_vs_neighbour_column": [float(v) for v in np.mean(seam, 0)[:2]], "pole_row_std": [float(v) for v in np.mean(seam, 0)[2:]], "faces": {}}
    for f, v in ys.items():
        y = np.stack(v)
        d1, d2 = np.abs(np.diff(y, axis=0)), np.abs(y[2:] - 2 * y[1:-1] + y[:-2])
        out["faces"][f] = {"mean_change": float(d1.mean()), "second_difference": float(d2.mean()), "second_difference_p999": float(np.percentile(d2[::3, ::2, ::2], 99.9))}
    (OUT / f"{tag}.json").write_bytes(json.dumps(out, indent=1).encode())
    print(tag, json.dumps({k: v for k, v in out.items() if k != "first_last"})[:900], flush=True)


CHECK = (285.0, 150.0, 60.0, 12.0, 4.0, 3.0, 2.0, 1.0)


def residuals(tag, variants, sky=True):
    """Frames of each variant against the last one, in display codes; first/second differences of the residual over three frames."""
    frames, spread = {}, {}
    for v, ch in variants.items():
        j = Journey(width=2048, height=1024, **ch)
        if not sky:
            j.r.view.sky.gain = 0.0
        try:
            for R in CHECK:
                t = j.time_at(R)
                spread[R] = len(j.r.exposure_times(t, j.shot)[0])
                frames[v, R] = np.stack([j.frame(t + k / 60)[0].astype(np.float32) @ L for k in range(3)])
        finally:
            j.r.close()
    *tests, last = variants
    w = np.cos((0.5 - (np.arange(1024) + 0.5) / 1024) * np.pi)[:, None]
    w = w / w.mean()
    res = {}
    for v in tests:
        for R in CHECK:
            e = frames[v, R] - frames[last, R]
            res[f"{v}-{R:g}"] = q = {"samples": spread[R], "rms": float(np.sqrt((e[1] ** 2 * w).mean())), "p999": float(np.percentile(np.abs(e[1]), 99.9)), "max": float(np.abs(e[1]).max()),
                                     "residual_first_difference_rms": float(np.sqrt((np.diff(e, axis=0) ** 2 * w).mean())), "residual_second_difference_rms": float(np.sqrt((np.diff(e, 2, axis=0) ** 2 * w).mean())),
                                     "frame_change_rms": float(np.sqrt((np.diff(frames[last, R], axis=0) ** 2 * w).mean()))}
            print(tag, v, f"{R:g}", {k: round(x, 3) for k, x in q.items()}, flush=True)
    (OUT / f"{tag}.json").write_bytes(json.dumps(res, indent=1).encode())


def sampling():
    dense = dict(temporal_samples=32, strong_samples=64)
    residuals("sampling-disk", {"accepted": {}, "dense": dense}, sky=False)
    residuals("sampling-full", {"accepted": {}, "dense": dense})


def boundary():
    residuals("boundary", {"k2-32": {}, "k2-64": dict(boundary_total=64), "k4-64": dict(boundary_total=64, boundary_k=4.0)})


def perf(name="C200"):
    from cosmic_engine import offline as O
    import temporal01_encode as E1
    stop, vram = threading.Event(), []
    threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
    rec = {"states": {}}
    j = Journey(name, width=7680, height=3840)
    rec.update(digest=j.cfg.digest(), gl_renderer=j.r.renderer)
    try:
        for R in (300.0, 200.0, 120.0, 60.0, 30.0, 14.0, 8.0, 5.2, 4.5, 3.0, 2.0, 1.0, 0.76):
            a = time.perf_counter()
            _, st, meta = j.frame(j.time_at(R) if R < 300 else 0.0)
            rec["states"][str(R)] = v = {"frame_s": time.perf_counter() - a, "vram_so_far": max(vram), "temporal_samples": meta["temporal_samples"], "timing": {k: x for k, x in meta["timing"].items() if isinstance(x, (int, float))}}
            print(name, R, round(v["frame_s"], 2), "s", {k: round(x, 2) for k, x in v["timing"].items() if x}, "VRAM", max(vram), flush=True)
    finally:
        j.r.close()
        stop.set()
    rec["vram_mib_peak"], rec["process"] = max(vram), E1.own_memory()
    (OUT / f"perf-{name}.json").write_bytes(json.dumps(rec, indent=1).encode())


# radius: {name: (yaw, pitch)} centres of native 8K crops
CROPS = {300.0: {"disk": (0, -12)}, 190.0: {"join-below": (0, -50), "join-side": (40, -45)}, 12.0: {"ground": (0, -45), "shadow": (0, 0)},
         3.1: {"arch": (30, 20)}, 2.0: {"light-band": (55, 0)}, 0.8: {"light-band": (70, 0), "milky-way": (-75, 10)}}


def native(n=1000):
    """Native 8K frames of the working composition: crops of the panorama itself (no resampling), PNG."""
    folder = OUT / "native"
    folder.mkdir(exist_ok=True)
    from cosmic_engine.production import planes
    sizes = {}
    j = Journey(width=7680, height=3840, output_bits=10)
    try:
        for R, places in CROPS.items():
            t = j.time_at(R) if R < 300 else 0.0
            j.r.view.display.look = replace(j.look, exposure_ev=exposure_path(R))
            rgb, _ = j.r.render(t, j.shot)
            p = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-s", "7680x3840", "-i", "-", "-c:v", "ffv1", "-level", "3", "-slices", "24",
                                "-slicecrc", "1", "-g", "1", "-f", "matroska", "-"], input=planes(rgb).tobytes(), capture_output=True, check=True)      # the production master format
            sizes[f"{R:g}"] = len(p.stdout) / 1e6
            img = (rgb >> 8).astype(np.uint8)
            for name, (yaw, pitch) in places.items():
                x, y = int((yaw / 360 + 0.5) * 7680) - n // 2, min(max(int((0.5 - pitch / 180) * 3840) - n // 2, 0), 3840 - n)
                Image.fromarray(np.take(img[y:y + n], range(x, x + n), axis=1, mode="wrap")).save(folder / f"{R:g}rg-{name}.png")
            print("native", R, round(sizes[f"{R:g}"], 1), "MB lossless", flush=True)
    finally:
        j.r.close()
    (OUT / "master-size.json").write_bytes(json.dumps(sizes, indent=1).encode())


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cmd, *a = sys.argv[1:]
    {"grid": grid, "preview": preview, "story": story, "clip": clip, "sampling": sampling, "boundary": boundary, "perf": perf, "native": native}[cmd](*a)
