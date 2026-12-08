"""LENS-01/02 scene-pass cost of each lens-footprint mode and ablation (RTX 3050, GL_TIME_ELAPSED per draw).

1080p perspective, one sample time per shot, D09-S1-R3 otherwise. Prints the mean GPU time of one scene
pass (one draw of the full frame) and the slowest pass.
Run from the project venv: python tools/lens02_cost.py [width height]
"""
from dataclasses import replace
import json
import sys

import numpy as np

from lens02_gpu import OUT, ROOT

sys.path.insert(0, str(ROOT))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from cosmic_engine.offline import PRESETS, OfflineRenderer, representative_shots  # noqa: E402


class TimedDraw:
    def __init__(self, renderer):
        self.ctx, self.draw, self.queries = renderer.ctx, renderer.view.triangle, []

    def render(self, **kwargs):
        with self.ctx.query(time=True) as q:
            self.draw.render(**kwargs)
        self.queries.append(q)


def run(width=1920, height=1080, modes=("off", "point", "finite", "linear", "stars", "diffuse"), projection="perspective"):
    shots = representative_shots(RadialInfall(60), InfallTimeline(300))
    out = {}
    for mode in modes:
        cfg = replace(PRESETS["D09-S1-R3"], width=width, height=height, projection=projection, lens_footprint=mode,
                      shutter_degrees=0.0)
        r = OfflineRenderer(cfg, "RTX 3050", profile=True)
        timer = TimedDraw(r)
        r.view.triangle = timer
        try:
            for name in ("distant", "cut-14rg", "photon-sphere", "late"):
                shot = shots[name]
                r.render(shot.start + 0.5, shot)
                timer.queries.clear()
                r.render(shot.start + 0.5, shot)
                ms = [q.elapsed / 1e6 for q in timer.queries]
                timer.queries.clear()
                passes = cfg.spatial_samples ** 2       # shutter 0: one temporal sample
                out.setdefault(name, {})[mode] = dict(pass_ms=float(np.sum(ms) / passes), longest_draw_ms=float(np.max(ms)),
                                                      draws_per_pass=len(ms) // passes)
                print(name, mode, "%.1f ms per pass, longest draw %.1f ms" % (np.sum(ms) / passes, np.max(ms)), flush=True)
        finally:
            r.view.triangle = timer.draw
            r.close()
    (OUT / f"cost-{projection}-{width}x{height}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    args = [int(a) for a in sys.argv[1:3]]
    run(*args) if args else run()
