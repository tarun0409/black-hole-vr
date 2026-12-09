"""LENS-01/03 native 8K (and 4K) comparisons on the production path (film clock, D09-S1-R3, yaw 0).

Configurations (section 13):
  F0           production (both lens modes off)
  lens-point   the accepted LENS-01/02 development configuration (lens-aware sky, original disk)
  disk         the corrected disk with the production sky (lens_disk = CANDIDATE)
  candidate    the corrected disk with the lens-aware sky
  candidate-strip  the same with the strip-corrected star remainder (sky mode point-strip)
and dense 8 x 8 controls (64 rays per pixel, tiled on the windows with the fixed capture tiling) of
F0, lens-point and candidate (the candidate's model in one pass, line-emission: at 1/8-pixel footprints
the second pass would flag almost nothing). Errors are 8-bit display codes (luma) against each model's own control;
the disk configuration is compared with the candidate's control in the disk windows.
Windows (512 x 256 native): the critical curve on the equator, the sky 40 px outside it, the Einstein
ring, ordinary sky 100 degrees away, the pole and the seam (geometric); the brightest disk edge and the
blue band (from F0); the two windows where the corrected disk changes the accepted lens-point image most
(disk-change) and the two where the candidate differs most from production (model-difference).
Also: the window luminance retained (scene-linear mean, S1 over control) and fine detail (high-pass
energy, S1 over control). 4K: the full frames of F0, lens-point and candidate at 3840 x 1920 with the
windows at half scale (no controls).
Run from the project venv: python tools/lens03_frames.py [state ...]   (one renderer at a time)
"""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time

import moderngl
import numpy as np
from PIL import Image, ImageDraw

from lens02_capture import tiles
from lens02_frames import CROP, H, LUMA, W, crop, states, windows, worst
from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import FLAG_UNIT, PRESETS, OfflineRenderer, Shot  # noqa: E402

OUT = ROOT / "renders/refinements/LENS-01/03/frames"
CANDIDATE = "line-emission-x"
BASE = PRESETS["D09-S1-R3"]
CONFIGS = {
    "F0": BASE,
    "lens-point": replace(BASE, lens_footprint="point"),
    "disk": replace(BASE, lens_disk=CANDIDATE),
    "candidate": replace(BASE, lens_footprint="point", lens_disk=CANDIDATE),
    "candidate-strip": replace(BASE, lens_footprint="point-strip", lens_disk=CANDIDATE),
}
CONTROLS = {"F0": "F0-8x8", "lens-point": "lens-point-8x8", "candidate": "candidate-8x8", "disk": "candidate-8x8",
            "candidate-strip": "candidate-8x8"}
SHEET = ("F0", "F0-8x8", "lens-point", "lens-point-8x8", "disk", "candidate", "candidate-8x8")
SCRIPT = __file__   # the script a child process runs (a wrapper with other configurations sets its own)


def config(key, dense=False):
    cfg = CONFIGS[key]
    if dense:
        cfg = replace(cfg, spatial_samples=8)
        if key == "candidate":
            # The dense control of the candidate's model: 64 single-pass samples per pixel. At 1/8-pixel
            # footprints the second pass would flag almost nothing.
            cfg = replace(cfg, lens_disk="line-emission")
    return cfg


def render(key, t, shot, rects=None, size=(W, H), dense=False):
    """Render in a fresh process (VRAM released between renders; three driver resets occurred when one
    process created a dozen 8K renderers in turn). Returns (rgb, scene-linear luminance, timing)."""
    with tempfile.TemporaryDirectory() as tmp:
        spec = Path(tmp) / "spec.json"
        out = Path(tmp) / "out.npz"
        spec.write_text(json.dumps(dict(key=key, t=t, shot=[shot.name, shot.start, shot.end], rects=rects,
                                        size=list(size), dense=dense)))
        subprocess.run([sys.executable, "-u", SCRIPT, "--one", str(spec), str(out)], check=True,
                       cwd=Path(__file__).parent, stdout=subprocess.DEVNULL)
        with np.load(out) as data:   # closed before the folder is removed (Windows locks open files)
            return data["rgb"], data["linear"], json.loads(str(data["timing"]))   # linear kept as float16


