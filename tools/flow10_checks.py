"""DISK-01/10 acceptance checks for the offline production renderer.

accepted     The production renderer (preset D09) reproduces the accepted iteration 09 film-clock
             stills (renders/refinements/DISK-01/09/stills/final/*-4k.png: 14 r_g with 4 samples,
             3.1 r_g with 16), and agrees with the review tool's shutter (flow09_shutter.Shutter)
             in equirectangular projection rendered now.
replay       Determinism and resumability through the CLI, each run in its own process: a segment
             rendered twice, one frame rendered alone, and a resumed segment after deleting a frame
             must be pixel-identical; sidecars must carry exact sample timestamps and the schedule.
regression   The nine legacy review presets render pixel-identically to the iteration 08 baseline
             (renders/refinements/DISK-01/08/legacy-regression), as in iterations 08 and 09.

Run from the project venv: python tools/flow10_checks.py accepted|replay|regression
"""

import argparse
from dataclasses import replace
import json
from pathlib import Path
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image

TOOLS = Path(__file__).resolve().parent
ROOT = TOOLS.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TOOLS))
from flow06_display import record  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

OUT = ROOT / "renders/refinements/DISK-01/10/checks"
STILLS = ROOT / "renders/refinements/DISK-01/09/stills/final"


def difference(a, b):
    d = np.abs(a.astype(np.int16) - b.astype(np.int16))
    return {"identical": bool(np.array_equal(a, b)), "max": int(d.max()), "pixels_differing": int((d.max(-1) > 0).sum())}


def accepted():
    from flow05_render import read_rgb
    from flow06_render import poses
    from flow09_shutter import Shutter

    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((STILLS / "manifest.json").read_text(encoding="utf-8"))
    results = {}
    every = poses()
    for key, entry in manifest.items():
        if not entry["film_clock"]:
            continue
        pose, t = every[key], entry["time"]
        shot = Shot(key, t - 1.0, t + 1.0, pose["yaw"], pose["pitch"], tuple(pose["position"]))
        config = replace(PRESETS["D09"], projection="perspective", width=entry["size"][0], height=entry["size"][1])
        r = OfflineRenderer(config, "RTX 3050")
        rgb, meta = r.render(t, shot)
        r.close()
        saved = np.asarray(Image.open(STILLS / f"{key}-4k.png").convert("RGB"))
        results[f"stills/{key}"] = {"film_seconds": t, "samples": meta["temporal_samples"],
                                    "accepted_samples": entry["samples"], **difference(rgb, saved)}
        print(key, results[f"stills/{key}"], flush=True)
    # Equirectangular, against the review shutter rendered now.
    size = (2048, 1024)
    for key in ("cut-14rg", "cut-photon"):
        pose = every[key]
        t = pose["film_seconds"]
        shot = Shot(key, t - 1.0, t + 1.0, pose["yaw"], pose["pitch"], tuple(pose["position"]))
        config = replace(PRESETS["D09"], projection="equirectangular", width=size[0], height=size[1])
        r = OfflineRenderer(config, "RTX 3050")
        rgb, meta = r.render(t, shot)
        r.close()
        s = Shutter(key, size, True, "amber35", 0.3, 4096)
        s.integrate(t, True, 60, 180, meta["temporal_samples"])
        review = read_rgb(s.frame)
        s.close()
        results[f"equirectangular/{key}"] = {"film_seconds": t, "samples": meta["temporal_samples"],
                                             **difference(rgb, review)}
        print(key, "equirectangular", results[f"equirectangular/{key}"], flush=True)
    record(OUT / "accepted.json", results)


def cli(preset, shot, frames, out, extra=()):
    command = [sys.executable, "-m", "cosmic_engine.offline", "--preset", preset, "--shot", shot,
               "--frames", str(frames[0]), str(frames[1]), "--out", str(out), "--require-renderer", "RTX 3050",
               "--set", "width=1920", "height=960", *extra]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(result.stdout.strip().splitlines()[-1])


def frames_in(folder):
    return {p.name: np.asarray(Image.open(p).convert("RGB")) for p in sorted(folder.glob("frame_*.png"))}


def replay():
    base = OUT / "replay"
    if base.exists():
        shutil.rmtree(base)
    results = {}
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    from cosmic_engine.offline import film_time_at_radius
    step = int(np.ceil((film_time_at_radius(5.0, RadialInfall(60), InfallTimeline(300)) - 1.0) * 60))
    # 14 r_g (4 samples, R3) and across the schedule's 8 -> 16 step (1 s before 5 r_g).
    for label, shot, frames in (("cut-14rg", "cut-14rg", (10885, 10891)), ("ramp-step", "ramp", (step - 3, step + 3))):
        a, b, c = base / label / "a", base / label / "b", base / label / "single"
        runs = {"a": cli("D09-S1-R3", shot, frames, a), "b": cli("D09-S1-R3", shot, frames, b)}
        middle = frames[0] + 3
        runs["single"] = cli("D09-S1-R3", shot, (middle, middle + 1), c)
        first, second, single = frames_in(a), frames_in(b), frames_in(c)
        name = f"frame_{middle:06d}.png"
        entry = {"runs": runs,
                 "replay_identical": all(np.array_equal(first[k], second[k]) for k in first) and first.keys() == second.keys(),
                 "single_frame_identical": bool(np.array_equal(first[name], single[name]))}
        (a / name).unlink()
        entry["resume"] = cli("D09-S1-R3", shot, frames, a)
        entry["resumed_identical"] = bool(np.array_equal(frames_in(a)[name], second[name]))
        entry["rerun_skips_all"] = cli("D09-S1-R3", shot, frames, a)["skipped"] == frames[1] - frames[0]
        metas = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(a.glob("frame_*.json"))]
        entry["schedule"] = [[m["frame_index"], m["temporal_samples"], len(m["field_times"] or [])] for m in metas]
        entry["timestamps_exact"] = all(m["film_seconds"] == m["frame_index"] / 60 for m in metas)
        entry["sample_times"] = {m["frame_index"]: m["sample_film_seconds"] for m in metas}
        config = json.loads((a / "config.json").read_text(encoding="utf-8"))
        entry["config_digest"] = config["digest"]
        results[label] = entry
        print(label, {k: v for k, v in entry.items() if k not in ("sample_times", "runs")}, flush=True)
    record(OUT / "replay.json", results)


def regression():
    from flow05_render import CONFIG, open_view, read_rgb
    from refinement import read_presets

    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    for key, pose in read_presets(CONFIG, []).items():
        size = (1280, 720)
        view = open_view(pose, [], size)
        frame = view.ctx.simple_framebuffer(size, components=4)
        frame.use()
        view.render_frame(size)
        prior = np.asarray(Image.open(ROOT / "renders/refinements/DISK-01/08/legacy-regression" / f"{key}.png").convert("RGB"))
        rows[key] = difference(read_rgb(frame), prior)
        rows[key]["renderer"] = view.ctx.info["GL_RENDERER"]
        frame.release()
        view.wnd.close()
        print(key, rows[key], flush=True)
    record(OUT / "legacy.json", rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=("accepted", "replay", "regression"))
    {"accepted": accepted, "replay": replay, "regression": regression}[parser.parse_args().stage]()
