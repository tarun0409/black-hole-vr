"""LENS-01/03 section 11: sky-disk compositing.

In the lens modes the sky of a sample is integrated over the sample's whole mapped footprint and added
once, after the orbit, weighted by the centre ray's remaining transmission (1 - coverage at each disk
crossing). Where the disk covers part of the footprint, sky that lies behind the disk is therefore
averaged in and scaled down, rather than excluded. This test isolates that term: the disk's emission is
switched off (an opaque black disk) so every pixel is composited sky only.

Skies (lens02_gpu): uniform (transmission alone), ribbon (a narrow bright band), wave (fine diffuse
structure), stars (point stars only). Patches as tools/lens03_references.py, at four states.
Reference: per-ray compositing, 48 x 48 jittered rays per pixel (two seeds), each with its own point
coverage and its own small sky footprint. Methods (S1): the accepted lens-point sky with the production
disk coverage; with the line-emission disk coverage (box-averaged edges); the same with the two-pass
emulation (flagged pixels at 8 x 8); and production-coverage 8 x 8 (per-ray compositing at 64 rays).
Errors relative to the patch reference mean: per pixel, per 4 x 4 block (star flux placement), and the
patch total.
Run from the project venv: python tools/lens03_compositing.py
"""
import json
import time

import numpy as np

from lens02_footprint import frame
from lens02_frames import states
from lens02_gpu import ROOT
from lens03_disk import PITCH, DiskScene
from lens03_references import LUMA, select_patches

OUT = ROOT / "renders/refinements/LENS-01/03/compositing"
STATES = ("intermediate", "cut-14rg", "photon-sphere", "horizon")
SKIES = ("uniform", "ribbon", "wave", "stars")
METHODS = {"point + production coverage": dict(), "point + line-emission coverage": dict(disk="line-emission"),
           "point + production coverage 8x8": dict(n=(8, 8)), "point + line-emission 8x8": dict(disk="line-emission", n=(8, 8))}


def stats(img, ref):
    lum, rl = img @ LUMA, ref @ LUMA
    m = max(rl.mean(), 1e-12)
    err = np.abs(lum - rl) / m
    block = lambda x: x.reshape(8, 4, 8, 4).mean((1, 3))
    berr = np.abs(block(lum) - block(rl)) / m
    return {"total": float(lum.mean() / m - 1), "pixel_p95_p99_max": [float(v) for v in np.percentile(err, (95, 99, 100))],
            "block4_p95_max": [float(v) for v in np.percentile(berr, (95, 100))]}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    chosen = select_patches(STATES)
    scene = DiskScene()
    result = {"renderer": scene.gl, "states": {}}
    try:
        for name in STATES:
            began = time.perf_counter()
            state = scene.renderer.state(states()[name])
            entry = result["states"].setdefault(name, {})
            for label, p in chosen[name]["patches"].items():
                d, ea, ep = frame(np.array(p["alpha"]), np.array(p["psi"]))
                args = (state, "H", d, ea * PITCH, ep * PITCH)
                for sky in SKIES:
                    s = f"lens:{sky}"
                    r1, _ = scene.patch(*args, n=(48, 48), jitter=1.0, sky=s, luminosity=0.0)
                    r2, _ = scene.patch(*args, n=(48, 48), jitter=2.0, sky=s, luminosity=0.0)
                    ref = 0.5 * (r1 + r2)
                    m = max((ref @ LUMA).mean(), 1e-12)
                    res = {"reference_mean": float(m),
                           "reference_uncertainty_p95": float(np.percentile(0.5 * np.abs((r1 - r2) @ LUMA) / m, 95))}
                    images = {}
                    for method, kw in METHODS.items():
                        images[method], _ = scene.patch(*args, sky=s, luminosity=0.0, **kw)
                        res[method] = stats(images[method], ref)
                    _, probe = scene.patch(*args, disk="line-emission", probe=True, sky=s, luminosity=0.0)
                    flag = probe[..., :2].max(-1) > 0.03
                    two = np.where(flag[..., None], images["point + line-emission 8x8"], images["point + line-emission coverage"])
                    res["point + line-emission two-pass"] = stats(two, ref) | {"flagged": float(flag.mean())}
                    flag = flag | (probe[..., 3] > 0.02)
                    two = np.where(flag[..., None], images["point + line-emission 8x8"], images["point + line-emission coverage"])
                    res["point + line-emission two-pass with edges"] = stats(two, ref) | {"flagged": float(flag.mean())}
                    entry.setdefault(label, {})[sky] = res
            (OUT / "compositing.json").write_text(json.dumps(result, indent=1))
            print(f"{name}: {time.perf_counter() - began:.0f} s", flush=True)
    finally:
        scene.close()


if __name__ == "__main__":
    main()
