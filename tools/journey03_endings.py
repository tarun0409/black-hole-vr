"""JOURNEY-01/03 sections 20-22: the interior ending compared as compositions (CPU, from the rendered radius grid).

  A   stable forward orientation for the whole film; the viewer turns the head
  B   the recentred direction turns from the infall direction to the light, a quintic ease (zero angular velocity and acceleration at both ends)
  C   a shorter interior, or an end at a larger radius, with A's orientation
Per radius: how much of a view holds detectable light when it is centred at each angle from the infall direction. Per ending: seconds
inside, seconds with an entirely dark forward view, the turn's peak angular velocity and acceleration.
Output: renders/refinements/JOURNEY-01/03/endings/. Run: python tools/journey03_endings.py (after journey03_film.py grid)"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
from cosmic_engine.cinema import view  # noqa: E402
from cosmic_engine.journey import SCHEDULES, PacedTimeline  # noqa: E402
from journey03_film import L, grid_radii, label  # noqa: E402

GRID = ROOT / "renders/refinements/JOURNEY-01/03/film/grid"
OUT = ROOT / "renders/refinements/JOURNEY-01/03/endings"
RADII, YAWS = (2.5, 2.0, 1.75, 1.5, 1.25, 1.0, 0.75), (0, 30, 45, 60, 75, 90, 120, 180)
LIT = 5.0                                 # display codes


def dark_half(r):
    return 180 - math.degrees(math.acos(ref.critical_cosine(float(r), True)))


def frame(r, radii):
    return np.asarray(Image.open(GRID / f"{int(np.argmin(np.abs(np.log(radii / r)))):04d}.jpg"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    radii, out, rows = grid_radii(), {"lit_threshold_codes": LIT, "views": {}, "endings": {}}, []
    for r in RADII:
        img = frame(r, radii)
        row, tiles = {}, []
        for yaw in YAWS:
            for sign in ((1,) if yaw in (0, 180) else (1, -1)):
                v = view(img, sign * yaw, 0, fov=90, size=300)
                y = v.astype(np.float32) @ L
                row[str(sign * yaw)] = {"lit": float((y > LIT).mean()), "mean_code": float(y.mean())}
                if sign == 1 and yaw in (0, 45, 60, 75, 90, 180):
                    tiles.append(label(v, f"{r:g} r_g, {yaw} deg from the fall"))
        out["views"][f"{r:g}"] = {"dark_half_angle": dark_half(r), "centred_at": row}
        rows.append(np.concatenate(tiles, 1))
        print(f"{r:g} r_g dark {dark_half(r):.1f} deg | lit % of a 90 deg view at yaw: " + " ".join(f"{k}:{100 * v['lit']:.0f}" for k, v in row.items()), flush=True)
    Image.fromarray(np.concatenate(rows, 0)).save(OUT / "views-by-direction.png")

    def inside(tl, dur, end):
        s = np.arange(0, dur + 1e-9, 0.1)
        r = np.array([tl.radius_at(t) for t in s])
        h = np.array([dark_half(v) if v < 2.6 else 0.0 for v in r])
        k = (r >= end - 1e-9)
        return {"seconds_inside": float(((r < 2) & k).sum() / 10), "dark_100deg_s": float(((h >= 50) & k).sum() / 10), "dark_88deg_s": float(((h >= 44) & k).sum() / 10),
                "final_dark_half_angle": dark_half(end)}

    for name, end in (("A-7.5min", 0.75), ("B-7.5min", 0.75), ("B-7.5min", 1.0), ("B-7.5min", 1.25), ("C-6min", 0.75)):
        dur, beats = SCHEDULES[name]
        out["endings"][f"{name} to {end:g}"] = v = inside(PacedTimeline(dur, beats), dur, end)
        print(name, end, {k: round(x, 1) for k, x in v.items()}, flush=True)
    # B: quintic ease of angle a over T: peak velocity 15/8 a/T, peak acceleration 10/sqrt(3) a/T^2
    for a, T in ((60, 10), (60, 20), (75, 20), (75, 34)):
        x = np.linspace(0, 1, 100001)
        q = a * x ** 3 * (10 - 15 * x + 6 * x * x)
        w, acc = np.gradient(q, x * T), np.gradient(np.gradient(q, x * T), x * T)
        assert abs(w.max() / (15 / 8 * a / T) - 1) < 1e-3 and abs(acc.max() / (10 / math.sqrt(3) * a / T ** 2) - 1) < 1e-2
        out["endings"][f"turn {a} deg in {T} s"] = {"peak_deg_per_s": float(w.max()), "peak_deg_per_s2": float(acc.max())}
        print("turn", a, T, round(float(w.max()), 2), "deg/s", round(float(acc.max()), 2), "deg/s2", flush=True)
    (OUT / "endings.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
