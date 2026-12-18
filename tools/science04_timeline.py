"""SCIENCE-01/04: the film's timeline as data, for integrating any per-state estimate over the journey without the engine.

One row per stored frame (27,000 at 60 fps; frame 26,999 is the last, 450 s a diagnostic endpoint only): frame, film time (s), observer
radius (r_g), the observer's proper time (M), main shutter samples per frame (4 / 8 / 16 by the renderer's own rule) and the frame's
duration share (1/27,000). Computed by the production classes (journey.PacedTimeline for schedule B-7.5min, infall.RadialInfall from 300 r_g)
and the renderer's samples_at rule with the I8-DEV settings, without a GL context.
Run: python tools/science04_timeline.py -> renders/refinements/SCIENCE-01/04/timeline.csv"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def main():
    from cosmic_engine.offline import OfflineRenderer, film_time_at_radius
    from science03_state import clocks
    c, fall, tl = clocks()
    probe = OfflineRenderer.__new__(OfflineRenderer)          # only its sample-count rule; no window
    probe.config = c
    probe.strong_time = film_time_at_radius(c.strong_radius, fall, tl)          # as OfflineRenderer.__init__
    rows = ["frame,t_s,observer_radius_rg,proper_time_M,main_samples,weight"]
    for k in range(27000):
        t = k / c.fps
        tau = tl.proper_time_at(t, fall)
        rows.append(f"{k},{t:.9f},{fall.radius_at_time(tau):.12g},{tau:.12g},{probe.samples_at(t)},{1 / 27000:.9g}")
    out = ROOT / "renders/refinements/SCIENCE-01/04/timeline.csv"
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(out, len(rows) - 1)


if __name__ == "__main__":
    main()
