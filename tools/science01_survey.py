"""SCIENCE-01/01: the delays the film really contains (CPU, float64, tools/science01_delay.py).

survey  at 300, 190, 60, 30, 14, 5, 3, 2, 1.25, 0.75 r_g and the last stored frame: visible first crossings of the opaque 6-200 r_g annulus on
        an equirectangular grid, by material domain and crossing order, weighted by solid angle and by received luminance B(g T) of the ring
        mean; lookback D, residual d = D - pivot, unwrapped and wrapped Keplerian phase, d in feature lifetimes, strain of the mapped footprint
images  the same disk point seen in several images at one arrival time: differential delays
higher  solid angle of visible orders 2-4 from a grid graded towards the critical curve, and what the survey's and the film's pixels miss
pivot   the traced mean lookbacks of SCIENCE-01/01 and their smooth fit (a diagnostic; cosmic_engine/disk_delay.py holds the constants)
SCIENCE-01/02: every reported residual uses the renderer's own pivot (rounded coefficients, held inside 5 r_g). SCIENCE-01/01 used the unheld fit.
Run: python tools/science01_survey.py survey|images|higher|pivot (pivot first)"""
import json
import math
import sys

import numpy as np

from science01_delay import CLOCK, DELIVERED, OUT, critical_angle, directions, generator_time, images, launch, omega, trace, visible

PATH = OUT / "delay"
STATES = {"300rg": 300.0, "190rg": 190.0, "60rg": 60.0, "30rg": 30.0, "14rg": 14.0, "5rg": 5.0, "3rg": 3.0, "2rg": 2.0, "1.25rg": 1.25, "0.75rg": 0.75, "last-frame": None}
BANDS = ((6.0, 17.0), (17.0, 51.0), (51.0, 153.0), (153.0, 200.0))        # centres of the blends between the four material domains
NAMES = ("D0 6-17", "D1 17-51", "D2 51-153", "D3 153-200")
PERIOD = lambda r: 2 * math.pi * r ** 1.5
LIFE = {"coarse": 1.0, "meso": 0.35, "fine": 0.30, "fine, short population": 0.105}      # local orbits (flow.py: O-BE)
PIVOT = ("solid angle x omega over first-order visible crossings; Chebyshev fit in ln(r_obs + 2)",)


def observer(name):
    if STATES[name] is not None:
        return STATES[name]
    from journey04_state import film_time, study_config
    from cosmic_engine.journey import SCHEDULES, PacedTimeline
    c = study_config("crop")
    return PacedTimeline(*SCHEDULES[c.journey]).radius_at(film_time(c, "last-frame"))


def proper_time(r):
    return math.sqrt(2) / 3 * (300 ** 1.5 - r ** 1.5)


def luminance_of(rho, g):
    """Received visible luminance of the ring-mean material, relative."""
    from cosmic_engine.disk_material import luminance
    from cosmic_engine.offline import PRESETS
    from cosmic_engine.spectral_gpu import page_thorne_flux
    ref = np.maximum(page_thorne_flux(np.linspace(6, 19, 64)), 0).max()
    t = PRESETS["I8-DEV"].disk_t_peak * (np.maximum(page_thorne_flux(rho), 0) / ref) ** 0.25 * g
    grid = np.geomspace(50, 1e7, 4000)
    return np.exp(np.interp(np.log(np.maximum(t, 50)), np.log(grid), np.log(np.maximum(luminance(grid), 1e-300))))


def wquant(x, w, q):
    i = np.argsort(x)
    c = np.cumsum(w[i])
    return [float(v) for v in np.interp(np.array(q) * c[-1], c - 0.5 * w[i], x[i])]


def pivots():
    """The fit's table (for diagnostics of the fit only)."""
    return json.loads((DELIVERED / "delay/pivot.json").read_text())


def renderer_pivot(k, r):
    """The reference lookback the renderer uses: every reported production statistic."""
    from cosmic_engine.disk_delay import pivot as held
    return float(held(float(r))[k])


def variable(r):
    """[-1, 1] over the fall, in ln(r + 2): the interior lasts about 1 M, so the fit must not resolve it as finely as ln r would."""
    a, b = math.log(2.75), math.log(302.0)
    return (2 * np.log(np.asarray(r) + 2) - a - b) / (b - a)


