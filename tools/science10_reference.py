"""SCIENCE-01/10 independent single-ray reference with a tabulated vertical profile (tools/science10_structure.py tables).

The SCIENCE-01/09 reference (tools/science09_reference.py, unchanged) with one change: with vt (a table read by
tools/science10_structure.read_table) the vertical depth and extinction come from the table's shapes, blended linearly between the two
bracketing rows at fixed z/H (vectorised NumPy, independent of the C++ tracer's code), and the cutoff is the table's. The depth-one faces
come from the model table written with the profile. Everything else (orbit, kinematics, uniform midpoint transfer, faces by bisection,
walls) is the /09 reference.

SCIENCE-01/09 independent single-ray reference for the edge interventions.

tools/science08_reference.py's method (RK4 orbit at pi/4096 with Hermite dense output, 3-D static-frame kinematics, uniform midpoint transfer
on 65,536 samples per window, faces by bisection) generalised to the /09 controls, independently of the C++ tracer:
  model    any table in the model.dat format (the tapers of tools/science09_edges.py); faces taken from the table (Gaussian) or recomputed
           from its column (other profiles, as tools/science08_reference.Variant)
  support  rin <= rho <= rout for E and V; P keeps 6..200
  walls    entering through the outer cylinder at tau_v >= 1 stops the ray (opaque, unlit), as /06-/08; entering through either cylinder
           inside the depth-one height is an E hit on an unlit wall (dark)
  source   emission set to zero for rin <= rho < rin + srcin and rout - srcout < rho <= rout (opacity kept); an E hit there is unlit
  edges    for each ray, the light-weighted radius of V and the ordered cylinder crossings inside the slab |z|/r <= 0.103 (from the dense samples)
Usage: python tools/science10_reference.py LIST.txt OUT.csv MODEL P RIN ROUT SRCIN SRCOUT [samples [VPROF]]
"""
from __future__ import annotations

import csv
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science06_reference as SR  # noqa: E402
import science08_reference as S8  # noqa: E402

SLAB = 0.103


def shapes(vt, ro, s):
    """g and k from the table at radii ro and z/H = s (log-linear in x, linear between rows)."""
    rr = vt["r"]
    j = np.clip(np.searchsorted(rr, ro) - 1, 0, rr.size - 2)
    f = (ro - rr[j]) / (rr[j + 1] - rr[j])
    xi = s / vt["dx"]
    i = np.clip(np.floor(xi).astype(int), 0, vt["lg"].shape[1] - 2)
    t = np.clip(xi - i, 0, 1)
    beyond = xi >= vt["lg"].shape[1] - 1
    out = []
    for arr in (vt["lg"], vt["lk"]):
        a0 = np.exp(arr[j, i] + t * (arr[j, i + 1] - arr[j, i]))
        a1 = np.exp(arr[j + 1, i] + t * (arr[j + 1, i + 1] - arr[j + 1, i]))
        out.append(np.where(beyond, 0.0, a0 + f * (a1 - a0)))
    return out


