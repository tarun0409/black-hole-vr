"""SKY-01/03 section 7: the faint-source mean map that remains under the hybrid. CPU only.

The fallback reads the faint mean map (stars below the explicit set, binned per GL cube texel at 512 per face edge
and divided by the texel's solid angle) at a mip level set by the kernel size; GL builds the mips by unweighted 2 x 2
averaging of radiance, although texel solid angles vary across a face (corner texels subtend about 0.19 of a
face-centre texel). Measured for the sky02 catalogue (seed 7) and seed 11, with the explicit set at 4096:
  mip bias      per level, the GL (unweighted) mip against the solid-angle-weighted (flux-conserving) average:
                |ratio - 1| at face centres, edges and corners (p50, p99, max); the aggregate flux of each level
  seams         relative difference between texels adjacent across a face edge against texels adjacent within a
                face (the same distance from the edge): if the seam ratio is ~1, the seams are invisible in the
                statistics of the map itself; at levels 0, 3, 5
  density       stars per texel (the faint population) at levels 0, 3, 5, 7, in the galactic plane (|b| < 5 deg) and
                at high latitude (|b| > 60 deg): the Poisson relative noise of the mean that a fallback reads
Run from the project venv: python tools/sky03_meanmap.py
"""
from dataclasses import replace
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_catalogue as SC  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/03/meanmap"


def down_unweighted(a):
    return 0.25 * (a[:, 0::2, 0::2] + a[:, 1::2, 0::2] + a[:, 0::2, 1::2] + a[:, 1::2, 1::2])


def down_weighted(a, w):
    f = a * w
    num = f[:, 0::2, 0::2] + f[:, 1::2, 0::2] + f[:, 0::2, 1::2] + f[:, 1::2, 1::2]
    ww = w[:, 0::2, 0::2] + w[:, 1::2, 0::2] + w[:, 0::2, 1::2] + w[:, 1::2, 1::2]
    return num / ww, ww


def regions(n):
    i = np.arange(n)
    u = (i + 0.5) / n * 2 - 1
    x, y = np.meshgrid(u, u, indexing="xy")
    r = np.maximum(np.abs(x), np.abs(y))
    corner = (np.abs(x) > 0.8) & (np.abs(y) > 0.8)
    edge = (r > 0.9) & ~corner
    centre = r < 0.2
    return dict(centre=centre, edge=edge, corner=corner)


def study(seed):
    st = replace(SC.preset("sky02"), seed=seed)
    a = SC.build(st)
    lum = a.mean @ SC.LUMA                                     # (6, 512, 512) radiance of the faint mean map
    n = lum.shape[1]
    w = np.broadcast_to(SC.cube_texel_solid_angle(n)[None], lum.shape).copy()
    out = dict(seed=seed, total_flux=float((lum * w).sum()))
    gl, wt, ww = lum, lum, w
    levels = {}
    for level in range(1, 9):
        gl = down_unweighted(gl)
        wt, ww = down_weighted(wt, ww)
        size = gl.shape[1]
        ratio = gl / np.maximum(wt, 1e-30)
        reg = regions(size)
        e = dict(size=size, flux_ratio_gl_over_true=float((gl * ww).sum() / (wt * ww).sum()))
        for k, m in reg.items():
            if m.any():
                d = np.abs(ratio[:, m] - 1).ravel()
                e[k] = [float(x) for x in np.percentile(d, [50, 99, 100])]
        levels[str(level)] = e
    out["mip_bias_abs_p50_p99_max"] = levels
    # Seams: GL cube face adjacency, edge texels against their neighbours across the seam (via directions).
    seams = {}
    for level in (0, 3, 5):
        m = lum
        for _ in range(level):
            m = down_unweighted(m)
        size = m.shape[1]
        d = SC.cube_directions(size).reshape(6, size, size, 3)
        step = 1.0 / size
        rel_seam, rel_in = [], []
        for f in range(6):
            for side in ("top", "bottom", "left", "right"):
                if side == "top":
                    j, i = np.zeros(size, int), np.arange(size); jn, inn = j + 1, i
                elif side == "bottom":
                    j, i = np.full(size, size - 1), np.arange(size); jn, inn = j - 1, i
                elif side == "left":
                    j, i = np.arange(size), np.zeros(size, int); jn, inn = j, i + 1
                else:
                    j, i = np.arange(size), np.full(size, size - 1); jn, inn = j, i - 1
                v = d[f, j, i]
                inward = d[f, jn, inn] - v
                across = v - inward                       # the direction one texel beyond the edge
                across /= np.linalg.norm(across, axis=1, keepdims=True)
                face, sc, tc, ma = SC.cube_face_coords(across)
                ii = np.clip(((sc / ma) * 0.5 + 0.5) * size, 0, size - 1).astype(int)
                jj = np.clip(((tc / ma) * 0.5 + 0.5) * size, 0, size - 1).astype(int)
                here, there, inside = m[f, j, i], m[face, jj, ii], m[f, jn, inn]
                ok = face != f
                rel_seam.append(np.abs(there[ok] - here[ok]) / np.maximum(0.5 * (there[ok] + here[ok]), 1e-30))
                rel_in.append(np.abs(inside - here) / np.maximum(0.5 * (inside + here), 1e-30))
        rs, ri = np.concatenate(rel_seam), np.concatenate(rel_in)
        seams[str(level)] = dict(size=size, across_seam_p50_p95=[float(x) for x in np.percentile(rs, [50, 95])],
                                 within_face_p50_p95=[float(x) for x in np.percentile(ri, [50, 95])],
                                 ratio_of_medians=float(np.median(rs) / max(np.median(ri), 1e-30)))
    out["seams"] = seams
    # Density of the faint population per texel.
    m = SC.model_catalogue(st)
    lumc = m["rgb"] @ SC.LUMA
    faint = ~SC._bright_set(lumc, st.bright_n)
    fr = SC.galactic_frame(st.centre_angle_deg)
    dw = m["direction"][faint] @ fr.T
    dw /= np.linalg.norm(dw, axis=1, keepdims=True)
    b = np.degrees(np.arcsin(np.clip(m["direction"][faint][:, 2], -1, 1)))
    dens = {}
    for level in (0, 3, 5, 7):
        size = 512 >> level
        face, sc, tc, ma = SC.cube_face_coords(dw)
        ii = np.clip(((sc / ma) * 0.5 + 0.5) * size, 0, size - 1).astype(int)
        jj = np.clip(((tc / ma) * 0.5 + 0.5) * size, 0, size - 1).astype(int)
        key = (face * size + jj) * size + ii
        counts = np.bincount(key, minlength=6 * size * size)
        e = {}
        for name, sel in (("plane |b|<5", np.abs(b) < 5), ("high |b|>60", np.abs(b) > 60)):
            ks = np.unique(key[sel])
            c = counts[ks]
            e[name] = dict(median_stars=float(np.median(c)), p5_stars=float(np.percentile(c, 5)),
                           poisson_rel_noise_median=float(1 / np.sqrt(max(np.median(c), 1))))
        dens[str(level)] = dict(size=size, **e)
    out["density"] = dens
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    for seed in [int(x) for x in sys.argv[1:]] or (7, 11):
        try:
            result[str(seed)] = study(seed)
        except FileNotFoundError as e:
            result[str(seed)] = dict(error=str(e))
        print(seed, json.dumps(result[str(seed)])[:3000], flush=True)
    (OUT / "meanmap.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
