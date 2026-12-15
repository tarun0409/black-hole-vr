"""JOURNEY-01/02 section 16: emission times in a horizon-regular time, and what a retarded-time disk would look like (CPU, float64).

Time coordinate: Painleve-Gullstrand T. Along the film's raindrop observer T equals proper time, and on a circular orbit
dphi/dT = dphi/dt = r^(-3/2) (T - t depends on r only), so "material state on the T slice through the observer" is exactly a
Keplerian clock per observer proper time, also inside the horizon. A retarded image replaces T_obs by T_obs + dT(ray), dT < 0.
Null ray, past-directed, observer energy 1, launch angle alpha from the outward radial: E = k_T = 1 + V cos(alpha), L = r sin(alpha);
  r'' = L^2/r^3 - 3 L^2/r^4,  phi' = L/r^2,  T' = -(E^2 + v^2 L^2/r^2) / (E + v r')       v = sqrt(2/r)
(the last is (E - v r')/(v^2 - 1) rationalised with the null condition: no 1 - 2/r, regular through r = 2 for the rays that leave
the interior). RK4 with step proportional to r^2/L-limited distance; disk crossings refined by linear interpolation in phi.
Checks: (1) against Schwarzschild time dt = r^2/(b(1-2/r)) dphi plus the closed-form T - t, outside the horizon, integrated
separately in phi; (2) step halving; (3) dT < 0 and monotonic with crossing order; (4) the null condition along the ray.
Output: renders/refinements/JOURNEY-01/02/retarded/. Run: python tools/journey02_retarded.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from journey01_reach import NORMAL  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/02/retarded"
LEGACY = 1.4 * 6 ** 1.5 / 4          # legacy pattern rate / Keplerian rate per M of observer proper time (5.144)


def trace(r0, d, r_out=200.0, kmax=2, step=0.02, n_max=6000):
    """d: (n, 3) observer-frame view directions, +z outward radial. Returns rho, dT, azimuth (disk frame): (n, kmax), nan if none."""
    d = d / np.linalg.norm(d, axis=-1, keepdims=True)
    c, s = d[:, 2], np.maximum(np.hypot(d[:, 0], d[:, 1]), 1e-9)
    t = np.stack([d[:, 0] / s, d[:, 1] / s, 0 * s], -1)
    V = math.sqrt(2 / r0)
    E, L = 1 + V * c, r0 * s
    phi1 = np.mod(np.arctan2(-NORMAL[2], t @ NORMAL), math.pi)
    phi1 = np.where(phi1 < 1e-9, phi1 + math.pi, phi1)
    y = np.stack([np.full_like(c, r0), c.copy(), 0 * c, 0 * c], 0)      # r, r', phi, T
    # k^r for the raindrop frame: k = -u + c e_r: k^r = V + c
    y[1] = V + c
    def f(y):              # E, L: the enclosing scope's current rays
        r = np.maximum(y[0], 1e-3)
        v = np.sqrt(2 / r)
        return np.stack([y[1], L * L / r ** 3 - 3 * L * L / r ** 4, L / r ** 2, -(E * E + v * v * L * L / r ** 2) / np.where(np.abs(E + v * y[1]) < 1e-12, 1e-12, E + v * y[1])])
    n = len(c)
    rho, dT, psi = (np.full((n, kmax), np.nan) for _ in range(3))
    null = np.zeros(n)
    count = np.zeros(n, int)
    # Inside the horizon a past ray with E <= 0 does not come from this exterior (it leaves through the past horizon, T -> -inf).
    idx = np.nonzero(E > 1e-6)[0]
    y = y[:, idx]
    # rays still travelling; everything below is compacted to them
    ax = np.cross(NORMAL, [0.0, 1.0, 0.0]); ax /= np.linalg.norm(ax)
    ay = np.cross(NORMAL, ax)
    E0, L0, full_t, full_phi = E, L, t, phi1
    for _ in range(n_max):
        E, L = E0[idx], L0[idx]           # f() reads these
        h = step * y[0] / np.maximum(np.hypot(y[1], L / y[0]), 1e-9)
        k1 = f(y); k2 = f(y + 0.5 * h * k1); k3 = f(y + 0.5 * h * k2); k4 = f(y + h * k3)
        z = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        target = full_phi[idx] + count[idx] * math.pi
        hit = np.nonzero(z[2] >= target)[0]
        if hit.size:
            yh, hh, tg = y[:, hit], h[hit], target[hit]
            E, L = E0[idx[hit]], L0[idx[hit]]
            frac = (tg - yh[2]) / (z[2, hit] - yh[2])
            for _k in range(3):           # RK4 to the exact fraction of the step, Newton-corrected in phi
                g = hh * frac
                a1 = f(yh); a2 = f(yh + 0.5 * g * a1); a3 = f(yh + 0.5 * g * a2); a4 = f(yh + g * a3)
                w = yh + g / 6 * (a1 + 2 * a2 + 2 * a3 + a4)
                frac = frac + (tg - w[2]) / (hh * L / w[0] ** 2)
            i, k = idx[hit], count[idx[hit]]
            rho[i, k], dT[i, k] = w[0], w[3]
            p = np.cos(tg)[:, None] * np.array([0, 0, 1.0]) + np.sin(tg)[:, None] * full_t[i]
            psi[i, k] = np.arctan2(p @ ay, p @ ax)
            count[i] += 1
            E, L = E0[idx], L0[idx]
        err = np.abs(z[1] ** 2 - E ** 2 + (1 - 2 / z[0]) * L * L / z[0] ** 2) / np.maximum(E ** 2, 1e-3)
        null[idx] = np.maximum(null[idx], np.where(z[0] > 0.5, err, 0))
        # past rays moving inward outside the horizon only approach it (captured); outward ones may start inside
        alive = (count[idx] < kmax) & (z[0] < 4 * max(r_out, r0)) & ~((z[1] < 0) & (z[0] < 2.02)) & (z[0] > 0.05)
        idx, y = idx[alive], z[:, alive]
        if not idx.size:
            break
    on = (rho >= 6) & (rho <= r_out)
    return np.where(on, rho, np.nan), np.where(on, dT, np.nan), np.where(on, psi, np.nan), null


def pg_minus_schwarzschild(r):
    return 2 * np.sqrt(2 * r) + 2 * np.log(np.abs((np.sqrt(r) - math.sqrt(2)) / (np.sqrt(r) + math.sqrt(2))))


def schwarzschild_check():
    """Independent: integrate u(phi) and dt/dphi = 1/(b u^2 (1 - 2u)) in phi for rays that never approach the horizon."""
    worst = 0.0
    rows = []
    for r0 in (60.0, 30.0, 14.0):
        for alpha in (2.6, 2.2, 1.6, 1.0):
            for beta in (-2.2, -1.2, 0.4, 1.7):
                d = np.array([[math.sin(alpha) * math.cos(beta), math.sin(alpha) * math.sin(beta), math.cos(alpha)]])
                rho, dT, _, _ = trace(r0, d, r_out=400.0, step=0.01)
                if not np.isfinite(rho[0, 0]):
                    continue
                V = math.sqrt(2 / r0)
                E, L = 1 + V * math.cos(alpha), r0 * math.sin(alpha)
                b = L / E
                t = np.array([math.cos(beta), math.sin(beta), 0])
                phi1 = math.fmod(math.atan2(-NORMAL[2], float(NORMAL @ t)) + 2 * math.pi, math.pi)
                N = 20000
                h = phi1 / N
                y = np.array([1 / r0, -(V + math.cos(alpha)) / L, 0.0])
                g = lambda y: np.array([y[1], 3 * y[0] ** 2 - y[0], 1 / (b * y[0] ** 2 * (1 - 2 * y[0]))])
                for _ in range(N):
                    k1 = g(y); k2 = g(y + h / 2 * k1); k3 = g(y + h / 2 * k2); k4 = g(y + h * k3)
                    y = y + h / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
                r1 = 1 / y[0]
                ref = -y[2] + pg_minus_schwarzschild(r1) - pg_minus_schwarzschild(r0)
                rows.append((r0, alpha, beta, float(rho[0, 0]), r1, float(dT[0, 0]), float(ref)))
                worst = max(worst, abs(dT[0, 0] - ref))
    return worst, max(abs(a[3] / a[4] - 1) for a in rows), len(rows)


def sphere(n_a=160, n_b=240):
    ca = 1 - 2 * (np.arange(n_a) + 0.5) / n_a
    be = 2 * math.pi * (np.arange(n_b) + 0.5) / n_b
    a, b = np.meshgrid(ca, be, indexing="ij")
    s = np.sqrt(1 - a * a)
    return np.stack([s * np.cos(b), s * np.sin(b), a], -1).reshape(-1, 3)


def visible(rho, dT, psi):
    first = np.isfinite(rho[:, 0])
    k = np.where(first, 0, 1)
    i = np.arange(len(k))
    return rho[i, k], dT[i, k], psi[i, k], np.where(np.isfinite(rho[i, k]), k, -1)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    out = {"legacy_over_keplerian": LEGACY}
    w, wr, n = schwarzschild_check()
    out["check_schwarzschild"] = {"rays": n, "max_abs_dT_error_M": w, "max_rel_radius_error": wr}
    print("Schwarzschild check", n, "rays: max |dT error|", w, "M, radius", wr)
    d = sphere()
    for name, r0 in (("60rg", 60.0), ("30rg", 30.0), ("14rg", 14.0), ("photon-sphere", 3.0), ("just-outside", 2.02), ("horizon", 2.0), ("just-inside", 1.98), ("interior-1rg", 1.0)):
        rho, dT, psi, null = trace(r0, d)
        _, dT2, _, _ = trace(r0, d[::37], step=0.01)
        conv = float(np.nanmax(np.abs(dT[::37] - dT2)))
        vr, vt, vp, order = visible(rho, dT, psi)
        row = {"max_dT": float(np.nanmax(dT)), "step_halving_M": conv}
        for lo, hi in ((6, 18), (18, 60), (60, 200)):
            for k in (0, 1):
                m = (order == k) & (vr >= lo) & (vr < hi)
                if m.sum() < 8:
                    continue
                # phase displacement of the Keplerian pattern relative to the median emission time of that band
                ph = np.abs(vt[m] - np.median(vt[m])) * vr[m] ** -1.5
                row[f"{lo}-{hi}_n{k}"] = {"rays": int(m.sum()), "dT_median": float(np.median(vt[m])), "dT_p5_p95": np.percentile(vt[m], [5, 95]).tolist(),
                                           "spread_total": float(np.ptp(vt[m])), "abs_phase_rad_total_median": float(np.median(np.abs(vt[m]) * vr[m] ** -1.5)),
                                           "relative_phase_rad_p50_p95": np.percentile(ph, [50, 95]).tolist()}
        out[name] = row
        print(f"{name:14s} halving {conv:.1e} max dT {row['max_dT']:.2f} " + " | ".join(
            f"{k}: med {v['dT_median']:.0f} p5-95 {v['dT_p5_p95'][0]:.0f}..{v['dT_p5_p95'][1]:.0f} rel.phase {v['relative_phase_rad_p50_p95'][0]:.2f}/{v['relative_phase_rad_p50_p95'][1]:.2f} rad"
            for k, v in row.items() if isinstance(v, dict)))
    # Two images of one source: the same disk point (rho, psi) seen at order 0 and order 1.
    crit = math.asin(min(1.0, math.sqrt(27) / 30 * 0.8))
    th = np.concatenate([np.linspace(0.02, 0.9, 700), crit * np.linspace(0.8, 1.6, 900)])      # angle from the hole's centre
    bb = 2 * math.pi * (np.arange(500) + 0.5) / 500
    tt, bb = np.meshgrid(th, bb, indexing="ij")
    rho, dT, psi, _ = trace(30.0, np.stack([np.sin(tt) * np.cos(bb), np.sin(tt) * np.sin(bb), -np.cos(tt)], -1).reshape(-1, 3), r_out=18.0)
    pairs = []
    both0, both1 = np.isfinite(rho[:, 0]), np.isfinite(rho[:, 1])
    for R, P in ((7.0, 0.5), (9.5, 2.5), (12.0, -1.5), (16.0, 0.0)):
        res = []
        for k, m in ((0, both0), (1, both1)):
            dist = np.hypot(rho[m, k] * np.cos(psi[m, k]) - R * math.cos(P), rho[m, k] * np.sin(psi[m, k]) - R * math.sin(P))
            j = int(np.argmin(dist))
            res.append((float(dist[j]), float(dT[m, k][j])))
        pairs.append({"rho": R, "psi": P, "direct": res[0], "secondary": res[1], "delay_M": res[1][1] - res[0][1], "orbit_fraction": (res[0][1] - res[1][1]) / (2 * math.pi * R ** 1.5)})
        print("source", R, P, "direct dT", round(res[0][1], 1), "secondary", round(res[1][1], 1), "(match within", [round(x[0], 2) for x in res], "r_g); lag =", round(pairs[-1]["orbit_fraction"], 2), "orbit")
    out["multiple_images_30rg"] = {"note": "nearest traced rays to the same disk point; geometric hits, the secondary may be hidden by the disk", "pairs": pairs}
    # Controlled rotating pattern: four bright sectors with a narrow spot, sampled on the T slice (global) or at emission.
    W, H = 640, 360
    tiles = []
    for r0, fov in ((30.0, 60.0), (14.0, 100.0), (3.0, 110.0)):
        f = 0.5 * W / math.tan(math.radians(fov) / 2)
        x, y = np.meshgrid(np.arange(W) + 0.5 - W / 2, H / 2 - np.arange(H) - 0.5)
        dirs = np.stack([x, y - 0.12 * f, np.full_like(x, -f)], -1).reshape(-1, 3)
        rho, dT, psi, _ = trace(r0, dirs, r_out=18.0)
        vr, vt, vp, order = visible(rho, dT, psi)
        def image(lag, rate):
            # co-rotating gas marked at T = -40 M by four straight spokes: phase at emission
            age = 40.0 + lag
            phase = vp - rate * np.nan_to_num(vr, nan=1e9) ** -1.5 * age
            v = np.clip(1.2 * np.cos(2 * phase), 0, 1) ** 2 * 0.9 + 0.1
            return np.where(order >= 0, v, 0).reshape(H, W)
        g, t = image(0.0, 1.0), image(np.nan_to_num(vt) - np.nanmedian(vt), 1.0)
        disk = (order >= 0).reshape(H, W)
        out.setdefault("pattern", {})[str(r0)] = {"rms_difference_over_pattern_sd": float(np.sqrt(((g - t)[disk] ** 2).mean()) / g[disk].std())}
        tiles.append(np.concatenate([g, t, np.abs(g - t)], 1))
        print("pattern", r0, out["pattern"][str(r0)])
    im = Image.fromarray((np.concatenate(tiles, 0) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    for i, r0 in enumerate((30, 14, 3)):
        for j, l in enumerate(("global T slice (median delay removed)", "retarded (per-ray emission time)", "|difference|")):
            dr.text((j * W + 6, i * H + 6), f"{r0} r_g: {l}", fill=255)
    im.save(OUT / "rotating-pattern.png")
    (OUT / "retarded.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    main()
