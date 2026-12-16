"""JOURNEY-01/03 section 6: residual beading in the outer domains D2 and D3 at native 8K (RTX 3050).

JOURNEY-01/02 removed the beads of D1 and checked them there. The same 8K view of D2/D3 from 190 r_g (and of D1/D2 from 60 r_g) is
rendered with the working textures and with a wider prefilter or finer D3 / D2. Same seed, state, presentation and camera.
  bead contrast   standard deviation of the luminance that varies faster than 8 pixels, over the local mean, on lit disk pixels
Output: renders/refinements/JOURNEY-01/03/beads/. Run: python tools/journey03_beads.py"""
import json
import sys
import threading
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01_encode as E1  # noqa: E402
from journey03_film import L, Journey, label  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/beads"
VARIANTS = {"working 4096,2048,2048 p0.7": {}, "prefilter 1.0": dict(disk_domain_prefilter=1.0), "D3 4096": dict(disk_domain_sizes="4096,2048,4096"),
            "D2 and D3 4096": dict(disk_domain_sizes="4096,4096,4096")}
VIEWS = {190.0: (46, -32), 60.0: (46, -32)}


def box(a, n):
    for ax in (0, 1):
        c = np.cumsum(np.pad(a, [(n // 2 + 1, n // 2) if k == ax else (0, 0) for k in (0, 1)], mode="edge"), ax, dtype=np.float64)
        a = (np.take(c, range(n, c.shape[ax]), ax) - np.take(c, range(0, c.shape[ax] - n), ax)) / n
    return a


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res, tiles = {}, {R: [] for R in VIEWS}
    for name, ch in VARIANTS.items():
        j = Journey(width=7680, height=3840, **ch)
        vram, stop = [], threading.Event()
        threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True).start()
        try:
            for R, (yaw, pitch) in VIEWS.items():
                img, _, meta = j.frame(j.time_at(R))
                x, y = int((yaw / 360 + 0.5) * 7680) - 300, int((0.5 - pitch / 180) * 3840) - 300
                c = img[y:y + 600, x:x + 600]
                v = c.astype(np.float32) @ L
                m = box(v, 9)
                lit = m > 8
                res[f"{name} at {R:g}"] = q = {"fine_contrast": float(np.sqrt(((v - m)[lit] ** 2).mean()) / m[lit].mean()), "mean_code": float(v.mean()), "frame_s": meta["timing"].get("total"),
                                               "vram_mib": max(vram, default=None)}
                Image.fromarray(c).save(OUT / f"{R:g}rg-{name.replace(' ', '-').replace(',', '_')}.png")
                z = np.clip(c[150:450, 150:450].astype(np.float32) * (2 if R > 100 else 1), 0, 255).astype(np.uint8)
                tiles[R].append(label(np.asarray(Image.fromarray(z).resize((600, 600), Image.NEAREST)), f"{R:g} r_g  {name}" + ("  (display x2)" if R > 100 else "")))
                print(name, R, q, flush=True)
        finally:
            stop.set()
            j.r.close()
    Image.fromarray(np.concatenate([np.concatenate(v, 1) for v in tiles.values()], 0)).save(OUT / "comparison.png")
    (OUT / "beads.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
