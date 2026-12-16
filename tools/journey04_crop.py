"""JOURNEY-01/04 section 4: is the central 2048-cell part of D3's 4096-cell texture the same material? (RTX 3050)

fields   level 0 and every mip level of the field and of the response map, full against crop, over the cells inside the crop
frames   the film at distant, near, strong-field and interior radii with D3 at 4096 cells and with its crop: linear and display
         differences over the sphere, and the same for the oblique and second-image directions (any direction that meets the disk)
Output: renders/refinements/JOURNEY-01/04/crop/. Run: python tools/journey04_crop.py [fields|frames]"""
import sys

import numpy as np

from journey04_state import L, OUT, Study, save_json

RADII = (300.0, 190.0, 150.0, 60.0, 14.0, 5.2, 3.0, 2.0, 1.0, 0.76)


def levels(tex, comps):
    n, out, k = tex.size[0], [], 0
    while n >= 1:
        out.append(np.frombuffer(tex.read(level=k, alignment=1), np.float16).reshape(n, n, comps).copy())
        n, k = n // 2, k + 1
    return out


def fields():
    res, keep = {}, {}
    for v in ("fine", "crop"):
        with Study(v, width=512) as s:
            for time in (0.0, 91.7, 119.123456):
                s.r.flow.extra.update(time)
                f, m = s.r.flow.extra.fields[2], s.r.flow.extra.materials[2]
                keep[v, time] = (levels(f.texture, f.components), levels(m.map, 4))
            if v == "fine":
                norm = (f.gain, f.normalization, f.split_norm, dict(f.morph), list(m.norm))
            else:
                res["calibration_equal"] = norm == (f.gain, f.normalization, f.split_norm, dict(f.morph), list(m.norm))
                res["extent"], res["texel"], res["size"] = f.extent, f.texel, f.settings.size
    for time in (0.0, 91.7, 119.123456):
        for j, what in enumerate(("field", "map")):
            a, b = keep["fine", time][j], keep["crop", time][j]
            rows = []
            for k, c in enumerate(b):
                n, big = c.shape[0], a[k]
                o = (big.shape[0] - n) // 2
                q = big[o:o + n, o:o + n] if big.shape[0] >= 2 * n and big.shape[0] - n == 2 * o and n > 1 else None
                rows.append(None if q is None else {"level": k, "equal": bool((q == c).all()), "differ": int((q != c).any(-1).sum()), "max": float(np.abs(q.astype(float) - c).max())})
            res[f"{what} at {time}"] = rows
            print(what, time, [(r["level"], r["equal"], r["differ"]) for r in rows if r], flush=True)
    print({k: v for k, v in res.items() if not isinstance(v, list)})
    save_json(OUT / "crop/fields.json", res)


def frames(width=4096):
    keep, res = {}, {}
    for v in ("fine", "crop", "control"):
        with Study(v, width=width) as s:
            for R in RADII:
                t = s.at_radius(R)["t"]
                img, meta = s.eight(t)
                lin = s.linear()
                if v == "fine":
                    keep[R] = (img, lin)
                    continue
                a, b = keep[R]
                d, e = np.abs(img.astype(int) - a.astype(int)).max(-1), np.abs(lin - b) @ L
                y = b @ L
                res.setdefault(v, {})[f"{R:g}"] = q = {"pixels_changed": int((d > 0).sum()), "max_code": int(d.max()), "code_rms": float(np.sqrt((d.astype(float) ** 2).mean())),
                                                       "linear_equal_pixels": float((e == 0).mean()), "max_linear": float(e.max()), "max_linear_relative": float((e / np.maximum(y, 1e-6)).max())}
                print(v, R, q, flush=True)
    save_json(OUT / "crop/frames.json", res)


if __name__ == "__main__":
    for what in sys.argv[1:] or ("fields", "frames"):
        {"fields": fields, "frames": frames}[what]()
