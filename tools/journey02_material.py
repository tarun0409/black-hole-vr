"""JOURNEY-01/02 sections 8-11: the outer material measured on its own maps (RTX 3050 generates, CPU analyses).

For a variant (I7-DEV + disk_extent 200 + overrides) one 256 x 128 frame per material time generates every field and map; the
local flux multiple x (flux / Page-Thorne ring mean) is recovered from channel 0 of each response map by inverting
f_0(x) = Y(T_0 x^(1/4)) / Y(T_0) (monotonic), and sampled bilinearly on rings (8,192 azimuths) and radial lines.
  rings     mean and sd of x, share of flux in x > 3, temperature 1/99 percentiles, azimuthal correlation length (half maximum)
            and radial correlation length, both in r_g and in units of the one-zone thickness H(r)
  overlap   the same for the partition-of-unity blend through both joins (the scene blends radiance: linear in x bolometrically),
            against the sd the two domains have alone: the blend of independent fields keeps the mean and lowers the sd
  temporal  correlation of x on each ring between material times dt apart (pattern rotation removed: best azimuthal shift)
  patches   6 x 6 r_g patches at 17, 30 and 50 r_g (x, float32) for cross-resolution comparison
Output: renders/refinements/JOURNEY-01/02/material/<tag>.json, <tag>-patches.npz.
Run: python tools/journey02_material.py measure TAG [key=value ...] | resolution"""
from __future__ import annotations

import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/JOURNEY-01/02/material"
RINGS = (8.0, 12.0, 15.0, 16.5, 17.0, 17.5, 20.0, 25.0, 30.0, 40.0, 47.0, 49.0, 50.5, 52.0, 53.0, 56.0, 70.0, 100.0, 140.0, 146.0, 152.0, 158.0, 170.0, 190.0)
N_PHI = 8192


def xmap(material, nodes):
    from cosmic_engine.disk_material import luminance
    w, h = material.map.size
    f = np.frombuffer(material.map.read(alignment=1), np.float16).reshape(h, w, 4)[..., 0].astype(np.float32)
    q = np.exp(np.linspace(math.log(1e-5), math.log(1e3), 6000))
    y = luminance(nodes[0] * q ** 0.25) / luminance(np.array([nodes[0]]))
    return np.interp(np.log(np.maximum(f, 1e-9)), np.log(y), np.log(q)).astype(np.float32)


def sample(lnx, extent, px, py):
    """Bilinear in x at disk-plane points."""
    n = lnx.shape[0]
    u, v = (px / extent + 0.5) * n - 0.5, (py / extent + 0.5) * n - 0.5
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    g = lambda jj, ii: np.exp(lnx[np.clip(jj, 0, n - 1), np.clip(ii, 0, n - 1)])
    return g(j, i) * (1 - a) * (1 - b) + g(j, i + 1) * a * (1 - b) + g(j + 1, i) * (1 - a) * b + g(j + 1, i + 1) * a * b


def half_width(v, step):
    """Lag at which the mean autocorrelation along the last axis falls to one half."""
    v = v - v.mean(-1, keepdims=True)
    n = v.shape[-1]
    ac = np.fft.irfft((np.abs(np.fft.rfft(v, 2 * n, axis=-1)) ** 2).mean(0))[:n] / np.arange(n, 0, -1)
    ac /= ac[0]
    k = int(np.argmax(ac < 0.5))
    return float((k - 1 + (ac[k - 1] - 0.5) / (ac[k - 1] - ac[k])) * step) if k else float("nan")


JOINS = None


def weights(r, radii):
    sm = lambda a, b: (lambda t: t * t * (3 - 2 * t))(np.clip((np.log(r) - math.log(a)) / (math.log(b) - math.log(a)), 0, 1))
    w1 = sm(radii[0][0], 18.0)
    w2 = sm(*JOINS[0]) if len(radii) > 1 else 0 * w1
    w3 = sm(*JOINS[1]) if len(radii) > 2 else 0 * w1
    return [1 - w1, w1 * (1 - w2), w2 * (1 - w3), w3][:len(radii) + 1]


