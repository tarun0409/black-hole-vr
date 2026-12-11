"""LIGHT-01/03 sections 4, 5: D5's fluctuations and energy (GPU for the field, CPU for the rest).

  extract   ring statistics of m and m^2 (48 equal-width rings, 6-18 r_g) over the film's disk times, longer evolution
            and several seeds; histograms of x = m^2 / <m^2> per ring; patches and their persistence
  report    temperature distributions, energy shares, flux conservation, the one-zone limits (d5/d5.json)
Run from the project venv: python tools/light03_d5.py extract|report
"""
from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/LIGHT-01/03/d5"
N = 48
EDGES = np.linspace(6.0, 18.0, N + 1)
LX = np.linspace(np.log(1e-4), np.log(1000), 401)
SEEDS = (42, 7, 11, 101, 2024)


def film_times():
    import light01_frequency as F
    return F.film_states()


def extract():
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import disk_radiance as D
    OUT.mkdir(parents=True, exist_ok=True)
    full = Shot("film", 0.0, 300.0)
    out = {}
    for seed in SEEDS:
        r = OfflineRenderer(replace(PRESETS["D09-S1-R3"], width=64, height=32, flow_seed=seed), "RTX 3050")
        f = r.flow
        if seed == SEEDS[0]:
            film = [r.state(float(t), full)["disk_time"] for t in np.linspace(0, 300, 25)]
            print("film disk time", film[0], film[-1], flush=True)
        long = list(np.linspace(0, 1000, 21)) if seed == SEEDS[0] else []
        times = film + long if seed == SEEDS[0] else film[::4]
        n = f.settings.size
        c = ((np.arange(n) + 0.5) / n - 0.5) * f.extent
        rad = np.hypot(c[None], c[:, None])
        ring = np.digitize(rad, EDGES) - 1
        on = (ring >= 0) & (ring < N)
        ri = ring[on]
        cnt = np.bincount(ri, minlength=N)
        norm = D.full_detail_norm(f, 2.0)
        m1, m2, hist = [], [], []
        for t in times:
            f.update(float(t), force=True)
            m = np.maximum(D.modulation(f.read_split(0)[on], f).astype(np.float64), 1e-6)
            m1.append(np.bincount(ri, m, N) / cnt); m2.append(np.bincount(ri, m * m, N) / cnt)
            b = np.clip(np.digitize(2 * np.log(m) + np.log(norm), LX) - 1, 0, 399)
            hist.append(np.bincount(ri * 400 + b, minlength=N * 400).reshape(N, 400))
        out.update({f"times_{seed}": np.array(times), f"m1_{seed}": np.array(m1), f"m2_{seed}": np.array(m2), f"hist_{seed}": np.array(hist), f"norm_{seed}": norm, "count": cnt, "n_film": len(film)})
        g = np.array(m2) * norm @ cnt / cnt.sum()
        print(seed, "norm", round(norm, 4), "global flux ratio over times", g.min().round(3), g.max().round(3), "ring", (np.array(m2) * norm).mean(0).min().round(3), (np.array(m2) * norm).mean(0).max().round(3), flush=True)
        if seed == SEEDS[0]:
            patches(r, f, norm, film[12], rad)
        r.close()
    np.savez_compressed(OUT / "rings.npz", **out)


