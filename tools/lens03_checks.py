"""LENS-01/03 regression, determinism and VR-compatibility checks on the RTX 3050.

regression   The nine legacy presets and the accepted D09 stills (DISK-01/10 checks, rerun here).
baseline     D09-S1-R3 with both lens modes off, through the offline CLI, against the archived
             DISK-01/10 frame 10888 (cut-14rg): must be pixel-identical.
lens-point   The accepted LENS-01/02 development configuration (lens_footprint=point, lens_disk off)
             against the archived LENS-01/02 replay frame 10888: must be pixel-identical.
replay       The candidate (point sky and the candidate disk mode) through the CLI: two runs, a single
             frame and a resumed segment must be pixel-identical; its digest must differ.
seam         Equirectangular wrapping with the candidate: yaw 0 and 180 degrees, one rolled by half the
             width, over the whole frame and the 8 columns around the seam.
Run from the project venv: python tools/lens03_checks.py [stage ...]
"""
from dataclasses import replace
import json
import shutil
import sys

import numpy as np
from PIL import Image

from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import flow10_checks  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

CHECKS = ROOT / "renders/refinements/LENS-01/03/checks"
DISK10 = ROOT / "renders/refinements/DISK-01/10/checks/replay/cut-14rg/single/frame_010888.png"
LENS02 = ROOT / "renders/refinements/LENS-01/02/checks/replay/single/frame_010888.png"
CANDIDATE = ("lens_footprint=point", "lens_disk=line-emission-x")
NAME = "frame_010888.png"


def record(name, data):
    CHECKS.mkdir(parents=True, exist_ok=True)
    (CHECKS / f"{name}.json").write_text(json.dumps(data, indent=1))
    print(name, json.dumps(data)[:600], flush=True)


def compare(folder, archive):
    a = np.asarray(Image.open(folder / NAME).convert("RGB")).astype(int)
    b = np.asarray(Image.open(archive).convert("RGB")).astype(int)
    return dict(identical=bool(np.array_equal(a, b)), max_difference=int(np.abs(a - b).max()),
                pixels_differing=int((np.abs(a - b).max(-1) > 0).sum()))


def regression():
    flow10_checks.OUT = CHECKS
    flow10_checks.regression()
    flow10_checks.accepted()


def baseline():
    out = CHECKS / "baseline"
    shutil.rmtree(out, ignore_errors=True)
    run = flow10_checks.cli("D09-S1-R3", "cut-14rg", (10888, 10889), out)
    record("baseline", dict(run=run, against="DISK-01/10 frame 10888", **compare(out, DISK10)))


def lens_point():
    out = CHECKS / "lens-point"
    shutil.rmtree(out, ignore_errors=True)
    run = flow10_checks.cli("D09-S1-R3", "cut-14rg", (10888, 10889), out, ("lens_footprint=point",))
    record("lens-point", dict(run=run, against="LENS-01/02 replay frame 10888", **compare(out, LENS02)))


def replay():
    base = CHECKS / "replay"
    shutil.rmtree(base, ignore_errors=True)
    frames = (10885, 10891)
    a, b, c = base / "a", base / "b", base / "single"
    runs = {"a": flow10_checks.cli("D09-S1-R3", "cut-14rg", frames, a, CANDIDATE),
            "b": flow10_checks.cli("D09-S1-R3", "cut-14rg", frames, b, CANDIDATE),
            "single": flow10_checks.cli("D09-S1-R3", "cut-14rg", (10888, 10889), c, CANDIDATE)}
    first, second, single = (flow10_checks.frames_in(x) for x in (a, b, c))
    entry = dict(candidate=CANDIDATE,
                 replay_identical=all(np.array_equal(first[k], second[k]) for k in first) and first.keys() == second.keys(),
                 single_frame_identical=bool(np.array_equal(first[NAME], single[NAME])))
    (a / NAME).unlink()
    flow10_checks.cli("D09-S1-R3", "cut-14rg", frames, a, CANDIDATE)
    entry["resumed_identical"] = bool(np.array_equal(flow10_checks.frames_in(a)[NAME], second[NAME]))
    digest = json.loads((a / "config.json").read_text())["digest"]
    entry["digest"] = digest
    entry["digest_differs_from_lens_point"] = digest != replace(PRESETS["D09-S1-R3"], lens_footprint="point").digest()
    entry["wall_s"] = {k: v.get("wall_s") for k, v in runs.items()}
    point = CHECKS / "lens-point" / NAME
    if point.exists():
        p = np.asarray(Image.open(point).convert("RGB")).astype(int)
        entry["changed_pixels_vs_lens_point_frame"] = float((np.abs(p - second[NAME]).max(-1) > 0).mean())
    record("replay", entry)


def seam():
    cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=512, **dict(x.split("=") for x in CANDIDATE))
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        a, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 0.0, 0.0))
        b, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 180.0, 0.0))
    finally:
        r.close()
    diff = np.abs(a.astype(int) - np.roll(b, 512, axis=1))
    record("seam", dict(candidate=CANDIDATE, whole_frame_codes_p50_p99_max=np.percentile(diff, [50, 99, 100]).tolist(),
                        seam_8_columns_codes_p50_p99_max=np.percentile(diff[:, np.r_[0:4, 1020:1024]], [50, 99, 100]).tolist()))


if __name__ == "__main__":
    stages = {"regression": regression, "baseline": baseline, "lens-point": lens_point, "replay": replay, "seam": seam}
    for name in sys.argv[1:] or stages:
        stages[name]()
