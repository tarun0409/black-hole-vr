"""LIGHT-01/01 sections 9-14: CPU studies with the float64 spectral reference (cosmic_engine.spectral).

  colour      CIE 1931 table versus the legacy analytic fit; quadrature convergence; spectral lines; gamut; clamping.
  stars       blackbody versus Pickles (1998) atmospheres under frequency shifts; the V ~ Y normalisation; the legacy RGB
              approximation (capped and uncapped) against the physically shifted spectra.
  extinction  the legacy power law versus CCM89/O'Donnell; the emitted-wavelength coverage the film's g range needs.
  diffuse     compact representations of the unresolved population mixture against the full twelve-type mixture
              (temperature spreads and per-shell extinction), over the film's g range, at representative fields.
  galaxy      the galaxy's components (disk, young population, bulge, foreground extinction) and an H II emission-line
              test for the knots.
Outputs: renders/refinements/LIGHT-01/01/spectra/<study>.json
Run from the project venv: python tools/light01_spectra.py colour|stars|extinction|diffuse|galaxy|all
"""
from __future__ import annotations

import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import spectral as S  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/01/spectra"
PICKLES = ROOT / "renders/refinements/LIGHT-01/01/data/pickles"
G_FILM = (0.38, 0.45, 0.5, 0.6, 0.7, 0.85, 1.0, 1.25, 1.5, 2.0, 3.0, 4.0, 5.0, 6.5, 8.22)
LAM = S.grid(1.0)


def save(name, data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=1))
    print(json.dumps(data, indent=1)[:4000])


# --------------------------------------------------------------------------------------------------------- colour
def colour():
    res = {}
    temps = np.geomspace(1000, 1e6, 61)
    fine = S.grid(0.1)
    ref = S.xyz(fine, S.planck_lam(fine, temps[:, None]))
    for step in (1, 2, 5, 10):
        lam = S.grid(step)
        x = S.xyz(lam, S.planck_lam(lam, temps[:, None]))
        res[f"quadrature_{step}nm"] = dict(max_rel_Y=float(np.abs(x[:, 1] / ref[:, 1] - 1).max()),
                                          max_duv=float(S.delta_uv(x, ref).max()))
    fit = S.xyz(LAM, S.planck_lam(LAM, temps[:, None]), "fit")
    tab = S.xyz(LAM, S.planck_lam(LAM, temps[:, None]))
    res["fit_vs_table_blackbody"] = dict(
        temps=[float(t) for t in temps[::6]], rel_Y=[float(v) for v in (fit[:, 1] / tab[:, 1] - 1)[::6]],
        duv=[float(v) for v in S.delta_uv(fit, tab)[::6]], max_rel_Y=float(np.abs(fit[:, 1] / tab[:, 1] - 1).max()),
        max_duv=float(S.delta_uv(fit, tab).max()))
    lines = {"H-beta 486.1": 486.1, "[O III] 500.7": 500.7, "H-alpha 656.3": 656.3, "Na D 589.0": 589.0, "400": 400.0, "700": 700.0}
    res["monochromatic_fit_vs_table"] = {k: dict(fit=[float(v) for v in S.cmf([l], "fit")[0]], table=[float(v) for v in S.cmf([l])[0]])
                                         for k, l in lines.items()}
    rgb = S.to_srgb(tab)
    chans_neg = (rgb < 0).any(1)
    res["blackbody_out_of_srgb_gamut"] = dict(temps_out=[float(t) for t in temps[chans_neg]],
                                               min_component_over_Y=[float(v) for v in (rgb.min(1) / tab[:, 1])[chans_neg]])
    # Clamping negatives before accumulation: luminance and chromaticity change of a clamped blackbody.
    clamped = np.maximum(rgb, 0)
    res["clamp_negative_rgb_error"] = dict(max_rel_Y=float(np.abs(S.srgb_luminance(clamped) / tab[:, 1] - 1).max()),
                                           max_duv=float(S.delta_uv(clamped @ S.SRGB_TO_XYZ.T, tab).max()))
    xy = S.chromaticity(tab)
    res["blackbody_xy"] = {f"{t:.0f}": [float(a), float(b)] for t, (a, b) in zip(temps[::6], xy[::6])}
    res["rayleigh_jeans_limit_xy"] = [float(v) for v in S.chromaticity(S.xyz(LAM, LAM ** -4.0))]
    save("colour", res)


