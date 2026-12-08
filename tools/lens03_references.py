"""LENS-01/03 converged disk references and the disk filtering experiments (sections 3, 7, 8, 9, 10, 12).

Patches: 32 x 32 observer-aligned pixels at the 8K pitch (rows along the observer's radial angle alpha),
centred on rays chosen from a transparent-disk audit of the full sky at the seven film states:
  k1-body   first contributing crossing (on the 6-18 r_g annulus) of order 1, radius 9-13 r_g, median kappa
  k1-inner  order 1 at the inner edge (6.0-6.25 r_g)
  k2-body   order 2, radius 7-14 r_g, median kappa;  k2-strong: the same at the 90th percentile of kappa
  k2-inner  order 2 at the inner edge (6.0-6.4 r_g);  k3: order 3 where the audit finds one
Reference: the production shader point-sampling the source at level 0 (footprint 1/64 pixel) with
64 x 64 jittered rays per pixel, two independent seeds; their mean is the reference and half their
difference its uncertainty. Methods use the S1 layout (2 x 2 centred strata, half-pixel footprints):
production, production 8 x 8 (dense supersampling), the lens_disk modes, hardware anisotropy levels,
more taps, prefiltered radiance, and an emulation of two-pass exceptional integration (line, with flagged
pixels replaced by the same method at 8 x 8, for line and line-emission). Frequency factors are first removed (geometry only), then restored.
Errors: luminance, relative to the patch's reference mean; per pixel p50/p95/p99/max, patch-mean bias,
and fine detail (high-pass energy relative to the reference; > 1 aliasing or noise, < 1 blur).
Run from the project venv: python tools/lens03_references.py [state ...]
"""
from dataclasses import replace
import json
from math import pi
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

from lens02_footprint import frame
from lens02_frames import states
from lens02_gpu import ROOT
from lens03_disk import PITCH, SOURCES, DiskScene
from lens03_gpu import DiskAudit

