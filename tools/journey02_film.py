"""JOURNEY-01/02 sections 17-22: the development candidate along the provisional journey (RTX 3050).

Candidate: tools/journey02_layers.CANDIDATES (default C200). Journey: marginally bound fall from 300 r_g in 7.5 minutes
(cosmic_engine/journey.py), the material on the Keplerian clock per observer proper time (= the Painleve-Gullstrand slice through the
observer; no retarded emission), sky gain x0.25 and the authored exposure. Only playback pacing differs from the accepted geodesic.
  perf NAME       native 8K frames at 60, 30, 14, 5.5, 3, 2 and 1 r_g on the accepted timeline: time, peak VRAM, commit
  sampling        4096 x 2048 frames of the journey at the accepted 4 / 16 temporal samples against 32 / 64 (and 8 x 8 spatial), both clocks
  sampling-material  the same without the sky and with the spatial samples unchanged: temporal sampling alone
  story           16 chronological frames: panoramas and a labelled contact sheet (100 deg perspective) with forward and rear views
  clip PASSAGE    continuous 60 fps passages rendered 4096 x 2048 (2048 x 1024 inside 5 r_g), perspective mp4 and motion statistics
Output: renders/refinements/JOURNEY-01/02/film/. Run: python tools/journey02_film.py COMMAND ..."""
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
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.journey import BEATS, PacedTimeline, authored_exposure  # noqa: E402
from journey02_layers import CANDIDATES, L  # noqa: E402
from journey02_retarded import LEGACY  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/film"
MINUTES, START = 7.5, 300.0
PASSAGES = {"landscape-100rg": (100.0, -20, {}), "join-60rg": (60.0, -40, {}), "join-30rg": (30.0, -40, {}),
            "photon-sphere": (3.2, 0, dict(width=2048, height=1024)), "horizon": (2.02, 0, dict(width=2048, height=1024))}


class Journey:
    def __init__(self, name="C200", legacy=False, combined=True, **changes):
        from cosmic_engine import offline as O
        cfg = replace(O.PRESETS["I7-DEV"], **{**dict(width=4096, height=2048, video_minutes=MINUTES, fall_start=START, material_clock_scale=1.0 if legacy else 1 / LEGACY),
                                             **CANDIDATES[name], **changes})
        self.r, self.cfg, self.O = O.OfflineRenderer(cfg, require_renderer="RTX 3050"), cfg, O
        self.tl = PacedTimeline(MINUTES * 60, BEATS[START])
        self.r.timeline = self.tl
        self.r.strong_time = O.film_time_at_radius(cfg.strong_radius, self.r.fall, self.tl)
        self.shot = O.Shot("journey", 0.0, MINUTES * 60)
        self.look = self.r.view.display.look
        self.combined = combined
        if combined:
            self.r.view.sky.gain *= 0.25

    def time_at(self, radius):
        return self.O.film_time_at_radius(radius, self.r.fall, self.tl)

    def frame(self, t):
        st = self.r.state(t)
        if self.combined:
            self.r.view.display.look = replace(self.look, exposure_ev=authored_exposure(st["observer_radius"]))
        rgb, meta = self.r.render(t, self.shot)
        return (rgb >> 8).astype(np.uint8), st, meta


def perf(name):
    from cosmic_engine import offline as O
    import temporal01_encode as E1
    cfg = replace(O.PRESETS["I7-DEV"], **CANDIDATES[name])
    stop, vram = threading.Event(), []
    threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
    t0 = time.perf_counter()
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    rec = {"digest": cfg.digest(), "gl_renderer": r.renderer, "init_s": time.perf_counter() - t0, "states": {}}
    try:
        for R in (60.0, 30.0, 14.0, 5.5, 3.0, 2.0, 1.0):
            t = O.film_time_at_radius(R, RadialInfall(60.0), InfallTimeline(300.0)) if R < 60 else 0.0
            a = time.perf_counter()
            _, meta = r.render(t, O.Shot("film", 0.0, 300.0))
            rec["states"][str(R)] = {"frame_s": time.perf_counter() - a, "vram_so_far": max(vram), "timing": {k: v for k, v in meta["timing"].items() if isinstance(v, (int, float))}}
            print(name, R, round(rec["states"][str(R)]["frame_s"], 2), "s VRAM", max(vram), flush=True)
    finally:
        r.close()
        stop.set()
    rec["vram_mib_peak"], rec["process"] = max(vram), E1.own_memory()
    (OUT / f"perf-{name}.json").write_bytes(json.dumps(rec, indent=1).encode())


def sampling():
    res = {}
    for legacy in (False, True):
        frames = {}
        for tag, ch in (("accepted", {}), ("dense", dict(temporal_samples=32, strong_samples=64, spatial_samples=8))):
            j = Journey(legacy=legacy, **ch)
            try:
                for R in (270.0, 100.0, 30.0, 14.0, 3.0):
                    img, st, _ = j.frame(j.time_at(R))
                    frames[tag, R] = img.astype(np.float32) @ L, j.r.scene_linear(0, None) @ L, st["disk_time"]
            finally:
                j.r.close()
        for R in (270.0, 100.0, 30.0, 14.0, 3.0):
            a, b = frames["accepted", R], frames["dense", R]
            d = np.abs(a[0] - b[0])
            res[f"{'legacy' if legacy else 'keplerian'}-{R:g}"] = {"rms_codes": float(np.sqrt((d ** 2).mean())), "p999_codes": float(np.percentile(d, 99.9)), "max_codes": float(d.max()),
                                                                    "scene_rel_rms": float(np.sqrt(((a[1] - b[1]) ** 2).mean()) / b[1].mean())}
            print("legacy" if legacy else "keplerian", R, res[f"{'legacy' if legacy else 'keplerian'}-{R:g}"], flush=True)
    (OUT / "sampling.json").write_bytes(json.dumps(res, indent=1).encode())


