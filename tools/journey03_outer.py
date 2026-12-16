"""JOURNEY-01/03 section 5: what the disk beyond 200 r_g changes (stored layers of C200, C400, O563 and S563; RTX 3050 display pass).

Shown with one presentation for all candidates (sky gain 0.5, exposure +0.1 EV far to -0.4 EV near), so only the disk differs.
Measured per state: solid-angle fraction covered by the disk, disk light and whole-scene light relative to C200, the sky light hidden,
the share of the cover darker than the Milky Way behind it, and the display difference from C200 (mean codes; share of the sphere
changed by more than 10 codes), over the sphere and in the six 90 degree views. Panoramas are written whole.
Output: renders/refinements/JOURNEY-01/03/outer/. Run: python tools/journey03_outer.py"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
from journey03_present import BASE, CANDIDATES, FACES, J2, L, ROOT, face_of, show  # noqa: E402
from cosmic_engine.cinema import PostProcessor  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/outer"
NAMES = ("C200", "C400", "O563", "S563")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w = np.broadcast_to(J2.solid_angle(2048), (2048, 4096))
    faces, res, tiles = face_of(2048, 4096), {}, []
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for s in ("600rg", "400rg", "300rg", "150rg", "60rg", "14rg"):
            row, base = [], None
            for n in NAMES:
                disk, sky = J2.load(n, s)
                img = show(pp, disk, sky, CANDIDATES["B"], J2.STATES[s])
                y, yd, ys = img.astype(np.float32) @ L, disk @ L, 0.5 * (sky @ L)
                hit = yd > 0
                v = {"cover": float((hit * w).mean()), "disk_light": float((yd * w).mean()), "sky_light": float((ys * w).mean())}
                if base is None:
                    base, b0 = y, v
                    blocks = np.median(ys[:2048, :4096].reshape(32, 64, 64, 64).transpose(0, 2, 1, 3).reshape(32, 64, -1), -1)
                    milky = float(np.percentile(blocks[blocks > 0], 95))
                d = np.abs(y - base)
                v.update(disk_light_vs_C200=v["disk_light"] / b0["disk_light"], sky_light_vs_C200=v["sky_light"] / b0["sky_light"],
                         scene_light_vs_C200=(v["disk_light"] + v["sky_light"]) / (b0["disk_light"] + b0["sky_light"]),
                         darker_than_milky_way=float(w[hit & (yd < milky)].sum() / w[hit].sum()), mean_code_change=float((d * w).mean()),
                         changed_over_10_codes=float((w * (d > 10)).mean()), faces_cover={f: float((hit * w)[faces == k].sum() / w[faces == k].sum()) for k, f in enumerate(FACES)},
                         faces_changed={f: float((w * (d > 10))[faces == k].sum() / w[faces == k].sum()) for k, f in enumerate(FACES)})
                res.setdefault(s, {})[n] = v
                print(f"{s:6} {n}: cover {100*v['cover']:.1f}% disk light x{v['disk_light_vs_C200']:.3f} sky x{v['sky_light_vs_C200']:.3f} darker than Milky Way {100*v['darker_than_milky_way']:.0f}% changed {100*v['changed_over_10_codes']:.1f}% of the sphere", flush=True)
                im = Image.fromarray(img).resize((800, 400), Image.LANCZOS)
                ImageDraw.Draw(im).text((6, 4), f"{s} {n}", fill=(255, 255, 0))
                row.append(np.asarray(im))
            tiles.append(np.concatenate(row, 1))
    finally:
        pp.close()
    Image.fromarray(np.concatenate(tiles, 0)).save(OUT / "panoramas.png")
    (OUT / "outer.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
