"""SKY-01/03 section 5: the original whole-frame orientation regression, repeated for every sky.

The SKY-01/01 check (reproduced by tools/sky02_seam.py): 1024 x 512 equirectangular, D09-S1-R3, point-strip +
line-emission-xgt-exact (the development configuration), production shutter, film time 228 s (shot 227-229 s), yaw 0
against yaw 180 rolled by half the width (512 px: the same pixel centres in exact arithmetic). For sky01 it gave a
31-code maximum, 27 pixels above 4 codes and 246 above 1 code.
Repeated for s0, sky01 (control), sky02 and sky02g. Per sky: whole-frame display statistics (max, pixels above 1 and 4
codes, p99, p99.9) and, for the pixels above 1 code, the component that differs (ring views stars / diffuse / disk,
linear), so sky-orientation defects are separated from the disk and ring integration's own orientation sensitivity
(which s0 measures, since its sky has no footprint-dependent kernels).
Run from the project venv: python tools/sky03_orientation.py
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/03/orientation"
SKIES = ("s0", "sky01", "sky02", "sky02g")


def render(view, yaw, sky, out):
    import sky02_seam as S
    rgb, lin, _ = S.render(view, float(yaw), sky)
    np.savez_compressed(out, rgb=rgb.astype(np.uint8), lin=lin.astype(np.float32))


def get(view, yaw, sky):
    p = OUT / f"{sky}-{view}-{int(yaw)}.npz"
    if not p.exists():
        subprocess.run([sys.executable, __file__, "--render", view, str(yaw), sky, str(p)], check=True)
    return np.load(p)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = dict(configuration="1024x512 equirectangular, D09-S1-R3, point-strip + line-emission-xgt-exact, production shutter, "
                                "film time 228 s; yaw 0 against yaw 180 rolled by 512 px",
                  original_sky01_report=dict(max=31, over_4=27, over_1=246))
    for sky in SKIES:
        a, b = get("off", 0, sky), get("off", 180, sky)
        diff = np.abs(a["rgb"].astype(int) - np.roll(b["rgb"].astype(int), 512, axis=1)).max(-1)
        e = dict(max=int(diff.max()), over_4=int((diff > 4).sum()), over_1=int((diff > 1).sum()),
                 p99=float(np.percentile(diff, 99)), p999=float(np.percentile(diff, 99.9)))
        flagged = diff > 1
        if flagged.any():
            comp = {}
            for view in ("stars", "diffuse", "disk"):
                va, vb = get(view, 0, sky)["lin"], get(view, 180, sky)["lin"]
                d = np.abs(va - np.roll(vb, 512, axis=1)).max(-1)
                scale = np.maximum(np.abs(a["lin"]).max(-1), 1e-30)
                comp[view] = float(np.median(d[flagged] / scale[flagged]))
            e["median_relative_linear_difference_at_flagged_pixels"] = comp
            e["dominant_component"] = max(comp, key=comp.get)
        result[sky] = e
        print(sky, json.dumps(e), flush=True)
    (OUT / "orientation.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--render":
        render(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5])
    else:
        main()