def blended(maps, radii, r, phi):
    """The scene's blend at polar points (broadcast) and the index of the domains present."""
    ws = weights(r, radii)
    total, alone = 0.0, []
    for w, (lnx, extent) in zip(ws, maps):
        if np.all(w <= 0):
            continue
        s = sample(lnx, extent, r * np.cos(phi), r * np.sin(phi))
        total = total + w * s
        alone.append((float(np.mean(w)), float(s.std() / s.mean()), float(s.mean())))
    return total, alone


def measure(tag, overrides):
    import light02_scenario as LS
    from cosmic_engine import disk_domains as DD, offline as O
    from cosmic_engine.disk_material import NODES
    from journey01_disk import scenario
    from journey02_tobs import t_eff_of
    OUT.mkdir(parents=True, exist_ok=True)
    cfg = replace(O.PRESETS["I7-DEV"], width=256, height=128, boundary_total=0, **{"disk_extent": 200.0, **overrides})
    from cosmic_engine.infall import InfallTimeline, RadialInfall
    t0 = O.film_time_at_radius(30.0, RadialInfall(60.0), InfallTimeline(300.0))
    sc = scenario()
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    out = {"tag": tag, "overrides": overrides, "digest": cfg.digest(), "rings": {}, "temporal": {}}
    try:
        flow, dom = r.flow, r.flow.extra
        radii = [tuple(map(float, f.radii)) for f in dom.fields]
        global JOINS
        JOINS = DD.joins(radii, dom.blend)
        nodes = [DD.COOL_BASIS[k][0] if dom.cool else NODES for k in range(len(radii))]
        out["texels"] = [f.texel for f in dom.fields]
        out["texture_bytes"] = dom.nbytes()
        snaps = []
        base_time = None
        for dt in (0.0, 1.0, 4.0):
            r.render(t0, O.Shot("film", 0.0, O.FILM_SECONDS)) if base_time is None else None
            base_time = flow.time if base_time is None else base_time
            for f, m in zip([flow, *dom.fields], [flow.radiance, *dom.materials]):
                f.update(base_time + dt, force=True)
                m.time = None
                m.update(f)
            snaps.append([(xmap(m, n), f.extent) for f, m, n in zip([flow, *dom.fields], [flow.radiance, *dom.materials], [NODES, *nodes])])
        out["material_time"] = base_time
    finally:
        r.close()
    maps = snaps[0]
    phi = 2 * math.pi * np.arange(N_PHI) / N_PHI
    for R in RINGS:
        v, alone = blended(maps, radii, np.full(N_PHI, R), phi)
        fl = LS.pt_closed(np.array([R]))[0] * sc["mdot_kg_s"] * LS.C ** 2 / sc["rg_m"] ** 2
        H = LS.vertical(1e9, R, float(fl))[-1]["H_over_r"] * R
        dr = R * 0.0002
        lines = R + dr * (np.arange(1024) - 512)
        rad, _ = blended(maps, radii, np.repeat(lines[None], 96, 0), np.repeat(phi[::N_PHI // 96][:96, None], 1024, 1))
        te = float(t_eff_of(np.array([R]))[0])
        laz, lr = half_width(v[None], 2 * math.pi * R / N_PHI), half_width(rad, dr)
        out["rings"][str(R)] = dict(mean=float(v.mean()), sd=float(v.std()), contrast=float(v.std() / v.mean()), share_above_3=float(v[v > 3].sum() / v.sum()),
                                    area_above_3=float((v > 3).mean()), T_p1_p99=[te * float(np.percentile(v, p)) ** 0.25 for p in (1, 99)], T_eff=te,
                                    azimuthal_half=laz, radial_half=lr, H=float(H), azimuthal_over_H=laz / H, radial_over_H=lr / H, domains=alone)
        c = []
        for later in snaps[1:]:
            w, _ = blended(later, radii, np.full(N_PHI, R), phi)
            cc = np.fft.irfft(np.conj(np.fft.rfft(v - v.mean())) * np.fft.rfft(w - w.mean())) / (N_PHI * v.std() * w.std())
            c.append(float(cc.max()))
        out["temporal"][str(R)] = c
    # annular flux: mean of x over each domain's own area and over the blend, area weighted
    rr = np.linspace(19, 199, 721)
    ring, _ = blended(maps, radii, np.repeat(rr[:, None], 1024, 1), np.repeat(phi[None, ::8], rr.size, 0))
    flux = LS.pt_closed(rr) * rr
    out["flux_weighted_mean_19_199"] = float((ring.mean(1) * flux).sum() / flux.sum())
    np.savez_compressed(OUT / f"{tag}-patches.npz", **{f"d1-{R:.0f}": patch(maps[1], R) for R in (17.0, 30.0, 50.0)}, d2_100=patch(maps[2], 100.0, 16.0),
                        inner_15=patch(maps[0], 15.0), **{f"blend-{R:.0f}": blend_patch(maps, radii, R, s) for R, s in ((18.0, 6.0), (51.0, 16.0), (150.0, 48.0))})
    (OUT / f"{tag}.json").write_bytes(json.dumps(out, indent=1).encode())
    print(tag, out["digest"], "flux mean", round(out["flux_weighted_mean_19_199"], 4), "MiB", round(out["texture_bytes"] / 2 ** 20))
    for R in ("12.0", "17.0", "25.0", "40.0", "50.5", "70.0", "100.0", "152.0", "190.0"):
        v = out["rings"][R]
        print(f"  {R:>6} mean {v['mean']:.3f} contrast {v['contrast']:.3f} >3: {v['share_above_3']:.2f} az {v['azimuthal_half']:.3f} ({v['azimuthal_over_H']:.2f}H) "
              f"rad {v['radial_half']:.3f} ({v['radial_over_H']:.2f}H) T {v['T_p1_p99'][0]:.0f}-{v['T_p1_p99'][1]:.0f} corr {[round(c, 2) for c in out['temporal'][R]]}", flush=True)


def patch(m, R, side=6.0, n=1536):
    c = side * ((np.arange(n) + 0.5) / n - 0.5)
    return sample(m[0], m[1], R + c[None, :], c[:, None] + 0 * c[None, :]).astype(np.float32)


def blend_patch(maps, radii, R, side, n=768):
    c = side * ((np.arange(n) + 0.5) / n - 0.5)
    X, Y = np.meshgrid(R + c, c)
    return blended(maps, radii, np.hypot(X, Y), np.arctan2(Y, X))[0].astype(np.float32)


def resolution():
    """Reconstruction error of D1 at each resolution against the 8,192^2 prefiltered reference on identical patches."""
    ref = np.load(OUT / "d1-8192-patches.npz")
    res = {}
    for tag in ("d1-2048-pf0", "d1-2048-pf1", "d1-4096-pf0", "d1-4096-pf0.7"):
        d = np.load(OUT / f"{tag}-patches.npz")
        row = {}
        for R in ("17", "30", "50"):
            a, b = d[f"d1-{R}"].astype(float), ref[f"d1-{R}"].astype(float)
            pa, pb = (np.abs(np.fft.rfft2(v - v.mean())) ** 2 for v in (a, b))
            k = np.hypot(np.fft.fftfreq(1536, 6 / 1536)[:, None], np.fft.rfftfreq(1536, 6 / 1536)[None])
            bands = {f"{lo}-{hi}": float(pa[(k >= lo) & (k < hi)].sum() / pb[(k >= lo) & (k < hi)].sum()) for lo, hi in ((0.2, 1), (1, 3), (3, 6), (6, 12), (12, 24))}
            row[R] = dict(mean_ratio=float(a.mean() / b.mean()), rms_over_sd=float(np.sqrt(((a - b) ** 2).mean()) / b.std()), power_ratio_by_cycles_per_rg=bands)
        res[tag] = row
        print(tag, {R: (round(v["mean_ratio"], 3), round(v["rms_over_sd"], 3), {k: round(x, 2) for k, x in v["power_ratio_by_cycles_per_rg"].items()}) for R, v in row.items()})
    (OUT / "resolution.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    if sys.argv[1] == "resolution":
        resolution()
    else:
        measure(sys.argv[2], {k: (float(v) if k.endswith(("prefilter", "blend")) or k == "disk_extent" else int(v) if k == "disk_domain_size" else v)
                              for k, v in (a.split("=", 1) for a in sys.argv[3:])})
