"""LENS-01/02 stellar flux tests on observer-aligned 8K patches (stars only, geometry only, no disk).

The production star catalogue (lens02_catalogue, verified against the GPU) is mapped forward through
the exact lens map: every image of every star in the patch, with its position and magnification
mu = |sin alpha / (sin Phi dPhi/dalpha)|. A star's source flux F is its integrated radiance; an image
should carry mu F, whatever the rendering does to its shape.

For each isolated image (all other images within 8 pixels together below 5% of its flux) the rendered patch
gives, over a 9 x 9 window: integrated flux / (mu F), centroid offset from the exact image, and
radial and tangential RMS widths (pixels). Each method is rendered at 8 sub-pixel phases (the patch
grid shifted by k/8 pixel along the radial axis, which carries the compression), giving each image's
flux variation across phases: the flicker a star shows as it drifts across the pixel grid (DNGR's
criterion was a 2% spread).
Methods: production F0 S1 (2 x 2), F0 16 x 16 (numerical control for the finite production stars),
lens point stars S1, lens finite stars S1.
Run from the project venv: python tools/lens02_stars.py
"""
import json
from math import pi

import numpy as np

from lens02_catalogue import catalogue
from lens02_gpu import Context, OUT
from lens02_reference import lens_map

PITCH = pi / 3840
SIZE = 128
PSI0 = 0.3
PHASES = 8
CASES = [("distant", 60.0, "ordinary"), ("distant", 60.0, "near"), ("cut-14rg", 14.0, "ordinary"),
         ("cut-14rg", 14.0, "near"), ("cut-14rg", 14.0, "caustic"), ("photon", 3.1, "near"),
         ("photon", 3.1, "caustic"), ("interior", 1.0, "near")]
METHODS = (("F0 S1 (production)", 2, "off"), ("F0 16x16", 16, "off"), ("lens point S1", 2, "point"),
           ("lens finite S1", 2, "finite"))


def rows_start(m, kind):
    if kind == "ordinary":
        return m.edge - 1.0
    if kind == "near":
        return m.edge - (SIZE + 1) * PITCH
    if kind == "caustic":
        return float(m.inverse(pi)) - SIZE * PITCH / 2
    raise ValueError(kind)


def geometry(alpha, psi):
    sa, ca, sp, cp = np.sin(alpha), np.cos(alpha), np.sin(psi), np.cos(psi)
    return (np.stack((sa * cp, sa * sp, ca), -1), np.stack((ca * cp, ca * sp, -sa), -1),
            np.stack((-sp, cp, 0 * alpha), -1))


def render(gpu, r, lo, dpsi, n, mode):
    k = (np.arange(SIZE * n) + 0.5) / n
    alpha = lo + k[:, None] * PITCH + 0 * k[None, :]
    psi = PSI0 + k[None, :] * dpsi + 0 * k[:, None]
    d, ea, ep = geometry(alpha, psi)
    arc = np.sin(alpha) * dpsi
    light, *_ = gpu.trace(r, True, d, ep * (arc / n)[..., None], ea * (PITCH / n), mode=mode,
                          geometry_only=True, no_disk=True, sky="stars")
    return light.reshape(SIZE, n, SIZE, n, 3).mean((1, 3))


