"""JOURNEY-01/01 sections 9-10: geodesic reach, crossing order and opaque occultation for extended disks, from the accepted
float64 Schwarzschild reference (tools/lens01_reference.py: conserved-quantity quadrature, no shader code).

Observer: the film's radially falling observer (marginally bound, the film trajectory) at radii OBSERVERS; the disk plane is
the renderer's (inclination 68 deg, roll 8 deg: the observer's radial line is 22 deg above the plane, so the observer never
meets the plane however close to the hole; "inside the disk extent" means r < R_out at that elevation, not inside the disk).
Sky directions: launch angle alpha from the outward radial with cos(alpha) uniform (equal solid angle), azimuth beta uniform;
beta selects the orbital plane, alpha the orbit. Along each past-directed ray the k-th disk-plane crossing lies at orbit angle
phi_1(beta) + (k - 1) pi and radius rho_k = 1/u(phi_k) (only crossings before escape or capture exist).
For each outer radius R_out (inner edge 6, thin opaque disk): the visible image is the first crossing with 6 <= rho_k <= R_out
(image order n = k - 1); everything after it is hidden. Reported per observer and R_out:
  coverage           solid-angle fraction of the sky covered by the disk, total and by image order n = 0..3
  captured_hits      fraction of the sky whose captured rays meet the disk, by crossing
  inner_occulted     fraction of the sky where the 6-18 r_g disk's image (some crossing) is hidden by the extension
                     (an earlier crossing lands in 18 < rho <= R_out)
  far_crossings      fraction of the sky with any crossing beyond R_out (rays that pass outside the disk)
  max_rho            largest crossing radius met (reach of the geometry)
Output: renders/refinements/JOURNEY-01/01/reach/reach.json. Run from the project venv: python tools/journey01_reach.py"""
from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/01/reach"
OBSERVERS = (300.0, 200.0, 100.0, 60.0, 30.0, 14.0, 6.0, 3.0, 2.0, 1.0)
R_OUTS = (18.0, 30.0, 60.0, 100.0, 200.0, 400.0)
N_ALPHA, N_BETA, K_MAX = 240, 96, 4
INC, ROLL = math.radians(68.0), math.radians(8.0)
NORMAL = np.array([math.sin(ROLL) * math.sin(INC), math.cos(ROLL) * math.sin(INC), math.cos(INC)])


def first_crossing(beta):
    """Orbit angle of the first disk-plane crossing in the plane of azimuth beta (radial = z; tangent in the x-y plane),
    as tools/ring01_geometry.first_crossing."""
    t = np.array([math.cos(beta), math.sin(beta), 0.0])
    angle = math.fmod(math.atan2(-NORMAL[2], NORMAL @ t) + 2 * math.pi, math.pi)
    return angle + math.pi if angle < 1e-5 else angle


def audit(r):
    cos_a = 1 - 2 * (np.arange(N_ALPHA) + 0.5) / N_ALPHA
    betas = 2 * math.pi * (np.arange(N_BETA) + 0.5) / N_BETA
    phi1 = np.array([first_crossing(b) for b in betas])
    rho = np.full((N_ALPHA, N_BETA, K_MAX), np.inf)
    kind = []
    for i, c in enumerate(cos_a):
        path = ref.trace(r, float(c), float(math.sqrt(max(0.0, 1 - c * c))), True)
        kind.append(path.kind)
        if path.kind in ("excluded", "critical") or not path.segments:
            continue
        total = path.angle()
        for j in range(N_BETA):
            for k in range(K_MAX):
                phi = phi1[j] + k * math.pi
                if phi >= total:
                    break
                v = path.radius_at(phi)
                if v is not None:
                    rho[i, j, k] = v
    kind = np.array(kind)
    captured = (kind == "capture")[:, None]
    res = {}
    for R in R_OUTS:
        on = (rho >= 6.0) & (rho <= R)
        first = np.where(on.any(-1), on.argmax(-1), -1)
        cov = {f"n{n}": float((first == n).mean()) for n in range(K_MAX)}
        on18 = (rho >= 6.0) & (rho <= 18.0)
        first18 = np.where(on18.any(-1), on18.argmax(-1), -1)
        hidden = (first >= 0) & (first18 >= 0) & (first < first18)
        res[str(int(R))] = {"coverage": float((first >= 0).mean()), "coverage_by_order": cov,
                            "captured_hits_by_crossing": {f"k{k + 1}": float(((first == k) & captured).mean()) for k in range(K_MAX)},
                            "inner_occulted": float(hidden.mean()),
                            "far_crossings": float(((rho > R) & np.isfinite(rho)).any(-1).mean())}
    finite = rho[np.isfinite(rho)]
    return {"observer_r": r, "kinds": {k: int((kind == k).sum()) for k in set(kind.tolist())}, "max_rho": float(finite.max()) if finite.size else None,
            "by_R_out": res}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"observers": [], "R_outs": R_OUTS, "grid": [N_ALPHA, N_BETA, K_MAX], "normal": NORMAL.tolist()}
    for r in OBSERVERS:
        t0 = time.perf_counter()
        a = audit(r)
        a["seconds"] = time.perf_counter() - t0
        out["observers"].append(a)
        row = a["by_R_out"]
        print(f"r {r:6.1f} cov " + " ".join(f"{R}:{row[str(int(R))]['coverage']:.3f}" for R in R_OUTS)
              + f" | inner hidden@200 {row['200']['inner_occulted']:.4f} | capt k2+@200 "
              + f"{sum(v for k, v in row['200']['captured_hits_by_crossing'].items() if k != 'k1'):.4f} | n1+@18 "
              + f"{sum(v for k, v in row['18']['coverage_by_order'].items() if k != 'n0'):.4f} @200 "
              + f"{sum(v for k, v in row['200']['coverage_by_order'].items() if k != 'n0'):.4f} ({a['seconds']:.0f}s)", flush=True)
        (OUT / "reach.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
