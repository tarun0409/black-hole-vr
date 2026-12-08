"""DISK-01/09 final comparison: the recommended configuration with shutter integration, beside
every required control, at matched poses and times.

Controls (stills/ from flow09.py): legacy Phase 5, V7, original O, corrected O-fast (wide
search, Cr), corrected O-B (wide search, Cr), BE40-T4, E30 (corrected O-BE, f = 0.30, P3),
P35 (the same with the 35% ember blend). Final: P35 with a 60 FPS, 180° shutter, 4 midpoint
samples, 16 in the strong-field pose (cut-photon). Diagnostic poses integrate disk time at a
fixed camera; film poses integrate the film clock, camera position and orientation.

schedule  the film's observer radius and camera turn rate against film time, and the
          deterministic sample schedule proposed from the convergence study.

Run from the project venv (from tools/): python flow09_final.py stills|sheets|schedule
"""

import json
import sys

import numpy as np
from PIL import Image

from flow09 import OUT
from flow09_shutter import Shutter
from flow05_render import read_rgb
from flow06_display import record, sheet
from flow06_render import cut, poses
from flow07_render import native_box

VIEWS = ("close-disk", "face-on", "distant", "intermediate", "cut-14rg", "cut-photon")
CONTROLS = ("legacy", "V7", "O", "wide-O", "wide-B", "BE40-T4", "E30", "amber35", "final")
LABELS = {"legacy": "Legacy Phase 5", "V7": "V7", "O": "O (iteration 07)", "wide-O": "O-fast, wide search, Cr",
          "wide-B": "O-B, wide search, Cr", "BE40-T4": "BE40-T4 (iteration 08)", "E30": "O-BE wide, f=0.30, P3",
          "amber35": "O-BE wide, f=0.30, P35", "final": "Final: P35 + 60 FPS 180° shutter"}


def samples_for(key):
    return 16 if key == "cut-photon" else 4


def stills():
    folder = OUT / "stills" / "final"
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for key in VIEWS:
        size = (3840, 2160)
        s = Shutter(key, size, False, "amber35", .3, 4096)
        film = key.startswith("cut-")
        t = s.pose["film_seconds"] if film else s.pose["shader_time"]
        n = samples_for(key)
        s.integrate(t, film, 60, 180, n)
        image = Image.fromarray(read_rgb(s.frame))
        image.save(folder / f"{key}-4k.png")
        image.resize((1280, 720), Image.Resampling.LANCZOS).save(folder / f"{key}-720p.png")
        image.crop(native_box(key, size)).save(folder / f"{key}-native.png")
        manifest[key] = {"film_clock": film, "time": t, "fps": 60, "shutter_deg": 180, "samples": n,
                         "renderer": s.ctx.info["GL_RENDERER"], "size": size}
        s.close()
        print("final", key, flush=True)
    record(folder / "manifest.json", manifest)


def sheets():
    for tag, width in (("native", 400), ("720p", 400)):
        entries = []
        for key in VIEWS:
            for name in CONTROLS:
                path = OUT / "stills" / name / f"{key}-{tag}.png"
                if path.exists():
                    entries.append((f"{LABELS[name]} | {key}", Image.open(path)))
        sheet(OUT / f"final-controls-{tag}.jpg", entries, columns=len(CONTROLS), width=width)


def schedule():
    """Observer radius along the film (the camera direction is fixed per preset), and the proposed
    deterministic sample schedule from the convergence study."""
    times = np.arange(0.0, 300.01, 0.5)
    radius = np.array([float(cut(float(t))["observer_radius"]) for t in times])
    disk = np.array([float(cut(float(t))["shader_time"]) for t in times])
    rate = np.gradient(radius, times)
    strong = times[radius < 5.0]
    result = {"t": times.tolist(), "observer_radius": radius.tolist(), "radius_rate_rg_per_s": rate.tolist(),
              "disk_seconds_per_video_second": np.gradient(disk, times).tolist(),
              "strong_field_start_s": float(strong.min()) if len(strong) else None,
              "strong_field_end_s": float(strong.max()) if len(strong) else None,
              "frames_at_60fps_below_5rg": int(len(strong) * 0.5 * 60),
              "proposal": "4 samples (60 FPS, 180°) while r > 5 r_g; 16 while r < 5 r_g, ramped 4 -> 8 -> 16 over "
                          "2 s each side so the residual integration noise changes gradually"}
    record(OUT / "convergence" / "schedule.json", result)
    print({k: v for k, v in result.items() if not isinstance(v, list)})




def bundle():
    """The compact independent-review ZIP."""
    import zipfile
    root = OUT
    files = ["final-controls-native.jpg", "final-controls-720p.jpg", "shares.jpg", "material-motion.mp4",
             "cores.json", "legacy.json"]
    files += [p.name for p in sorted(root.glob("V7-*-native.jpg"))] + [p.name for p in sorted(root.glob("warm-*.jpg"))]
    for folder in ("coverage", "flux", "convergence", "tracks", "timing"):
        files += [f"{folder}/{p.name}" for p in sorted((root / folder).glob("*.json"))]
    files += [f"spatial/{p.name}" for p in sorted((root / "spatial").glob("*")) if p.suffix in (".json", ".jpg", ".png")]
    files += ["fields/intermittent.json"] + [f"fields/{p.parent.name}/metrics.json" for p in sorted((root / "fields").glob("*/metrics.json"))]
    files += [f"motion/{p.name}" for p in sorted((root / "motion").glob("*.mp4"))]
    files += [f"motion/{p.name}" for p in sorted((root / "motion").glob("*.json"))]
    files += [f"spherical/{p.name}" for p in sorted((root / "spherical").glob("*.mp4")) if p.name != "headset-source.mp4"]
    files += [f"spherical/{p.name}" for p in sorted((root / "spherical").glob("*-[48].jpg"))]
    files += ["spherical/cut-14rg-amber35-0.3-60-180-4-0.jpg", "spherical/cut-photon-amber35-0.3-60-180-16-0.jpg"]
    archive = root / "independent-review.zip"
    missing = []
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(root / "review-bundle" / "README.md", "README.md")
        z.write(root.parent.parent.parent.parent / "docs" / "DISK-01-09.md", "DISK-01-09.md")
        for name in dict.fromkeys(files):
            path = root / name
            if path.exists():
                z.write(path, name)
            else:
                missing.append(name)
        for name in CONTROLS:
            for key in VIEWS:
                path = root / "stills" / name / f"{key}-native.png"
                if path.exists() and name in ("O", "wide-B", "BE40-T4", "amber35", "final"):
                    z.write(path, f"native/{name}/{key}.png")
    count = len(zipfile.ZipFile(archive).namelist())
    print(f"{archive} {archive.stat().st_size / 2 ** 20:.1f} MiB, {count} files; missing {missing}")


if __name__ == "__main__":
    {"stills": stills, "sheets": sheets, "schedule": schedule, "bundle": bundle}[sys.argv[1]]()
