"""RING-01/01 sections 9 and 11: trustworthy references for the strongly compressed disk images.

LENS-01/03's references used 64 x 64 jittered rays per pixel. A third-order pixel's footprint on the disk
is up to ~100 r_g long and thousands of times longer than it is wide (LENS-01/03 section 3), almost all of
it along the observer's radial angle alpha. Uniform 64 x 64 sampling puts only 64 rays along that axis.
Here the reference samples anisotropically: n_alpha x n_psi = 2048 x 8 (and 4096 x 16 for convergence) per
pixel, two independent seeds. The patches are LENS-01/03's (k2-strong and k3 at six states; k1-body as a
control), the sources H (full D09, frequency factors on), A (uniform) and E (filaments, linear).
Reported per patch: the old reference against the new one (the old reference's own error), the new
references' uncertainty and convergence, and against the new reference: production, line-emission S1, and
the two-pass emulations with 2 x 2, 3 x 3 and 4 x 4 subdivision of flagged pixels (line-emission at
4 x 4, 6 x 6 and 8 x 8 per pixel), as p95 / max of |error| / patch mean over the pixels of the patch's order,
and the patch-mean bias.
Run from the project venv: python tools/ring01_references.py [state ...]
"""
import json
import sys
import time

import numpy as np

from lens02_footprint import frame
from lens02_frames import states
from lens02_gpu import ROOT
from lens03_disk import PITCH, DiskScene
from lens03_references import LUMA

OUT = ROOT / "renders/refinements/RING-01/01/references"
OLD = ROOT / "renders/refinements/LENS-01/03/references/references.json"
STATES = ("distant", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior")
PATCHES = ("k1-body", "k2-strong", "k3")
SOURCES = (("H", False), ("A", True), ("E", True))


def stats(img, ref, mask):
    lum, rl = img @ LUMA, ref @ LUMA
    m = max(rl.mean(), 1e-12)
    err = (np.abs(lum - rl) / m)[mask] if mask.sum() >= 4 else np.abs(lum - rl).ravel() / m
    return dict(p95=float(np.percentile(err, 95)), max=float(err.max()), bias=float(lum.mean() / m - 1))


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    old = json.loads(OLD.read_text())
    path = OUT / "references.json"
    results = json.loads(path.read_text()) if path.exists() else {}
    scene = DiskScene()
    try:
        for name in names:
            state = scene.renderer.state(states()[name])
            for label in PATCHES:
                p = old["states"][name]["patches"].get(label)
                if p is None:
                    continue
                d, ea, ep = frame(np.array(p["alpha"]), np.array(p["psi"]))
                for source, geometry_only in SOURCES:
                    began = time.perf_counter()
                    args = (state, source, d, ea * PITCH, ep * PITCH)
                    kw = dict(geometry_only=geometry_only)
                    a1, _ = scene.patch(*args, n=(2048, 8), jitter=11.0, **kw)
                    a2, _ = scene.patch(*args, n=(2048, 8), jitter=12.0, **kw)
                    b1, _ = scene.patch(*args, n=(4096, 16), jitter=13.0, band_rays=1 << 21, **kw)
                    o1, _ = scene.patch(*args, n=(64, 64), jitter=1.0, **kw)
                    o2, _ = scene.patch(*args, n=(64, 64), jitter=2.0, **kw)
                    ref = (a1 + a2 + 4 * b1) / 6   # rays-weighted mean of the three dense references
                    _, probe = scene.patch(*args, disk="line-emission", probe=True, **kw)
                    mask = probe[..., 2] == int(label[1])
                    flag = (probe[..., :2].max(-1) > 0.03) | (probe[..., 3] > 0.02)
                    entry = {"pixels_of_order": int(mask.sum()), "flagged": float(flag.mean()),
                             "new_seeds_half_difference": stats(a1, a2, mask), "new_2048x8_vs_4096x16": stats(0.5 * (a1 + a2), b1, mask),
                             "old_64x64_vs_new": stats(0.5 * (o1 + o2), ref, mask), "old_seeds_half_difference": stats(o1, o2, mask)}
                    methods = {"production": scene.patch(*args, **kw)[0], "line-emission": scene.patch(*args, disk="line-emission", **kw)[0]}
                    for k in (2, 3, 4):
                        dense = scene.patch(*args, disk="line-emission", n=(2 * k, 2 * k), **kw)[0]
                        methods[f"two-pass {k}x{k}"] = np.where(flag[..., None], dense, methods["line-emission"])
                    methods["line-emission 16x16 everywhere"] = scene.patch(*args, disk="line-emission", n=(16, 16), **kw)[0]
                    for method, img in methods.items():
                        entry[method] = stats(img, ref, mask)
                        entry[method + " vs old reference"] = stats(img, 0.5 * (o1 + o2), mask)
                    results.setdefault(name, {}).setdefault(label, {})[f"{source}-{'nofreq' if geometry_only else 'freq'}"] = entry
                    print(name, label, source, f"{time.perf_counter() - began:.0f}s",
                          "old-vs-new p95 %.3f" % entry["old_64x64_vs_new"]["p95"], "seeds %.3f" % entry["new_seeds_half_difference"]["p95"],
                          " ".join(f"{m}:{entry[m]['p95']:.3f}" for m in methods), flush=True)
                    path.write_text(json.dumps(results, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1:] or list(STATES))
