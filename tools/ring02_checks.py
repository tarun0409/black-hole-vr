"""RING-01/02 combined regression validation of the exact-edge developmental configurations (tools/lens03_checks.py).

baseline           production (both lens modes off) against the DISK-01/10 archive frame 10888: pixel-identical
previous           the previous reference (point sky, disk off) against the LENS-01/02 archive frame 10888
replay-economical  point-strip + line-emission-exact through the CLI: two runs, a single frame and a resumed segment
replay-final       point-strip + line-emission-x-exact, the same
seam-economical / seam-final   yaw 0 against 180 degrees, rolled; the eight seam columns and the eight pole rows
appearance         exact-edge modes against their box-edge predecessors: display codes away from and near the curve
finite             scene-linear frames of both configurations (and their non-exact predecessors) at four states,
                   every pixel finite and below the HDR clamp
regression         the nine legacy presets and the accepted D09 stills
Run from the project venv: python tools/ring02_checks.py [stage ...]
"""
from dataclasses import replace
import sys

import numpy as np

import lens03_checks as checks
from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot  # noqa: E402

checks.CHECKS = ROOT / "renders/refinements/RING-01/02/checks"
ECONOMICAL = ("lens_footprint=point-strip", "lens_disk=line-emission-exact")
FINAL = ("lens_footprint=point-strip", "lens_disk=line-emission-x-exact")


def seam_and_poles(which):
    candidate = ECONOMICAL if which == "economical" else FINAL
    cfg = replace(PRESETS["D09-S1-R3"], width=1024, height=512, **dict(x.split("=") for x in candidate))
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        a, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 0.0, 0.0))
        b, _ = r.render(228.0, Shot("seam", 227.0, 229.0, 180.0, 0.0))
    finally:
        r.close()
    diff = np.abs(a.astype(int) - np.roll(b, 512, axis=1))
    pct = lambda v: np.percentile(v, [50, 99, 100]).tolist()
    checks.record(f"seam-{which}", dict(candidate=candidate, whole_frame_codes_p50_p99_max=pct(diff),
                                        seam_8_columns_codes_p50_p99_max=pct(diff[:, np.r_[0:4, 1020:1024]]),
                                        pole_8_rows_codes_p50_p99_max=pct(diff[np.r_[0:4, 508:512]])))


def finite():
    from lens02_frames import states
    out = {}
    for name, extra in (("economical-exact", ECONOMICAL), ("final-exact", FINAL),
                        ("economical", ("lens_footprint=point-strip", "lens_disk=line-emission")),
                        ("final", ("lens_footprint=point-strip", "lens_disk=line-emission-x"))):
        cfg = replace(PRESETS["D09-S1-R3"], width=2048, height=1024, **dict(x.split("=") for x in extra))
        r = OfflineRenderer(cfg, "RTX 3050")
        try:
            for state in ("cut-14rg", "photon-sphere", "horizon", "interior"):
                t = states()[state]
                shot = Shot(state, t - 1.0, t + 1.0, 0.0, 0.0)
                r.render(t, shot)
                lin = r.scene_linear(t, shot)
                out[f"{name} {state}"] = dict(finite=bool(np.isfinite(lin).all()), max=float(np.nanmax(lin)),
                                              below_clamp=bool((lin < 60000.0).all()))
        finally:
            r.close()
    checks.record("finite", out)


def appearance():
    """Exact-edge modes against their box-edge predecessors (2048 x 1024, production shutter): display-code
    differences away from the critical curve (> 6 px; the direct disk, sky) and near it."""
    from lens02_frames import states
    import ring02_orbit as orb
    out = {}
    pairs = (("economical", ("lens_footprint=point-strip", "lens_disk=line-emission"), ECONOMICAL),
             ("final", ("lens_footprint=point-strip", "lens_disk=line-emission-x"), FINAL))
    for name, before, after in pairs:
        frames = {}
        for tag, extra in (("box", before), ("exact", after)):
            cfg = replace(PRESETS["D09-S1-R3"], width=2048, height=1024, **dict(x.split("=") for x in extra))
            r = OfflineRenderer(cfg, "RTX 3050")
            try:
                for state in ("cut-14rg", "photon-sphere", "horizon", "interior"):
                    t = states()[state]
                    rgb, _ = r.render(t, Shot(state, t - 1.0, t + 1.0, 0.0, 0.0))
                    frames[(tag, state)] = (rgb.astype(int), r.state(t)["observer_radius"])
            finally:
                r.close()
        for state in ("cut-14rg", "photon-sphere", "horizon", "interior"):
            a, radius = frames[("box", state)]
            b, _ = frames[("exact", state)]
            diff = np.abs(a - b).max(-1)
            lon = ((np.arange(2048) + 0.5) / 2048 - 0.5) * 2 * np.pi
            lat = (0.5 - (np.arange(1024) + 0.5) / 1024) * np.pi
            lo, la = np.meshgrid(lon, lat)
            alpha = np.arccos(np.clip(-np.cos(lo) * np.cos(la), -1, 1))
            far = np.abs(alpha - orb.critical_alpha(radius)) / (np.pi / 1024) > 6
            pct = lambda v: [float(np.percentile(v, 99)), float(v.max()), float((v > 4).mean())]
            out[f"{name} {state}"] = dict(away_from_curve_p99_max_share_over_4=pct(diff[far]), near_curve_p99_max_share_over_4=pct(diff[~far]))
    checks.record("appearance", out)


def run(stage):
    if stage in ("baseline", "regression"):
        getattr(checks, stage)()
    elif stage == "previous":
        checks.lens_point()
    elif stage == "finite":
        finite()
    elif stage == "appearance":
        appearance()
    elif stage.startswith("seam-"):
        seam_and_poles(stage.split("-")[1])
    else:
        kind, which = stage.split("-")
        checks.CANDIDATE = ECONOMICAL if which == "economical" else FINAL
        before = checks.record

        def record(name, data):
            before(f"{name}-{which}", data)
        checks.record = record
        try:
            getattr(checks, kind)()
        finally:
            checks.record = before


if __name__ == "__main__":
    for name in sys.argv[1:] or ("baseline", "previous", "replay-economical", "replay-final", "seam-economical",
                                 "seam-final", "finite", "appearance", "regression"):
        run(name)