def pivot_fit(table, k, r):
    """The unheld fit, unrounded: fitting and diagnostics only."""
    r = float(r)
    return float(np.polynomial.chebyshev.chebval(variable(r), table["coefficients"][k]))


def pivot():
    old = pivots() if (DELIVERED / "delay/pivot.json").exists() else None
    if old:                                                                # the traced values; only the fit changes
        return fit_pivot(np.array(old["nodes"]), np.array(old["values"]))
    d, w = directions(512, 256)
    nodes = np.geomspace(0.75, 300, 64)
    rows = []
    for r0 in nodes:
        order, v = visible(trace(float(r0), d, kmax=1))
        row = []
        for a, b in BANDS:
            m = (order == 0) & (v["rho"] >= a) & (v["rho"] < b)
            ww = w[m] * omega(v["rho"][m])
            row.append(float((v["D"][m] * ww).sum() / ww.sum()) if m.sum() > 3 else np.nan)
        rows.append(row)
    # the grid is too coarse for the inner disk seen from far away: trace a cone round the hole there
    for i, r0 in enumerate(nodes):
        if r0 < 12:
            continue
        for k, (a, b) in enumerate(BANDS[:3]):
            cone = min(math.pi, 1.6 * b / r0) if r0 > 1.2 * b else None
            if cone is None or cone > 1.5:
                continue
            x, y = np.meshgrid(np.linspace(-cone, cone, 300), np.linspace(-cone, cone, 300))
            th, ph = np.hypot(x, y).ravel(), np.arctan2(y, x).ravel()
            q = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), -np.cos(th)], -1)
            order, v = visible(trace(float(r0), q, kmax=1))
            m = (order == 0) & (v["rho"] >= a) & (v["rho"] < b)
            ww = omega(v["rho"][m]) * np.sin(th[m]) / np.maximum(th[m], 1e-9)
            rows[i][k] = float((v["D"][m] * ww).sum() / ww.sum())
    return fit_pivot(nodes, np.array(rows))


def fit_pivot(nodes, y):
    x = variable(nodes)
    coef, fit = [], []
    for k in range(4):
        ok = np.isfinite(y[:, k])
        c = np.polynomial.chebyshev.chebfit(x[ok], y[ok, k], 12)
        coef.append([float(v) for v in c])
        fit.append(float(np.abs(np.polynomial.chebyshev.chebval(x[ok], c) - y[ok, k]).max()))
    out = {"definition": PIVOT, "bands": BANDS, "variable": "x = (2 ln(r + 2) - ln 302 - ln 2.75) / (ln 302 - ln 2.75)", "coefficients": coef, "max_fit_residual_M": fit,
           "nodes": nodes.tolist(), "values": y.tolist()}
    PATH.mkdir(parents=True, exist_ok=True)
    (PATH / "pivot.json").write_bytes(json.dumps(out, indent=1).encode())
    print("fit residual (M)", fit)
    for r0 in (300, 190, 60, 30, 14, 5, 2, 0.75):
        p = [pivot_fit(out, k, r0) for k in range(4)]
        # apparent speed of the material: dT_p / dT_obs along the fall, dr/dT = -V
        e = 1e-3 * r0
        rate = [1 + math.sqrt(2 / r0) * (pivot_fit(out, k, min(r0 + e, 300)) - pivot_fit(out, k, max(r0 - e, 0.75))) / (min(r0 + e, 300) - max(r0 - e, 0.75)) for k in range(4)]
        print(r0, "pivot", np.round(p, 2), "dTp/dTobs", np.round(rate, 3))


