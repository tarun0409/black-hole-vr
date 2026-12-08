"""LENS-01/02 footprint validation: neighbouring rays (F1), integrated sensitivity (F2) and the
Schwarzschild Jacobian (F3) against the converged reference, plus the disk-plane footprint.

Sky footprint. In the symmetric frames the observer-to-source Jacobian is diag(Phi', sin Phi / sin alpha).
  F1  neighbouring GPU rays one pixel, a quarter and a sixteenth of an 8K pixel away, forward and
      centred differences, radially (Phi') and in azimuth (tangential factor, as the tangent-space
      angle between the two neighbours' source directions; no wrapped coordinates). Neighbours with a
      different fate from the centre are rejected, never differenced.
  F2  the GPU's integrated sensitivity dPhi/dalpha = -w / u' at escape.
  F3  the tangential factor |sin Phi| / sin alpha from the ray's own Phi; and, for the radial factor,
      the strong-deflection asymptote dPhi/dalpha ~ 1 / (alpha_c - alpha).
Disk footprint. The first emitting crossing of neighbouring GPU rays (same crossing index only) gives
the disk-plane footprint of an 8K pixel; it is compared with the production estimate
pixel x r_observer / max(0.22, |plane|) used for the disk's coverage edges and texture level.
Run from the project venv: python tools/lens02_footprint.py
"""
import json
from math import pi

import numpy as np

from lens02_gpu import Context, OUT
from lens02_reference import lens_map

PITCH = pi / 3840
DELTAS = (1.0, 0.3, 0.1, 3e-2, 1e-2, 3e-3, 1e-3, 3e-4, 1e-4, 3e-5, 1e-5, 3e-6, 1e-6)
FALLING = (60.0, 30.0, 14.0, 5.0, 3.1, 2.0, 1.0, 0.75)


def frame(alpha, psi):
    sa, ca, sp, cp = np.sin(alpha), np.cos(alpha), np.sin(psi), np.cos(psi)
    return (np.stack((sa * cp, sa * sp, ca), -1), np.stack((ca * cp, ca * sp, -sa), -1),
            np.stack((-sp, cp, 0 * alpha), -1))


def source_direction(phi, psi):
    return np.stack((np.sin(phi) * np.cos(psi), np.sin(phi) * np.sin(psi), np.cos(phi)), -1)


def angle_between(a, b):
    return np.arctan2(np.linalg.norm(np.cross(a, b), axis=-1), (a * b).sum(-1))


def sky(gpu):
    rows = []
    psis = np.linspace(0.2, 2 * pi - 0.2, 8)
    for falling, radii in ((True, FALLING), (False, (14.0, 3.1))):
        for r in radii:
            m = lens_map(r, falling)
            deltas = np.array([d for d in DELTAS if d < m.edge])
            alpha = np.concatenate([m.edge - deltas, np.linspace(0.05, m.edge - 1.0, 6)])[:, None] + 0 * psis
            psi = psis[None, :] + 0 * alpha
            for eps in (PITCH, PITCH / 4, PITCH / 16):
                offsets = ((0, 0), (eps, 0), (-eps, 0), (0, eps), (0, -eps))
                out = []
                for da, dp in offsets:
                    a2 = alpha + da
                    p2 = psi + dp / np.sin(alpha)
                    d, ea, ep = frame(a2, p2)
                    _, path, _, _ = gpu.trace(r, falling, d, ep * PITCH, ea * PITCH, mode="point", no_disk=True)
                    out.append((path, a2, p2))
                (c, _, _), (ap, _, _), (am, _, _), (tp, _, pp), (tm, _, pm) = out
                escaped = (c[..., 0] == 1)
                same_r = escaped & (ap[..., 0] == 1) & (am[..., 0] == 1)
                same_t = escaped & (tp[..., 0] == 1) & (tm[..., 0] == 1)
                ref = m.derivative(alpha)
                ref_phi = m(alpha)
                ref_tf = np.abs(np.sin(ref_phi)) / np.sin(alpha)
                forward = (ap[..., 1] - c[..., 1]) / eps
                centred = (ap[..., 1] - am[..., 1]) / (2 * eps)
                tangential = angle_between(source_direction(tp[..., 1], pp), source_direction(tm[..., 1], pm)) / (2 * eps)
                f3_tf = np.abs(np.sin(c[..., 1])) / np.sin(alpha)
                delta = m.edge - alpha
                for i in range(alpha.shape[0]):
                    for j in range(alpha.shape[1]):
                        rows.append(dict(r=r, falling=falling, eps_px=eps / PITCH, delta=float(delta[i, j]),
                                         alpha=float(alpha[i, j]), ref_dphi=float(ref[i, j]), ref_tf=float(ref_tf[i, j]),
                                         escaped=bool(escaped[i, j]), radial_valid=bool(same_r[i, j]),
                                         tangential_valid=bool(same_t[i, j]),
                                         f1_forward=float(forward[i, j]), f1_centred=float(centred[i, j]),
                                         f1_tangential=float(tangential[i, j]), f2=float(c[i, j, 3]),
                                         f3_tangential=float(f3_tf[i, j]), asymptote=float(1 / delta[i, j])))
    return rows


