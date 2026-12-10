"""LIGHT-01/01 section 24: short deterministic motion comparisons on the actual film clock.

Clips (60 fps, 1 s each): photon-sphere approach (yaw 48, pitch 4), horizon crossing (forward, centred on the crossing
at 240 s), interior rear view (yaw 180), film end (the last second, yaw 66 and pitch 5 as the late shot: facing the hole inside the horizon only the excluded black cone is in view). Configurations: sky02g + D0 (the accepted
look, legacy RGB approximation capped at g = 4) and sky02gs + D2 at T_max 29,000 K (spectral candidate). Each frame is the
full D09-S1-R3 sample schedule (2 x 2 spatial, shutter 180 degrees, 4 -> 16 temporal samples near the hole, adaptive field
reuse) with the economical lensing (point-strip, line-emission-exact), 960 x 540 perspective (65 degrees), float32 scene.
Per frame: mean luminance (scene-linear) of the frame and of fixed screen regions; per clip: the frame-to-frame change
and its high-frequency part (difference from a 9-frame running mean), which separates flicker from genuine evolution.
Side-by-side H.264 previews: compare/<clip>.mp4 (left accepted, right spectral).
Run from the project venv: python tools/light01_motion.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/01/motion"
CLIPS = {"photon-sphere": (lambda S: S["photon-sphere"][0] - 0.5, 48.0, 4.0), "horizon": (lambda S: 239.5, 0.0, 0.0),
         "interior-rear": (lambda S: S["interior"][0] - 0.5, 180.0, 0.0), "end": (lambda S: 299.0, 66.0, 5.0)}
CONFIGS = {"accepted": dict(sky_model="sky02g"), "spectral": dict(sky_model="sky02gs", disk_spectral="D2", disk_t_peak=2.9e4)}
LUMA = np.array([0.2126, 0.7152, 0.0722])


def render(config, clip):
    from PIL import Image
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    states = F.film_states()
    start_fn, yaw, pitch = CLIPS[clip]
    start = start_fn(states)
    cfg = replace(PRESETS["D09-S1-R3"], width=960, height=540, projection="perspective", fov=65.0, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", scene_f32=True, **CONFIGS[config])
    out = OUT / clip / config
    out.mkdir(parents=True, exist_ok=True)
    r = OfflineRenderer(cfg, "RTX 3050")
    stats = []
    try:
        shot = Shot(clip, start, start + 1.0, yaw, pitch)
        for k in range(60):
            t = start + k / 60.0
            rgb, meta = r.render(t, shot)
            Image.fromarray(rgb).save(out / f"{k:03d}.png")
            lin = r.scene_linear(t, shot)
            y = lin @ LUMA
            h, w = y.shape
            regions = {"frame": y, "centre": y[h // 3: 2 * h // 3, w // 3: 2 * w // 3], "top": y[: h // 4], "bottom": y[3 * h // 4:]}
            stats.append(dict(t=t, samples=meta["temporal_samples"], finite=bool(np.isfinite(lin).all()),
                              **{f"mean_{n}": float(v.mean()) for n, v in regions.items()}, p999=float(np.percentile(y, 99.9))))
    finally:
        r.close()
    (out / "stats.json").write_text(json.dumps(stats, indent=1))


def summarise():
    res = {}
    for clip in CLIPS:
        for config in CONFIGS:
            p = OUT / clip / config / "stats.json"
            if not p.exists():
                continue
            s = json.loads(p.read_text())
            row = {}
            for key in ("mean_frame", "mean_centre", "mean_top", "mean_bottom", "p999"):
                v = np.array([x[key] for x in s])
                rel = np.diff(v) / np.maximum(v[:-1], 1e-12)
                smooth = np.convolve(np.pad(v, 4, mode="edge"), np.ones(9) / 9, mode="valid")
                hf = (v - smooth) / np.maximum(smooth, 1e-12)
                row[key] = dict(first=float(v[0]), last=float(v[-1]), max_step=float(np.abs(rel).max()), hf_rms=float(np.sqrt((hf[4:-4] ** 2).mean())),
                                hf_max=float(np.abs(hf[4:-4]).max()))
            row["all_finite"] = all(x["finite"] for x in s)
            res[f"{clip}|{config}"] = row
        a, b = OUT / clip / "accepted", OUT / clip / "spectral"
        if (a / "059.png").exists() and (b / "059.png").exists():
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "60", "-i", str(a / "%03d.png"),
                            "-framerate", "60", "-i", str(b / "%03d.png"), "-filter_complex", "hstack=inputs=2", "-c:v", "libx264",
                            "-crf", "16", "-pix_fmt", "yuv420p", str(OUT / f"{clip}.mp4")], check=True)
    (OUT / "motion.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1)[:3000])


def main():
    for clip in CLIPS:
        for config in CONFIGS:
            if (OUT / clip / config / "stats.json").exists():
                continue
            proc = subprocess.run([sys.executable, __file__, "render", config, clip], capture_output=True, text=True)
            print(clip, config, "ok" if proc.returncode == 0 else "FAILED " + proc.stderr[-2000:], flush=True)
    summarise()


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "render":
        render(sys.argv[2], sys.argv[3])
    elif len(sys.argv) > 1 and sys.argv[1] == "summary":
        summarise()
    else:
        main()
