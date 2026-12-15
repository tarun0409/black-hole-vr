"""JOURNEY-01/01 section 12 (continued): which pixels of the inner-preservation test should change, by disk radius.

Every pixel's direction in the 2048 x 1024 panoramas of tools/journey01_inner.py (equirectangular, camera basis right (1,0,0),
up (0,1,0), forward (0,0,-1): the film's yaw 0) is traced by the production shader's own orbit with the disk transparent
(tools/lens03_gpu.DiskAudit, RTX 3050), giving the radius rho_1 of its first disk-plane crossing. For the direct-image view
(order-1) a control pixel shows the disk at rho_1. Expected: identical wherever rho_1 lies below 16 r_g (the first outer
domain begins at 16 r_g; the accepted outer ramp begins at 16.2 r_g) by more than the pixel's footprint; different inside 16-18
r_g. Reported per state: identical fraction of control-disk pixels by rho_1 band (6-15, 15-16, 16-18), and the largest relative
difference at rho_1 < 15.
Output: renders/refinements/JOURNEY-01/01/inner/by_radius.json. Run from the project venv: python tools/journey01_inner_radius.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from lens03_gpu import DiskAudit  # noqa: E402
import journey01_inner as JI  # noqa: E402

W, H = 2048, 1024
L = np.array([0.2126, 0.7152, 0.0722])


def directions():
    """World directions of the panorama's pixel centres, top-down rows (as scene_linear returns them)."""
    x = (np.arange(W) + 0.5) / W - 0.5
    y = (np.arange(H) + 0.5) / H - 0.5
    lon, lat = np.meshgrid(x * 2 * math.pi, y * math.pi)
    d = np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), -np.cos(lon) * np.cos(lat)], -1)
    return d[::-1]                       # gl_FragCoord rows are bottom-up; scene_linear is top-down


def main():
    d = directions()
    tang = np.cross(d, np.array([0.0, 1.0, 0.0]))
    tang /= np.maximum(np.linalg.norm(tang, axis=-1, keepdims=True), 1e-9)
    px = tang * (2 * math.pi / W)
    py = np.cross(d, tang) * (math.pi / H)
    audit = DiskAudit()
    res = {}
    try:
        for s, radius in JI.STATES.items():
            point, _, _, _, _ = audit.crossings(radius, True, d, px, py)
            rho1 = np.linalg.norm(point[:, :, 0], axis=-1)
            ctl = np.load(JI.OUT / f"r18-{s}-order-1.npy").astype(np.float64)
            disk = (ctl @ L) > 0
            for n in ("r60", "r200"):
                ext = np.load(JI.OUT / f"{n}-{s}-order-1.npy").astype(np.float64)
                same = np.all(ext == ctl, axis=-1)
                rel = np.abs((ext - ctl) @ L) / np.maximum(ctl @ L, 1e-12)
                row = {}
                for lo, hi in ((6, 15), (15, 16), (16, 18), (18, 1e9)):
                    m = disk & (rho1 >= lo) & (rho1 < hi)
                    row[f"{lo}-{hi:g}"] = {"pixels": int(m.sum()), "identical": float(same[m].mean()) if m.any() else None}
                m = disk & (rho1 < 15)
                row["max_rel_diff_below_15"] = float(rel[m].max()) if m.any() else None
                row["no_crossing_disk_pixels"] = int((disk & ~np.isfinite(rho1)).sum())
                res[f"{s}-{n}"] = row
                print(s, n, row, flush=True)
    finally:
        if hasattr(audit, "close"):
            audit.close()
    (JI.OUT / "by_radius.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    main()