def summarise(rows):
    out = {}
    bins = ((0.1, 2.0), (1e-3, 0.1), (1e-4, 1e-3), (1e-5, 1e-4), (5e-7, 1e-5))
    for lo, hi in bins:
        sel = [x for x in rows if lo <= x["delta"] < hi and x["escaped"]]
        entry = {}
        for eps in (1.0, 0.25, 0.0625):
            s = [x for x in sel if abs(x["eps_px"] - eps) < 1e-9]
            rad = [x for x in s if x["radial_valid"]]
            tan = [x for x in s if x["tangential_valid"]]
            rel = lambda key, ref, data: np.abs(np.array([x[key] / x[ref] - 1 for x in data])) if data else np.array([np.nan])
            entry[f"eps {eps:g} px"] = dict(
                samples=len(s), rejected_radial=len(s) - len(rad),
                f1_forward=np.percentile(rel("f1_forward", "ref_dphi", rad), [50, 100]).tolist(),
                f1_centred=np.percentile(rel("f1_centred", "ref_dphi", rad), [50, 100]).tolist(),
                f1_tangential=np.percentile(rel("f1_tangential", "ref_tf", tan), [50, 100]).tolist())
        f2 = np.abs(np.array([x["f2"] / x["ref_dphi"] - 1 for x in sel if x["eps_px"] == 1.0]))
        f3 = np.abs(np.array([x["f3_tangential"] / x["ref_tf"] - 1 for x in sel if x["eps_px"] == 1.0 and x["ref_tf"] > 1e-3]))
        asym = np.abs(np.array([x["asymptote"] / x["ref_dphi"] - 1 for x in sel if x["eps_px"] == 1.0]))
        entry["f2"] = np.percentile(f2, [50, 100]).tolist() if len(f2) else None
        entry["f3_tangential"] = np.percentile(f3, [50, 100]).tolist() if len(f3) else None
        entry["asymptote_1_over_delta"] = np.percentile(asym, [50, 100]).tolist() if len(asym) else None
        out[f"delta {lo:g}-{hi:g} rad"] = entry
    return out


