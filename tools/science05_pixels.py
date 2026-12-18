"""SCIENCE-01/05 section 4: the float64 reference on the renderer's equirectangular pixels, for the thin disk and the raised surfaces (CPU).

Point rays at pixel centres (the renderer's geometric-flag mapping, tools/science04_pixels.directions: longitude (x/W - 0.5) 2 pi, latitude from
the bottom row, forward -z, outward radial +z), optionally s x s stratified sub-pixel points averaged (the bridge to the renderer's 2 x 2).
Instantaneous: one observer state per image, no shutter. Per surface (C200 k = 0, 1, 4, 7):
  cover        sharp (any entry) and tapered (the accepted opacity at each entry, composited over three entries), per pixel
  first entry  kind (+1 top face, -1 bottom face, 2 outer rim, 3 inner rim), rho, plane crossings before it, g, mu, PG delay
  light        visible band, limb law, linear sRGB (D65, cosmic_engine.spectral) of a blackbody at g T(rho), composited with the tapered opacity;
               also bolometric g^4 F (1 + 2.06 mu)/2.373. Units: CIE-weighted W m^-2 sr^-1 (scaled to the renderer's units in science05_present).
Run: python tools/science05_pixels.py STATE R W [S]  -> renders/refinements/SCIENCE-01/05/pixels/STATE-W[-sS].npz"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science05_sphere as Q  # noqa: E402
import science05_surface as SF  # noqa: E402

OUT = SF.OUT / "pixels"
KS = (0.0, 1.0, 4.0, 7.0)


def directions(W, s=1):
    H = W // 2
    o = (np.arange(s) + 0.5) / s
    xs = (np.arange(W)[:, None] + o[None, :]).ravel() / W
    ys = (H - 1 - np.arange(H)[:, None] + (1 - o)[None, :]).ravel() / H      # top-down rows, counted from the bottom
    lon, lat = np.meshgrid((xs - 0.5) * 2 * np.pi, (ys - 0.5) * np.pi)
    d = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), -np.cos(lon) * np.cos(lat)], -1)
    return d.reshape(-1, 3), (H * s, W * s)


def box(a, s):
    if s == 1:
        return a
    h, w = a.shape[:2]
    return a.reshape(h // s, s, w // s, s, *a.shape[2:]).mean((1, 3))


def render(R, W, s=1, h=math.pi / 512):
    from cosmic_engine import spectral as S
    d, shape = directions(W, s)
    surf = [("C200", k) for k in KS]
    began = time.perf_counter()
    tr = SF.trace(R, d, surf, h=h)
    out = {"end": box((tr["end"] == 1).astype(np.float32).reshape(shape), s)}          # share of each pixel whose ray escapes
    for si, (e, k) in enumerate(surf):
        outer, width = SF.EXTENTS[e]
        trans = np.ones(d.shape[0])
        rgb = np.zeros((d.shape[0], 3))
        bol = np.zeros(d.shape[0])
        for m in range(SF.MAX_ENTRIES):
            em = SF.emission(R, tr, si, m)
            inn = tr["entries"][si] > m
            o = np.where(inn, Q.smoothstep((outer - np.nan_to_num(em["rho"], nan=outer)) / width), 0.0)
            lt = Q.lights(em, k)
            xyz = np.stack([lt["visX"], lt["visY"], lt["visZ"]], -1)
            rgb += (trans * o)[:, None] * S.to_srgb(xyz)
            bol += trans * o * lt["limb"]
            trans *= 1 - o
            if m == 0:
                first = em
        tag = f"k{k:g}"
        f = first["face"]
        out[f"{tag}_sharp"] = box((tr["entries"][si] > 0).astype(np.float32).reshape(shape), s)
        out[f"{tag}_cover"] = box((1 - trans).astype(np.float32).reshape(shape), s)
        out[f"{tag}_rgb"] = box(rgb.astype(np.float32).reshape(*shape, 3), s)
        out[f"{tag}_bol"] = box(bol.astype(np.float32).reshape(shape), s)
        if s == 1:
            out[f"{tag}_kind"] = tr["kind"][si, 0].reshape(shape)
            out[f"{tag}_order"] = tr["crossings"][si, 0].reshape(shape)
            for q in ("rho", "g", "mu", "delay"):
                out[f"{tag}_{q}"] = np.where(f | (q == "rho"), first[q], np.nan).astype(np.float32).reshape(shape)
    meta = {"R": R, "W": W, "subsamples": s, "h": h, "image_label": SF.IMAGE_LABEL, "counters": tr["counters"], "seconds": time.perf_counter() - began}
    return out, meta


def main(state, R, W, s=1):
    OUT.mkdir(parents=True, exist_ok=True)
    out, meta = render(R, W, s)
    name = f"{state}-{W}" + (f"-s{s}" if s > 1 else "")
    np.savez_compressed(OUT / f"{name}.npz", **out)
    (OUT / f"{name}.json").write_text(json.dumps(meta, indent=1))
    print(name, round(meta["seconds"]), meta["counters"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]) if len(sys.argv) > 4 else 1)
