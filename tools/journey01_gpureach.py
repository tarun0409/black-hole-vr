"""JOURNEY-01/01 section 10: the renderer's own disk-plane crossings at large radii against the float64 reference.

tools/lens03_gpu.DiskAudit runs the production lensed_scene (accurate stepping, as the offline renderer) with the disk made
transparent and records the first three disk-plane crossings of each past-directed ray (RTX 3050, GL_RENDERER checked).
The same directions (launch angle alpha from the outward radial, azimuth beta; observer frame +z radial) are traced by
tools/lens01_reference.py; crossing k lies at orbit angle phi_1(beta) + (k - 1) pi. Reported per falling observer radius:
relative radius error |rho_gpu / rho_ref - 1| by crossing and by reference radius band (6-18, 18-60, 60-200, 200-600, 600-2000),
crossing-count agreement, and the worst cases.
Output: renders/refinements/JOURNEY-01/01/reach/gpu.json. Run from the project venv: python tools/journey01_gpureach.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
import journey01_reach as RCH  # noqa: E402
from lens03_gpu import DiskAudit  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/01/reach"
OBSERVERS = (300.0, 60.0, 30.0, 14.0, 6.0, 3.0)
NA, NB = 96, 32
BANDS = ((6, 18), (18, 60), (60, 200), (200, 600), (600, 2000))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    cos_a = 1 - 2 * (np.arange(NA) + 0.5) / NA
    alpha = np.arccos(cos_a)
    beta = 2 * math.pi * (np.arange(NB) + 0.5) / NB
    a, b = np.meshgrid(alpha, beta, indexing="ij")
    rays = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), np.cos(a)], -1)
    tang = np.stack([-np.sin(b), np.cos(b), np.zeros_like(b)], -1) * 1e-4
    out = {"grid": [NA, NB], "observers": {}}
    audit = DiskAudit()
    try:
        out["gl_renderer"] = audit.renderer if hasattr(audit, "renderer") else None
        for r in OBSERVERS:
            point, _, _, _, path = audit.crossings(r, True, rays, tang, np.cross(rays, tang))
            gpu = np.linalg.norm(point, axis=-1)                                  # (NA, NB, 3)
            refr = np.full((NA, NB, 3), np.nan)
            for i, al in enumerate(alpha):
                p = ref.trace(r, math.cos(al), math.sin(al), True)
                if p.kind not in ("escape", "capture") or not p.segments:
                    continue
                total = p.angle()
                for j, be in enumerate(beta):
                    phi1 = RCH.first_crossing(be)
                    for k in range(3):
                        phi = phi1 + k * math.pi
                        if phi >= total:
                            break
                        v = p.radius_at(phi)
                        if v is not None:
                            refr[i, j, k] = v
            both = np.isfinite(gpu) & np.isfinite(refr)
            count_agree = float((np.isfinite(gpu) == np.isfinite(refr)).mean())
            rel = np.abs(gpu / refr - 1)
            row = {"crossing_presence_agreement": count_agree, "bands": {}}
            for lo, hi in BANDS:
                for k in range(3):
                    m = both[..., k] & (refr[..., k] >= lo) & (refr[..., k] < hi)
                    if m.any():
                        v = rel[..., k][m]
                        row["bands"][f"{lo}-{hi}_k{k + 1}"] = {"n": int(m.sum()), "median": float(np.median(v)), "p99": float(np.percentile(v, 99)),
                                                               "max": float(v.max())}
            bad = np.argwhere(both & (rel > 1e-3) & (refr < 2000))
            row["worst"] = [{"alpha": float(alpha[i]), "beta": float(beta[j]), "k": int(k + 1), "ref": float(refr[i, j, k]), "gpu": float(gpu[i, j, k])}
                            for i, j, k in bad[np.argsort(-rel[tuple(bad.T)])][:8]] if len(bad) else []
            out["observers"][str(r)] = row
            print(r, "presence", round(count_agree, 4), {k: (v["n"], f"{v['p99']:.1e}", f"{v['max']:.1e}") for k, v in row["bands"].items()}, flush=True)
    finally:
        audit.close() if hasattr(audit, "close") else None
    (OUT / "gpu.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