def sampling_material():
    """Temporal sampling alone: the sky removed and the spatial samples unchanged, so only the number of material and camera times differs."""
    radii, res = (270.0, 100.0, 30.0, 14.0, 3.0), {}
    for legacy in (False, True):
        frames = {}
        for tag, ch in (("accepted", {}), ("dense", dict(temporal_samples=32, strong_samples=64))):
            j = Journey(legacy=legacy, **ch)
            j.r.view.sky.gain = 0.0
            try:
                for R in radii:
                    img, _, _ = j.frame(j.time_at(R))
                    frames[tag, R] = img.astype(np.float32) @ L, j.r.scene_linear(0, None) @ L
            finally:
                j.r.close()
        for R in radii:
            a, b = frames["accepted", R], frames["dense", R]
            d, key = np.abs(a[0] - b[0]), f"{'legacy' if legacy else 'keplerian'}-{R:g}"
            res[key] = {"rms_codes": float(np.sqrt((d ** 2).mean())), "p999_codes": float(np.percentile(d, 99.9)), "max_codes": float(d.max()),
                        "scene_rel_rms": float(np.sqrt(((a[1] - b[1]) ** 2).mean()) / b[1].mean())}
            print(key, res[key], flush=True)
    (OUT / "sampling-material.json").write_bytes(json.dumps(res, indent=1).encode())


def story():
    j = Journey()
    rec, tiles = [], []
    try:
        for t in np.linspace(0, MINUTES * 60 - 1 / 60, 16):
            img, st, _ = j.frame(float(t))
            R = st["observer_radius"]
            Image.fromarray(img).resize((2048, 1024), Image.LANCZOS).save(OUT / f"story-{int(t):03d}s.jpg", quality=92)
            f = Image.fromarray(view(img, 0, 0 if R < 10 else -12, fov=62, size=300, aspect=1.6))
            b = Image.fromarray(view(img, 180, 0, fov=62, size=300, aspect=0.8))
            tile = np.concatenate([np.asarray(f), np.asarray(b)], 1)
            im = Image.fromarray(tile)
            ImageDraw.Draw(im).text((6, 4), f"{int(t) // 60}:{int(t) % 60:02d}  r = {R:.2f} r_g  day {st['proper_time'] * 4925.5 / 86400:.1f}", fill=(255, 255, 0))
            ImageDraw.Draw(im).text((486, 4), "rear", fill=(255, 255, 0))
            tiles.append(np.asarray(im))
            rec.append({"playback_s": float(t), "radius": R, "proper_time_M": st["proper_time"], "disk_time": st["disk_time"], "exposure_ev": authored_exposure(R)})
            print("story", round(t), round(R, 2), flush=True)
    finally:
        j.r.close()
    Image.fromarray(np.concatenate([np.concatenate(tiles[k:k + 4], 1) for k in range(0, 16, 4)], 0)).save(OUT / "storyboard.png")
    (OUT / "story.json").write_bytes(json.dumps({"configuration": j.cfg.digest(), "display": "I6, sky gain x0.25, authored exposure", "frames": rec}, indent=1).encode())


def clip(passage, name="C200", legacy=False, n=90):
    R, pitch, ch = PASSAGES[passage]
    j = Journey(name, legacy=legacy, **ch)
    tag = f"{passage}-{name}-{'legacy' if legacy else 'keplerian'}"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-framerate", "60", "-i", "-",
                           "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(OUT / f"{tag}.mp4")], stdin=subprocess.PIPE)
    ys, means = [], []
    try:
        t0 = j.time_at(R)
        for k in range(n):
            img, st, _ = j.frame(t0 + (k - n / 2) / 60)
            v = view(img, 0, pitch, fov=50 if R > 5 else 75, size=720, aspect=16 / 9)
            ff.stdin.write(v.tobytes())
            ys.append((v.astype(np.float32) @ L)[::2, ::2])
            means.append(float((img.astype(np.float32) @ L).mean()))
    finally:
        j.r.close()
        ff.stdin.close()
        ff.wait()
    y = np.stack(ys)
    d1, d2 = np.abs(np.diff(y, axis=0)), np.abs(y[2:] - 2 * y[1:-1] + y[:-2])
    rec = {"radius": R, "frames": n, "mean_abs_change_codes": float(d1.mean()), "second_difference_codes": float(d2.mean()), "second_difference_p999": float(np.percentile(d2, 99.9)),
           "flicker_ratio": float(d2.mean() / d1.mean()), "mean_code_max_step": float(np.abs(np.diff(means)).max()), "mean_code_second_difference_max": float(np.abs(np.diff(means, 2)).max())}
    (OUT / f"{tag}.json").write_bytes(json.dumps(rec, indent=1).encode())
    print(tag, {k: round(v, 4) for k, v in rec.items()}, flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    cmd, *a = sys.argv[1:]
    if cmd == "clip":
        clip(a[0], a[1] if len(a) > 1 else "C200", "legacy" in a[2:], 60 if a[0] in ("photon-sphere", "horizon") else 90)
    else:
        {"perf": perf, "sampling": sampling, "sampling-material": sampling_material, "story": story}[cmd](*a)
