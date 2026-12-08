"""Width of the near-critical band where the accepted GPU solver's escape error exceeds 8K pixel sizes.

Same observer states, azimuth rule and reference as lens01_measure.py, at intermediate offsets
(radians from the critical direction, both sides). Writes band.json.
Run from the project venv: python tools/lens01_band.py
"""
import json
from math import acos, cos, degrees, pi, sin

import numpy as np
from lens01_gpu import OUT, Probe
from lens01_measure import INFALL, STATIC
from lens01_reference import critical_cosine, trace

OFFSETS = (3e-2, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4)
PIXEL = 0.046875


def run():
    probe = Probe()
    rows = {}
    try:
        for offset in OFFSETS:
            errors, fates = [], 0
            for falling, radii in ((False, STATIC), (True, INFALL)):
                for r in radii:
                    edge = acos(critical_cosine(r, falling))
                    angles = [edge - offset, edge + offset]
                    az = np.arange(2) * 2.399963229728653 + 0.3
                    rays = np.stack((np.cos(angles), np.sin(angles) * np.cos(az), np.sin(angles) * np.sin(az),
                                     np.full(2, 1e-4)), axis=-1)[None]
                    data = probe.run(r, falling, rays)[0][0]
                    for a, (fate, phi, _, _) in zip(angles, data):
                        path = trace(r, cos(a), sin(a), falling)
                        gpu = ("budget", "escape", "capture", "excluded", "opaque", "invalid")[int(fate)]
                        fates += gpu != path.kind
                        if gpu == path.kind == "escape":
                            errors.append(degrees(abs(float(phi) - path.angle())))
            e = np.array(errors)
            rows[f"{offset:g}"] = dict(offset_rad=offset, offset_8k_px=degrees(offset) / PIXEL, rays=48,
                                       fate_disagreements=int(fates), escaping=len(e),
                                       error_deg_p50_p95_max=np.percentile(e, [50, 95, 100]).tolist(),
                                       over_1px=int((e > PIXEL).sum()), over_0p1px=int((e > 0.1 * PIXEL).sum()))
            print(offset, rows[f"{offset:g}"], flush=True)
    finally:
        probe.close()
    (OUT / "band.json").write_text(json.dumps(dict(renderer=probe.renderer, pixel_deg=PIXEL, offsets=rows), indent=2))


if __name__ == "__main__":
    run()
