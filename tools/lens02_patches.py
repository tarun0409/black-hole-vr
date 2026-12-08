"""LENS-01/02 converged diffuse-sky references and sampling comparisons on observer-aligned patches.

Patches are 32 x 32 pixels at the nominal 8K equirectangular interval (pi/3840 rad), aligned with the
observer's radial axis: rows step in alpha (the angle from the outward radial direction), columns in
azimuth, so the critical curve runs along rows. That is the hardest orientation for radial
integration; production frames (lens02_frames.py) show the camera's own orientations.

Reference (diffuse sky: band, galaxies, dust; geometry only, no disk): the observer-plane box
integral of each pixel, exact through the 1D lens map. Along alpha it is integrated uniformly in the
source angle Phi (step 0.001 rad) with weight dalpha = dPhi / Phi'(alpha), down to 1e-5 of a pixel from
the critical direction; along azimuth with 8 midpoints. The source is the GPU's own procedural
diffuse sky evaluated at the reference source directions. The reference is recomputed at half
resolution (step 0.002, 4 azimuths) to measure its own uncertainty.

Methods: production F0 at n x n uniform sub-samples (n = 2 is D09-S1-R3's S1; 4, 8, 16, 32 are numerical
controls) and the lens-footprint modes with S1 (2 x 2) and S0 (1 sample).
Run from the project venv: python tools/lens02_patches.py
"""
import json
from math import ceil, pi

import numpy as np
from PIL import Image, ImageDraw

from lens02_gpu import Context, OUT
from lens02_reference import lens_map

PITCH = pi / 3840
SIZE = 32
PSI0 = 0.3
STATES = [("distant", 60.0), ("intermediate", 30.0), ("cut-14rg", 14.0), ("strong", 5.0), ("photon", 3.1),
          ("horizon", 2.0), ("interior", 1.0)]


def patch_rows(m, kind):
    """Lower alpha edge of the first row, or None when the patch does not exist for this observer."""
    if kind == "ordinary":
        return m.edge - 1.0 - SIZE * PITCH / 2
    if kind == "near":
        return m.edge - (SIZE + 1) * PITCH
    if kind == "critical":
        return m.edge - (SIZE - 8) * PITCH
    if kind == "caustic":
        if m.phi[0] < pi:
            return None
        return float(m.inverse(pi)) - SIZE * PITCH / 2
    raise ValueError(kind)


def geometry(alpha, psi):
    sa, ca, sp, cp = np.sin(alpha), np.cos(alpha), np.sin(psi), np.cos(psi)
    d = np.stack((sa * cp, sa * sp, ca), -1)
    e_alpha = np.stack((ca * cp, ca * sp, -sa), -1)
    e_psi = np.stack((-sp, cp, np.zeros_like(alpha)), -1)
    return d, e_alpha, e_psi


def render(gpu, r, lo, dpsi, n, mode, sky="diffuse"):
    """Average of n x n uniform sub-samples per pixel with footprints of 1/n pixel."""
    k = (np.arange(SIZE * n) + 0.5) / n
    alpha = lo + k[:, None] * PITCH + 0 * k[None, :]
    psi = PSI0 + k[None, :] * dpsi + 0 * k[:, None]
    d, ea, ep = geometry(alpha, psi)
    arc = np.sin(alpha) * dpsi
    light, path, probe, ms = gpu.trace(r, True, d, ep * (arc / n)[..., None], ea * (PITCH / n), mode=mode,
                                       geometry_only=True, no_disk=True, sky=sky)
    img = light.reshape(SIZE, n, SIZE, n, 3).mean((1, 3))
    return img, ms, path, probe