# --------------------------------------------------------------------------------------------------------- stars
PICKLES_TYPES = {"uko5v": ("O5 V", 39000), "ukb1v": ("B1 V", 25000), "ukb57v": ("B5-7 V", 14000), "uka2v": ("A2 V", 9000),
                 "ukf5v": ("F5 V", 6500), "ukg2v": ("G2 V", 5800), "ukk3v": ("K3 V", 4600), "ukm3v": ("M3 V", 3400),
                 "ukk0iii": ("K0 III", 4800), "ukm3iii": ("M3 III", 3500), "ukf0i": ("F0 I", 7300)}


def pickles(name):
    rows = np.loadtxt(gzip.open(PICKLES / f"{name}.dat.gz", "rt"), comments="#")
    return rows[:, 0] / 10.0, rows[:, 1]          # nm, F_lambda (relative)


def pickles_spectrum(name, t_tail):
    """Pickles F_lambda with a blackbody tail beyond 2500 nm (matched in level at 2400-2500 nm) and below 115 nm."""
    wl, f = pickles(name)
    ok = f > 0
    wl, f = wl[ok], f[ok]
    band = (wl > 2400) & (wl <= 2500)
    k = np.median(f[band] / S.planck_lam(wl[band], t_tail))

    def spec(lam):
        lam = np.asarray(lam, float)
        inside = (lam >= wl[0]) & (lam <= wl[-1])
        return np.where(inside, np.interp(lam, wl, f), np.where(lam > wl[-1], k * S.planck_lam(lam, t_tail), 0.0))
    return spec, wl[0], wl[-1]


def shifted_xyz(spec, g, lam=LAM, a_v=0.0, law="ccm"):
    """XYZ of an emitted F_lambda spectrum (callable) after extinction (emitted frame) and the shift g."""
    em = lambda l: spec(l) * S.transmission(l, a_v, law)
    return S.xyz(lam, S.shift_lam(em, g)(lam))


def stars():
    res = {}
    for name, (label, t) in PICKLES_TYPES.items():
        spec, lo, hi = pickles_spectrum(name, t)
        y0p = shifted_xyz(spec, 1.0)[1]
        bb = lambda l, t=t: S.planck_lam(l, t)
        y0b = shifted_xyz(bb, 1.0)[1]
        rows = {}
        for g in G_FILM:
            xp = shifted_xyz(spec, g) / y0p
            xb = shifted_xyz(bb, g) / y0b
            coverage = "inside" if (g * 360 >= lo and g * 830 <= hi) else ("partly tail" if g * 360 <= hi else "tail")
            rows[str(g)] = dict(Y_atm=float(xp[1]), Y_bb=float(xb[1]), Y_ratio_bb_over_atm=float(xb[1] / xp[1]),
                                duv=float(S.delta_uv(xb, xp)), xy_atm=[float(v) for v in S.chromaticity(xp)],
                                xy_bb=[float(v) for v in S.chromaticity(xb)], emitted_coverage=coverage)
        # The legacy RGB approximation (from the g = 1 catalogue colour) against the physical blackbody shift.
        rgb1 = S.to_srgb(S.source_xyz(t, 0.0, 1.0))
        leg = {}
        for g in G_FILM:
            phys = S.source_xyz(t, 0.0, g)
            for cap in (4.0, 1e9):
                l_rgb = S.legacy_shift(rgb1, g, cap)
                lx = l_rgb @ S.SRGB_TO_XYZ.T
                leg.setdefault("capped" if cap == 4 else "uncapped", {})[str(g)] = dict(
                    Y_ratio_legacy_over_physical=float(lx[1] / phys[1]), duv=float(S.delta_uv(lx, phys)))
        res[label] = dict(teff_assumed=t, shifts=rows, legacy_vs_blackbody=leg)
    # V ~ Y: a Johnson-V-like Gaussian (551 nm, FWHM 88 nm; an approximation, not the tabulated filter) against ybar.
    temps = np.geomspace(2500, 50000, 25)
    vband = np.exp(-0.5 * ((LAM - 551.0) / (88.0 / 2.3548)) ** 2)
    yb = S.cmf(LAM)[:, 1]
    sp = S.planck_lam(LAM, temps[:, None])
    v = sp @ vband / (S.planck_lam(LAM, 5800.0) @ vband)
    y = sp @ yb / (S.planck_lam(LAM, 5800.0) @ yb)
    res["V_versus_Y_normalised_at_5800K"] = {f"{t:.0f}": float(a / b) for t, a, b in zip(temps, v, y)}
    save("stars", res)


