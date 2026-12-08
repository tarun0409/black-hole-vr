"""LENS-01/03: per-seed mean radiance of the two point-star layers (cosmic_engine/data/lens_footprint.json).

LENS-01/02 measured the layer means for star seed 42 only. Across 16 other seeds they differ from those
constants by -2.4% to +2.6% (sampling error about 0.8%; tools/lens03_stars.py), so each seed gets its own
constants here, measured exactly as tools/lens02_tables.py measured seed 42: the lens-aware star layer
at a negligible footprint over 4 x 1024^2 uniformly distributed directions on the RTX 3050. Seed 42 keeps
its LENS-01/02 constants (the accepted renderer stays pixel-identical). cosmic_engine.lens.set_uniforms
refuses a seed without constants.
Run from the project venv: python tools/lens03_star_means.py [first_seed last_seed]   (default 0 63)
"""
import json
import sys

import numpy as np

from lens02_gpu import ROOT, Context
from lens02_tables import sphere


def main(first=0, last=63):
    path = ROOT / "cosmic_engine/data/lens_footprint.json"
    data = json.loads(path.read_text(encoding="utf8"))
    table = data.setdefault("star_mean_by_seed", {})
    gpu = Context()
    try:
        batches = [sphere(1024, s) for s in range(4)]
        for seed in range(first, last + 1):
            if seed == 42:
                continue
            means = []
            for mode in (3, 4):
                total = np.zeros(3)
                for dirs in batches:
                    total += gpu.source(dirs, 1e-6, mode, star_seed=seed).reshape(-1, 3).mean(0)
                means.append((total / len(batches)).tolist())
            table[str(seed)] = dict(lens_star_mean1=means[0], lens_star_mean2=means[1])
            print(seed, [round(m[1], 7) for m in means], flush=True)
        data["star_mean_by_seed_note"] = ("LENS-01/03 per-seed constants (tools/lens03_star_means.py); seed 42 uses star_mean, "
                                          "the LENS-01/02 constants")
        data["star_mean_by_seed_renderer"] = gpu.renderer
    finally:
        gpu.close()
    path.write_text(json.dumps(data, indent=1), encoding="utf8")


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:3]))
