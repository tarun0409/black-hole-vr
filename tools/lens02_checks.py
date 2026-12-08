"""LENS-01/02 regression and VR-compatibility checks on the RTX 3050.

regression   The nine legacy presets and the accepted D09 stills (DISK-01/10 checks, rerun here).
baseline     D09-S1-R3 with the new mode off, through the offline CLI, against the archived DISK-01/10
             frame 10888 (cut-14rg): must be pixel-identical.
replay       The lens point mode through the CLI: two runs, a single frame and a resumed segment must
             all be pixel-identical (determinism, resumability), and the digest must differ from F0's.
seam         Equirectangular wrapping in the lens point mode: frames at yaw 0 and 180 degrees, one rolled
             by half the width, compared over the whole frame and the 8 columns around the seam.
Run from the project venv: python tools/lens02_checks.py [stage ...]
"""
from dataclasses import replace
import json
import shutil
import sys

import numpy as np
from PIL import Image

from lens02_gpu import OUT, ROOT

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import flow10_checks  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

CHECKS = OUT / "checks"
ARCHIVE = ROOT / "renders/refinements/DISK-01/10/checks/replay/cut-14rg/single/frame_010888.png"


def record(name, data):
    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / f"{name}.json").write_text(json.dumps(data, indent=1))
    print(name, json.dumps(data)[:600], flush=True)


def regression():
    flow10_checks.OUT = CHECKS
    flow10_checks.regression()
    flow10_checks.accepted()


def baseline():
    out = CHECKS / "baseline"
    shutil.rmtree(out, ignore_errors=True)
    run = flow10_checks.cli("D09-S1-R3", "cut-14rg", (10888, 10889), out)
    a = np.asarray(Image.open(out / "frame_010888.png").convert("RGB"))
    b = np.asarray(Image.open(ARCHIVE).convert("RGB"))
    record("baseline", dict(run=run, identical_to_disk01_10=bool(np.array_equal(a, b)),
                            max_difference=int(np.abs(a.astype(int) - b).max())))


def replay():
    base = CHECKS / "replay"
    shutil.rmtree(base, ignore_errors=True)
    frames = (10885, 10891)
    extra = ("lens_footprint=point",)
    a, b, c = base / "a", base / "b", base / "single"
    runs = {"a": flow10_checks.cli("D09-S1-R3", "cut-14rg", frames, a, extra),
            "b": flow10_checks.cli("D09-S1-R3", "cut-14rg", frames, b, extra),
            "single": flow10_checks.cli("D09-S1-R3", "cut-14rg", (10888, 10889), c, extra)}
    first, second, single = (flow10_checks.frames_in(x) for x in (a, b, c))
    name = "frame_010888.png"
    entry = dict(replay_identical=all(np.array_equal(first[k], second[k]) for k in first) and first.keys() == second.keys(),
                 single_frame_identical=bool(np.array_equal(first[name], single[name])))
    (a / name).unlink()
    flow10_checks.cli("D09-S1-R3", "cut-14rg", frames, a, extra)
    entry["resumed_identical"] = bool(np.array_equal(flow10_checks.frames_in(a)[name], second[name]))
    lens_digest = json.loads((a / "config.json").read_text())["digest"]
    entry["digest"] = lens_digest
    entry["digest_differs_from_production"] = lens_digest != PRESETS["D09-S1-R3"].digest()
    entry["changed_pixels_vs_production_frame"] = None
    production = CHECKS / "baseline" / name
    if production.exists():
        p = np.asarray(Image.open(production).convert("RGB"))
        entry["changed_pixels_vs_production_frame"] = float((np.abs(p.astype(int) - second[name]).max(-1) > 0).mean())
    record("replay", entry)


def seam():
    cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=512, lens_footprint="point")
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        a, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 0.0, 0.0))
        b, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 180.0, 0.0))
    finally:
        r.close()
    diff = np.abs(a.astype(int) - np.roll(b, 512, axis=1))
    record("seam", dict(whole_frame_codes_p50_p99_max=np.percentile(diff, [50, 99, 100]).tolist(),
                        seam_8_columns_codes_p50_p99_max=np.percentile(diff[:, np.r_[0:4, 1020:1024]], [50, 99, 100]).tolist()))


if __name__ == "__main__":
    stages = {"regression": regression, "baseline": baseline, "replay": replay, "seam": seam}
    for name in sys.argv[1:] or stages:
        stages[name]()
