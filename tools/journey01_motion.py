"""JOURNEY-01/01 sections 17, 19: selected motion comparisons (RTX 3050).

The 200 r_g candidate (disk_extent 200) and the compact control, the film's falling observer at 30 r_g and 14 r_g, 90 frames
(1.5 s at 60 fps, the film's own timeline and shutter, I7-DEV temporal integration) rendered 4096 x 2048 equirectangular (the
cinema display works on the whole sphere) and extracted as a 1280 x 720 perspective view of 90 deg looking 35 deg below the
infall direction at the disk (11.4 px/deg source against 14.2 output: slightly upsampled), under two material clocks:
  current     disk_time = proper time / 4 (the pattern turns 5.14x faster than Keplerian)
  keplerian   material_clock_scale = 1/5.14 (Keplerian pattern rate per M of observer proper time)
Each clip is written near-lossless (x264 CRF 0, 4:4:4, from the 8-bit display frames) and a side-by-side comparison is assembled; the
frame-to-frame luminance change of the disk is reported (mean |dY| per frame, scene-linear) as a motion measure.
Output: renders/refinements/JOURNEY-01/01/motion/. Run from the project venv: python tools/journey01_motion.py [child ...]"""
from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/JOURNEY-01/01/motion"
CLOCKS = {"current": 1.0, "keplerian": 1 / 5.14}
CANDS = {"r200": dict(disk_extent=200.0), "r18": {}}
STATES = {"30rg": 30.0, "14rg": 14.0}
N = 90
L = np.array([0.2126, 0.7152, 0.0722])


def child(cand, state, clock):
    from cosmic_engine import offline as O
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    sys.path.insert(0, str(ROOT / "tools"))
    from journey01_views import gnomonic
    cfg = replace(O.PRESETS["I7-DEV"], width=4096, height=2048, boundary_total=0,
                  material_clock_scale=CLOCKS[clock], **CANDS[cand])
    t0 = O.film_time_at_radius(STATES[state], RadialInfall(60.0), InfallTimeline(300.0))
    shot = O.Shot("film", 0.0, O.FILM_SECONDS)
    name = f"{cand}-{state}-{clock}"
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720", "-framerate", "60",
                           "-i", "-", "-c:v", "libx264", "-crf", "0", "-pix_fmt", "yuv444p", str(OUT / f"{name}.mp4")], stdin=subprocess.PIPE)
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    change, prev = [], None
    try:
        for k in range(N):
            t = t0 + k / 60.0
            rgb, _ = r.render(t, shot)
            view = gnomonic(np.asarray(rgb >> 8 if rgb.dtype == np.uint16 else rgb), 1280, 720, 90.0, 0.0, -35.0)
            ff.stdin.write(np.clip(np.round(view), 0, 255).astype(np.uint8).tobytes())
            y = gnomonic(r.scene_linear(t, None), 640, 360, 90.0, 0.0, -35.0).astype(np.float64) @ L
            if prev is not None:
                change.append(float(np.abs(y - prev).mean()))
            prev = y
    finally:
        r.close()
        ff.stdin.close()
        ff.wait()
    (OUT / f"{name}.json").write_bytes(json.dumps({"mean_abs_dY_per_frame": float(np.mean(change)), "frames": N, "t0": t0}).encode())
    print(name, round(float(np.mean(change)), 6), flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for cand in CANDS:
        for state in STATES:
            for clock in CLOCKS:
                if not (OUT / f"{cand}-{state}-{clock}.json").exists():
                    subprocess.run([sys.executable, __file__, "child", cand, state, clock], check=True, cwd=ROOT)
            a, b = OUT / f"{cand}-{state}-current.mp4", OUT / f"{cand}-{state}-keplerian.mp4"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(a), "-i", str(b), "-filter_complex", "hstack=inputs=2",
                            "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(OUT / f"{cand}-{state}-current-vs-keplerian.mp4")], check=True)
    summary = {p.stem: json.loads(p.read_text()) for p in sorted(OUT.glob("*.json")) if p.stem != "motion"}
    (OUT / "motion.json").write_bytes(json.dumps(summary, indent=1).encode())
    print(json.dumps({k: round(v["mean_abs_dY_per_frame"], 6) for k, v in summary.items()}))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "child":
        child(*sys.argv[2:5])
    else:
        main()