def ray(model, light, var, R, alpha, psi, rin=6.0, rout=200.0, srcin=0.0, srcout=0.0, samples=65536, window=0.32, limb=2.06, vt=None):
    norm = 1 + 2 * limb / 3
    nrm = SR.frame(alpha, psi)
    root = math.atan2(nrm[0], -nrm[1])
    E, L, h, us, ws = SR.orbit(R, alpha)
    end = (us.size - 1) * h
    out = {"plane": 0.0, "es": 0.0, "volume": 0.0, "volume_above": 0.0, "coverES": 0.0, "dark": 0.0, "depth": 0.0, "rhoW": 0.0, "maxTau": 0.0}
    if E <= 0:
        return out
    rr, HH, ee = model["rho"], model["H"], model["es"]
    fc = var.face
    cut = vt["cut"] if vt is not None else (9.0 if (var.p == 2 and not var.matched) else 40.0)
    tau, got_es, mid = 0.0, False, root
    lo_rho = max(rin, rr[0])

    def masked(x):
        return ((srcin > 0) & (x < rin + srcin)) | ((srcout > 0) & (x > rout - srcout))

    while mid - window < end:
        if not out["plane"] and mid <= end:
            u, w = SR.hermite(us, ws, h, np.array([mid]))
            if 1 / 200 <= u[0] <= 1 / 6:
                rho0 = 1 / u[0]
                g, rho, mu = S8.kinematics(np.array([mid]), u, w, E, L, nrm, np.array([rho0 ** -1.5]), np.zeros(1), np.ones(1))
                out["plane"] = float(light.Y(rho, g)[0] * (1 + limb * abs(mu[0])) / norm)
        lo, hi = max(0.0, mid - window), min(end, mid + window)
        if hi > lo and tau < 30:
            d = (hi - lo) / samples
            p = lo + (np.arange(samples) + 0.5) * d
            u, w = SR.hermite(us, ws, h, p)
            cz = nrm[0] * np.cos(p) + nrm[1] * np.sin(p)
            st = np.sqrt(np.maximum(1 - cz * cz, 1e-300))
            rho = st / np.where(u > 0, u, np.nan)
            z = np.abs(cz) / np.where(u > 0, u, np.nan)
            ok = (u > 0) & (rho >= lo_rho) & (rho <= rout)
            if ok.any():
                i = np.flatnonzero(ok)
                ro, zz = rho[i], z[i]
                Hh, col, face = np.interp(ro, rr, HH), np.interp(ro, rr, ee), np.interp(ro, rr, fc)
                aH = np.interp(ro, rr, var.aH)
                s = zz / Hh
                if vt is not None:
                    gg, kk = shapes(vt, ro, s)
                    tv = col * gg
                    k = col * kk / Hh
                elif var.p == 2 and not var.matched:
                    tv = col * np.vectorize(math.erfc)(s / math.sqrt(2))
                    k = col * math.sqrt(2 / math.pi) * np.exp(-s * s / 2) / Hh
                else:
                    uu = s / aH
                    tv = col * var.prof.tau(uu)
                    k = col * var.prof.dens(uu) / (aH * Hh)
                live = s <= cut
                k, tv = np.where(live, k, 0.0), np.where(live, tv, 0.0)
                # entry through a cylinder: the first supported sample after an unsupported one
                entry = np.zeros(i.size, bool)
                entry[1:] = np.diff(i) > 1
                entry[0] = i[0] > 0
                prev_rho = rho[np.maximum(i - 1, 0)]
                prev_rho = np.where(np.isfinite(prev_rho), prev_rho, np.inf)     # u <= 0: escaped, beyond the outer edge
                from_out = entry & (prev_rho > rout)
                from_in = entry & (prev_rho < lo_rho)
                stop = np.flatnonzero(from_out & (tv >= 1))
                ncut = stop[0] if stop.size else i.size
                om = var.omega(ro, zz, u[i], model)
                g, _, _ = S8.kinematics(p[i], u[i], w[i], E, L, nrm, om)
                dt = k * d / (g * L * u[i] ** 2)
                dt[ncut:] = 0.0
                before = tau + np.cumsum(dt) - dt
                emit = light.Y(ro, g) * (1 + limb * tv) / norm * np.where(masked(ro), 0.0, 1.0)
                contrib = emit * np.exp(-before) * -np.expm1(-dt)
                out["maxTau"] = max(out["maxTau"], float(tv[:ncut].max()) if ncut else 0.0)
                if not got_es:
                    inside = np.flatnonzero((zz[:ncut] <= face[:ncut]) & (face[:ncut] > 0))
                    if inside.size:
                        j = inside[0]
                        out["volume_above"] += float(contrib[:j].sum())
                        got_es = True
                        out["coverES"] = 1.0
                        if from_in[j] or from_out[j]:
                            out["dark"] = 1.0                     # entered through a cylinder inside the depth-one height
                        else:
                            a = p[i[j]] - d if j == 0 else p[i[j - 1]]
                            b = p[i[j]]
                            for _ in range(60):
                                m = 0.5 * (a + b)
                                um, _ = SR.hermite(us, ws, h, np.array([m]))
                                czm = nrm[0] * math.cos(m) + nrm[1] * math.sin(m)
                                rm = math.sqrt(1 - czm * czm) / um[0]
                                if abs(czm) / um[0] <= np.interp(rm, rr, fc) and lo_rho <= rm <= rout:
                                    b = m
                                else:
                                    a = m
                            ub, wb = SR.hermite(us, ws, h, np.array([b]))
                            czb = nrm[0] * math.cos(b) + nrm[1] * math.sin(b)
                            rb = math.sqrt(1 - czb * czb) / ub[0]
                            jj = np.clip(np.searchsorted(rr, rb) - 1, 0, rr.size - 2)
                            slope = (fc[jj + 1] - fc[jj]) / (rr[jj + 1] - rr[jj])
                            omb = var.omega(np.array([rb]), np.array([abs(czb) / ub[0]]), ub, model)
                            g2, rho_b, mu = S8.kinematics(np.array([b]), ub, wb, E, L, nrm, omb, np.array([slope]), np.array([1.0 if czb > 0 else -1.0]))
                            if not masked(rho_b[0]):
                                out["es"] = float(light.Y(rho_b, g2)[0] * (1 + limb * mu[0]) / norm)
                    else:
                        out["volume_above"] += float(contrib.sum())
                out["volume"] += float(contrib.sum())
                out["rhoW"] += float((contrib * ro).sum())
                tau += float(dt.sum())
                if stop.size:
                    tau = 40.0
        if got_es and tau > 30 and out["plane"]:
            break
        mid += math.pi
    out["depth"] = tau
    out["rhoW"] = out["rhoW"] / out["volume"] if out["volume"] > 0 else 0.0
    return out


def setup(model_path, p):
    model = SR.read_model(Path(model_path)) if model_path else SR.read_model()
    return model, S8.Variant(model, p, False, 0, 0, 0.0)


def compare(list_file, out_csv, model_path, p, rin, rout, srcin, srcout, samples=65536, vprof=None):
    import science10_structure as ST
    vt = ST.read_table(vprof) if vprof else None
    model, var = setup(model_path, p)
    light = SR.Light()
    P = np.loadtxt(list_file, ndmin=2)
    rows = [[R, a, q] + [ray(model, light, var, R, a, q, rin, rout, srcin, srcout, samples, vt=vt)[k] for k in ("plane", "es", "volume", "volume_above", "coverES", "dark", "depth", "rhoW")]
            for R, a, q in P]
    with open(out_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["R", "alpha", "psi", "plane", "es", "volume", "volume_above", "coverES", "dark", "depth", "rhoW"])
        w.writerows(rows)
    return np.array(rows)


if __name__ == "__main__":
    a = sys.argv
    compare(a[1], a[2], a[3] if a[3] != "-" else None, float(a[4]), float(a[5]), float(a[6]), float(a[7]), float(a[8]), int(a[9]) if len(a) > 9 else 65536, a[10] if len(a) > 10 else None)
