"""SKY-01/01 section 19: the background through the black hole, S0 against SKY-01, along the film.

Economical configuration (D09-S1-R3, point-strip + line-emission-exact), shutter 0, exact field. For each state
(60, 30, 14, 4.9 r_g, photon-sphere vicinity, horizon, 1 r_g, film end):
  equirect     2048 x 1024 frames, S0 and SKY-01 (normal view, frequency factors on)
  geometry     SKY-01 sky alone (ring view "sky") with frequency factors off (sky01-geo): the lensing geometry
  views        60-degree perspective views forward (toward the hole), lateral (yaw 90) and rear (yaw 180), SKY-01
  solo         the images of one bright catalogue star (the brightest within 25 degrees of the hole's direction),
               stars-only, geometry only: its primary and secondary images
Native 8K crops (7680 x 3840, a 960 x 540 window around the shadow) at 14 r_g, the photon-sphere vicinity and the
horizon, S0 and SKY-01.
Run from the project venv: python tools/sky01_lensed.py [state ...]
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
OUT = ROOT / "renders/refinements/SKY-01/01/lensed"
STATES = ("distant", "intermediate", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior", "end")


def film_time(name):
    from lens02_frames import states
    if name == "end":
        return 300.0
    if name == "intermediate":
        from cosmic_engine.offline import InfallTimeline, RadialInfall, film_time_at_radius
        return film_time_at_radius(30.0, RadialInfall(60.0), InfallTimeline(300.0))
    return states()[name]


def solo_index():
    from cosmic_engine import sky_catalogue as SC
    a = SC.build()
    rec = a.pos.reshape(-1, 4)
    near = rec[:, :3] @ np.array([0.0, 0.0, -1.0]) > np.cos(np.radians(25.0))
    idx = np.nonzero(near)[0]
    return int(idx[np.argmax(rec[idx, 3])])


def render(name, tag, sky, view, width, height, projection, yaw, out, solo=-1):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = film_time(name)
    cfg = replace(PRESETS["D09-S1-R3"], width=width, height=height, projection=projection, fov=60.0, lens_footprint="point-strip",
                  lens_disk="line-emission-exact", sky_model=sky, shutter_degrees=0.0, field_reuse="exact", ring_view=view)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        if solo >= 0:
            r.view.sky.solo = solo
        shot = Shot(name, t - 1.0, t + 1.0, yaw, 0.0)
        rgb, meta = r.render(t, shot)
        if out.endswith(".npy"):
            np.save(out, r.scene_linear(t, shot)[::-1])
        else:
            Image.fromarray(rgb).save(out, quality=92)
        print(tag, f"{meta['timing']['scene_s']:.2f}s", flush=True)
    finally:
        r.close()


def run(*args):
    subprocess.run([sys.executable, __file__, "--render", *map(str, args)], check=True)


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    solo = solo_index()
    (OUT / "solo.json").write_text(json.dumps(dict(record=solo)))
    for name in names or STATES:
        jobs = [(f"{name}-s0", "s0", "off", 2048, 1024, "equirectangular", 0.0, f"{name}-s0.jpg"),
                (f"{name}-sky01", "sky01", "off", 2048, 1024, "equirectangular", 0.0, f"{name}-sky01.jpg"),
                (f"{name}-sky01-geometry", "sky01-geo", "sky", 2048, 1024, "equirectangular", 0.0, f"{name}-sky01-geometry.jpg"),
                (f"{name}-forward", "sky01", "off", 1024, 1024, "perspective", 0.0, f"{name}-forward.jpg"),
                (f"{name}-lateral", "sky01", "off", 1024, 1024, "perspective", 90.0, f"{name}-lateral.jpg"),
                (f"{name}-rear", "sky01", "off", 1024, 1024, "perspective", 180.0, f"{name}-rear.jpg")]
        for job in jobs:
            if not (OUT / job[-1]).exists():
                run(name, job[0], job[1], job[2], job[3], job[4], job[5], job[6], OUT / job[-1])
        if not (OUT / f"{name}-solo.npy").exists():
            run(name, f"{name}-solo", "sky01-geo", "stars", 2048, 1024, "equirectangular", 0.0, OUT / f"{name}-solo.npy", solo)
        if name in ("cut-14rg", "photon-sphere", "horizon"):
            for sky in ("s0", "sky01"):
                p = OUT / f"{name}-{sky}-8k.npy"
                if not (OUT / f"{name}-{sky}-8k-crop.png").exists():
                    run(name, f"{name}-{sky}-8k", sky, "off", 7680, 3840, "equirectangular", 0.0, OUT / f"{name}-{sky}-8k.jpg")
                    full = np.asarray(Image.open(OUT / f"{name}-{sky}-8k.jpg"))
                    full[1920 - 270:1920 + 270, 3840 - 480:3840 + 480].copy()
                    Image.fromarray(full[1920 - 270:1920 + 270, 3840 - 480:3840 + 480]).save(OUT / f"{name}-{sky}-8k-crop.png")
                    (OUT / f"{name}-{sky}-8k.jpg").unlink()
        # The solo star's images: bright local maxima of its stars-only view.
        img = np.load(OUT / f"{name}-solo.npy") @ np.array([0.2126, 0.7152, 0.0722])
        peak = img.max()
        ys, xs = np.nonzero(img > 0.05 * peak)
        lum8 = (np.clip(img / max(peak, 1e-30), 0, 1) ** 0.25 * 255).astype(np.uint8)
        Image.fromarray(lum8).save(OUT / f"{name}-solo.png")
        print(name, "solo images: pixels above 5% of peak", len(ys), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        a = sys.argv[2:]
        render(a[0], a[1], a[2], a[3], int(a[4]), int(a[5]), a[6], float(a[7]), a[8], int(a[9]) if len(a) > 9 else -1)
    else:
        main(sys.argv[1:])
