"""LIGHT-01/01 sections 6-7: frequency-shift validation and the film's actual frequency distributions.

  validate      independent float64 checks (light01_geodesic): analytic special cases, the renderer's sky and disk
                formulas against the covariant g from traced four-momenta, crossing radii of the renderer's Binet
                integrator (float64 port) against the PG trace, continuity through the horizon.
  distribution  per film state (actual observer radii from the film clock): g of the sky and of each disk crossing
                order over an equirectangular grid, solid-angle and radiance weighted; maps; cap statistics.
Run from the project venv: python tools/light01_frequency.py validate|distribution
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light01_geodesic as G  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/01/frequency"
INCL, ROLL = np.radians(68.0), np.radians(8.0)
N_D = np.array([np.sin(ROLL) * np.sin(INCL), np.cos(ROLL) * np.sin(INCL), np.cos(INCL)])   # preview.py disk_normal
R_IN, R_OUT = 6.0, 18.0


def film_states():
    from cosmic_engine.offline import InfallTimeline, RadialInfall, film_time_at_radius
    fall, tl = RadialInfall(60.0), InfallTimeline(300.0)
    at = lambda r: film_time_at_radius(r, fall, tl)
    times = {"distant": 0.5, "intermediate": at(30.0) + 0.5, "cut-14rg": at(14.0) + 0.5, "close-disk": at(8.0) + 0.5,
             "strong-field": at(5.0) + 0.5, "photon-sphere": at(3.1) + 0.5, "horizon": 239.5, "late": at(1.75) + 0.5,
             "interior": at(1.0) + 0.5, "end": 300.0}
    return {k: (t, float(fall.radius_at_time(tl.proper_time_at(t, fall)))) for k, t in times.items()}


def sphere(n):
    """Fibonacci directions (n, 3), equal solid angle 4 pi / n."""
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    phi = np.pi * (1 + 5 ** 0.5) * i
    s = np.sqrt(1 - z * z)
    return np.stack([s * np.cos(phi), s * np.sin(phi), z], -1)


def validate():
    res = {}
    rng = np.random.default_rng(5)
    # 1. Flat spacetime, stationary observer and emitter at rest: g = 1 exactly.
    d = sphere(200)
    x, p, pt = G.initial(10.0, d, "flat", 0.0)
    res["flat_stationary_max_abs_g_minus_1"] = float(np.abs(1.0 / -pt - 1).max())
    # 2. Special-relativistic: observer moving at b; g against a source at rest = 1 / (gamma (1 + b.k)), k the photon's
    #    propagation direction in the observer's frame (approaching: b.k < 0, blueshift).
    errs = []
    for speed in (0.3, 0.9, 0.99):
        b = speed * np.array([0.0, 0.6, -0.8])
        x, p, pt = G.initial(10.0, d, "flat", 0.0, boost=b)
        gam = 1 / np.sqrt(1 - speed ** 2)
        analytic = 1 / (gam * (1 + (-d) @ b))
        errs.append(float(np.abs(1 / -pt / analytic - 1).max()))
        # aberration: the coordinate-frame direction of the photon versus the relativistic aberration formula
        kc = p / np.linalg.norm(p, axis=-1, keepdims=True)
        bh = b / speed
        cos_obs = (-d) @ bh
        cos_coord = (cos_obs + speed) / (1 + speed * cos_obs)
        errs.append(float(np.abs(kc @ bh - cos_coord).max()))
    res["special_relativity_doppler_and_aberration_max_rel_err"] = max(errs)
    # 3. Static observers: a static emitter at r_e and a static observer at r_o: g = sqrt(1 - 2/r_e) / sqrt(1 - 2/r_o)
    #    for every direction; sky (r_e = inf): 1 / sqrt(1 - 2/r_o).
    stat = {}
    for r_o in (60.0, 14.0, 6.0, 3.0, 2.2):
        dd = sphere(400)
        tr = G.trace(r_o, dd, N_D, "static", max_crossings=2)
        sky = tr["sky_g"][tr["escaped"]]
        e_sky = float(np.abs(sky * np.sqrt(1 - 2 / r_o) - 1).max())
        rc = tr["cross_r"][:, 0]
        ok = np.isfinite(rc) & (rc > 2.05)
        g_static = np.sqrt(1 - 2 / rc[ok]) / -tr["pt"][ok]          # -p.u_static_em = -p_t / sqrt(1 - 2/r)
        e_em = float(np.abs(g_static / (np.sqrt(1 - 2 / rc[ok]) / np.sqrt(1 - 2 / r_o)) - 1).max())
        stat[str(r_o)] = dict(sky_rel_err=e_sky, static_emitter_rel_err=e_em, escaped_fraction=float(tr["escaped"].mean()))
    res["static_observers"] = stat
    # 4. Raindrop observer, sky: the renderer's g = 1 / (1 + sqrt(2/r) cos alpha) against the traced 1 / E.
    # 5-8. Keplerian disk, direct and higher orders, photon sphere, horizon, interior: the renderer's crossing
    #      formula (evaluated at the reference crossing point and direction) against the covariant g.
    cases = {}
    for name, r_o in (("60", 60.0), ("14", 14.0), ("8", 8.0), ("5", 5.0), ("photon-sphere", 3.03), ("horizon-out", 2.001),
                      ("horizon-in", 1.999), ("1", 1.0), ("end", 0.75)):
        dd = sphere(3000)
        t0 = time.perf_counter()
        tr = G.trace(r_o, dd, N_D, "raindrop", max_crossings=6)
        sky_err = np.abs(tr["sky_g"] / G.shader_sky_g(r_o, dd) - 1)
        out = dict(trace_s=round(time.perf_counter() - t0, 2), escaped=float(tr["escaped"].mean()),
                   sky_rel_err_max=float(np.nanmax(sky_err)) if tr["escaped"].any() else None,
                   sky_g_range=[float(np.nanmin(tr["sky_g"])), float(np.nanmax(tr["sky_g"]))] if tr["escaped"].any() else None)
        for k in range(6):
            rc = tr["cross_r"][:, k]
            sel = np.isfinite(rc) & (rc >= R_IN) & (rc <= R_OUT)
            if not sel.any():
                continue
            gs = G.shader_disk_g(r_o, dd[sel], tr["cross_pos"][sel, k], tr["cross_dir"][sel, k], N_D)
            gr = tr["cross_g"][sel, k]
            out[f"crossing{k + 1}"] = dict(n=int(sel.sum()), g_range=[float(gr.min()), float(gr.max())],
                                           shader_formula_rel_err_max=float(np.abs(gs / gr - 1).max()))
        cases[name] = out
    res["raindrop"] = cases
    # 9. The renderer's integrator (float64 port of the accurate RK4 Binet path) against the PG trace: crossing radii.
    integ = {}
    for name, r_o in (("14", 14.0), ("photon-sphere", 3.03), ("1", 1.0)):
        dd = sphere(4000)[rng.choice(4000, 300, replace=False)]
        tr = G.trace(r_o, dd, N_D, "raindrop", max_crossings=4)
        b, esc = G.binet_crossings(r_o, dd, N_D, accurate=True, max_crossings=4)
        row = {}
        for k in range(4):
            sel = np.isfinite(tr["cross_r"][:, k]) & np.isfinite(b[:, k]) & (tr["cross_r"][:, k] < 40)
            if sel.sum():
                dr = np.abs(b[sel, k] - tr["cross_r"][sel, k])
                gref = tr["cross_g"][sel, k]
                # the g error this radius error implies (finite difference of the Keplerian formula along r)
                row[f"crossing{k + 1}"] = dict(n=int(sel.sum()), max_abs_dr=float(dr.max()), median_abs_dr=float(np.median(dr)))
        row["escape_flag_agreement"] = float((esc == tr["escaped"]).mean())
        integ[name] = row
    res["binet_port_vs_pg"] = integ
    # 10. Continuity through the horizon: sky g and first-crossing g for fixed directions at r = 2 +- eps.
    dd = sphere(2000)
    a = G.trace(2.0 + 1e-6, dd, N_D, "raindrop", max_crossings=1)
    b = G.trace(2.0 - 1e-6, dd, N_D, "raindrop", max_crossings=1)
    both = a["escaped"] & b["escaped"]
    cont = dict(sky_max_rel_jump=float(np.abs(a["sky_g"][both] / b["sky_g"][both] - 1).max()),
                escape_flag_changes=int((a["escaped"] != b["escaped"]).sum()))
    sel = np.isfinite(a["cross_g"][:, 0]) & np.isfinite(b["cross_g"][:, 0])
    cont["disk_max_rel_jump"] = float(np.abs(a["cross_g"][sel, 0] / b["cross_g"][sel, 0] - 1).max())
    res["horizon_continuity"] = cont
    # 11. Hamiltonian constraint (null) conservation along traces: H at the end of a long trace.
    x, p, pt = G.initial(3.03, dd[:200], "raindrop")
    res["note"] = "g = (-p.u_obs)/(-p.u_em) with p the future-directed photon momentum; the renderer traces the reversed ray."
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "validation.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


# ------------------------------------------------------------------------------------------------ distributions
def equirect(w, h):
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * np.pi
    lat = (0.5 - (np.arange(h) + 0.5) / h) * np.pi
    lo, la = np.meshgrid(lon, lat)
    d = np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)   # sky03_hdr / renderer
    omega = np.cos(la) * (2 * np.pi / w) * (np.pi / h)
    return d, omega, lo, la


def source_density(directions, weights, w=720, h=360):
    """Per-steradian density of sources on an equirectangular grid of world directions (x, y, z), and a lookup."""
    lon = np.arctan2(directions[:, 0], -directions[:, 2])
    lat = np.arcsin(np.clip(directions[:, 1], -1, 1))
    i = np.clip(((0.5 - lat / np.pi) * h).astype(int), 0, h - 1)
    j = np.clip(((lon / (2 * np.pi) + 0.5) * w).astype(int), 0, w - 1)
    hist = np.zeros((h, w))
    np.add.at(hist, (i, j), weights)
    omega = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)[:, None] * (2 * np.pi / w) * (np.pi / h)
    dens = hist / omega

    def at(dirs):
        lo = np.arctan2(dirs[..., 0], -dirs[..., 2])
        la = np.arcsin(np.clip(dirs[..., 1], -1, 1))
        ii = np.clip(((0.5 - la / np.pi) * h).astype(int), 0, h - 1)
        jj = np.clip(((lo / (2 * np.pi) + 0.5) * w).astype(int), 0, w - 1)
        return dens[ii, jj]
    return at


def wstats(g, w):
    g = np.asarray(g, float)
    w = np.asarray(w, float)
    ok = np.isfinite(g) & (w > 0)
    g, w = g[ok], w[ok]
    if g.size == 0:
        return None
    o = np.argsort(g)
    g, w = g[o], w[o]
    c = np.cumsum(w) / w.sum()
    pct = {str(q): float(np.interp(q / 100, c, g)) for q in (0.1, 1, 5, 25, 50, 75, 95, 99, 99.9)}
    return dict(min=float(g[0]), max=float(g[-1]), weighted_percentiles=pct, frac_above_4=float(w[g > 4].sum() / w.sum()),
                frac_above_2=float(w[g > 2].sum() / w.sum()), frac_below_0_5=float(w[g < 0.5].sum() / w.sum()), total_weight=float(w.sum()))


def gmap_png(g, path, title):
    """log2 g on a diverging scale: red (redshift, g = 1/4) - grey (g = 1) - blue (blueshift, g = 4) - white (g >= 8);
    black: no contribution."""
    from PIL import Image, ImageDraw
    h, w = g.shape
    x = np.clip(np.log2(np.where(np.isfinite(g), g, 1.0)) / 2.0, -1, 1.5)
    red = np.array([0.80, 0.25, 0.18]); grey = np.array([0.55, 0.55, 0.55]); blue = np.array([0.20, 0.40, 0.85]); white = np.array([1.0, 1.0, 1.0])
    t = x[..., None]
    col = np.where(t < 0, grey + (-t) * (red - grey), np.where(t <= 1, grey + t * (blue - grey), blue + (t - 1) / 0.5 * (white - blue)))
    col = np.where(np.isfinite(g)[..., None], col, 0.0)
    img = Image.fromarray((col * 255).astype(np.uint8))
    bar_h = 40
    canvas = Image.new("RGB", (w, h + bar_h), (20, 20, 20))
    canvas.paste(img, (0, 0))
    d = ImageDraw.Draw(canvas)
    for i in range(256):
        v = -1 + 2.5 * i / 255
        c = grey + (-v) * (red - grey) if v < 0 else (grey + v * (blue - grey) if v <= 1 else blue + (v - 1) / 0.5 * (white - blue))
        d.line([(10 + i, h + 8), (10 + i, h + 20)], fill=tuple(int(255 * a) for a in c))
    for v, lab in ((-1, "1/4"), (0, "1"), (1, "4"), (1.5, "8")):
        xx = 10 + int((v + 1) / 2.5 * 255)
        d.text((xx - 6, h + 22), lab, fill=(220, 220, 220))
    d.text((290, h + 10), title + "   (g = nu_obs / nu_em; black: none)", fill=(220, 220, 220))
    canvas.save(path)


def distribution(width=480, height=240, states=None):
    from cosmic_engine import sky_catalogue as SC
    out = OUT / "distribution"
    out.mkdir(parents=True, exist_ok=True)
    a = SC.build(SC.preset("sky02g"))
    rec = a.pos.reshape(-1, 4)
    rec = rec[rec[:, 3] > 0]
    stars_at = source_density(rec[:, :3], np.ones(len(rec)))
    flux_at = source_density(rec[:, :3], rec[:, 3])
    top = np.argsort(rec[:, 3])[-4096:]
    bright_at = source_density(rec[top, :3], np.ones(4096))
    gal = [s for s in a.sources if s.get("model") == 2 or "centre" in s][0]
    gal_c = np.asarray(gal["centre"], float); gal_c /= np.linalg.norm(gal_c)
    gal_r = np.radians(3.0 * float(gal["scale_length_deg"]))
    d, omega, lon, lat = equirect(width, height)
    flat = d.reshape(-1, 3)
    report = {}
    for name, (t, r_o) in film_states().items():
        if states and name not in states:
            continue
        cache = out / f"{name}.npz"
        if cache.exists():
            z = dict(np.load(cache))
        else:
            t0 = time.perf_counter()
            tr = G.trace(r_o, flat, N_D, "raindrop", max_crossings=6)
            z = {k: tr[k] for k in ("cross_r", "cross_g", "escaped", "sky_g", "esc_dir", "count")}
            z["seconds"] = np.array(time.perf_counter() - t0)
            np.savez_compressed(cache, **z)
        cr, cg = z["cross_r"], z["cross_g"]
        ann = np.isfinite(cr) & (cr >= R_IN) & (cr <= R_OUT)
        first = np.where(ann.any(1), ann.argmax(1), 99)
        visible_sky = z["escaped"] & (first == 99)
        om = omega.reshape(-1)
        # Source solid angle per pixel (sky): |ds/dlon x ds/dlat| from the escape directions.
        s = z["esc_dir"].reshape(height, width, 3)
        ds_lon = (np.roll(s, -1, 1) - np.roll(s, 1, 1)) / 2
        ds_lat = (np.roll(s, -1, 0) - np.roll(s, 1, 0)) / 2
        jac = np.linalg.norm(np.cross(ds_lon, ds_lat), axis=-1).reshape(-1)
        jac[~np.isfinite(jac)] = 0
        jac[[*range(width), *range((height - 1) * width, height * width)]] = 0     # rows without both neighbours
        sky = np.where(visible_sky, z["sky_g"], np.nan)
        src = np.where(visible_sky[:, None], z["esc_dir"], np.nan)
        res = dict(film_seconds=t, observer_radius=r_o, trace_seconds=float(z["seconds"]), grid=[width, height])
        res["sky_diffuse_solid_angle"] = wstats(sky, om)
        res["sky_bolometric_radiance_weighted"] = wstats(sky, om * np.nan_to_num(sky) ** 4)
        ok = visible_sky
        res["stars_all_images"] = wstats(sky, np.where(ok, jac * np.nan_to_num(stars_at(np.nan_to_num(src))), 0))
        res["stars_flux_weighted"] = wstats(sky, np.where(ok, jac * np.nan_to_num(flux_at(np.nan_to_num(src))) * np.nan_to_num(sky) ** 4, 0))
        res["stars_explicit_4096"] = wstats(sky, np.where(ok, jac * np.nan_to_num(bright_at(np.nan_to_num(src))), 0))
        in_gal = ok & (np.nan_to_num(src) @ gal_c > np.cos(gal_r))
        res["galaxy_solid_angle"] = wstats(sky, np.where(in_gal, om, 0))
        x = cr / R_IN
        rest_flux = np.where(ann, x ** -3 * (1 - x ** -0.5) / 0.0566528, 0)
        orders = {}
        gmaps = {}
        for k in range(6):
            vis = ann[:, k] & (first == k)
            g = np.where(vis, cg[:, k], np.nan)
            key = f"order{k + 1}" if k < 3 else "order4plus"
            gmaps.setdefault(key, np.full(len(flat), np.nan))
            gmaps[key] = np.where(vis, cg[:, k], gmaps[key])
            if k >= 3:
                g = gmaps["order4plus"]
                vis = np.isfinite(g)
            orders[key] = dict(solid_angle=wstats(g, np.where(vis, om, 0)),
                               legacy_radiance=wstats(g, np.where(vis, om * rest_flux[:, k] * np.minimum(np.nan_to_num(g), 4) ** 3, 0)),
                               bolometric_radiance=wstats(g, np.where(vis, om * rest_flux[:, k] * np.nan_to_num(g) ** 4, 0)))
        res["disk"] = orders
        # worst cases
        allg = np.concatenate([sky[np.isfinite(sky)], cg[ann]])
        res["worst_max_g"] = float(np.max(allg)) if allg.size else None
        iw = int(np.nanargmax(np.where(np.isfinite(sky), sky, -1)))
        res["worst_sky_pixel"] = dict(lon_deg=float(np.degrees(lon.reshape(-1)[iw])), lat_deg=float(np.degrees(lat.reshape(-1)[iw])), g=float(sky[iw]))
        report[name] = res
        gmap_png(sky.reshape(height, width), out / f"{name}-sky-g.png", f"{name} r={r_o:.3f}: sky")
        for key, gm in gmaps.items():
            if np.isfinite(gm).any():
                gmap_png(gm.reshape(height, width), out / f"{name}-disk-{key}-g.png", f"{name} r={r_o:.3f}: disk {key}")
        print(name, r_o, json.dumps({k: (v["min"], v["max"]) for k, v in res.items() if isinstance(v, dict) and "min" in v}), flush=True)
    prev = json.loads((out / "distribution.json").read_text()) if (out / "distribution.json").exists() else {}
    prev.update(report)
    (out / "distribution.json").write_text(json.dumps(prev, indent=1))


if __name__ == "__main__":
    {"validate": validate, "distribution": distribution}[sys.argv[1]](*sys.argv[2:])
