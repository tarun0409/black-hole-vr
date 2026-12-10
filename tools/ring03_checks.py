"""RING-01/03 combined regression of the orbit-table modes (tools/ring02_checks.py's stages, table modes added).

baseline        production (both lens modes off) against the DISK-01/10 archive frame 10888: pixel-identical
previous        the previous reference (point sky, disk off) against the LENS-01/02 archive frame 10888
replay-xgt      point-strip + line-emission-xgt-exact through the CLI: two runs, a single frame and a resumed segment
replay-xgt-qq   point-strip + line-emission-xgt-qq-exact, the same (tables rebuilt per run and per frame)
seam-xgt / seam-xgt-qq   yaw 0 against 180 degrees, rolled; the eight seam columns and the eight pole rows
finite          scene-linear frames of the table modes at five states (film end included): every pixel finite, below
                the HDR clamp
regression      the nine legacy presets and the accepted D09 stills (I2 included)
The table-off modes (final-exact, xg) are compared bit for bit with RING-01/02's 8K crops by tools/ring03_frames_score.py.
Run from the project venv: python tools/ring03_checks.py [stage ...]
"""
from dataclasses import replace
import sys

import numpy as np

import lens03_checks as checks
from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

checks.CHECKS = ROOT / "renders/refinements/RING-01/03/checks"
MODES = {"xgt": ("lens_footprint=point-strip", "lens_disk=line-emission-xgt-exact"),
         "xgt-qq": ("lens_footprint=point-strip", "lens_disk=line-emission-xgt-qq-exact")}


def finite():
    import ring02_frames as F
    out = {}
    for name, extra in MODES.items():
        cfg = replace(PRESETS["D09-S1-R3"], width=2048, height=1024, **dict(x.split("=") for x in extra))
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            for state in ("cut-14rg", "photon-sphere", "horizon", "interior", "end"):
                t = F.film_time(state)
                shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
                r.render(t, shot)
                lin = r.scene_linear(t, shot)
                out[f"{name} {state}"] = dict(finite=bool(np.isfinite(lin).all()), max=float(np.nanmax(lin)),
                                              below_clamp=bool((lin < 60000.0).all()))
        finally:
            r.close()
    checks.record("finite", out)


def seam(which):
    cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=512, **dict(x.split("=") for x in MODES[which]))
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        a, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 0.0, 0.0))
        b, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 180.0, 0.0))
    finally:
        r.close()
    diff = np.abs(a.astype(int) - np.roll(b, 512, axis=1))
    pct = lambda v: np.percentile(v, [50, 99, 100]).tolist()
    checks.record(f"seam-{which}", dict(candidate=MODES[which], whole_frame_codes_p50_p99_max=pct(diff),
                                        seam_8_columns_codes_p50_p99_max=pct(diff[:, np.r_[0:4, 1020:1024]]),
                                        pole_8_rows_codes_p50_p99_max=pct(diff[np.r_[0:4, 508:512]])))


def run(stage):
    if stage in ("baseline", "regression"):
        getattr(checks, stage)()
    elif stage == "previous":
        checks.lens_point()
    elif stage == "finite":
        finite()
    elif stage.startswith("seam-"):
        seam(stage[5:])
    elif stage.startswith("replay-"):
        which = stage[7:]
        checks.CANDIDATE = MODES[which]
        before = checks.record

        def record(name, data):
            before(f"{name}-{which}", data)
        checks.record = record
        try:
            checks.replay()
        finally:
            checks.record = before
    else:
        raise ValueError(stage)


if __name__ == "__main__":
    for name in sys.argv[1:] or ("baseline", "previous", "replay-xgt", "replay-xgt-qq", "seam-xgt", "seam-xgt-qq",
                                 "finite", "regression"):
        run(name)
