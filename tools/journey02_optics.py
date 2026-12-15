"""JOURNEY-01/02 section 12: the production shader's disk crossings against float64 on difficult extended-disk cases (RTX 3050 + CPU).

Reference: tools/journey02_retarded.trace (RK4 in an affine parameter, its own code path; step halving agrees to 1e-5 M or better).
Directions: 160 x 240 equal-solid-angle plus, per observer, 4,000 near-grazing rays (first crossing within 2 deg of the disk plane as seen
by the observer) and 4,000 rays just outside the critical curve. Every class reports median, P99 and the worst relative radius error of
crossings with 6 <= rho <= 400, and crossings found by one side only. The frequency ratio of the shader's formula is compared with the
invariant form g = sqrt(1 - 3/rho) / (E + Omega L (t.v)). Coverage is given per solid angle.
Output: renders/refinements/JOURNEY-01/02/optics/optics.json. Run: python tools/journey02_optics.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import lens01_reference as ref  # noqa: E402
from journey01_reach import NORMAL  # noqa: E402
from journey02_retarded import sphere, trace  # noqa: E402
from lens03_gpu import DiskAudit  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/optics"


def gpu(audit, r0, d):
    out = []
    for i in range(0, len(d), 4096):
        q = d[i:i + 4096][None]
        t = np.cross(q, [0.0, 1.0, 0.0])
        t /= np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-9)
        out.append(np.linalg.norm(audit.crossings(r0, True, q, t * 1e-4, np.cross(q, t) * 1e-4)[0][0], axis=-1)[:, :2])
    return np.concatenate(out)


def stats(a, b):
    """a: GPU, b: float64, both (n, 2) radii."""
    res = {}
    for k in (0, 1):
        inside = lambda v: np.isfinite(v) & (v >= 6) & (v <= 400)
        both = inside(a[:, k]) & inside(b[:, k])
        e = np.abs(a[both, k] / b[both, k] - 1)
        one = inside(a[:, k]) ^ inside(b[:, k])
        # a crossing lost at the 6 or 400 r_g limit by rounding is not a geometric disagreement
        near = np.minimum(np.abs(np.nan_to_num(b[:, k], nan=1e9, posinf=1e9) / 6 - 1), np.abs(np.nan_to_num(b[:, k], nan=1e9, posinf=1e9) / 400 - 1)) < 2e-3
        res[f"crossing{k + 1}"] = {"n": int(both.sum()), "only_one_side": int((one & ~near).sum()), **({"median": float(np.median(e)), "p99": float(np.percentile(e, 99)), "worst": float(e.max())} if both.any() else {})}
    return res


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    audit = DiskAudit()
    rng = np.random.default_rng(3)
    out = {}
    N = NORMAL / np.linalg.norm(NORMAL)
    for name, r0 in (("outside 300", 300.0), ("outer edge 200", 200.0), ("190", 190.0), ("60", 60.0), ("14", 14.0), ("photon sphere", 3.0), ("just inside 1.98", 1.98), ("interior 1", 1.0)):
        row = {}
        classes = {"sphere": sphere()}
        g = rng.normal(size=(4000, 3))
        g -= (g @ N)[:, None] * N
        g /= np.linalg.norm(g, axis=-1, keepdims=True)
        classes["grazing"] = g + N * np.tan(np.radians(rng.uniform(-2, 2, 4000)))[:, None]
        if r0 > 3:
            crit = math.pi - math.acos(ref.critical_cosine(r0, True))
            a = crit * (1 + 10 ** rng.uniform(-4, -1, 4000))
            b = rng.uniform(0, 2 * math.pi, 4000)
            classes["near critical"] = np.stack([np.sin(a) * np.cos(b), np.sin(a) * np.sin(b), -np.cos(a)], -1)
        for c, d in classes.items():
            d = d / np.linalg.norm(d, axis=-1, keepdims=True)
            rho, _, _, _ = trace(r0, d, r_out=1e5, kmax=2, step=0.01)
            G = gpu(audit, r0, d)
            row[c] = stats(G, rho)
            if c == "sphere":
                first = np.where((rho[:, 0] >= 6) & (rho[:, 0] <= 200), 1, np.where((rho[:, 1] >= 6) & (rho[:, 1] <= 200), 2, 0))
                row["coverage_200_solid_angle"] = float((first > 0).mean())
        out[name] = row
        print(f"{name:17s} cover(200) {row['coverage_200_solid_angle']*100:.2f}% " + " | ".join(f"{c}: " + ", ".join(f"k{k[-1]} med {v.get('median', 0):.1e} p99 {v.get('p99', 0):.1e} worst {v.get('worst', 0):.1e} missed {v['only_one_side']}/{v['n']}" for k, v in s.items()) for c, s in row.items() if isinstance(s, dict)), flush=True)
    # frequency ratio: shader's orthonormal-frame form against the invariant form, including the largest redshifts
    r = rng.uniform(6, 400, 200000); E = rng.uniform(0.05, 2.4, 200000); L = E * rng.uniform(0, 1, 200000) * r / np.sqrt(1 - 2 / r); c = rng.uniform(-1, 1, 200000)
    v = 1 / np.sqrt(r - 2); gam = 1 / np.sqrt(1 - v * v)
    a = 1 / (gam * (E / np.sqrt(1 - 2 / r) + v * L / r * c)); b = np.sqrt(1 - 3 / r) / (E + r ** -1.5 * L * c)
    out["g_formula_max_rel"] = float(np.abs(a / b - 1).max())
    print("g formula", out["g_formula_max_rel"])
    (OUT / "optics.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