OUT = ROOT / "renders/refinements/LENS-01/03/references"
LUMA = np.array([0.2126, 0.7152, 0.0722])
STATES = ("distant", "intermediate", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior")
TAPS32 = "#define LENS_DISK_TAPS 32\n"
METHODS = {
    "production": dict(),
    "production-8x8": dict(n=(8, 8)),
    "grad-iso": dict(disk="grad-iso"),
    "grad-a4": dict(disk="grad", anisotropy=4.0),
    "grad": dict(disk="grad"),
    "grad-smooth": dict(disk="grad-smooth"),
    "line": dict(disk="line"),
    "line-t32": dict(disk="line", extra=TAPS32),
    "line-emission": dict(disk="line-emission"),
    "prefiltered-grad": dict(disk="grad", extra="#define PREFILTERED\n"),
    "prefiltered-line": dict(disk="line", extra="#define PREFILTERED\n"),
    "line-8x8": dict(disk="line", n=(8, 8)),
    "line-emission-8x8": dict(disk="line-emission", n=(8, 8)),
}
TAUS = (0.03, 0.1, 0.3)
SHEET = ("production", "grad", "line", "line-emission", "prefiltered-line", "production-8x8")


def observer_radius(t):
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    fall = RadialInfall(60)
    return fall.radius_at_time(InfallTimeline(300).proper_time_at(t, fall))


def select_patches(names, grid=(384, 768)):
    audit = DiskAudit()
    rng = np.random.default_rng(7)
    h, w = grid
    alpha = np.clip((np.arange(h)[:, None] + rng.random((h, w))) / h * pi, 1e-3, pi - 1e-3)
    psi = (np.arange(w)[None, :] + rng.random((h, w))) / w * 2 * pi
    d, ea, ep = frame(alpha, psi)
    out = {}
    try:
        for name in names:
            r = observer_radius(states()[name])
            point, _, _, kappa, _ = audit.crossings(r, True, d, ea * PITCH * 0.5, ep * PITCH * 0.5)
            radius = np.linalg.norm(point, axis=-1)
            on = (radius >= 6.0) & (radius <= 18.0)
            first = np.where(on.any(-1), on.argmax(-1), -1)
            rad = np.take_along_axis(radius, np.maximum(first, 0)[..., None], -1)[..., 0]
            kap = np.take_along_axis(kappa[..., 0], np.maximum(first, 0)[..., None], -1)[..., 0]
            cats = {"k1-body": (first == 0) & (rad >= 9) & (rad <= 13), "k1-inner": (first == 0) & (rad >= 6) & (rad <= 6.25),
                    "k2-body": (first == 1) & (rad >= 7) & (rad <= 14), "k2-strong": (first == 1) & (rad >= 7) & (rad <= 14),
                    "k2-inner": (first == 1) & (rad >= 6) & (rad <= 6.4), "k3": first == 2}
            patches = {}
            for label, sel in cats.items():
                idx = np.argwhere(sel)
                if len(idx) == 0:
                    continue
                values = kap[sel]
                target = np.percentile(values, 90 if label == "k2-strong" else 50)
                i, j = idx[np.argmin(np.abs(values - target))]
                patches[label] = dict(alpha=float(alpha[i, j]), psi=float(psi[i, j]), radius=float(rad[i, j]),
                                      kappa_alpha_half_pixel=float(kap[i, j]), candidates=int(len(idx)))
            out[name] = dict(observer_radius=r, patches=patches)
            print(name, {k: (round(v["radius"], 2), round(v["kappa_alpha_half_pixel"], 4)) for k, v in patches.items()}, flush=True)
    finally:
        audit.close()
    return out


def box3(x):
    p = np.pad(x, 1, mode="edge")
    return sum(p[i:i + x.shape[0], j:j + x.shape[1]] for i in range(3) for j in range(3)) / 9.0


def metrics(img, ref, mask=None):
    lum, rl = img @ LUMA, ref @ LUMA
    m = max(rl.mean(), 1e-12)
    err = np.abs(lum - rl) / m
    hp_ref = ((rl - box3(rl)) ** 2).sum()
    out = {"bias": float(lum.mean() / m - 1), "err": [float(v) for v in np.percentile(err, (50, 95, 99, 100))],
           "detail": float(((lum - box3(lum)) ** 2).sum() / hp_ref) if hp_ref > 0 else None}
    if mask is not None and mask.sum() >= 4:
        out["err_order"] = [float(v) for v in np.percentile(err[mask], (50, 95, 99, 100))]
        out["bias_order"] = float(lum[mask].sum() / max(rl[mask].sum(), 1e-12) - 1)
    return out


def show(img, scale):
    x = np.clip(img / scale, 0, 1) ** (1 / 2.2)
    return Image.fromarray((x * 255).astype(np.uint8)).resize((128, 128), Image.Resampling.NEAREST)


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "references.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    chosen = select_patches(names)
    scene = DiskScene()
    results["renderer"] = scene.gl
    try:
        for name in names:
            t = states()[name]
            state = scene.renderer.state(t)
            entry = results.setdefault("states", {}).setdefault(name, {})
            entry["observer_radius"] = state["observer_radius"]
            entry["patches"] = chosen[name]["patches"]
            began = time.perf_counter()
            sheets = {}
            for source in SOURCES:
                for geometry_only in (True, False):
                    tag = f"{source}-{'nofreq' if geometry_only else 'freq'}"
                    for label, p in chosen[name]["patches"].items():
                        d, ea, ep = frame(np.array(p["alpha"]), np.array(p["psi"]))
                        args = (state, source, d, ea * PITCH, ep * PITCH)
                        r1, _ = scene.patch(*args, n=(64, 64), jitter=1.0, geometry_only=geometry_only)
                        r2, _ = scene.patch(*args, n=(64, 64), jitter=2.0, geometry_only=geometry_only)
                        ref = 0.5 * (r1 + r2)
                        _, probe = scene.patch(*args, disk="line", probe=True, geometry_only=geometry_only)
                        order = probe[..., 2]
                        k = int(label[1])
                        mask = order == k
                        rl = ref @ LUMA
                        res = {"reference_mean": float(rl.mean()),
                               "reference_uncertainty": [float(v) for v in np.percentile(0.5 * np.abs((r1 - r2) @ LUMA) / max(rl.mean(), 1e-12), (50, 95, 99))],
                               "pixels_of_order": int(mask.sum()),
                               "kappa_max_p50_p95": [float(v) for v in np.percentile(probe[..., :2].max(-1), (50, 95))]}
                        images = {}
                        for method, kw in METHODS.items():
                            images[method], _ = scene.patch(*args, geometry_only=geometry_only, **kw)
                            res[method] = metrics(images[method], ref, mask)
                        flag = probe[..., :2].max(-1)
                        for base in ("line", "line-emission"):
                            for tau in TAUS:
                                sel = flag > tau
                                combined = np.where(sel[..., None], images[f"{base}-8x8"], images[base])
                                key = f"two-pass tau {tau:g}" if base == "line" else f"two-pass emission tau {tau:g}"
                                res[key] = metrics(combined, ref, mask) | {"flagged": float(sel.mean())}
                        entry.setdefault("results", {}).setdefault(label, {})[tag] = res
                        if tag == "H-freq":
                            sheets[label] = (ref, {m: images[m] for m in SHEET})
                path.write_text(json.dumps(results, indent=1))
            # Sheet: per patch, the reference, the methods and their error maps (x5, white = 20% of the mean).
            rows = list(sheets)
            sheet = Image.new("RGB", (128 * (1 + len(SHEET)), len(rows) * 2 * 140), "black")
            pen = ImageDraw.Draw(sheet)
            for row, label in enumerate(rows):
                ref, ims = sheets[label]
                scale = max(np.percentile(ref, 99.5), 1e-9)
                y = row * 280
                sheet.paste(show(ref, scale), (0, y + 12))
                pen.text((2, y), f"{name} {label} reference", fill="white")
                m = max((ref @ LUMA).mean(), 1e-12)
                for col, method in enumerate(SHEET):
                    x = 128 * (col + 1)
                    sheet.paste(show(ims[method], scale), (x, y + 12))
                    err = np.abs((ims[method] - ref) @ LUMA) / m * 5
                    sheet.paste(Image.fromarray((np.clip(err, 0, 1) * 255).astype(np.uint8)).resize((128, 128), Image.Resampling.NEAREST), (x, y + 152))
                    pen.text((x + 2, y), method, fill="white")
            sheet.save(OUT / f"{name}-H-patches.png")
            print(f"{name}: {time.perf_counter() - began:.0f} s", flush=True)
    finally:
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:] or list(STATES))