# --------------------------------------------------------------------------------------------------------- extinction
def extinction():
    res = {}
    lam = np.array([137, 200, 300, 360, 440, 551, 650, 830, 1500, 2200, 3500, 5000, 6820.0])
    res["A_lambda_over_A_V"] = {f"{l:.0f}": dict(ccm=float(a), power=float(b))
                               for l, a, b in zip(lam, S.extinction_ccm(lam), S.extinction_powerlaw(lam))}
    res["emitted_range_needed_nm"] = [0.38 * 360, 8.22 * 830]
    out = {}
    for t in (3500.0, 5800.0, 20000.0):
        for av in (1.0, 3.0, 6.0):
            row = {}
            for g in G_FILM:
                a = S.source_xyz(t, av, g, "ccm")
                b = S.source_xyz(t, av, g, "power")
                row[str(g)] = dict(Y_ratio_power_over_ccm=float(b[1] / a[1]), duv=float(S.delta_uv(a, b)),
                                   Y_ccm=float(a[1]))
            out[f"T{t:.0f}_AV{av:g}"] = row
    res["shifted_reddened_blackbody"] = out
    # Reddening then shifting is not shifting then reddening: the order matters (dust in the source's galaxy).
    a = S.source_xyz(5800.0, 3.0, 4.0)
    wrong = S.source_xyz(5800.0, 0.0, 4.0) * (S.source_xyz(5800.0, 3.0, 1.0)[1])
    res["order_check_T5800_AV3_g4"] = dict(correct_Y=float(a[1]), reddening_as_g1_factor_Y=float(wrong[1]))
    save("extinction", res)


# --------------------------------------------------------------------------------------------------------- diffuse
FIELDS = {"galactic centre": (0, 0), "anticentre": (180, 0), "north pole": (0, 90), "south pole": (0, -90),
          "dust lane l=30 b=0": (30, 0), "low extinction l=90 b=20": (90, 20), "high extinction l=10 b=0.5": (10, 0.5),
          "intermediate l=300 b=5": (300, 5)}


def mixture(model, l_deg, b_deg, n_shell=160, s_max=30000.0, spread_nodes=7, faint_only_v=None):
    """The population mixture along one line of sight: arrays (component) of luminance weight (V-band flux, the
    catalogue's normalisation, Y of the unreddened blackbody), temperature and A_V (each type x temperature node x
    distance shell). faint_only_v: keep only stars fainter than this apparent V (the unresolved part)."""
    from cosmic_engine.sky_model import normal_cdf
    l, b = math.radians(l_deg), math.radians(b_deg)
    d = np.array([math.cos(b) * math.cos(l), math.cos(b) * math.sin(l), math.sin(b)])[None, :]
    shells = np.geomspace(1.0, s_max, n_shell + 1)
    s_mid = np.sqrt(shells[:-1] * shells[1:])
    ds = np.diff(shells)
    dust = model.dust_density(d[:, None, :], s_mid[None, :])[0]
    a_edge = np.concatenate([[0.0], np.cumsum(dust * ds)])
    a_mid = 0.5 * (a_edge[:-1] + a_edge[1:])
    vol = s_mid ** 2 * ds
    mu = 5 * np.log10(s_mid / 10.0)
    xs, ws = np.polynomial.hermite_e.hermegauss(spread_nodes)
    ws = ws / ws.sum()
    W, T, A = [], [], []
    for t in model.types:
        dens = model.density(t, d[:, None, :], s_mid[None, :])[0] * vol
        c = 0.4 * math.log(10) * t.sigma
        mean_l = 10 ** (-0.4 * t.mv) * math.exp(0.5 * c * c)
        frac = 1.0
        if faint_only_v is not None:
            m_cut = faint_only_v - mu - a_mid
            frac = 1 - normal_cdf((m_cut - t.mv + c * t.sigma) / t.sigma)
        lum = dens * mean_l * 10 ** (-0.4 * mu) * frac
        for x, w in zip(xs, ws):
            W.append(lum * w)
            T.append(np.full_like(lum, t.teff * math.exp(t.log_teff_sigma * math.log(10) * x)))
            A.append(a_mid)
    return np.concatenate(W), np.concatenate(T), np.concatenate(A)


def table_xyz(temps, avs, gs, law="ccm"):
    """source_xyz on a set of (T, A, g), batched by unique T to keep memory bounded."""
    return S.source_xyz(temps, avs, gs, law)


