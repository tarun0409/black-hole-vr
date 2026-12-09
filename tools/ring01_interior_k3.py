"""RING-01/01 section 11: the non-monotonic third-order convergence at 1 r_g.

The interior k3 patch of LENS-01/03 stays non-monotonic against the anisotropic dense reference of
tools/ring01_references.py (line-emission second pass 2 x 2: 278%, 3 x 3: 227%, 4 x 4: 332%, and 178% with
16 x 16 line-emission everywhere), so reference uncertainty does not explain it. Hypothesis: these
footprints are far from linear (kappa in the tens), and line-emission's taps follow the linearised major
axis across the whole (sub-)footprint, sampling disk points the true footprint never covers; subdivision
helps only once kappa / K is small. Tests on that patch (H, frequency factors on; also the A and E sources):
  point-like dense sampling   production disk (flat-space width, far below a texel) at n x n = 8, 16, 32
  hardware filter only        grad at 8, 16, 32 (corrected footprint, no taps)
  line-emission               at 8, 16, 32
  nonlinear fallback          the S1 line-emission image with flagged pixels replaced by point-like
                              sampling at 8 x 8 (emulating a second pass that does not filter over invalid
                              linearisations)
and the probe's kappa distribution over the patch (S1 and per sub-sample at 8 x 8).
Run from the project venv: python tools/ring01_interior_k3.py
"""
import json

import numpy as np

from lens02_footprint import frame
from lens02_frames import states
from lens02_gpu import ROOT
from lens03_disk import PITCH, DiskScene
from ring01_references import OLD, stats

OUT = ROOT / "renders/refinements/RING-01/01/references"
CASES = (("interior", "k3"), ("horizon", "k3"), ("cut-14rg", "k3"))


def main():
    old = json.loads(OLD.read_text())
    scene = DiskScene()
    result = {}
    try:
        for name, label in CASES:
            state = scene.renderer.state(states()[name])
            p = old["states"][name]["patches"][label]
            d, ea, ep = frame(np.array(p["alpha"]), np.array(p["psi"]))
            for source, geometry_only in (("H", False), ("A", True), ("E", True)):
                kw = dict(geometry_only=geometry_only)
                args = (state, source, d, ea * PITCH, ep * PITCH)
                a1 = scene.patch(*args, n=(2048, 8), jitter=11.0, **kw)[0]
                a2 = scene.patch(*args, n=(2048, 8), jitter=12.0, **kw)[0]
                b1 = scene.patch(*args, n=(512, 64), jitter=14.0, **kw)[0]     # balanced, as a check
                ref = (a1 + a2 + 2 * b1) / 4
                _, probe = scene.patch(*args, disk="line-emission", probe=True, **kw)
                _, probe8 = scene.patch(*args, disk="line-emission", probe=True, n=(8, 8), **kw)
                mask = probe[..., 2] == 3
                flag = (probe[..., :2].max(-1) > 0.03) | (probe[..., 3] > 0.02)
                entry = {"reference_seed_half_difference": stats(a1, a2, mask), "anisotropic_vs_balanced_reference": stats(0.5 * (a1 + a2), b1, mask),
                         "kappa_s1_p50_p95_max": [float(x) for x in np.percentile(probe[..., :2].max(-1)[mask], (50, 95, 100))] if mask.any() else None,
                         "kappa_8x8_p50_p95_max": [float(x) for x in np.percentile(probe8[..., :2].max(-1)[mask], (50, 95, 100))] if mask.any() else None}
                line = scene.patch(*args, disk="line-emission", **kw)[0]
                for n in (8, 16, 32):
                    entry[f"point-like {n}x{n}"] = stats(scene.patch(*args, n=(n, n), **kw)[0], ref, mask)
                    entry[f"grad {n}x{n}"] = stats(scene.patch(*args, disk="grad", n=(n, n), **kw)[0], ref, mask)
                    entry[f"line-emission {n}x{n}"] = stats(scene.patch(*args, disk="line-emission", n=(n, n), **kw)[0], ref, mask)
                fallback = np.where(flag[..., None], scene.patch(*args, n=(8, 8), **kw)[0], line)
                entry["nonlinear fallback (point-like 8x8 in flagged pixels)"] = stats(fallback, ref, mask)
                entry["line-emission S1"] = stats(line, ref, mask)
                result.setdefault(f"{name} {label}", {})[f"{source}-{'nofreq' if geometry_only else 'freq'}"] = entry
                print(name, label, source, {k: (round(v["p95"], 3) if isinstance(v, dict) else v) for k, v in entry.items()}, flush=True)
                (OUT / "interior-k3.json").write_text(json.dumps(result, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    main()