def survey():
    out = {"definition_of_pivot": PIVOT + ("; as the renderer evaluates it: cosmic_engine.disk_delay.pivot, held inside 5 r_g",), "grid": "2048 x 1024 equirectangular", "lifetimes_in_local_orbits": LIFE, "states": {}}
    d, w = directions(2048, 1024)
    for name in STATES:
        r0 = observer(name)
        tau = proper_time(r0)
        order, v = visible(trace(r0, d, kmax=3, step=0.02))
        on = order >= 0
        lum = np.zeros(len(order))
        lum[on] = luminance_of(v["rho"][on], v["g"][on]) * w[on]
        state = {"observer_radius": r0, "T_obs": tau, "disk_solid_angle_fraction": float(w[on].sum() / w.sum()), "rows": {}}
        for k, ((a, b), label) in enumerate(zip(BANDS, NAMES)):
            p = renderer_pivot(k, r0)
            for o in range(3):
                m = (order == o) & (v["rho"] >= a) & (v["rho"] < b)
                if m.sum() < 30:
                    continue
                D, om = v["D"][m], omega(v["rho"][m])
                res = D - p
                strain = v["rho"][m] * om * np.hypot(v["gx"][m], v["gy"][m])
                q = (0.05, 0.5, 0.95)
                ring = D - np.interp(v["rho"][m], *ring_mean(v["rho"][m], D, w[m]))
                state["rows"][f"{label} order {o + 1}"] = {
                    "rays": int(m.sum()), "share_of_disk_solid_angle": float(w[m].sum() / w[on].sum()), "share_of_disk_light": float(lum[m].sum() / lum.sum()), "pivot_M": p,
                    "T_em_range": [float(tau - D.max()), float(tau - D.min())], "generator_time_range": [generator_time(tau - float(D.max())), generator_time(tau - float(D.min()))],
                    "D_p5_p50_p95_solid_angle": wquant(D, w[m], q), "D_p5_p50_p95_light": wquant(D, lum[m], q),
                    "phase_unwrapped_rad_p5_p50_p95": wquant(om * D, w[m], q), "residual_M_p5_p50_p95": wquant(res, w[m], q), "abs_residual_phase_rad_p50_p95": wquant(np.abs(om * res), w[m], (0.5, 0.95)),
                    "abs_residual_phase_rad_p50_p95_light": wquant(np.abs(om * res), lum[m], (0.5, 0.95)), "abs_residual_M_p50_p95_light": wquant(np.abs(res), lum[m], (0.5, 0.95)), "abs_residual_phase_wrapped_rad_p50_p95_light": wquant(np.abs((om * res + math.pi) % (2 * math.pi) - math.pi), lum[m], (0.5, 0.95)),
                    "abs_residual_in_lifetimes_p50_p95_light": {n: wquant(np.abs(res) / (f * PERIOD(v["rho"][m])), lum[m], (0.5, 0.95)) for n, f in LIFE.items()}, "abs_residual_phase_wrapped_rad_p50_p95": wquant(np.abs((om * res + math.pi) % (2 * math.pi) - math.pi), w[m], (0.5, 0.95)),
                    "residual_beyond_own_ring_mean_M_p95": wquant(np.abs(ring), w[m], (0.95,))[0],
                    "abs_residual_in_lifetimes_p50_p95": {n: wquant(np.abs(res) / (f * PERIOD(v["rho"][m])), w[m], (0.5, 0.95)) for n, f in LIFE.items()},
                    "abs_lookback_in_lifetimes_p50": {n: wquant(D / (f * PERIOD(v["rho"][m])), w[m], (0.5,))[0] for n, f in LIFE.items()},
                    "footprint_strain_p50_p95": wquant(strain, w[m], (0.5, 0.95))}
        out["states"][name] = state
        print(f"\n{name} r {r0:.5g} T_obs {tau:.1f} disk {100 * state['disk_solid_angle_fraction']:.1f}% of the sphere")
        for n, r in state["rows"].items():
            print(f"  {n:22} {100 * r['share_of_disk_solid_angle']:5.1f}% sr {100 * r['share_of_disk_light']:5.1f}% light | D {r['D_p5_p50_p95_solid_angle'][0]:.1f} {r['D_p5_p50_p95_solid_angle'][1]:.1f} {r['D_p5_p50_p95_solid_angle'][2]:.1f} pivot {r['pivot_M']:.1f} | "
                  f"residual phase {r['abs_residual_phase_rad_p50_p95'][0]:.2f} {r['abs_residual_phase_rad_p50_p95'][1]:.2f} | lives fine {r['abs_residual_in_lifetimes_p50_p95']['fine'][0]:.2f} {r['abs_residual_in_lifetimes_p50_p95']['fine'][1]:.2f} short {r['abs_residual_in_lifetimes_p50_p95']['fine, short population'][1]:.2f} | strain {r['footprint_strain_p50_p95'][1]:.2f}", flush=True)
    PATH.mkdir(parents=True, exist_ok=True)
    (PATH / "survey.json").write_bytes(json.dumps(out, indent=1).encode())


