"""JOURNEY-01/03 section 15: the establishing view from 300 and 400 r_g under the working presentation (stored C200 layers; RTX 3050 display pass).

Same sky, same material time, presentation B. Reported: the shadow's diameter, the disk's extent and share of the sphere, pixels of an 8K
panorama across the shadow, proper time to 200 r_g, and the display statistics of the whole sphere.
Output: renders/refinements/JOURNEY-01/03/start/. Run: python tools/journey03_start.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from journey03_present import BASE, CANDIDATES, J2, L, ROOT, show  # noqa: E402
from cosmic_engine.cinema import PostProcessor, view  # noqa: E402
from cosmic_engine.infall import RadialInfall  # noqa: E402
from journey03_endings import dark_half  # noqa: E402
from journey03_film import label  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/start"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w = np.broadcast_to(J2.solid_angle(2048), (2048, 4096))
    lat = 90 - (np.arange(2048) + 0.5) / 2048 * 180
    res, rows = {}, []
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for R in (300, 400):
            disk, sky = J2.load("C200", f"{R}rg")
            img = show(pp, disk, sky, CANDIDATES["B"], float(R))
            hit = disk @ L > 0
            y = img.astype(np.float32) @ L
            cols, lines = np.nonzero(hit.any(0))[0], np.nonzero(hit.any(1))[0]
            d = 2 * dark_half(float(R))
            fall = RadialInfall(float(R))
            res[str(R)] = v = {"shadow_diameter_deg": d, "shadow_pixels_at_8k": d / 360 * 7680, "disk_width_deg": float((cols[-1] - cols[0] + 1) / 4096 * 360),
                               "disk_height_deg": float(lat[lines[0]] - lat[lines[-1]]), "disk_share_of_sphere": float((hit * w).mean()),
                               "disk_median_code": float(np.median(y[hit])), "days_to_200_rg": float(fall.time_at_radius(200.0) * 4925.5 / 86400),
                               "disk_light": float(((disk @ L) * w).mean())}
            print(R, {k: round(x, 4) for k, x in v.items()}, flush=True)
            rows.append(np.concatenate([label(view(img, 0, 0, fov=74, size=450, aspect=16 / 9), f"{R} r_g, forward 106 deg"), label(view(img, 0, -4, fov=20, size=450), "centre 20 deg"),
                                        label(np.asarray(Image.fromarray(img).resize((900, 450), Image.LANCZOS)), "whole sphere")], 1))
    finally:
        pp.close()
    Image.fromarray(np.concatenate(rows, 0)).save(OUT / "establishing-300-400.png")
    (OUT / "start.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
