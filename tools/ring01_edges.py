"""RING-01/01 section 13: exact straight-edge coverage against the uniform radial spread.

LENS-01/03's edges average the sharp inner edge over a uniform radial spread of the footprint's full radial
extent E = |e.V_x| + |e.V_y|. For a parallelogram the projected radius is the sum of two uniform variables:
its density is a trapezoid, not uniform. The experimental LENS_DISK_EDGE 2 (line-emission-exact) uses that
trapezoid's exact CDF for a straight edge across the linear footprint.
Coverage alone is isolated with a uniform sky (value 1) behind a disk whose emission is off: each pixel is its
uncovered fraction. Reference: 64 x 64 jittered rays (k1, k2 patches) or 2048 x 8 (k3), each with its own
point coverage. Also the uniform emitting disk (A) and the filaments (E) with a black sky.
Patches: LENS-01/03's k1-inner, k2-inner, k2-body and k3 at six states.
Run from the project venv: python tools/ring01_edges.py
"""
import json

import numpy as np

from lens02_footprint import frame
from lens02_frames import states
from lens02_gpu import ROOT
from lens03_disk import PITCH, DiskScene
from ring01_references import OLD, stats

OUT = ROOT / "renders/refinements/RING-01/01/edges"
STATES = ("distant", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior")
PATCHES = ("k1-inner", "k2-inner", "k2-body", "k3")
TESTS = (("coverage", dict(sky=1.0, luminosity=0.0, geometry_only=True), "H"),
         ("uniform disk", dict(geometry_only=True), "A"),
         ("filaments", dict(geometry_only=True), "E"))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    old = json.loads(OLD.read_text())
    scene = DiskScene()
    results = {}
    try:
        for name in STATES:
            state = scene.renderer.state(states()[name])
            for label in PATCHES:
                p = old["states"][name]["patches"].get(label)
                if p is None:
                    continue
                d, ea, ep = frame(np.array(p["alpha"]), np.array(p["psi"]))
                for test, kw, source in TESTS:
                    args = (state, source, d, ea * PITCH, ep * PITCH)
                    n = (2048, 8) if label == "k3" else (64, 64)
                    ref = 0.5 * (scene.patch(*args, n=n, jitter=21.0, **kw)[0] + scene.patch(*args, n=n, jitter=22.0, **kw)[0])
                    _, probe = scene.patch(*args, disk="line-emission", probe=True, **kw)
                    mask = probe[..., 2] == int(label[1])
                    entry = {"edge_pixels": int((probe[..., 3] > 0.02).sum())}
                    for method in ("production", "line-emission", "line-emission-exact"):
                        img = scene.patch(*args, **({} if method == "production" else {"disk": method}), **kw)[0]
                        entry[method] = stats(img, ref, mask)
                        edge = probe[..., 3] > 0.02
                        entry[method + " edge pixels"] = stats(img, ref, edge) if edge.sum() >= 4 else None
                    results.setdefault(name, {}).setdefault(label, {})[test] = entry
                    print(name, label, test, " ".join(f"{m}:{entry[m]['p95']:.4f}" for m in ("production", "line-emission", "line-emission-exact")),
                          "| edge px", entry["edge_pixels"], flush=True)
                (OUT / "edges.json").write_text(json.dumps(results, indent=1))
    finally:
        scene.close()


if __name__ == "__main__":
    main()