def star_images(m, lo, dpsi, phase_span):
    """Exact images in the patch rows (plus margin) for the catalogue stars that can land there."""
    hi = lo + (SIZE + phase_span) * PITCH
    a = np.linspace(lo, min(hi, m.edge - 1e-9), 400)
    p_lo, p_hi = float(m(a[0])), float(m(a[-1]))
    phis = np.linspace(p_lo, p_hi, int((p_hi - p_lo) / 0.004) + 2)
    psis = PSI0 + np.linspace(-2, SIZE + 2, 40) * dpsi
    P, Q = np.meshgrid(phis, psis, indexing="ij")
    region = np.stack((np.sin(P) * np.cos(Q), np.sin(P) * np.sin(Q), np.cos(P)), -1).reshape(-1, 3)
    region = np.concatenate([region, region * np.array([-1, -1, 1])])     # the opposite azimuth side
    cat = catalogue(region[:: max(1, len(region) // 200000)], pad=1)
    theta = np.arccos(np.clip(cat["direction"][:, 2], -1, 1))
    azimuth = np.arctan2(cat["direction"][:, 1], cat["direction"][:, 0])
    images = []
    for side in (1, -1):
        psi_img = np.mod(azimuth + (0 if side == 1 else pi), 2 * pi)
        col = (psi_img - PSI0) / dpsi
        near = (col > -3) & (col < SIZE + 3)
        for n in range(0, 8):
            target = (theta + 2 * pi * n) if side == 1 else (2 * pi - theta + 2 * pi * n)
            ok = near & (target >= p_lo) & (target <= p_hi)
            if not ok.any():
                continue
            alpha = m.inverse(target[ok])
            mu = np.abs(np.sin(alpha) / (np.sin(theta[ok]) * m.derivative(alpha)))
            for idx, al, c, u in zip(np.flatnonzero(ok), alpha, col[ok], mu):
                images.append(dict(star=int(idx), order=n, side=side, alpha=float(al), col=float(c), mu=float(u),
                                   flux=float(cat["flux"][idx] @ [0.2126, 0.7152, 0.0722])))
    return images


def measure(img, image, lo, dpsi, alpha_mid):
    lum = img @ np.array([0.2126, 0.7152, 0.0722])
    row = (image["alpha"] - lo) / PITCH
    i0, j0 = int(row), int(image["col"])
    if i0 < 8 or j0 < 8 or i0 >= SIZE - 8 or j0 >= SIZE - 8:
        return None
    win = lum[i0 - 4:i0 + 5, j0 - 4:j0 + 5]
    area = PITCH * PITCH                      # pixel solid angle (arc pitch = PITCH at the patch centre)
    flux = win.sum() * area
    if flux <= 0:
        return dict(flux_ratio=0.0)
    ys, xs = np.mgrid[i0 - 4:i0 + 5, j0 - 4:j0 + 5] + 0.5
    cy, cx = (win * ys).sum() / win.sum(), (win * xs).sum() / win.sum()
    wr = np.sqrt(max((win * (ys - cy) ** 2).sum() / win.sum(), 0))
    wt = np.sqrt(max((win * (xs - cx) ** 2).sum() / win.sum(), 0))
    return dict(flux_ratio=flux / (image["mu"] * image["flux"]), centroid_px=float(np.hypot(cy - row, cx - image["col"])),
                radial_width_px=float(wr), tangential_width_px=float(wt))


def run():
    dest = OUT / "stars"
    dest.mkdir(parents=True, exist_ok=True)
    gpu = Context()
    results = {}
    try:
        for name, r, kind in CASES:
            m = lens_map(r, True)
            lo0 = rows_start(m, kind)
            dpsi = PITCH / np.sin(lo0 + SIZE * PITCH / 2)
            images = star_images(m, lo0, dpsi, 1.0)
            # Isolated images, bright enough to measure: the total flux of all other images within
            # 8 pixels (binned) must stay below 5% of the image's own.
            alphas = np.array([x["alpha"] for x in images]); cols = np.array([x["col"] for x in images])
            fluxes = np.array([x["mu"] * x["flux"] for x in images])
            rows = np.floor((alphas - lo0) / PITCH).astype(int) + 8
            cells = np.floor(cols).astype(int) + 8
            grid = np.zeros((SIZE + 24, SIZE + 24))
            inside = (rows >= 0) & (rows < SIZE + 24) & (cells >= 0) & (cells < SIZE + 24)
            np.add.at(grid, (rows[inside], cells[inside]), fluxes[inside])
            padded = np.pad(grid, 8)
            window = sum(padded[8 + di:8 + di + grid.shape[0], 8 + dj:8 + dj + grid.shape[1]]
                         for di in range(-8, 9) for dj in range(-8, 9))
            floor = 1e-4 * fluxes.max() if len(fluxes) else 0
            keep = [k for k in np.flatnonzero(inside & (fluxes > floor))
                    if window[rows[k], cells[k]] - fluxes[k] < 0.05 * fluxes[k]]
            entry = dict(r=r, patch=kind, images_in_patch=len(images), isolated=len(keep), methods={})
            luma = np.array([0.2126, 0.7152, 0.0722])
            for label, n, mode in METHODS:
                per_image = {k: [] for k in keep}
                field = []
                for phase in range(PHASES):
                    lo = lo0 + phase / PHASES * PITCH
                    img = render(gpu, r, lo, dpsi, n, mode)
                    for k in keep:
                        result = measure(img, images[k], lo, dpsi, lo + SIZE * PITCH / 2)
                        if result is not None:
                            per_image[k].append(result)
                    # Crowded field: all rendered flux in the interior against the exact images there.
                    rendered = (img[8:-8, 8:-8] @ luma).sum() * PITCH * PITCH
                    inner = [(alphas - lo) / PITCH, cols]
                    sel = (inner[0] >= 8) & (inner[0] < SIZE - 8) & (inner[1] >= 8) & (inner[1] < SIZE - 8)
                    field.append(rendered / max(fluxes[sel].sum(), 1e-30))
                field = np.array(field)
                entry.setdefault("field_flux", {})[label] = dict(ratio_mean=float(field.mean()),
                                                                phase_spread=float((field.max() - field.min()) / field.mean()))
                ratios, spread, centroid, wr, wt, mus = [], [], [], [], [], []
                for k, rows in per_image.items():
                    if len(rows) < PHASES:
                        continue
                    f = np.array([x["flux_ratio"] for x in rows])
                    ratios.append(f.mean())
                    spread.append((f.max() - f.min()) / max(f.mean(), 1e-12))
                    centroid.append(np.mean([x.get("centroid_px", np.nan) for x in rows]))
                    wr.append(np.mean([x.get("radial_width_px", np.nan) for x in rows]))
                    wt.append(np.mean([x.get("tangential_width_px", np.nan) for x in rows]))
                    mus.append(images[k]["mu"])
                if not ratios:
                    continue
                pct = lambda v: np.nanpercentile(v, [5, 50, 95]).tolist()
                entry["methods"][label] = dict(images=len(ratios), flux_ratio_p5_p50_p95=pct(ratios),
                                               phase_spread_p50_p95_max=np.nanpercentile(spread, [50, 95, 100]).tolist(),
                                               centroid_px_p50_p95=np.nanpercentile(centroid, [50, 95]).tolist(),
                                               radial_width_px_p50=float(np.nanmedian(wr)),
                                               tangential_width_px_p50=float(np.nanmedian(wt)),
                                               mu_p5_p50_p95=pct(mus))
                print(name, kind, label, json.dumps({k: (np.round(v, 3).tolist() if isinstance(v, list) else round(v, 3))
                                                     for k, v in entry["methods"][label].items()}), flush=True)
            results[f"{name}/{kind}"] = entry
            (dest / "stars.json").write_text(json.dumps(dict(renderer=gpu.renderer, phases=PHASES, results=results), indent=1))
    finally:
        gpu.close()


if __name__ == "__main__":
    run()
