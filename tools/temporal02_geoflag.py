"""TEMPORAL-01/02: a geometric boundary flag. For the infalling observer the view direction's angle alpha from the outward
radial depends only on the pixel and the shot's orientation; the critical angle alpha_c depends only on the radius. A pixel is
flagged when alpha lies within k pixels (of the panorama's angular scale) of alpha_c at any time of the exposure. Evaluated
offline against the localized references (shadow series: any refinement factor) and on the validation windows (refinement to
16 samples, against the luminance-range flag at the same factor). Pixel centres; k covers the 2 x 2 sub-sample offsets.
Run from the project venv: python tools/temporal02_geoflag.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import temporal01 as T1  # noqa: E402
import temporal02_shadow as S  # noqa: E402
from cosmic_engine import temporal as T  # noqa: E402
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402

W, H = 7680, 3840
fall, tl = RadialInfall(60.0), InfallTimeline(300.0)


def alpha_map(x0, y0, w, h, yaw=0.0, pitch=0.0):
    """The shader's scene_ray (equirectangular, pixel centre) and ring_alpha, for a crop (top-down image coordinates)."""
    sy, cy, sp, cp = math.sin(yaw), math.cos(yaw), math.sin(pitch), math.cos(pitch)
    right, up, fwd = np.array([cy, 0, sy]), np.array([-sy * sp, cp, cy * sp]), np.array([sy * cp, sp, -cy * cp])
    gx = np.arange(x0, x0 + w) + 0.5
    gy = (H - 1 - np.arange(y0, y0 + h)) + 0.5          # gl_FragCoord.y counts from the bottom
    ax = (gx / W - 0.5) * 2 * math.pi
    ay = (gy / H - 0.5) * math.pi
    AX, AY = np.meshgrid(ax, ay)
    d = (np.sin(AX) * np.cos(AY))[..., None] * right + np.sin(AY)[..., None] * up + (np.cos(AX) * np.cos(AY))[..., None] * fwd
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    r = np.array([0.0, 0.0, 1.0])
    return np.arctan2(np.linalg.norm(np.cross(r, d), axis=-1), d @ r)


def alpha_c(radius):
    s = (3.0 - radius) * math.sqrt((radius + 6.0) / radius ** 3)
    k2, v = 27.0 / radius ** 2, math.sqrt(2.0 / radius)
    c = max(-1.0, min(1.0, (s - k2 * v) / (1.0 + k2 * v * v)))
    return math.atan2(math.sqrt(max(1 - c * c, 0.0)), c)


def flag(alpha, t0, t1, k):
    r0 = fall.radius_at_time(tl.proper_time_at(t0, fall))
    r1 = fall.radius_at_time(tl.proper_time_at(t1, fall))
    a0, a1 = sorted((alpha_c(r0), alpha_c(r1)))
    px = math.pi / H
    return (alpha > a0 - k * px) & (alpha < a1 + k * px)


def shadow():
    res = {}
    for name in S.STATES:
        d = np.load(S.OUT / f"{name}.npz")
        meta = json.loads((S.OUT / f"{name}.json").read_text())
        grid = d["grid"]
        ref = 0.5 * (S.trapezoid(grid) + d["offset"].astype(np.float64).mean(0))
        yref = T.luminance(ref)
        x, y, w, h = meta["crop"][0]
        al = alpha_map(x, y, w, h)
        t0, t1 = meta["exposure"]
        base, _ = S.midpoint(grid, 4)
        maps = np.load(S.OUT / f"{name}-maps.npy")
        boundary = maps[4] > 0.5
        row = {}
        for k in (1, 2, 4, 8, 16):
            fl = flag(al, t0, t1, k)
            for m in (4, 8, 16):
                fine, _ = S.midpoint(grid, 4 * m)
                c = np.where(fl[..., None], fine, base)
                e = np.abs(T.luminance(c - ref)) / np.maximum(yref, T1.FLOOR)
                row[f"k{k}-x{m}"] = {"flagged": float(fl.mean()), "recall_boundary": float((fl & boundary).sum() / max(boundary.sum(), 1)),
                                     "boundary_rel_p99": float(np.percentile(e[boundary], 99)), "boundary_rel_max": float(e[boundary].max()),
                                     "other_rel_p99": float(np.percentile(e[~boundary], 99))}
        res[name] = row
        print(name, {k: (round(v["flagged"], 3), round(v["recall_boundary"], 2), round(v["boundary_rel_p99"], 4)) for k, v in row.items() if k.endswith("x8")}, flush=True)
    return res


def windows():
    base = ROOT / "renders/refinements/TEMPORAL-01/02/windows"
    res = {}
    for wdir in sorted(base.iterdir()):
        rec = json.loads((wdir / "window.json").read_text())
        for reg, crops in rec["crops"].items():
            al = np.concatenate([alpha_map(*c) for c in crops], axis=1)
            row = {}
            for k in (2, 4, 8):
                fr = []
                for f in rec["frames"]:
                    i, t = f["index"], f["t"]
                    dur = 0.5 / 60
                    fl = flag(al, t - dur / 2, t + dur / 2, k)
                    fr.append(float(fl.mean()))
                    e4 = np.load(wdir / f"{i}-{reg}-exact4.npy").astype(np.float64)
                    e16 = np.load(wdir / f"{i}-{reg}-exact16.npy").astype(np.float64)
                    np.save(wdir / f"{i}-{reg}-geo-k{k}-x4.npy", np.where(fl[..., None], e16, e4).astype(np.float32))
                row[f"k{k}"] = {"flagged_mean": float(np.mean(fr))}
            res[f"{wdir.name}/{reg}"] = row
            print(wdir.name, reg, {k: round(v["flagged_mean"], 4) for k, v in row.items()}, flush=True)
    return res


if __name__ == "__main__":
    out = {"shadow": shadow(), "windows": windows()}
    (ROOT / "renders/refinements/TEMPORAL-01/02/geoflag.json").write_text(json.dumps(out, indent=1))
