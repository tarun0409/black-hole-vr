"""SKY-01/01 section 15 (motion samples): S0 against SKY-01 on the film clock, side by side.

Economical configuration (D09-S1-R3, point-strip + line-emission-exact) at the production shutter and temporal
schedule, perspective 960 x 540 per side, 60 FPS on the film clock:
  approach-forward   3 s from 14 r_g, looking at the hole (lensed background sliding past the shadow)
  strong-rear        3 s at the photon-sphere vicinity, looking away from the hole (aberration of the whole sky)
Frames are rendered by one renderer per sky (assets and tables are reused); H.264 CRF 14 (tools/video.py).
Run from the project venv: python tools/sky01_clips.py [clip ...]
"""
from dataclasses import replace
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/01/motion"
CLIPS = {"approach-forward": ("cut-14rg", 0.0), "strong-rear": ("photon-sphere", 180.0)}
SECONDS, FPS, W, H = 3.0, 60, 960, 540


def frames(clip, sky):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from lens02_frames import states
    name, yaw = CLIPS[clip]
    t0 = states()[name]
    cfg = replace(PRESETS["D09-S1-R3"], width=W, height=H, projection="perspective", fov=75.0, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model=sky)
    r = OfflineRenderer(cfg, "RTX 3050")
    folder = OUT / f"{clip}-{sky}"
    folder.mkdir(parents=True, exist_ok=True)
    try:
        shot = Shot(clip, t0 - 1.0, t0 + SECONDS + 1.0, yaw, 0.0)
        for k in range(int(SECONDS * FPS)):
            path = folder / f"{k:04d}.png"
            if path.exists():
                continue
            rgb, meta = r.render(t0 + k / FPS, shot)
            Image.fromarray(rgb).save(path)
            if k % 30 == 0:
                print(clip, sky, k, f"{meta['timing']['scene_s']:.2f}s", flush=True)
    finally:
        r.close()


def main(clips):
    from video import Mp4Writer
    OUT.mkdir(parents=True, exist_ok=True)
    info = {}
    for clip in clips or CLIPS:
        for sky in ("s0", "sky01"):
            subprocess.run([sys.executable, __file__, "--frames", clip, sky], check=True)
        writer = Mp4Writer(OUT / f"{clip}.mp4", (2 * W + 8, H), FPS)
        for k in range(int(SECONDS * FPS)):
            a = np.asarray(Image.open(OUT / f"{clip}-s0" / f"{k:04d}.png"))
            b = np.asarray(Image.open(OUT / f"{clip}-sky01" / f"{k:04d}.png"))
            writer.write(Image.fromarray(np.concatenate([a, np.full((H, 8, 3), 40, np.uint8), b], 1)))
        info[clip] = writer.close()
        print(clip, info[clip], flush=True)
    (OUT / "clips.json").write_text(json.dumps(info, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--frames":
        frames(sys.argv[2], sys.argv[3])
    else:
        main(sys.argv[1:])