def regions(mask):
    """Area (texels) and width (twice the largest distance to the outside, in chessboard steps) of each 8-connected region."""
    depth, e = mask.astype(np.int32), mask
    while e.any():                                          # depth = number of erosions survived
        q = np.pad(e, 1)
        e = q[1:-1, 1:-1] & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:] & q[:-2, :-2] & q[2:, 2:] & q[:-2, 2:] & q[2:, :-2]
        depth += e
    j, i = np.nonzero(mask)
    key = {(a, b): k for k, (a, b) in enumerate(zip(j.tolist(), i.tolist()))}
    parent = list(range(len(j)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for (a, b), k in key.items():
        for d in ((0, 1), (1, -1), (1, 0), (1, 1)):
            q = key.get((a + d[0], b + d[1]))
            if q is not None:
                parent[find(q)] = find(k)
    root = np.array([find(k) for k in range(len(j))])
    _, inv = np.unique(root, return_inverse=True)
    width = np.zeros(inv.max() + 1 if len(inv) else 0)
    np.maximum.at(width, inv, 2.0 * depth[j, i] - 1)
    return np.bincount(inv), width


def patches(r, f, norm, t0, rad):
    """Connected regions above flux thresholds, and how long they last in the co-rotating frame."""
    from cosmic_engine import disk_radiance as D
    n, px = f.settings.size, f.extent / f.settings.size
    on = (rad > 6) & (rad < 18)

    def field(t):
        f.update(float(t), force=True)
        return np.where(on, np.maximum(D.modulation(f.read_split(0), f), 1e-6) ** 2 * norm, 0)
    x = field(t0)
    res = {}
    for th in (10, 20, 50, 85):
        area, width = regions(x > th)
        a, w = area * px * px, width * px
        big = area > 9
        res[str(th)] = dict(regions=len(a), area_fraction=float((x > th).sum() / on.sum()), flux_fraction=float(x[x > th].sum() / x[on].sum()),
                            area_median_rg2=float(np.median(a[big])) if big.any() else None, width_median_rg=float(np.median(w[big])) if big.any() else None,
                            width_max_rg=float(w.max()) if len(w) else None, area_max_rg2=float(a.max()) if len(a) else None)
    # persistence: sample the later field at points carried round by the field's own rotation, 1.4 (6/r)^1.5 rad per disk second
    rng = np.random.default_rng(0)
    pers = {}
    for th in (5, 20, 50):
        j, i = np.nonzero(x > th)
        p = rng.choice(len(j), min(20000, len(j)), replace=False)
        cx, cy = ((i[p] + 0.5) / n - 0.5) * f.extent, ((j[p] + 0.5) / n - 0.5) * f.extent
        rr, ph = np.hypot(cx, cy), np.arctan2(cy, cx)
        base = float((x > th).sum() / on.sum())
        pers[th] = dict(r=rr, ph=ph, base=base, curve={})
    for dt in (0.0, 0.05, 0.1, 0.2, 0.4, 0.8, 1.6, 3.2, 6.4, 12.8):
        y = field(t0 + dt)
        for th, q in pers.items():
            best = 0
            for sign in (1, -1):
                ang = q["ph"] + sign * 1.4 * (6 / q["r"]) ** 1.5 * dt
                i = np.clip(((q["r"] * np.cos(ang) / f.extent + 0.5) * n).astype(int), 0, n - 1)
                j = np.clip(((q["r"] * np.sin(ang) / f.extent + 0.5) * n).astype(int), 0, n - 1)
                best = max(best, float((y[j, i] > th).mean()))
            q["curve"][str(dt)] = best
    res["persistence"] = {str(th): dict(chance=q["base"], still_above=q["curve"]) for th, q in pers.items()}
    (OUT / "patches.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res), flush=True)


def weighted_percentiles(v, w, q):
    o = np.argsort(v)
    return [float(a) for a in np.interp(np.array(q) / 100, np.cumsum(w[o]) / w.sum(), v[o])]


def report():
    import math
    import light02_scenario as L
    from cosmic_engine import disk_material as DM, spectral_gpu as SG
    z = np.load(OUT / "rings.npz")
    x0 = np.exp(0.5 * (LX[1:] + LX[:-1]))
    rc = 0.5 * (EDGES[1:] + EDGES[:-1])
    nf, count = int(z["n_film"]), z["count"].astype(float)
    flux = SG.page_thorne_flux(rc); flux = flux / flux.max()                    # T_0^4 over T_max^4 (peak near 9.55)
    res = {}
    for lab, cap in (("LIGHT-01/02 (unbounded, one constant)", 0.0), ("bounded at 10, radial profile", 10.0)):
        for s in SEEDS:
            h = z[f"hist_{s}"].astype(float)                                    # (time, ring, x bins); x0 = m^2 norm
            m2 = x0 / float(z[f"norm_{s}"])
            q = DM.bound(m2, cap)
            ring = (h * q).sum(2) / h.sum(2)
            if cap:
                a = (rc - 12) / 6
                ref = np.polynomial.polynomial.polyval(a, np.polynomial.polynomial.polyfit(a, (ring[nf:] if s == SEEDS[0] else ring).mean(0), 3, w=np.sqrt(count)))
            else:
                ref = np.full(N, 1 / float(z[f"norm_{s}"]))
                ring = np.array(z[f"m2_{s}"])                                   # exact moments (the histogram clips the extreme tail)
            e = ring / ref
            lum = (e * flux * count).sum(1) / (flux * count).sum()
            film = slice(0, nf) if s == SEEDS[0] else slice(None)
            r = dict(film_luminosity=[float(v) for v in (lum[film].min(), lum[film].mean(), lum[film].max())], all_times_luminosity=[float(v) for v in (lum.min(), lum.mean(), lum.max())],
                     ring_time_mean=[float(e.mean(0).min()), float(e.mean(0).max())], ring_instant_sd=float((e / e.mean(0)).std()), ring_instant=[float(e.min()), float(e.max())])
            if s == SEEDS[0]:
                xx = q[None] / ref[:, None]                                      # (ring, bin): local flux over the ring's Page-Thorne flux
                w = h[:nf].sum(0) / h[:nf].sum((0, 2))[:, None] * count[:, None]  # area weight
                for sc, tp in (("B", 29225.0), ("C", 16434.0)):
                    T = tp * (flux[:, None] * xx) ** 0.25
                    ew = w * xx * flux[:, None]
                    r[sc] = dict(T_area_percentiles=dict(zip(("1", "50", "99", "99.9", "max"), weighted_percentiles(T.ravel(), w.ravel(), (1, 50, 99, 99.9, 100)))),
                                 T_flux_percentiles=dict(zip(("1", "50", "99"), weighted_percentiles(T.ravel(), ew.ravel(), (1, 50, 99)))))
                r["energy_above"] = {str(k): dict(area=float(w[xx > k].sum() / w.sum()), energy=float(ew[xx > k].sum() / ew.sum())) for k in (2, 5, 10, 20, 50, 85, 200)}
                lt = np.log10(xx) / 4; mu = (lt * w).sum() / w.sum()
                r["sd_log10_T"] = float(math.sqrt(((lt - mu) ** 2 * w).sum() / w.sum())); r["max_flux_ratio"] = float(xx[w > 0].max())
            res[f"{lab} | seed {s}"] = r
            print(lab, s, json.dumps(r))
    v = {}
    for name, m in (("B", 1e9), ("C", 1e10)):
        rg = L.G * m * L.MSUN / L.C ** 2
        mdot = 0.03 * 4 * math.pi * L.G * m * L.MSUN * L.MP * L.C / L.SIGMA_T / ((1 - math.sqrt(8 / 9)) * L.C ** 2)
        for r_ in (7.0, 9.55, 14.0, 18.0):
            F = float(L.pt_closed(np.array([r_]))[0]) * mdot * L.C ** 2 / rg ** 2
            v[f"{name} r={r_}"] = {str(x): [dict(H_over_r=q["H_over_r"], tau_es=q["tau_es"], tau_eff=q["tau_eff"]) for q in L.vertical(m, r_, F * x)] for x in (1, 3, 10, 30, 100, 1000)}
    res["one-zone steady structure at multiples of the mean flux (alpha 0.1)"] = v
    mu = np.linspace(0, 1, 100001)
    res["limb law normalisation 2 int mu (1 + 2.06 mu) / 2.373"] = float(np.trapezoid(2 * mu * (1 + 2.06 * mu) / 2.373, mu))
    (OUT / "d5.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    {"extract": extract, "report": report}[sys.argv[1]]()
