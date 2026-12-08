"""LENS-01/03 scene-pass cost of the disk modes and their ablations (RTX 3050, GL_TIME_ELAPSED per draw).

D09-S1-R3 with the shutter closed (one sample time per shot), so each frame is four S1 scene passes.
Configurations (sky mode, disk mode) isolate the parts of the cost (section 20):
  off/off production; point/off the accepted sky; off/line-emission the disk alone;
  point/grad      + disk differentials and hardware anisotropic filtering
  point/line      + extended integration (up to 8 hardware-filtered taps)
  point/line-emission  + the emission per tap
  point/line-emission-x and point/line-x  + the second pass on flagged samples
Prints the mean GPU time of one scene pass, of its second pass where there is one, and the longest draw.
Run from the project venv: python tools/lens03_cost.py [width height projection]
"""
from dataclasses import replace
import json
import sys

import numpy as np

from lens02_cost import TimedDraw
from lens02_gpu import ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import LENS_BANDS, PRESETS, OfflineRenderer, representative_shots  # noqa: E402

OUT = ROOT / "renders/refinements/LENS-01/03/cost"
MODES = (("off", "off"), ("point", "off"), ("off", "line-emission"), ("point", "grad"), ("point", "line"),
         ("point", "line-emission"), ("point", "line-emission-x"), ("point", "line-x"))
VIEWS = ("distant", "cut-14rg", "photon-sphere", "late")


def run(width=1920, height=1080, projection="perspective", modes=MODES):
    OUT.mkdir(parents=True, exist_ok=True)
    shots = representative_shots(RadialInfall(60), InfallTimeline(300))
    out = {}
    for sky, disk in modes:
        cfg = replace(PRESETS["D09-S1-R3"], width=width, height=height, projection=projection, lens_footprint=sky,
                      lens_disk=disk, shutter_degrees=0.0)
        r = OfflineRenderer(cfg, "RTX 3050", profile=True)
        timer = TimedDraw(r)
        r.view.triangle = timer
        key = f"{sky}/{disk}"
        try:
            for name in VIEWS:
                shot = shots[name]
                r.render(shot.start + 0.5, shot)
                timer.queries.clear()
                r.render(shot.start + 0.5, shot)
                ms = np.array([q.elapsed / 1e6 for q in timer.queries])
                timer.queries.clear()
                passes = cfg.spatial_samples ** 2
                entry = dict(pass_ms=float(ms.sum() / passes), longest_draw_ms=float(ms.max()), draws=len(ms))
                if r.flags is not None:
                    second = ms.reshape(passes, 2, -1)[:, 1].sum() / passes
                    entry["second_pass_ms"] = float(second)
                out.setdefault(name, {})[key] = entry
                print(name, key, "%.1f ms per pass%s, longest draw %.1f ms" % (
                    entry["pass_ms"], f" (second pass {entry['second_pass_ms']:.1f})" if "second_pass_ms" in entry else "",
                    entry["longest_draw_ms"]), flush=True)
        finally:
            r.view.triangle = timer.draw
            r.close()
    out["renderer"] = r.renderer
    out["bands"] = LENS_BANDS
    (OUT / f"cost-{projection}-{width}x{height}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    if len(sys.argv) >= 3:
        run(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3] if len(sys.argv) > 3 else "perspective")
    else:
        run()
