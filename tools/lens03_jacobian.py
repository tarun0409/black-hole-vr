"""LENS-01/03 D1 and D2: the disk-plane footprint Jacobian.

D2 is the shader's analytic Jacobian (lens_disk.glsl: the integrated sensitivity w, the crossing's
Hermite slope and the crossing-angle variation), recorded for the first three geometric disk-plane
crossings of each ray. It is compared with
  D1   neighbouring rays traced by the same shader (float32), same crossing index, centred and one-sided
       differences at probe separations of 0.01 to 4 8K pixels; and
  REF  the float64 conserved-quantity quadrature of LENS-01/01 (tools/lens01_reference.py), centred
       differences of the exact crossing point, for a random subset of rays (independent of the shader).
Rays: a jittered full-sky grid for the falling observer of the film at seven radii. Statistics are
for crossings on the disk annulus (6 to 18 r_g), by crossing order k. A pair of neighbours missing the
k-th crossing (escape or capture first) is a rejected derivative: evidence that the footprint changes
branch. The one-sided differences' disagreement, |forward - backward| / |centred| at half a pixel,
measures the map's curvature across the footprint; it is compared with the shader's kappa_alpha.
Run from the project venv: python tools/lens03_jacobian.py
"""
import json
from math import pi
import sys
import time

import numpy as np

from lens02_gpu import ROOT
from lens02_footprint import frame
from lens03_gpu import DiskAudit, disk_axes, disk_normal
import lens01_reference as ref

OUT = ROOT / "renders/refinements/LENS-01/03/jacobian"
PITCH = pi / 3840
STATES = (60.0, 30.0, 14.0, 5.0, 3.1, 2.0, 1.0)
EPS_PX = (0.01, 0.1, 0.5, 1.0, 4.0)
GRID = (192, 384)
REF_PER_ORDER = 60


def crossing_angle(normal, psi, k):
    t = np.array([np.cos(psi), np.sin(psi), 0.0])
    plane = (normal[2], normal @ t)
    angle = np.mod(np.arctan2(-plane[0], plane[1]), pi)
    if angle < 1e-5:
        angle += pi
    return angle + (k - 1) * pi


def ref_point(path, normal, ex, ey, psi, k):
    angle = crossing_angle(normal, psi, k)
    radius = path.radius_at(angle)
    if radius is None:
        return None
    t = np.array([np.cos(psi), np.sin(psi), 0.0])
    p = radius * (np.cos(angle) * np.array([0.0, 0.0, 1.0]) + np.sin(angle) * t)
    return np.array([p @ ex, p @ ey])


def reference_partials(r, alpha, psi, k, normal, ex, ey, eps=2e-6):
    """float64 dP/dalpha and dP/dpsi of the k-th crossing by centred differences (None if missing)."""
    trace = lambda a: ref.trace(r, np.cos(a), np.sin(a), True)
    base = trace(alpha)
    points = [ref_point(trace(alpha + eps), normal, ex, ey, psi, k), ref_point(trace(alpha - eps), normal, ex, ey, psi, k),
              ref_point(base, normal, ex, ey, psi + eps, k), ref_point(base, normal, ex, ey, psi - eps, k)]
    if any(p is None for p in points):
        return None
    return (points[0] - points[1]) / (2 * eps), (points[2] - points[3]) / (2 * eps)


def rel(a, b):
    return np.linalg.norm(a - b, axis=-1) / np.maximum(np.linalg.norm(b, axis=-1), 1e-30)