def disk(gpu):
    """Disk-plane footprint of an 8K pixel from neighbouring rays on a full-sky grid."""
    out = {}
    from cosmic_engine.offline import PRESETS
    cfg = PRESETS["D09-S1-R3"]
    inc, roll = np.radians([cfg.disk_inclination, 8.0])
    normal = np.array([np.sin(roll) * np.sin(inc), np.cos(roll) * np.sin(inc), np.cos(inc)])
    ex = np.cross(normal, [0.0, 1.0, 0.0]); ex /= np.linalg.norm(ex)
    ey = np.cross(normal, ex)
    for r in (30.0, 14.0, 5.0, 3.1, 2.0):
        h, w = 384, 768
        alpha = ((np.arange(h) + 0.5) / h * pi)[:, None] + 0 * np.arange(w)[None, :]
        psi = ((np.arange(w) + 0.5) / w * 2 * pi)[None, :] + 0 * alpha
        hits = []
        for da, dp in ((0, 0), (PITCH, 0), (0, PITCH)):
            a2 = alpha + da
            p2 = psi + dp / np.sin(alpha)
            d, ea, ep = frame(a2, p2)
            gpu.trace(r, True, d, ep * PITCH, ea * PITCH, mode="off")
            hit = gpu.last_hit.copy()
            t = np.stack((np.cos(p2), np.sin(p2), 0 * p2), -1)
            radial = np.array([0.0, 0.0, 1.0])
            point = hit[..., :1] * (np.cos(hit[..., 1:2]) * radial + np.sin(hit[..., 1:2]) * t)
            hits.append((hit, np.stack((point @ ex, point @ ey), -1)))
        (h0, p0), (h1, p1), (h2, p2_) = hits
        ok = (h0[..., 3] == 1) & (h1[..., 3] == 1) & (h2[..., 3] == 1)
        order = np.floor(h0[..., 1] / pi).astype(int) + 1
        same = ok & (np.floor(h1[..., 1] / pi) == order - 1) & (np.floor(h2[..., 1] / pi) == order - 1)
        va, vb = p1 - p0, p2_ - p0
        # Semi-axes of the parallelogram's equivalent ellipse (singular values of [va vb]).
        a11, a12, a22 = (va * va).sum(-1), (va * vb).sum(-1), (vb * vb).sum(-1)
        tr, det = a11 + a22, a11 * a22 - a12 * a12
        major = np.sqrt(0.5 * (tr + np.sqrt(np.maximum(tr * tr - 4 * det, 0))))
        minor = np.sqrt(np.maximum(0.5 * (tr - np.sqrt(np.maximum(tr * tr - 4 * det, 0))), 0))
        heuristic = np.clip(PITCH * r / np.maximum(0.22, h0[..., 2]), 0.001, 0.6)
        entry = {}
        for k in (1, 2, 3):
            sel = same & (order == k)
            if sel.sum() < 10:
                continue
            entry[f"order {k}"] = dict(pixels=int(sel.sum()), rejected_order_change=int((ok & (order == k) & ~same).sum()),
                                       major_rg_p50_p95=np.percentile(major[sel], [50, 95]).tolist(),
                                       minor_rg_p50_p95=np.percentile(minor[sel], [50, 95]).tolist(),
                                       heuristic_rg_p50=float(np.median(heuristic[sel])),
                                       major_over_heuristic_p5_p50_p95=np.percentile(major[sel] / heuristic[sel], [5, 50, 95]).tolist(),
                                       minor_over_heuristic_p5_p50_p95=np.percentile(minor[sel] / heuristic[sel], [5, 50, 95]).tolist(),
                                       anisotropy_p50_p95=np.percentile(major[sel] / np.maximum(minor[sel], 1e-9), [50, 95]).tolist())
        out[f"r {r:g}"] = entry
    return out


def run():
    OUT.mkdir(parents=True, exist_ok=True)
    gpu = Context()
    try:
        rows = sky(gpu)
        disk_result = disk(gpu)
        renderer = gpu.renderer
    finally:
        gpu.close()
    result = dict(renderer=renderer, pitch_rad=PITCH, sky=summarise(rows), disk=disk_result)
    (OUT / "footprint.json").write_text(json.dumps(result, indent=1))
    with (OUT / "footprint-rows.json").open("w") as f:
        json.dump(rows, f)
    print(json.dumps(result["sky"], indent=1)[:6000])
    print(json.dumps(disk_result, indent=1)[:4000])


if __name__ == "__main__":
    run()