def mixture_xyz(W, T, A, g):
    keep = W > W.sum() * 1e-7
    return (W[keep, None] * S.source_xyz(T[keep], A[keep], g)).sum(0)


def represent(W, T, A, scheme):
    """Compact records: list of (weight, T, A) components; weights are luminance (normalisation) weights."""
    if scheme == "single":
        # One colour temperature and one extinction matching the rest-frame XYZ (fit by search).
        ref = mixture_xyz(W, T, A, 1.0)
        tt = np.geomspace(2000, 60000, 400)
        best = None
        for av in np.linspace(0, 6, 61):
            x = S.source_xyz(tt, av, 1.0)
            d = S.delta_uv(x, ref[None])
            i = int(d.argmin())
            if best is None or d[i] < best[0]:
                best = (d[i], tt[i], av, x[i])
        return [(ref[1] / best[3][1], best[1], best[2])]
    kind, n = scheme.split(":")
    n = int(n)
    # Weights: each component's reddened rest-frame luminance (what the rest-frame map holds); the bin's extinction is
    # the A whose transmission matches the bin's reddened-to-unreddened luminance ratio (exact at g = 1 for the bin's
    # mean temperature), so a record reproduces the rest frame and only the shifted spectra test the representation.
    yr = W * S.source_xyz(T, A, 1.0)[..., 1]
    edges = np.geomspace(2000, 60000, n + 1)
    out = []
    for i in range(n):
        m = (T >= edges[i]) & (T < edges[i + 1])
        if not m.any() or W[m].sum() <= 0:
            continue
        w = W[m].sum()
        if kind == "bins":            # unreddened weight, luminance-weighted log T, effective A (rest luminance matched)
            t = math.exp((W[m] * np.log(T[m])).sum() / w)
            a = _effective_a(t, yr[m].sum() / w)
            out.append((w, t, a))
        elif kind == "bins2a":        # two extinction components per bin (split at the bin's weighted median A)
            o = np.argsort(A[m])
            c = np.cumsum(W[m][o]) / w
            for part in (c <= 0.5, c > 0.5):
                sel = o[part]
                if sel.size and W[m][sel].sum() > 0:
                    ws = W[m][sel].sum()
                    tt = math.exp((W[m][sel] * np.log(T[m][sel])).sum() / ws)
                    out.append((ws, tt, _effective_a(tt, yr[m][sel].sum() / ws)))
        elif kind == "fixedT":        # temperature fixed at the bin's geometric centre; weight and effective A only
            t = math.sqrt(edges[i] * edges[i + 1])
            out.append((w, t, _effective_a(t, yr[m].sum() / w)))
    return out


def _effective_a(t, ratio):
    """A_V at which a blackbody at t keeps the given fraction of its rest luminance."""
    grid_a = np.linspace(0, 40, 801)
    y = S.source_xyz(np.full_like(grid_a, t), grid_a, 1.0)[..., 1]
    return float(np.interp(-math.log(max(ratio, 1e-30)), -np.log(np.maximum(y, 1e-300)), grid_a))


def rep_xyz(comps, g):
    return sum(w * S.source_xyz(t, a, g) for w, t, a in comps)


def diffuse(seeds=(7, 11)):
    from cosmic_engine.sky_model import SkyModel
    schemes = ["single", "bins:3", "bins:5", "bins:6", "bins:8", "bins:12", "fixedT:6", "fixedT:8", "bins2a:5", "bins2a:6"]
    res = {}
    for seed in seeds:
        model = SkyModel(seed=seed)
        for fname, (l, b) in FIELDS.items():
            if seed != seeds[0] and fname not in ("galactic centre", "dust lane l=30 b=0", "high extinction l=10 b=0.5"):
                continue
            for part, cut in (("all", None), ("unresolved V>11", 11.0)):
                W, T, A = mixture(model, l, b, faint_only_v=cut)
                ref = {g: mixture_xyz(W, T, A, g) for g in G_FILM}
                row = dict(A_V_lum_weighted=float((W * A).sum() / W.sum()), A_V_column=float(A.max()))
                for sc in schemes:
                    comps = represent(W, T, A, sc)
                    errs = {}
                    for g in G_FILM:
                        x = rep_xyz(comps, g)
                        errs[str(g)] = (float(x[1] / ref[g][1] - 1), float(S.delta_uv(x, ref[g])))
                    row[sc] = dict(components=len(comps), max_abs_rel_Y=max(abs(e[0]) for e in errs.values()),
                                   max_duv=max(e[1] for e in errs.values()), per_g=errs)
                res[f"seed{seed} {fname} [{part}]"] = row
                print(seed, fname, part, {sc: (round(row[sc]["max_abs_rel_Y"], 4), round(row[sc]["max_duv"], 4)) for sc in schemes}, flush=True)
    # Averaging temperatures does not preserve the averaged shifted spectrum: a two-temperature example.
    t1, t2 = 3500.0, 20000.0
    tw = math.exp(0.5 * (math.log(t1) + math.log(t2)))
    demo = {}
    for g in G_FILM:
        mix = 0.5 * (S.source_xyz(t1, 0, g) + S.source_xyz(t2, 0, g))
        avg = S.source_xyz(tw, 0, g)
        demo[str(g)] = dict(Y_ratio_avgT_over_mix=float(avg[1] / mix[1]), duv=float(S.delta_uv(avg, mix)))
    res["temperature_averaging_demo_3500K_20000K"] = demo
    save("diffuse", res)