def ring_mean(rho, D, w, n=40):
    e = np.geomspace(rho.min() * 0.999, rho.max() * 1.001, n + 1)
    i = np.digitize(rho, e) - 1
    s, c = np.bincount(i, D * w, n), np.bincount(i, w, n)
    ok = c > 0
    return np.sqrt(e[1:] * e[:-1])[ok], (s[ok] / c[ok])


def multiple():
    out = []
    for name in ("300rg", "60rg", "30rg", "14rg", "5rg", "3rg", "2rg", "1.25rg", "0.75rg"):
        r0 = STATES[name]
        for rho, psi in ((6.5, 0.0), (8.0, 1.6), (10.0, 3.1), (15.0, -1.6), (30.0, 0.5)):
            q = images(r0, rho, psi, 4)
            # visible: no earlier crossing of the same ray lies on the annulus
            for i in q:
                raw = trace(r0, np.array([i["direction"]]), kmax=i["order"] + 1)["raw"][0]
                i["visible"] = not any(6 <= x <= 200 for x in raw[:i["order"]])
                i.pop("direction")
            base = q[0]["D"] if q else np.nan
            row = {"state": name, "rho": rho, "psi": psi, "images": q, "extra_delay_M": [i["D"] - base for i in q], "extra_orbits": [(i["D"] - base) / PERIOD(rho) for i in q]}
            out.append(row)
            print(name, rho, psi, [(i["order"] + 1, round(i["D"], 2), "seen" if i["visible"] else "hidden") for i in q], "extra orbits", np.round(row["extra_orbits"], 3), flush=True)
    (PATH / "images.json").write_bytes(json.dumps(out, indent=1).encode())


def higher():
    """Visible solid angle by order on a grid in ln|alpha - alpha_c| (both sides) x azimuth, against an equirectangular grid."""
    out = {}
    for name in STATES:
        r0 = observer(name)
        ac = critical_angle(r0)
        nb = 720
        be = (np.arange(nb) + 0.5) / nb * 2 * math.pi
        tot = np.zeros(4)
        light = np.zeros(4)
        for side in (-1, 1):
            far = ac if side < 0 else math.pi - ac
            edges = far * np.geomspace(1e-9, 1, 901)
            edges[0] = 0
            mid = 0.5 * (edges[1:] + edges[:-1])
            al = ac + side * mid
            wa = np.abs(np.cos(ac + side * edges[1:]) - np.cos(ac + side * edges[:-1])) * 2 * math.pi / nb
            A, B = np.meshgrid(al, be, indexing="ij")
            W = np.repeat(wa, nb)
            dd = np.stack([np.sin(A) * np.cos(B), np.sin(A) * np.sin(B), np.cos(A)], -1).reshape(-1, 3)
            order, v = visible(trace(r0, dd, kmax=4, step=0.02))
            for k in range(4):
                m = order == k
                tot[k] += W[m].sum()
                if m.any():
                    light[k] += (W[m] * luminance_of(v["rho"][m], v["g"][m])).sum()
        px = (2 * math.pi / 7680) ** 2
        d, w = directions(2048, 1024)
        order, _ = visible(trace(r0, d, kmax=3, step=0.02))
        grid = [float(w[order == k].sum()) for k in range(3)]
        width = [None] * 4
        # width of each order's band across the critical curve, in 8K pixels: solid angle / circumference
        for k in range(1, 4):
            width[k] = float(tot[k] / (2 * math.pi * math.sin(ac)) / (2 * math.pi / 7680))
        out[name] = {"observer_radius": r0, "solid_angle_sr": tot.tolist(), "share_of_disk_light": (light / light.sum()).tolist(), "equirect_2048_sr": grid, "mean_band_width_8k_pixels": width, "8k_pixels": (tot / px).tolist()}
        print(name, "sr", tot, "light", np.round(light / light.sum(), 5), "grid 2048", np.round(grid, 6), "width px", width, flush=True)
    (PATH / "higher.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    {"survey": survey, "images": multiple, "higher": higher, "pivot": pivot}[sys.argv[1]]()
