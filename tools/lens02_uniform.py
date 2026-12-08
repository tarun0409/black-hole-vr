"""LENS-01/02 test A: a uniform unit-radiance sky under geometry-only lensing (no disk, no frequency factors).

Lensing conserves surface brightness, so every fully visible pixel must read exactly 1, every fully
captured pixel exactly 0, and a pixel straddling the critical curve its visible fraction. Patches as
in lens02_patches.py (32 x 32 at the 8K interval, observer-aligned); rows 0-23 of the critical patch are
visible, row 23 ends exactly on the critical curve, rows 24-31 are captured. A second patch puts the
curve through the middle of a row (fraction 0.5). Methods: production F0 S1 and the lens modes S1 / S0.
Run from the project venv: python tools/lens02_uniform.py
"""
import json

import numpy as np

from lens02_gpu import Context, OUT
from lens02_patches import PITCH, SIZE, STATES, render
from lens02_reference import lens_map

LUMA = np.array([0.2126, 0.7152, 0.0722])


def run():
    gpu = Context()
    results = {}
    try:
        for name, r in STATES:
            m = lens_map(r, True)
            for label, offset in (("edge on a row boundary", 0.0), ("edge mid-row", 0.5)):
                lo = m.edge - (SIZE - 8 - offset) * PITCH
                dpsi = PITCH / np.sin(lo + SIZE * PITCH / 2)
                expected = np.clip((m.edge - (lo + np.arange(SIZE) * PITCH)) / PITCH, 0, 1)
                entry = {}
                for method, n, mode in (("F0 S1", 2, "off"), ("lens S1", 2, "point"), ("lens S0", 1, "point")):
                    import lens02_patches as P
                    k = (np.arange(SIZE * n) + 0.5) / n
                    alpha = lo + k[:, None] * PITCH + 0 * k[None, :]
                    psi = P.PSI0 + k[None, :] * dpsi + 0 * k[:, None]
                    d, ea, ep = P.geometry(alpha, psi)
                    arc = np.sin(alpha) * dpsi
                    light, *_ = gpu.trace(r, True, d, ep * (arc / n)[..., None], ea * (PITCH / n), mode=mode,
                                          geometry_only=True, no_disk=True, sky="uniform")
                    img = (light.reshape(SIZE, n, SIZE, n, 3).mean((1, 3))) @ LUMA
                    err = img - expected[:, None]
                    visible = expected == 1
                    captured = expected == 0
                    partial = ~visible & ~captured
                    entry[method] = dict(visible_max_abs_error=float(np.abs(err[visible]).max()),
                                         captured_max_light=float(np.abs(img[captured]).max()) if captured.any() else None,
                                         partial_rows_expected=expected[partial].tolist(),
                                         partial_rows_mean=img[partial].mean(1).tolist())
                results[f"{name}/{label}"] = entry
                print(name, label, {k: (round(v["visible_max_abs_error"], 6), v["captured_max_light"],
                                        [round(x, 4) for x in v["partial_rows_mean"]]) for k, v in entry.items()},
                      "expected partial", [round(x, 4) for x in expected[(expected > 0) & (expected < 1)]], flush=True)
    finally:
        gpu.close()
    (OUT / "uniform.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    run()
