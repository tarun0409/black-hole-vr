"""LIGHT-01/02 sections 11, 13: what the source model changes in the actual sky.

  resolved   the catalogue's integrated observed light by g: LIGHT-01/01's blackbodies, blackbodies with the physical
             temperature floors, atmospheres with the floors
  diffuse    the unresolved mixture at representative fields: LIGHT-01/01 (blackbody, 3-node spread, no floor) against
             atmospheres + floors + resolved spread, and the infrared extinction laws (ccm, g21, i05)
  galaxy     single blackbodies against composite populations with the same rest-frame chromaticity
Run from the project venv: python tools/light02_population.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import atmospheres as AT, sky_catalogue as SC, sky_model as SM, spectral as S, spectral_gpu as SG  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/population"
G = (0.38, 0.5, 0.7, 0.85, 1.0, 1.5, 2.0, 3.0, 4.0, 6.5, 8.22)


def cells(m, floor):
    lum, cls, av = m["rgb"] @ SC.LUMA, AT.TYPE_CLASS[m["kind"]], m["av"]
    t = AT.spectral_teff(cls, m["teff"]) if floor else m["teff"]
    k = cls * 10 ** 6 + np.round(np.log(t / 1000) * 80).astype(int) * 1000 + np.round(av * 10).astype(int)
    _, inv = np.unique(k, return_inverse=True)
    w = np.bincount(inv, lum)
    return np.bincount(inv, cls) / np.bincount(inv), np.bincount(inv, t * lum) / w, np.bincount(inv, av * lum) / w, w


def resolved(m):
    res = {}
    for name, floor, atm in (("blackbody (01)", False, False), ("blackbody + floor", True, False), ("atmosphere + floor", True, True)):
        c, t, a, w = cells(m, floor)
        c = c.astype(int)
        f = (lambda g: AT.source_xyz(c, t, a, g)) if atm else (lambda g: S.source_xyz(t, a, g))
        r = f(1.0)[:, 1:2]
        res[name] = {str(g): (w[:, None] * f(g) / r).sum(0) / w.sum() for g in G}
    ref = res["atmosphere + floor"]
    out = {n: {g: dict(Y_over_rest=float(v[1]), ratio_to_new=float(v[1] / ref[g][1]), duv=float(S.delta_uv(v, ref[g]))) for g, v in r.items()} for n, r in res.items()}
    for n, r in out.items():
        print(n.ljust(20), " ".join(f"g{g}:{v['Y_over_rest']:.3g}({v['ratio_to_new']:.2f},{v['duv']:.3f})" for g, v in r.items()))
    return out


def unresolved(model, d, v_lim=11.0, new=True, law="g21", n_shell=160):
    """Rest-normalised observed XYZ of the unresolved mixture along galactic directions d (n, 3): dict g -> (n, 3)."""
    shells = np.geomspace(1.0, 30000.0, n_shell + 1)
    sm, ds = np.sqrt(shells[:-1] * shells[1:]), np.diff(shells)
    mu = 5 * np.log10(sm / 10)
    dust = model.dust_density(d[:, None, :], sm[None])
    edge = np.concatenate([np.zeros((len(d), 1)), np.cumsum(dust * ds, 1)], 1)
    am = 0.5 * (edge[:, 1:] + edge[:, :-1])
    an = np.concatenate([np.linspace(0, 12, 121), np.geomspace(12.2, 80, 60)])
    f = np.interp(np.minimum(am, 80), an, np.arange(an.size))
    i0 = np.minimum(f.astype(int), an.size - 2)
    fa = f - i0
    num, den = {g: np.zeros((len(d), 3)) for g in G}, np.zeros(len(d))
    for j, t in enumerate(model.types):
        c = 0.4 * np.log(10) * t.sigma
        lum = model.density(t, d[:, None, :], sm[None]) * sm ** 2 * ds * 10 ** (-0.4 * (t.mv + mu)) * np.exp(0.5 * c * c)
        lum = lum * (1 - SM.normal_cdf((v_lim - mu - am - t.mv + c * t.sigma) / t.sigma))
        cls = int(AT.TYPE_CLASS[j])
        if new:
            T, w = AT.temperature_nodes(t, cls)
            W = np.full(T.size, w)
        else:
            x, W = np.polynomial.hermite_e.hermegauss(3)
            T, W = t.teff * 10.0 ** (t.log_teff_sigma * x), W / W.sum()
        for T1, W1 in zip(T, W):
            if new:
                y = {g: AT.source_xyz(cls, T1, an, g, law) for g in G}
            else:
                y = {g: S.source_xyz(T1, an, g, law) for g in G}
            lk = lambda q: ((1 - fa)[..., None] * q[i0] + fa[..., None] * q[i0 + 1])
            den += W1 * (lum * lk(y[1.0])[..., 1]).sum(1)
            for g in G:
                num[g] += W1 * (lum[..., None] * lk(y[g])).sum(1)
    return {g: num[g] / den[:, None] for g in G}


FIELDS = {"galactic centre": (0, 0), "l=10 b=0.5": (10, 0.5), "dust lane l=30": (30, 0), "l=300 b=5": (300, 5), "anticentre": (180, 0),
          "l=90 b=20": (90, 20), "north pole": (0, 90)}


def diffuse():
    model = SM.SkyModel(SC.preset("sky02gs").galaxy, seed=7)
    l, b = np.radians(np.array(list(FIELDS.values()), float)).T
    d = np.stack([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)], -1)
    v = {"01 (bb, 3 nodes, ccm)": unresolved(model, d, new=False, law="ccm"), "new ccm": unresolved(model, d, law="ccm"),
         "new g21": unresolved(model, d, law="g21"), "new i05": unresolved(model, d, law="i05")}
    ref = v["new g21"]
    out = {n: {f: {str(g): dict(Y_over_rest=float(r[g][i, 1]), ratio_to_g21=float(r[g][i, 1] / ref[g][i, 1]), duv=float(S.delta_uv(r[g][i], ref[g][i]))) for g in G}
               for i, f in enumerate(FIELDS)} for n, r in v.items()}
    for n, r in out.items():
        print(n)
        for f, row in r.items():
            print("  ", f.ljust(16), " ".join(f"g{g}:{q['Y_over_rest']:.3g}({q['ratio_to_g21']:.2f},{q['duv']:.3f})" for g, q in row.items() if g in ("0.38", "0.5", "0.7", "1.5", "2.0", "4.0", "8.22")))
    return out


def composite(young_weight):
    """Luminance weights per (type, node) of a galaxy population: the model's old populations (bulge column) plus the
    thin-disk young types scaled by young_weight."""
    comp = []
    for j, t in enumerate(SM.TYPES):
        cls = int(AT.TYPE_CLASS[j])
        lum = 10 ** (-0.4 * t.mv) * np.exp(0.5 * (0.4 * np.log(10) * t.sigma) ** 2)
        # Bulge weights are relative numbers; the young part uses the solar-neighbourhood densities of the thin disk.
        w = t.bulge * lum + young_weight * t.density * 1e2 * lum
        if w > 0:
            T, p = AT.temperature_nodes(t, cls)
            comp += [(w * p, cls, x) for x in T]
    a = np.array(comp)
    return a[:, 0] / a[:, 0].sum(), a[:, 1].astype(int), a[:, 2]


def galaxy():
    out = {}
    for name, t in (("disk 5200 K", 5200.0), ("young 11000 K", 11000.0), ("bulge 4300 K", 4300.0)):
        target = S.source_xyz(t, 0.0, 1.0)
        best = min(((float(S.delta_uv((composite(y)[0][:, None] * AT.source_xyz(*composite(y)[1:], 0.0, 1.0)).sum(0), target)), y) for y in np.geomspace(1e-3, 1e6, 46)))
        w, c, T = composite(best[1])
        r = {}
        for g in G:
            x, q = (w[:, None] * AT.source_xyz(c, T, 0.6556, g, "g21")).sum(0), S.source_xyz(t, 0.6556, g)
            x0, q0 = (w * AT.source_xyz(c, T, 0.6556, 1.0, "g21")[:, 1]).sum(), S.source_xyz(t, 0.6556, 1.0)[1]
            r[str(g)] = dict(bb_over_composite=float(q[1] / q0 / (x[1] / x0)), duv=float(S.delta_uv(x, q)), composite_Y=float(x[1] / x0))
        out[name] = dict(rest_duv=best[0], young_weight=float(best[1]), rows=r)
        print(name, f"rest duv {best[0]:.4f}", " ".join(f"g{g}:bb/comp {v['bb_over_composite']:.2f},{v['duv']:.3f}" for g, v in r.items()))
    return out


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    m = SC.model_catalogue(SC.preset("sky02gs"))
    lam = np.array([1000, 1500, 2164, 3000, 3500, 4500, 5800, 6820.0])
    print("A/A_V at um", lam / 1000, {k: S.extinction(lam, k).round(4).tolist() for k in ("ccm", "g21", "i05")})
    (OUT / "population.json").write_text(json.dumps(dict(resolved=resolved(m), diffuse=diffuse(), galaxy=galaxy()), indent=1))
