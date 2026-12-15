"""JOURNEY-01/02 sections 4, 13-14: the combined presentation candidate on the 200 and 400 r_g disks, and its continuity.
accepted: sky gain x1, I6 (-0.9 EV); sky: x0.25 only; combined: sky x0.25 with the authored exposure (journey.authored_exposure).
Output: renders/refinements/JOURNEY-01/02/present/combined-*.png, combined.json."""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine.cinema import PostProcessor  # noqa: E402
from cosmic_engine.infall import RadialInfall  # noqa: E402
from cosmic_engine.journey import BEATS, PacedTimeline, authored_exposure  # noqa: E402
from journey02_layers import STATES  # noqa: E402
from journey02_present import BASE, OUT, grid  # noqa: E402

pp = PostProcessor(BASE, buffer="f4")
combo = lambda s: replace(BASE, exposure_ev=authored_exposure(STATES[s]))
V = {"accepted": (1.0, BASE), "sky x0.25": (0.25, BASE), "sky x0.25 + authored exposure": (0.25, combo)}
out = {"A200": grid(pp, "A200", ("600rg", "300rg", "150rg", "60rg", "14rg", "horizon"), V, "combined-A200"),
       "A400": grid(pp, "A400", ("1000rg", "600rg", "300rg", "150rg", "60rg"), V, "combined-A400")}
pp.close()
rates = {}
for r0 in (300.0, 400.0):
    for m in (5, 7.5, 10):
        tl, fall = PacedTimeline(m * 60.0, BEATS[r0]), RadialInfall(r0)
        ev = np.array([authored_exposure(tl.radius_at(t)) for t in np.arange(0, m * 60, 1 / 60)])
        rates[f"{r0:.0f}-{m}min"] = {"max_ev_per_s": float(np.abs(np.diff(ev)).max() * 60), "max_ev_step_per_frame": float(np.abs(np.diff(ev)).max()), "monotonic": bool((np.diff(ev) <= 1e-12).all())}
out["exposure_rate"] = rates
(OUT / "combined.json").write_bytes(json.dumps(out, indent=1).encode())
print(rates)
for n in ("A200", "A400"):
    for s, v in out[n].items():
        print(n, s, {k: (round(x["mean_code"], 1), round(x["p99_code"]), x["rear_stars"], round(x.get("disk_duv_display", 0), 3)) for k, x in v.items()})
