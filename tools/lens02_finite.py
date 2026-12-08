"""LENS-01/02 non-finite stress test: no sample may return NaN, infinity or an implausible radiance.

Concentrates samples where the near-critical map degenerates: view directions within 1e-5 rad of the
critical direction (and exactly on it in float32), with randomly oriented S1-sized footprints at the
8K and 1080p pixel scales, at six observer states, plus uniformly random directions. Counts samples whose
sky radiance is not finite or exceeds 1e3 (the production sky never exceeds ~25 before frequency factors).
Run from the project venv: python tools/lens02_finite.py
"""
import json

import numpy as np

from lens02_gpu import Context, OUT
from lens02_reference import critical_angle


def frame(alpha, psi):
    sa, ca, sp, cp = np.sin(alpha), np.cos(alpha), np.sin(psi), np.cos(psi)
    return (np.stack((sa * cp, sa * sp, ca), -1), np.stack((ca * cp, ca * sp, -sa), -1),
            np.stack((-sp, cp, 0 * alpha), -1))


def run(n=2048, rounds=2):
    gpu = Context()
    rng = np.random.default_rng(11)
    result = {}
    try:
        for r in (60.0, 14.0, 4.847, 3.1, 2.0, 1.75):
            edge = critical_angle(r, True)
            bad = total = 0
            for pixel in (np.pi / 3840 / 2, np.radians(65.0) / 1080 / 2):
                for k in range(rounds):
                    near = k % 2 == 0
                    if near:
                        alpha = edge + rng.uniform(-1e-5, 1e-5, (n, n))
                        alpha[:, : n // 8] = np.float32(edge)          # exactly on the curve in float32
                    else:
                        alpha = np.arccos(rng.uniform(-1, 1, (n, n)))
                    psi = rng.uniform(0, 2 * np.pi, (n, n))
                    d, ea, ep = frame(alpha, psi)
                    turn = rng.uniform(0, 2 * np.pi, (n, n))[..., None]
                    dx = (np.cos(turn) * ep + np.sin(turn) * ea) * pixel
                    dy = (-np.sin(turn) * ep + np.cos(turn) * ea) * pixel
                    for mode in ("point", "finite"):
                        light, *_ = gpu.trace(r, True, d, dx, dy, mode=mode, no_disk=True)
                        bad += int((~np.isfinite(light).all(-1) | (light.max(-1) > 1e3)).sum())
                        total += n * n
            result[f"{r:g}"] = dict(samples=total, bad=bad)
            print(r, result[f"{r:g}"], flush=True)
        result["renderer"] = gpu.renderer
    finally:
        gpu.close()
    (OUT / "checks").mkdir(parents=True, exist_ok=True)
    (OUT / "checks/finite.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    run()
