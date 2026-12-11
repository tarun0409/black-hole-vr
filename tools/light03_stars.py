"""LIGHT-01/03 section 8 (CPU): astrophysical consistency of the spectral source parameters.
For every catalogue star (as the spectral model uses it, floors applied): M_V from its apparent magnitude, distance and A_V;
the bolometric correction of its atmosphere; luminosity and radius; then which combinations are implausible and how much of
the visible light they carry against g. The same for the candidates behind the unresolved map and the analytic populations.
Run from the project venv: python tools/light03_stars.py"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "renders/refinements/LIGHT-01/03/stars"
from cosmic_engine import atmospheres as AT, sky_catalogue as SC, sky_model as SM, spectral as S, spectral_sky as Q  # noqa: E402

MBOL_SUN, MV_SUN, T_SUN = 4.74, 4.83, 5772.0


def bolometric_correction(cls, t):
    """BC_V = M_bol - M_V from the library: the ratio of sigma T^4 to the V-band light (photopic Y as V), tied to the Sun."""
    lam = np.geomspace(20, 60000, 3000)
    def raw(c, T):
        f = S.planck_lam(lam, T) * np.exp(AT.ln_ratio(c, T, np.clip(lam, 91, 10400)))
        y = S.xyz(S.grid(), S.planck_lam(S.grid(), T) * np.exp(AT.ln_ratio(c, T, S.grid())))[1]
        return -2.5 * np.log10(np.trapezoid(f, lam) / y)
    grid = np.geomspace(2000, 60000, 120)
    sun = raw(0, T_SUN)
    tab = np.array([[raw(c, max(T, AT.T_FLOOR[c])) for T in grid] for c in range(3)]) - sun + (MBOL_SUN - MV_SUN)
    x = np.interp(np.log(t), np.log(grid), np.arange(grid.size))
    i = np.minimum(x.astype(int), grid.size - 2)
    return tab[cls, i] * (1 - x + i) + tab[cls, i + 1] * (x - i)


def describe(kind, v, av, dist, teff):
    cls = AT.TYPE_CLASS[kind]
    t = AT.spectral_teff(cls, teff)
    mv = v - av - 5 * np.log10(dist / 10)
    mbol = mv + bolometric_correction(cls, t)
    lum = 10 ** (0.4 * (MBOL_SUN - mbol))
    return cls, t, mv, lum, np.sqrt(lum) * (T_SUN / t) ** 2


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    st = SC.preset("sky02ga")
    m = np.load(SC.CACHE / f"model-{st.key()}.npz")
    c = np.load(SC.CACHE / f"candidates-{st.key()}.npz")
    print("model", {k: m[k].shape for k in m.files}); print("candidates", {k: c[k].shape for k in c.files})
    names = [t.name for t in SM.TYPES]
    gs = (0.5, 1.0, 2.0, 4.0, 8.2)
    res = {}
    table = Q.source_table()
    for label, z in (("resolved", m), ("candidates", c)):
        kind, v, av, teff = z["kind"], z["v"], z["av"], z["teff"]
        dk = next(k for k in ("distance", "dist", "s") if k in z.files)
        cls, t, mv, lum, rad = describe(kind, v, av, z[dk], teff)
        y = z["rgb"] @ SC.LUMA
        obs = np.stack([y * np.concatenate([Q.lookup(a, b, d, g, table)[:, 1] for a, b, d in zip(*(np.array_split(q, 40) for q in (cls, t, np.minimum(av, 8.0))))]) for g in gs], -1)
        tot = obs.sum(0)
        # Limits: Humphreys-Davidson (log L <= 5.8 cool, 6.1 hot), red supergiant radii <= 1,500 R_sun, red giants' tip L <= 2,500 (RGB) / 30,000 (AGB)
        hd = np.where(t < 10000, 10 ** 5.8, 10 ** 6.1 * np.maximum(t / 30000, 1) ** 1.0)
        bad = {"above the Humphreys-Davidson limit": lum > hd, "cool supergiant radius > 1,500 R_sun": (cls == 2) & (t < 5000) & (rad > 1500),
               "giant brighter than 30,000 L_sun": (cls == 1) & (lum > 3e4), "supergiant fainter than 1,000 L_sun": (cls == 2) & (lum < 1e3), "raw temperature below the floor": teff < t - 0.5}
        r = dict(stars=len(v), types={}, implausible={}, light_share_supergiants_by_T={})
        for j, n in enumerate(names):
            k = kind == j
            if k.sum():
                r["types"][n] = dict(count=int(k.sum()), M_V=[float(a) for a in np.percentile(mv[k], (1, 50, 99))], T=[float(a) for a in np.percentile(t[k], (1, 50, 99))],
                                     L=[float(a) for a in np.percentile(lum[k], (1, 50, 99, 100))], R=[float(a) for a in np.percentile(rad[k], (1, 50, 99, 100))], share={str(g): float(obs[k, i].sum() / tot[i]) for i, g in enumerate(gs)})
        for n, k in bad.items():
            top = np.argsort(-obs[:, -1] * k)[:3]
            r["implausible"][n] = dict(count=int(k.sum()), share={str(g): float(obs[k, i].sum() / tot[i]) for i, g in enumerate(gs)}, worst=[dict(T=float(t[q]), M_V=float(mv[q]), L=float(lum[q]), R=float(rad[q]), V=float(v[q])) for q in top if k[q]])
        for lo, hi in ((2000, 3401), (3401, 4500), (4500, 7000), (7000, 15000), (15000, 1e6)):
            k = (cls == 2) & (t >= lo) & (t < hi)
            r["light_share_supergiants_by_T"][f"{lo}-{hi:.0f}"] = dict(count=int(k.sum()), share={str(g): float(obs[k, i].sum() / tot[i]) for i, g in enumerate(gs)})
        order = np.argsort(-obs, 0)
        r["light_of_brightest_10"] = {str(g): float(obs[order[:10, i], i].sum() / tot[i]) for i, g in enumerate(gs)}
        res[label] = r
        print("==", label, len(v))
        for n, q in r["types"].items():
            print("  %-11s n %-8d" % (n, q["count"]), "MV", np.round(q["M_V"], 1), "T", np.round(q["T"]), "L", ["%.2g" % a for a in q["L"]], "R", ["%.3g" % a for a in q["R"]], "share", {g: round(a, 3) for g, a in q["share"].items()})
        for part in ("implausible", "light_share_supergiants_by_T"):
            for n, q in r[part].items():
                print("  ", n, q["count"], {g: round(a, 4) for g, a in q["share"].items()}, q.get("worst", [])[:2])
        print("   brightest ten", {g: round(a, 3) for g, a in r["light_of_brightest_10"].items()})
    (OUT / "stars.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