def render_here(spec_path, out_path):
    s = json.loads(Path(spec_path).read_text())
    shot = Shot(s["shot"][0], s["shot"][1], s["shot"][2], 0.0, 0.0)
    rgb, linear, timing = _render(config(s["key"], s["dense"]), s["t"], shot, s["rects"], tuple(s["size"]))
    np.savez(out_path, rgb=rgb, linear=linear.astype(np.float16), timing=json.dumps(timing))


def _render(cfg, t, shot, rects=None, size=(W, H)):
    r = OfflineRenderer(replace(cfg, width=size[0], height=size[1], projection="equirectangular"), "RTX 3050", profile=True)
    try:
        if rects is not None:
            def draw_region():
                # The fixed capture tiling (target cleared first), with both passes of a two-pass mode.
                program = r.view.program
                r.scene.scissor = None
                r.scene.clear()
                passes = [(r.scene, None)] if r.flags is None else [(r.scene_flags, 0), (r.scene, 1)]
                for target, number in passes:
                    target.use()
                    if number is not None:
                        program["lens_pass"].value = number
                        if number == 1:
                            r.flags.use(location=FLAG_UNIT)
                            program["lens_flags"].value = FLAG_UNIT
                        else:
                            r.no_flags.use(location=FLAG_UNIT)
                    for rect in rects:
                        target.scissor = tuple(rect)
                        r.view.triangle.render(mode=moderngl.TRIANGLES, vertices=3)
                        r.ctx.finish()
                    target.scissor = None
                if r.flags is not None:
                    program["lens_pass"].value = 0
            r._scene_pass = draw_region
        else:
            r.render(t - 1 / 60, shot)    # warm-up
        began = time.perf_counter()
        rgb, meta = r.render(t, shot)
        elapsed = time.perf_counter() - began
        linear = r.scene_linear(t, shot) @ LUMA
        return rgb, linear, dict(frame_s=elapsed, scene_s=meta["timing"]["scene_s"], samples=meta["temporal_samples"],
                                 renderer=meta["renderer"], radius=meta["sample_states"][0]["observer_radius"])
    finally:
        r.close()


def highpass(x):
    p = np.pad(x, 1, mode="edge")
    return x - sum(p[i:i + x.shape[0], j:j + x.shape[1]] for i in range(3) for j in range(3)) / 9.0