def reference(gpu, m, r, lo, dpsi, step=0.001, azimuths=8, cut=1e-5):
    out = np.zeros((SIZE, SIZE, 3))
    total = 0
    for i in range(SIZE):
        a_lo = lo + i * PITCH
        a_hi = min(a_lo + PITCH, m.edge - cut * PITCH)
        if a_hi <= a_lo:
            continue
        p_lo, p_hi = float(m(a_lo)), float(m(a_hi))
        count = max(16, ceil((p_hi - p_lo) / step))
        phis = p_lo + (np.arange(count) + 0.5) * (p_hi - p_lo) / count
        alphas = m.inverse(phis)
        weights = (p_hi - p_lo) / count / m.derivative(alphas)
        psis = PSI0 + (np.arange(SIZE * azimuths) + 0.5) / azimuths * dpsi
        P, Q = np.meshgrid(phis, psis, indexing="ij")
        source = np.stack((np.sin(P) * np.cos(Q), np.sin(P) * np.sin(Q), np.cos(P)), -1)
        values = np.zeros((count, SIZE * azimuths, 3))
        rows = max(1, 2 ** 22 // (SIZE * azimuths))
        for s in range(0, count, rows):
            values[s:s + rows] = gpu.source(source[s:s + rows], 1e-7, 1, r=r)
        column = (weights[:, None, None] * values).sum(0) / PITCH
        out[i] = column.reshape(SIZE, azimuths, 3).mean(1)
        total += count * SIZE * azimuths
    return out, total


def stats(img, ref):
    lum = np.array([0.2126, 0.7152, 0.0722])
    a, b = img @ lum, ref @ lum
    scale = b.mean()
    err = np.abs(a - b) / scale
    return dict(p50=float(np.percentile(err, 50)), p95=float(np.percentile(err, 95)),
                p99=float(np.percentile(err, 99)), max=float(err.max()),
                bias=float((a.mean() - b.mean()) / scale))


def display(x, scale):
    y = x / scale * 0.18
    return np.clip(255 * (y / (1 + y)) ** (1 / 2.2), 0, 255).astype(np.uint8)


def run():
    dest = OUT / "patches"
    dest.mkdir(parents=True, exist_ok=True)
    gpu = Context()
    results = {}
    try:
        for name, r in STATES:
            m = lens_map(r, True)
            for kind in ("ordinary", "near", "critical", "caustic"):
                lo = patch_rows(m, kind)
                if lo is None:
                    continue
                dpsi = PITCH / np.sin(lo + SIZE * PITCH / 2)
                ref, evaluations = reference(gpu, m, r, lo, dpsi)
                coarse, _ = reference(gpu, m, r, lo, dpsi, step=0.002, azimuths=4)
                entry = dict(r=r, alpha_lo_deg=float(np.degrees(lo)),
                             delta_first_row_px=float((m.edge - lo) / PITCH),
                             reference_evaluations=int(evaluations),
                             reference_uncertainty=stats(coarse, ref), methods={})
                images = {"reference": ref}
                for label, n, mode in (("F0 S1 (production)", 2, "off"), ("F0 4x4", 4, "off"), ("F0 8x8", 8, "off"),
                                       ("F0 16x16", 16, "off"), ("F0 32x32", 32, "off"),
                                       ("lens S1", 2, "point"), ("lens S0", 1, "point"), ("lens S1 linear", 2, "linear")):
                    img, ms, path, probe = render(gpu, r, lo, dpsi, n, mode)
                    entry["methods"][label] = dict(stats(img, ref), gpu_ms=ms, samples_per_pixel=n * n)
                    images[label] = img
                results[f"{name}/{kind}"] = entry
                lum = np.array([0.2126, 0.7152, 0.0722])
                scale = (ref @ lum).mean()
                keys = ("reference", "F0 S1 (production)", "F0 16x16", "lens S1")
                tile = 192
                sheet = Image.new("RGB", (tile * 4, (tile + 20) * 2), (18, 20, 23))
                draw = ImageDraw.Draw(sheet)
                for j, key in enumerate(keys):
                    sheet.paste(Image.fromarray(display(images[key], scale)).resize((tile, tile), Image.NEAREST),
                                (j * tile, 20))
                    draw.text((j * tile + 4, 4), key, fill="white")
                    if key != "reference":
                        err = np.abs((images[key] - ref) @ lum) / scale
                        heat = np.clip(255 * err / 0.5, 0, 255).astype(np.uint8)
                        sheet.paste(Image.fromarray(heat).resize((tile, tile), Image.NEAREST), (j * tile, tile + 40))
                        draw.text((j * tile + 4, tile + 24), "|error| / mean, white = 50%", fill="white")
                sheet.save(dest / f"{name}-{kind}.png")
                print(name, kind, {k: round(v["p95"], 4) for k, v in entry["methods"].items()}, flush=True)
                (dest / "patches.json").write_text(json.dumps(dict(renderer=gpu.renderer, pitch_rad=PITCH,
                                                                   results=results), indent=1))
    finally:
        gpu.close()


if __name__ == "__main__":
    run()