def pct(x, q=(50, 95, 99, 100)):
    x = np.asarray(x)
    x = x[np.isfinite(x)]
    return [float(v) for v in np.percentile(x, q)] if x.size else None


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gpu = DiskAudit()
    normal = disk_normal()
    ex, ey = disk_axes(normal)
    rng = np.random.default_rng(3)
    h, w = GRID
    alpha = (np.arange(h)[:, None] + rng.random((h, w))) / h * pi
    psi = (np.arange(w)[None, :] + rng.random((h, w))) / w * 2 * pi
    alpha = np.clip(alpha, 1e-3, pi - 1e-3)
    result = {"renderer": gpu.renderer, "pitch_rad": PITCH, "grid": GRID, "eps_px": EPS_PX, "states": {}}
    try:
        for r in STATES:
            began = time.perf_counter()
            d, ea, ep = frame(alpha, psi)
            dx, dy = ea * PITCH, ep * PITCH
            point, j_alpha, j_psi, kappa, path = gpu.crossings(r, True, d, dx, dy)
            radius = np.linalg.norm(point, axis=-1)
            on_disk = (radius >= 6.0) & (radius <= 18.0)
            state = {}
            fd = {}
            for e in EPS_PX:
                da = e * PITCH
                dpsi = e * PITCH / np.sin(alpha)
                runs = {}
                for key, (a2, p2) in {"a+": (alpha + da, psi), "a-": (alpha - da, psi),
                                      "p+": (alpha, psi + dpsi), "p-": (alpha, psi - dpsi)}.items():
                    d2, ea2, ep2 = frame(a2, p2)
                    runs[key] = gpu.crossings(r, True, d2, ea2 * PITCH, ep2 * PITCH)[0]
                fd[e] = runs
            for k in range(3):
                sel = on_disk[..., k]
                if sel.sum() < 20:
                    continue
                entry = {"rays": int(sel.sum())}
                for e in EPS_PX:
                    runs = fd[e]
                    da = e * PITCH
                    dpsi = (e * PITCH / np.sin(alpha))[..., None]
                    p0 = point[..., k, :]
                    pa, pm = runs["a+"][..., k, :], runs["a-"][..., k, :]
                    qa, qm = runs["p+"][..., k, :], runs["p-"][..., k, :]
                    ok_a = sel & np.isfinite(pa).all(-1) & np.isfinite(pm).all(-1)
                    ok_p = sel & np.isfinite(qa).all(-1) & np.isfinite(qm).all(-1)
                    centred_a = (pa - pm) / (2 * da)
                    forward_a, backward_a = (pa - p0) / da, (p0 - pm) / da
                    centred_p = (qa - qm) / (2 * dpsi)
                    forward_p, backward_p = (qa - p0) / dpsi, (p0 - qm) / dpsi
                    entry[f"eps {e:g} px"] = {
                        "rejected_alpha_order_change": int((sel & ~ok_a).sum()),
                        "rejected_psi_order_change": int((sel & ~ok_p).sum()),
                        "rel_error_alpha_vs_centred_p50_p95_p99_max": pct(rel(j_alpha[..., k, :], centred_a)[ok_a]),
                        "rel_error_psi_vs_centred_p50_p95_p99_max": pct(rel(j_psi[..., k, :], centred_p)[ok_p]),
                        "rel_error_alpha_vs_forward_p50_p95": pct(rel(j_alpha[..., k, :], forward_a)[ok_a], (50, 95)),
                        "asymmetry_alpha_p50_p95_p99": pct((np.linalg.norm(forward_a - backward_a, axis=-1)
                                                            / np.maximum(np.linalg.norm(centred_a, axis=-1), 1e-30))[ok_a], (50, 95, 99)),
                        "asymmetry_psi_p50_p95_p99": pct((np.linalg.norm(forward_p - backward_p, axis=-1)
                                                          / np.maximum(np.linalg.norm(centred_p, axis=-1), 1e-30))[ok_p], (50, 95, 99)),
                    }
                    if e == 0.5:
                        asym = np.linalg.norm(forward_a - backward_a, axis=-1) / np.maximum(np.linalg.norm(centred_a, axis=-1), 1e-30)
                        ka = kappa[..., k, 0]
                        good = ok_a & (asym > 1e-4) & (ka > 1e-4)
                        if good.sum() > 10:
                            ratio = ka[good] / asym[good]
                            entry["kappa_alpha_over_measured_asymmetry_p5_p50_p95"] = pct(ratio, (5, 50, 95))
                            entry["kappa_alpha_vs_asymmetry_log_correlation"] = float(np.corrcoef(np.log(ka[good]), np.log(asym[good]))[0, 1])
                # Footprint of an 8K pixel: semi-axes of [J_alpha PITCH, J_psi PITCH / sin(alpha)].
                va = j_alpha[..., k, :] * PITCH
                vb = j_psi[..., k, :] * (PITCH / np.sin(alpha))[..., None]
                a11, a12, a22 = (va * va).sum(-1), (va * vb).sum(-1), (vb * vb).sum(-1)
                tr, det = a11 + a22, a11 * a22 - a12 * a12
                root = np.sqrt(np.maximum(tr * tr - 4 * det, 0))
                major, minor = np.sqrt(0.5 * (tr + root)), np.sqrt(np.maximum(0.5 * (tr - root), 0))
                entry["major_rg_p50_p95"] = pct(major[sel], (50, 95))
                entry["anisotropy_p50_p95_p99"] = pct((major / np.maximum(minor, 1e-12))[sel], (50, 95, 99))
                entry["kappa_alpha_p50_p95_p99"] = pct(kappa[..., k, 0][sel], (50, 95, 99))
                entry["kappa_psi_p50_p95_p99"] = pct(kappa[..., k, 1][sel], (50, 95, 99))
                # Independent float64 reference on a random subset.
                idx = np.argwhere(sel)
                pick = idx[rng.choice(len(idx), min(REF_PER_ORDER, len(idx)), replace=False)]
                errs_a, errs_p, gpu_fd_a, gpu_fd_p, missing = [], [], [], [], 0
                ok_1a = np.isfinite(fd[1.0]["a+"][..., k, :]).all(-1) & np.isfinite(fd[1.0]["a-"][..., k, :]).all(-1)
                ok_1p = np.isfinite(fd[1.0]["p+"][..., k, :]).all(-1) & np.isfinite(fd[1.0]["p-"][..., k, :]).all(-1)
                for i, j in pick:
                    refp = reference_partials(r, alpha[i, j], psi[i, j], k + 1, normal, ex, ey)
                    if refp is None:
                        missing += 1
                        continue
                    ra, rp = refp
                    errs_a.append(rel(j_alpha[i, j, k], ra))
                    errs_p.append(rel(j_psi[i, j, k], rp))
                    if ok_1a[i, j]:
                        c = (fd[1.0]["a+"][i, j, k] - fd[1.0]["a-"][i, j, k]) / (2 * PITCH)
                        gpu_fd_a.append(rel(c, ra))
                    if ok_1p[i, j]:
                        dp = PITCH / np.sin(alpha[i, j])
                        c = (fd[1.0]["p+"][i, j, k] - fd[1.0]["p-"][i, j, k]) / (2 * dp)
                        gpu_fd_p.append(rel(c, rp))
                entry["float64_reference"] = {
                    "rays": int(len(errs_a)), "missing_in_reference": missing,
                    "analytic_alpha_rel_error_p50_p95_max": pct(errs_a, (50, 95, 100)),
                    "analytic_psi_rel_error_p50_p95_max": pct(errs_p, (50, 95, 100)),
                    "neighbour_1px_alpha_rel_error_p50_p95_max": pct(gpu_fd_a, (50, 95, 100)),
                    "neighbour_1px_psi_rel_error_p50_p95_max": pct(gpu_fd_p, (50, 95, 100)),
                }
                # Categories: grazing (small |plane|) and near the inner edge (within one footprint).
                state[f"order {k + 1}"] = entry
            result["states"][f"r {r:g}"] = state
            print(f"r {r:5.2f}: {time.perf_counter() - began:6.1f} s", {k: v["rays"] for k, v in state.items()}, flush=True)
            (OUT / "jacobian.json").write_text(json.dumps(result, indent=1))
    finally:
        gpu.close()


if __name__ == "__main__":
    main()
