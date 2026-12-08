"""LENS-01/03 reference-based sampling flicker on the film clock (DISK-01/10 metric), section 14.

E_t = I_t - R_t and flicker_t = |E_t - E_(t-1)|, in 8-bit display luminance, for 30 consecutive
60 FPS frames at 1920 x 1080 perspective with the production shutter (4 -> 8 -> 16 samples) and S1.
Each model against its own 6 x 6 supersampled control (36 rays per pixel):
  lens-point       the accepted LENS-01/02 configuration       control lens-point 6 x 6
  line-emission    the corrected disk, one pass                 control candidate 6 x 6
  candidate        the corrected disk with two-pass (line-emission-x)   control candidate 6 x 6
The candidate's control is its model in one pass (line-emission) at 6 x 6: at 1/6-pixel footprints the
second pass would flag almost nothing.
Disk and background are separated with a mask from a render whose disk emission is off (the disk then
occludes but adds nothing; single-pass line-emission coverage): a pixel is disk where the candidate's
control exceeds that render by more than 2 codes on average.
Linear/nonlinear switching: the candidate's flicker against line-emission's, overall and on the disk.
Views: 14 r_g, strong field, photon sphere, horizon crossing, interior (late).
Run from the project venv: python tools/lens03_flicker.py [view ...]
"""
from dataclasses import replace
import json
import sys

import numpy as np
from PIL import Image

import lens02_flicker
from lens02_flicker import BASE, sequence, shots, stats
from lens02_gpu import ROOT

OUT = ROOT / "renders/refinements/LENS-01/03/flicker"
FRAMES = 30   # LENS-01/02 used 60; the two-pass candidate and its 6 x 6 control cost several times more
lens02_flicker.FRAMES = FRAMES
CANDIDATE = "line-emission-x"
CONFIGS = {
    "lens-point": replace(BASE, lens_footprint="point"),
    "line-emission": replace(BASE, lens_footprint="point", lens_disk="line-emission"),
    "candidate": replace(BASE, lens_footprint="point", lens_disk=CANDIDATE),
    "lens-point-6x6": replace(BASE, lens_footprint="point", spatial_samples=6),
    "candidate-6x6": replace(BASE, lens_footprint="point", lens_disk="line-emission", spatial_samples=6),
    "sky-only": replace(BASE, lens_footprint="point", lens_disk="line-emission", disk_luminosity=0.0),
}
CONTROL = {"lens-point": "lens-point-6x6", "line-emission": "candidate-6x6", "candidate": "candidate-6x6"}


def run(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "flicker.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    for view, shot in shots().items():
        if names and view not in names:
            continue
        start = shot.start + 0.25
        data, middle = {}, {}
        for key, cfg in CONFIGS.items():
            data[key], middle[key] = sequence(cfg, shot, start)
            print(view, key, "rendered", flush=True)
        disk = (data["candidate-6x6"].astype(np.float32) - data["sky-only"].astype(np.float32)).mean(0) > 2.0
        entry = dict(start=start, frames=FRAMES, disk_pixel_share=float(disk.mean()))
        for key, control in CONTROL.items():
            reference = data[control].astype(np.float32)
            error = data[key].astype(np.float32) - reference
            flicker = np.abs(np.diff(error, axis=0))
            entry[key] = dict(reference=control, error=stats(np.abs(error)), flicker=stats(flicker),
                              flicker_disk=stats(flicker[:, disk]), flicker_background=stats(flicker[:, ~disk]),
                              reference_motion=stats(np.abs(np.diff(reference, axis=0))))
            entry[key]["flicker"]["max"] = float(flicker.max())
            entry[key]["flicker_disk"]["max"] = float(flicker[:, disk].max()) if disk.any() else 0.0
            Image.fromarray(np.uint8(np.clip(flicker.mean(0) * 8, 0, 255))).save(OUT / f"{view}-{key}-flicker-x8.png")
            Image.fromarray(middle[key]).save(OUT / f"{view}-{key}.png")
        Image.fromarray(np.uint8(disk) * 255).save(OUT / f"{view}-disk-mask.png")
        for key in ("lens-point-6x6", "candidate-6x6"):
            Image.fromarray(middle[key]).save(OUT / f"{view}-{key}.png")
        results[view] = entry
        path.write_text(json.dumps(results, indent=1))
        print(view, {k: (round(entry[k]["flicker"]["mean"], 3), round(entry[k]["flicker"]["p99"], 2),
                         round(entry[k]["flicker"]["p999"], 2), round(entry[k]["flicker_disk"]["p999"], 2)) for k in CONTROL}, flush=True)
        del data


if __name__ == "__main__":
    run(sys.argv[1:])
