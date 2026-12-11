"""LIGHT-01/02 sections 9-12: the atmosphere library and its validation.

  build      tools/data/atmospheres/library.npz from the downloaded grids (gitignored, see tools/data/atmospheres/README.md)
  validate   ATLAS9/PHOENIX against the measured Pickles (1998) spectra and the blackbody, shifted; gravity and
             metallicity sensitivity; wavelength coverage; energy normalisation
  population the actual catalogue and unresolved mixture: atmosphere against blackbody by g (absolute and relative)
  photometry CIE ybar against the tabulated Johnson V
Run from the project venv: python tools/light02_atmospheres.py build|validate|population|photometry
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import atmospheres as AT, spectral as S  # noqa: E402

DATA = ROOT / "renders/refinements/LIGHT-01/02/data"
OUT = ROOT / "renders/refinements/LIGHT-01/02/atmospheres"
G_FILM = (0.38, 0.45, 0.5, 0.6, 0.7, 0.85, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 5.0, 6.5, 8.22)
WL_RANGE = (90.0, 10500.0)


def fits_table(path):
    """The first binary table of a FITS file whose columns are all 1E or 1D: {name: array}."""
    b = Path(path).read_bytes()
    pos, hdr = 0, None
    for _ in range(2):
        cards = {}
        while True:
            block = b[pos:pos + 2880]
            pos += 2880
            lines = [block[k:k + 80].decode("latin1") for k in range(0, 2880, 80)]
            for c in lines:
                if c[8:10] == "= ":
                    cards[c[:8].strip()] = c[10:].split("/")[0].strip().strip("'").strip()
            if any(c.startswith("END     ") for c in lines):
                break
        hdr = cards
    n = int(hdr["TFIELDS"])
    dt = np.dtype([(hdr[f"TTYPE{i + 1}"], ">f4" if "E" in hdr[f"TFORM{i + 1}"] else ">f8") for i in range(n)])
    a = np.frombuffer(b, dt, count=int(hdr["NAXIS2"]), offset=pos)
    return {k: a[k].astype(float) for k in dt.names}


def at_gravity(tab, logg):
    """F_lambda at log g by linear interpolation of ln F between the available (non-zero) gravities; the used value."""
    gs = sorted((int(k[1:]) / 10, k) for k in tab if k.startswith("g") and np.any(tab[k] > 0))
    v = np.array([x[0] for x in gs])
    use = float(np.clip(logg, v[0], v[-1]))
    i = int(np.clip(np.searchsorted(v, use) - 1, 0, max(len(v) - 2, 0)))
    if len(v) == 1:
        return tab[gs[0][1]], use
    f = (use - v[i]) / (v[i + 1] - v[i])
    ln = lambda k: np.log(np.maximum(tab[k], 1e-60))
    return np.exp((1 - f) * ln(gs[i][1]) + f * ln(gs[i + 1][1])), use


def rebin(wl, f, target):
    """Mean F_lambda in bins centred on the target wavelengths (finer source grids)."""
    e = np.concatenate([[target[0] - 0.5 * (target[1] - target[0])], 0.5 * (target[1:] + target[:-1]), [target[-1] + 0.5 * (target[-1] - target[-2])]])
    c = np.concatenate([[0], np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(wl))])
    return np.diff(np.interp(e, wl, c)) / np.diff(e)


def grids():
    ck = {int(p.stem.split("_")[1]): p for p in (DATA / "ck04").glob("*.fits")}
    px = {int(p.stem.split("_")[1]): p for p in (DATA / "phoenix").glob("*.fits")}
    return ck, px


def build():
    ck, px = grids()
    wl = fits_table(ck[5750])["WAVELENGTH"] / 10.0
    keep = (wl >= WL_RANGE[0]) & (wl <= WL_RANGE[1])
    wl = wl[keep]
    temps = sorted([t for t in px if t < 3500] + list(ck))
    lr = np.zeros((3, len(temps), wl.size), np.float32)
    used, bol = np.zeros((3, len(temps))), np.zeros((3, len(temps)))
    for i, t in enumerate(temps):
        tab = fits_table(px[t] if t in px and t < 3500 else ck[t])
        w = tab["WAVELENGTH"] / 10.0
        for c, cls in enumerate(AT.CLASSES):
            f, used[c, i] = at_gravity(tab, AT.logg_of(cls, t))
            f = f * 1e-3 * 10.0                                 # erg/s/cm2/A -> W/m2/nm
            bol[c, i] = np.trapezoid(f, w) / (S.SIGMA_SB * t ** 4)
            f = rebin(w, f, wl) if t < 3500 else f[keep]
            lr[c, i] = np.log(np.maximum(f, 1e-60) / (np.pi * S.planck_lam(wl, t)))
    lr = np.maximum(lr, -60.0)
    AT.LIBRARY.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(AT.LIBRARY, wavelength_nm=wl.astype(np.float32), teff=np.array(temps, np.float32), ln_ratio=lr, logg_used=used.astype(np.float32))
    print("library", lr.shape, f"{AT.LIBRARY.stat().st_size / 2 ** 20:.2f} MiB; wavelengths {wl[0]:.1f}-{wl[-1]:.0f} nm; int F / sigma T^4: {bol.min():.4f}-{bol.max():.4f}")
    for c, cls in enumerate(AT.CLASSES):
        print(cls, {t: round(float(used[c, i]), 2) for i, t in enumerate(temps) if t in (2000, 2800, 3500, 4750, 8000, 12000, 20000, 36000, 50000)})


def validate():
    from light01_spectra import PICKLES_TYPES, pickles
    OUT.mkdir(parents=True, exist_ok=True)
    lam = S.grid()
    cls_of = {"V": 0, "III": 1, "I": 2}
    res = dict(pickles={}, gravity={}, metallicity={})
    for name, (label, t) in PICKLES_TYPES.items():
        wl, f = pickles(name)
        ok = f > 0
        wl, f = wl[ok], f[ok]
        c = cls_of[label.split()[-1]]
        # The template's T_eff is set by matching the rest-frame chromaticity within +-12% (Pickles' types have their own scale).
        obs = lambda g: S.xyz(lam, g ** 5 * np.interp(g * lam, wl, f, left=0.0, right=0.0))
        y0 = obs(1.0)
        ts = np.geomspace(0.8 * t, 1.2 * t, 81)
        cand = AT.source_xyz(c, ts, 0.0, 1.0)
        best = float(ts[S.delta_uv(cand, y0[None] / y0[1]).argmin()])
        bbt = float(ts[S.delta_uv(S.source_xyz(ts, 0.0, 1.0), y0[None] / y0[1]).argmin()])
        row = {}
        for g in G_FILM:
            if g * 360 < wl[0] or g * 830 > wl[-1]:
                continue
            p, a, b = obs(g) / y0[1], AT.source_xyz(c, best, 0.0, g), S.source_xyz(bbt, 0.0, g)
            row[str(g)] = dict(atm=(float(a[1] / p[1]), float(S.delta_uv(a, p))), bb=(float(b[1] / p[1]), float(S.delta_uv(b, p))))
        res["pickles"][label] = dict(t_atmosphere=best, t_blackbody=bbt, rows=row)
        print(label.ljust(8), f"T {best:.0f}/{bbt:.0f}", " ".join(f"g{g}:{v['atm'][0]:.2f}/{v['bb'][0]:.2f}" for g, v in row.items()))
    ck, px = grids()
    m05 = {int(p.stem.split("_")[1]): p for p in (DATA / "ckm05").glob("*.fits")}

    def shifted(path, logg, g):
        tab = fits_table(path)
        f, _ = at_gravity(tab, logg)
        w = tab["WAVELENGTH"] / 10
        o = lambda q: S.xyz(lam, q ** 5 * np.interp(q * lam, w, f))
        return o(g) / o(1.0)[1]
    for t in sorted(m05):
        gl = float(AT.logg_of("dwarf", t))
        res["metallicity"][t] = {str(g): (float(shifted(m05[t], gl, g)[1] / shifted(ck[t], gl, g)[1]), float(S.delta_uv(shifted(m05[t], gl, g), shifted(ck[t], gl, g)))) for g in (0.38, 0.5, 0.7, 2.0, 4.0, 8.22)}
        print("[M/H] -0.5 / 0", t, {g: round(v[0], 3) for g, v in res["metallicity"][t].items()})
    for t in (3600, 4750, 8000, 12000):
        res["gravity"][t] = {str(g): (float((AT.source_xyz(1, t, 0, g) / AT.source_xyz(0, t, 0, g))[1]), float((AT.source_xyz(2, t, 0, g) / AT.source_xyz(0, t, 0, g))[1])) for g in G_FILM}
        print("giant, supergiant / dwarf", t, {g: (round(v[0], 2), round(v[1], 2)) for g, v in res["gravity"][t].items() if g in ("0.38", "0.5", "0.7", "2.0", "4.0", "8.22")})
    (OUT / "validate.json").write_text(json.dumps(res, indent=1))


def population():
    from cosmic_engine import sky_catalogue as SC, spectral_gpu as SG
    OUT.mkdir(parents=True, exist_ok=True)
    st = SC.preset("sky02gs")
    m = SC.model_catalogue(st)
    lum = m["rgb"] @ SC.LUMA
    cls, t, av = AT.TYPE_CLASS[m["kind"]], m["teff"], m["av"]
    res = dict(resolved={}, by_type={}, brightest={})
    # Bin the catalogue (class, T, A) to keep the direct integration small.
    tn, an = np.geomspace(1000, 60000, 240), np.linspace(0, 6, 61)
    it, ia = np.clip(np.searchsorted(tn, t), 0, 239), np.clip(np.round(av / 0.1).astype(int), 0, 60)
    key, inv = np.unique(cls * 240 * 61 + it * 61 + ia, return_inverse=True)
    w = np.bincount(inv, lum)
    c, tt, aa = key // (240 * 61), np.bincount(inv, t * lum) / w, np.bincount(inv, av * lum) / w
    ya = AT.source_xyz(c, tt, aa, 1.0)[:, 1]
    yb = S.source_xyz(tt, aa, 1.0)[:, 1]
    print(f"{len(lum)} stars in {len(w)} cells")
    top = np.argsort(lum)[-4096:]
    for g in G_FILM:
        a = AT.source_xyz(c, tt, aa, g) / ya[:, None]
        b = S.source_xyz(tt, aa, g) / yb[:, None]
        A, Bm = (w[:, None] * a).sum(0), (w[:, None] * b).sum(0)
        ra = AT.source_xyz(cls[top], t[top], av[top], g)[:, 1] / AT.source_xyz(cls[top], t[top], av[top], 1.0)[:, 1] * lum[top]
        rb = S.source_xyz(t[top], av[top], g)[:, 1] / S.source_xyz(t[top], av[top], 1.0)[:, 1] * lum[top]
        o = np.argsort(np.maximum(ra, rb))[-100:]
        res["resolved"][str(g)] = dict(atm_over_rest=float(A[1] / w.sum()), bb_over_rest=float(Bm[1] / w.sum()), bb_over_atm=float(Bm[1] / A[1]),
                                       duv=float(S.delta_uv(A, Bm)), abs_change_over_rest=float((A[1] - Bm[1]) / w.sum()))
        res["brightest"][str(g)] = dict(median_abs_mag=float(np.median(np.abs(2.5 * np.log10(ra[o] / rb[o])))), max_abs_mag=float(np.abs(2.5 * np.log10(ra[o] / rb[o])).max()),
                                        same_top100=int(len(set(np.argsort(ra)[-100:]) & set(np.argsort(rb)[-100:]))))
        r = res["resolved"][str(g)]
        print(f"g {g}: resolved Y/rest atm {r['atm_over_rest']:.4g} bb {r['bb_over_rest']:.4g} bb/atm {r['bb_over_atm']:.3f} duv {r['duv']:.4f} | brightest 100: {res['brightest'][str(g)]}")
    (OUT / "population.json").write_text(json.dumps(res, indent=1))


def photometry():
    from cosmic_engine import sky_catalogue as SC
    v = np.loadtxt(ROOT / "tools/data/svo/Generic_Johnson.V.dat")
    lam = S.grid()
    band = np.interp(lam, v[:, 0] / 10, v[:, 1], left=0, right=0)
    yb = S.cmf(lam)[:, 1]
    vega_like = 9500.0
    res = {}
    for c, cls in enumerate(AT.CLASSES):
        rows = {}
        for t in (3000, 3600, 4700, 5800, 8000, 12000, 20000, 36000):
            f = S.planck_lam(lam, t) * np.exp(AT.ln_ratio(c, t, lam))
            z = S.planck_lam(lam, vega_like) * np.exp(AT.ln_ratio(0, vega_like, lam))
            q = lambda s, b: s @ b
            rows[t] = [float(-2.5 * math.log10(q(f * S.transmission(lam, a), band) / q(z, band) / (q(f * S.transmission(lam, a), yb) / q(z, yb)))) for a in (0.0, 3.0, 6.0)]
        res[cls] = rows
        print(cls, "V - m(ybar) [mag] at A_V 0, 3, 6 (zero for a 9,500 K dwarf):", {k: [round(x, 3) for x in r] for k, r in rows.items()})
    m = SC.model_catalogue(SC.preset("sky02gs"))
    lum = m["rgb"] @ SC.LUMA
    i = np.random.default_rng(0).choice(len(lum), 20000, replace=False)
    c = AT.TYPE_CLASS[m["kind"][i]]
    f = S.planck_lam(lam, m["teff"][i][:, None]) * np.exp(AT.ln_ratio(c, m["teff"][i], np.broadcast_to(lam, (len(i), lam.size)))) * S.transmission(lam, m["av"][i][:, None])
    z = S.planck_lam(lam, vega_like) * np.exp(AT.ln_ratio(0, vega_like, lam))
    d = -2.5 * np.log10((f @ band) / (z @ band) / ((f @ yb) / (z @ yb)))
    res["catalogue"] = dict(mean=float(d.mean()), sd=float(d.std()), p1=float(np.percentile(d, 1)), p99=float(np.percentile(d, 99)), flux_weighted_mean=float((d * lum[i]).sum() / lum[i].sum()))
    print("catalogue V - m(ybar):", res["catalogue"])
    (OUT / "photometry.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    for a in sys.argv[1:]:
        {"build": build, "validate": validate, "population": population, "photometry": photometry}[a]()