# --------------------------------------------------------------------------------------------------------- galaxy
def galaxy():
    from cosmic_engine import sky_catalogue as SC
    res = {}
    for preset in ("sky02",):
        a = SC.build(SC.preset(preset))
        for src in a.sources:
            spec = src.get("spectral", {})
            res[f"{preset}:{src['name']}"] = dict(spectral=spec, foreground_av=src.get("foreground_av"),
                                                  disk_rgb=list(map(float, src["disk_rgb"])), young_rgb=list(map(float, src["young_rgb"])),
                                                  bulge_rgb=list(map(float, src["bulge_rgb"])))
    comps = {"disk 5200 K": 5200.0, "young 11000 K": 11000.0, "bulge 4300 K": 4300.0}
    av_fg = [v["foreground_av"] for v in res.values() if v.get("foreground_av") is not None]
    av = float(av_fg[0]) if av_fg else 0.3
    shifts = {}
    for label, t in comps.items():
        rgb1 = S.to_srgb(S.source_xyz(t, av, 1.0))
        row = {}
        for g in G_FILM:
            phys = S.source_xyz(t, av, g)
            leg = S.legacy_shift(rgb1, g) @ S.SRGB_TO_XYZ.T
            row[str(g)] = dict(xy=[float(v) for v in S.chromaticity(phys)], Y=float(phys[1]),
                               legacy_Y_ratio=float(leg[1] / phys[1]), legacy_duv=float(S.delta_uv(leg, phys)))
        shifts[label] = row
    res["components_shifted_foreground_av"] = dict(A_V=av, rows=shifts)
    # H II knots: the young-population continuum plus Balmer and [O III] lines. Line luminosity set by an H-alpha
    # equivalent width (typical giant H II regions: hundreds of angstrom), the other lines by standard ratios
    # (case B H-beta = H-alpha / 2.86, [O III] 500.7 = 1 x H-beta for a moderately excited region).
    knots = {}
    t = 11000.0
    cont = lambda l: S.planck_lam(l, t)
    for ew_aa in (100.0, 500.0, 1000.0):
        ha = ew_aa / 10.0 * cont(656.3)
        lines = ((656.3, ha), (486.1, ha / 2.86), (500.7, ha / 2.86), (434.0, ha / 2.86 * 0.47))
        row = {}
        for g in G_FILM:
            xc = shifted_xyz(cont, g)
            xl = np.zeros(3)
            for l0, f in lines:
                lo = l0 / g                  # observed wavelength of the line (nu_obs = g nu_em)
                if 360 <= lo <= 830:
                    xl += g ** 4 * f * S.cmf([lo])[0]    # a line's integrated radiance transforms as the bolometric g^4
            row[str(g)] = dict(Y_with_lines_over_continuum=float((xc + xl)[1] / xc[1]), duv=float(S.delta_uv(xc + xl, xc)))
        knots[f"EW(H-alpha) {ew_aa:.0f} A"] = row
    res["hii_knot_lines"] = knots
    save("galaxy", res)


if __name__ == "__main__":
    which = sys.argv[1]
    for name, fn in (("colour", colour), ("stars", stars), ("extinction", extinction), ("diffuse", diffuse), ("galaxy", galaxy)):
        if which in (name, "all"):
            fn()
