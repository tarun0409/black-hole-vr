"""Measured constants for the LENS-01/02 lens-footprint mode: cosmic_engine/data/lens_footprint.json.

critical_offset  C(r) in Phi ~ C - ln(alpha_c - alpha) near the critical direction (quadrature
                 reference at an offset of 1e-7 rad; the change from 1e-6 is recorded as its error).
star_mean        mean radiance of each procedural star layer over the sphere: the converged value of a
                 pixel whose footprint covers many stars (layer 2 before its band factor), measured on
                 the RTX 3050 from 4.2 million uniformly distributed directions with the lens-aware
                 star evaluation and no lensing.
Run from the project venv: python tools/lens02_tables.py
"""
import json
from math import cos, log, sin

import numpy as np

from lens01_reference import trace
from lens02_gpu import Context, ROOT
from lens02_reference import critical_angle


def offset(r, falling, delta):
    a = critical_angle(r, falling) - delta
    return trace(r, cos(a), sin(a), falling).angle() + log(delta)


def sphere(n, seed):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n, n, 3))
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def run():
    table = {}
    error = 0.0
    for falling, radii in ((True, np.geomspace(0.5, 80, 161)), (False, np.geomspace(2.02, 80, 121))):
        rows = []
        for r in radii:
            c = offset(r, falling, 1e-7)
            error = max(error, abs(c - offset(r, falling, 1e-6)))
            rows.append([float(r), c])
        table["falling" if falling else "static"] = rows
    gpu = Context()
    means, production = [], None
    try:
        for mode in (3, 4):
            total = np.zeros(3)
            for seed in range(4):
                total += gpu.source(sphere(1024, seed), 1e-6, mode).reshape(-1, 3).mean(0)
            means.append((total / 4).tolist())
        production = np.mean([gpu.source(sphere(1024, s), 1e-6, 2).reshape(-1, 3).mean(0) for s in range(4)], 0)
        renderer = gpu.renderer
    finally:
        gpu.close()
    data = dict(note="LENS-01/02 constants; regenerate with tools/lens02_tables.py",
                critical_offset=table, critical_offset_change_between_offsets=error,
                star_mean=dict(lens_star_mean1=means[0], lens_star_mean2=means[1]),
                production_star_mean_with_band=production.tolist(), renderer=renderer, directions=4 * 1024 ** 2)
    out = ROOT / "cosmic_engine/data/lens_footprint.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(data, indent=1), encoding="utf8")
    print(json.dumps({k: v for k, v in data.items() if k != "critical_offset"}, indent=1))


if __name__ == "__main__":
    run()