def run(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "frames.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    for name in names:
        t = states()[name]
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        images, linear, timing = {}, {}, {}
        for key in CONFIGS:
            images[key], linear[key], timing[key] = render(key, t, shot)
            print(name, key, f"{timing[key]['frame_s']:.1f} s", flush=True)
        radius = timing["F0"]["radius"]
        boxes = windows(radius)
        boxes["pole"] = (W // 2, CROP[1] // 2)
        boxes["seam"] = (CROP[0] // 2, H // 2)
        f0 = images["F0"].astype(np.int16)
        r, b = f0[..., 0], f0[..., 2]
        boxes["disk-edge"] = worst(np.abs(np.diff(r, axis=0, prepend=r[:1])) * (r > b + 15), 1)[0]
        boxes["blue-band"] = worst(np.maximum(b - r, 0) * (b > 30), 1)[0]
        change = np.abs(images["candidate"].astype(np.int16) - images["lens-point"]) @ LUMA
        boxes.update({f"disk-change-{i + 1}": xy for i, xy in enumerate(worst(change))})
        model = np.abs(images["candidate"].astype(np.int16) - images["F0"]) @ LUMA
        boxes.update({f"model-difference-{i + 1}": xy for i, xy in enumerate(worst(model))})
        boxes = {k: (int(x), int(y)) for k, (x, y) in boxes.items()}
        rects = tiles(boxes)
        for key in ("F0", "lens-point", "candidate"):
            control = f"{key}-8x8"
            images[control], linear[control], timing[control] = render(key, t, shot, rects, dense=True)
            print(name, control, f"{timing[control]['frame_s']:.1f} s", flush=True)
        entry = dict(t=t, radius=radius, windows=boxes, timing=timing, errors={}, retained={}, detail={},
                     changed_fraction_candidate_vs_lens_point=float((change > 0.5).mean()))
        strip = np.abs(images["candidate-strip"].astype(np.int16) - images["candidate"]) @ LUMA
        entry["strip_vs_candidate"] = dict(changed_fraction=float((strip > 0.5).mean()),
                                           codes_p99_max=[float(np.percentile(strip, 99)), float(strip.max())],
                                           linear_mean_ratio=float(linear["candidate-strip"].mean(dtype=np.float64)
                                                                   / linear["candidate"].mean(dtype=np.float64)))
        for key, control in CONTROLS.items():
            for label, centre in boxes.items():
                a, _ = crop(images[key], centre)
                c, _ = crop(images[control], centre)
                err = np.abs(a.astype(np.int16) - c) @ LUMA
                entry["errors"].setdefault(key, {})[label] = [float(v) for v in np.percentile(err, (50, 95, 99, 100))]
                la, _ = crop(linear[key], centre)
                lc, _ = crop(linear[control], centre)
                entry["retained"].setdefault(key, {})[label] = float(la.mean(dtype=np.float64) / max(lc.mean(dtype=np.float64), 1e-12))
                ha, hc = highpass(a @ LUMA), highpass(c @ LUMA)
                entry["detail"].setdefault(key, {})[label] = float((ha ** 2).sum() / max((hc ** 2).sum(), 1e-12))
        sheet = Image.new("RGB", (len(SHEET) * CROP[0], len(boxes) * (CROP[1] + 20)), (18, 20, 23))
        pen = ImageDraw.Draw(sheet)
        for i, (label, centre) in enumerate(boxes.items()):
            y = i * (CROP[1] + 20)
            for j, key in enumerate(SHEET):
                part, (x0, y0) = crop(images[key], centre)
                sheet.paste(Image.fromarray(np.ascontiguousarray(part)), (j * CROP[0], y + 20))
                pen.text((j * CROP[0] + 6, y + 4), f"{name} {label} ({x0},{y0}) | {key}", fill="white")
        sheet.save(OUT / f"{name}-crops.png")
        for key in ("F0", "lens-point", "candidate"):
            Image.fromarray(images[key]).resize((1920, 960), Image.Resampling.LANCZOS).save(OUT / f"{name}-{key}-1920.jpg", quality=92)
        del images, linear
        # 4K: full frames, windows at half scale.
        k4 = {}
        for key in ("F0", "lens-point", "candidate"):
            k4[key], _, info = render(key, t, shot, size=(W // 2, H // 2))
            entry.setdefault("timing_4k", {})[key] = info
        sheet = Image.new("RGB", (3 * 256, len(boxes) * (128 + 16)), (18, 20, 23))
        pen = ImageDraw.Draw(sheet)
        for i, (label, (x, y)) in enumerate(boxes.items()):
            for j, key in enumerate(("F0", "lens-point", "candidate")):
                x0 = int(np.clip(x // 2 - 128, 0, W // 2 - 256))
                y0 = int(np.clip(y // 2 - 64, 0, H // 2 - 128))
                sheet.paste(Image.fromarray(np.ascontiguousarray(k4[key][y0:y0 + 128, x0:x0 + 256])), (j * 256, i * 144 + 16))
                pen.text((j * 256 + 4, i * 144 + 2), f"4K {name} {label} | {key}", fill="white")
        sheet.save(OUT / f"{name}-crops-4k.png")
        results[name] = entry
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(results, indent=1, allow_nan=False))
        temp.replace(path)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--one"]:
        render_here(sys.argv[2], sys.argv[3])
    else:
        run(sys.argv[1:] or list(states()))
