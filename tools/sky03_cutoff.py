"""SKY-01/03 section 4: sensitivity of accounting v2 to the candidate-generation cutoff V_cand. CPU only.

Accounting v2 (sky_model.generate_v2) classifies each voxel's stars by a threshold at the shell's mid-point,
m_cand = V_cand - mu_mid - A_mid, while a star's own magnitude uses its exact distance and the sightline's extinction
interpolated there (within a shell the generator's dust density is constant, so A grows linearly with distance). A star
in the analytic faint integral (M > m_cand) can therefore be brighter than an operating limit v_lim when the extinction
or distance modulus at its position is lower than at mid-shell. Its flux is not lost (it is in the unresolved map), but
it is not resolved. Three parts:

  A  analytic (no Monte Carlo variance): with the generator's own grid semantics (shells, per-shell densities and dust,
     linear A within a shell, the s^2 distance law; 8-point Gauss-Legendre in s^3 per shell), the expected number and
     flux of stars with V <= v_lim that the generator classifies as faint ("missed"), against the expected total with
     V <= v_lim, for V_cand = 12.5 (production), 13.5 and 14.5 and v_lim = 10, 11, 12; overall, by latitude band and
     by sightline extinction column. Direction grid 128 x 256 (the per-voxel logic is the generator's; sightlines are
     sampled 4x coarser than production)
  B  sub-pixel sightlines: the generator samples the clumpy dust once per direction pixel. For 1,500 production pixels
     (512 x 1024) within |b| < 15 deg, the dust column is evaluated on 4 x 4 sub-sightlines; the expected N(V <= 11)
     with each sub-sightline's own extinction profile, averaged, against the pixel-centre profile (the model resolution
     limit, separate from the cutoff)
  C  Monte Carlo cross-check: generate_v2 on a 64 x 128 grid with V_cand = 12.5 and 14.0 (same seed, independent draws),
     resolved counts and flux at v_lim = 11 with Poisson errors; the realised total against expected
Run from the project venv: python tools/sky03_cutoff.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_model as SM  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/03/cutoff"
V_CAND = (12.5, 13.5, 14.5)
V_LIM = (10.0, 11.0, 12.0)
LAT_BANDS = ((0, 5), (5, 10), (10, 20), (20, 40), (40, 90))
AV_BINS = (0, 0.5, 1, 2, 4, 8, 100)


def shells(n_shell=160, s_min=1.0, s_max=30.0 * SM.KPC):
    e = np.geomspace(s_min, s_max, n_shell + 1)
    return e, np.sqrt(e[:-1] * e[1:]), np.diff(e)


def sub_points(edges, j=8):
    """Gauss-Legendre nodes in s^3 within each shell (the s^2 law), as distances and fractional positions."""
    x, w = np.polynomial.legendre.leggauss(j)
    u = 0.5 * (x + 1)
    s3 = edges[:-1, None] ** 3 + u[None, :] * (edges[1:, None] ** 3 - edges[:-1, None] ** 3)
    s = np.cbrt(s3)
    frac = (s - edges[:-1, None]) / (edges[1:, None] - edges[:-1, None])
    return s, frac, 0.5 * w


def sightline(model, d, edges, s_mid, ds):
    """Extinction at shell edges along directions d (n, 3): (n, n_shell + 1)."""
    dust = model.dust_density(d[:, None, :], s_mid[None, :])
    return np.concatenate([np.zeros((d.shape[0], 1)), np.cumsum(dust * ds[None, :], axis=1)], 1)


def analytic(model, shape=(128, 256)):
    edges, s_mid, ds = shells()
    s_j, frac, wj = sub_points(edges)
    mu_mid = 5 * np.log10(s_mid / 10.0)
    mu_j = 5 * np.log10(s_j / 10.0)                       # (n_shell, J)
    h, w = shape
    d, omega = SM.direction_grid(h, w)
    lat = (0.5 - (np.arange(h) + 0.5) / h) * 180.0
    ln10 = math.log(10)
    # Accumulators per row: [v_lim][v_cand] missed count/flux; totals per v_lim; the column extinction per pixel.
    tot_n = np.zeros((h, w, len(V_LIM))); tot_f = np.zeros((h, w, len(V_LIM)))
    mis_n = np.zeros((h, w, len(V_LIM), len(V_CAND))); mis_f = np.zeros_like(mis_n)
    column = np.zeros((h, w))
    for row in range(h):
        dr = d[row]
        a_edge = sightline(model, dr, edges, s_mid, ds)        # (w, n_shell + 1)
        column[row] = a_edge[:, -1]
        a_mid = 0.5 * (a_edge[:, :-1] + a_edge[:, 1:])
        a_j = a_edge[:, :-1, None] + frac[None] * (a_edge[:, 1:, None] - a_edge[:, :-1, None])   # (w, S, J)
        vol = s_mid ** 2 * ds
        for t in model.types:
            dens = model.density(t, dr[:, None, :], s_mid[None, :]) * vol[None, :] * omega[row]   # stars per voxel
            c = 0.4 * ln10 * t.sigma
            mean_l = 10 ** (-0.4 * t.mv) * math.exp(0.5 * c * c)
            obs = 10 ** (-0.4 * (mu_j[None] + a_j))              # (w, S, J)
            for i, vl in enumerate(V_LIM):
                b = vl - mu_j[None] - a_j                          # M bound for V <= v_lim at each node
                n_true = (SM.normal_cdf((b - t.mv) / t.sigma) * wj).sum(-1)
                f_true = (mean_l * SM.normal_cdf((b - t.mv + c * t.sigma) / t.sigma) * obs * wj).sum(-1)
                tot_n[row, :, i] += (dens * n_true).sum(1)
                tot_f[row, :, i] += (dens * f_true).sum(1)
                for k, vc in enumerate(V_CAND):
                    a = (vc - mu_mid[None, :] - a_mid)[..., None]    # the voxel's threshold, broadcast over nodes
                    pn = np.maximum(SM.normal_cdf((b - t.mv) / t.sigma) - SM.normal_cdf((a - t.mv) / t.sigma), 0.0)
                    pf = np.maximum(SM.normal_cdf((b - t.mv + c * t.sigma) / t.sigma) - SM.normal_cdf((a - t.mv + c * t.sigma) / t.sigma), 0.0)
                    mis_n[row, :, i, k] += (dens * (pn * wj).sum(-1)).sum(1)
                    mis_f[row, :, i, k] += (dens * (mean_l * pf * obs * wj).sum(-1)).sum(1)
        if row % 16 == 0:
            print(f"analytic row {row}/{h}", flush=True)
    res = {}
    for i, vl in enumerate(V_LIM):
        entry = dict(expected_n=float(tot_n[..., i].sum()), expected_flux=float(tot_f[..., i].sum()))
        for k, vc in enumerate(V_CAND):
            e = dict(missed_n=float(mis_n[..., i, k].sum()), missed_flux=float(mis_f[..., i, k].sum()))
            e["missed_fraction_n"] = e["missed_n"] / entry["expected_n"]
            e["missed_fraction_flux"] = e["missed_flux"] / entry["expected_flux"]
            band = {}
            for lo, hi in LAT_BANDS:
                m = (np.abs(lat) >= lo) & (np.abs(lat) < hi)
                band[f"{lo}-{hi}"] = float(mis_n[m, :, i, k].sum() / max(tot_n[m, :, i].sum(), 1e-30))
            e["missed_fraction_n_by_latitude"] = band
            av = {}
            for lo, hi in zip(AV_BINS[:-1], AV_BINS[1:]):
                m = (column >= lo) & (column < hi)
                if m.any():
                    av[f"{lo}-{hi}"] = dict(pixels=int(m.sum()), missed_fraction_n=float(mis_n[..., i, k][m].sum() / max(tot_n[..., i][m].sum(), 1e-30)))
            e["missed_fraction_n_by_column_av"] = av
            entry[f"V_cand {vc:g}"] = e
        res[f"v_lim {vl:g}"] = entry
    return res


def subpixel(model, n=1500, k=4, v_lim=11.0, seed=3):
    """Expected N(V <= v_lim) with sub-sightline extinction against the pixel-centre sightline, near the plane."""
    edges, s_mid, ds = shells()
    s_j, frac, wj = sub_points(edges)
    mu_j = 5 * np.log10(s_j / 10.0)
    h, w = 512, 1024
    rng = np.random.default_rng(seed)
    rows = []
    lat_lim = int(h * 15 / 180)
    cand = rng.integers(h // 2 - lat_lim, h // 2 + lat_lim, n), rng.integers(0, w, n)
    out = []
    for r, cidx in zip(*cand):
        b0 = (0.5 - (r + 0.5) / h) * np.pi; l0 = (cidx + 0.5) / w * 2 * np.pi
        db, dl = np.pi / h, 2 * np.pi / w
        offs = (np.arange(k) + 0.5) / k - 0.5
        bb, ll = np.meshgrid(b0 + offs * db, l0 + offs * dl, indexing="ij")
        dirs = np.stack([np.cos(bb) * np.cos(ll), np.cos(bb) * np.sin(ll), np.sin(bb)], -1).reshape(-1, 3)
        dirs = np.vstack([[np.cos(b0) * np.cos(l0), np.cos(b0) * np.sin(l0), np.sin(b0)], dirs])
        a_edge = sightline(model, dirs, edges, s_mid, ds)
        a_j = a_edge[:, :-1, None] + frac[None] * (a_edge[:, 1:, None] - a_edge[:, :-1, None])
        vol = s_mid ** 2 * ds
        ncount = np.zeros(dirs.shape[0])
        for t in model.types:
            dens = model.density(t, dirs[:1, None, :], s_mid[None, :])[0] * vol        # same density across the pixel
            b = v_lim - mu_j[None] - a_j
            ncount += (dens[None] * (SM.normal_cdf((b - t.mv) / t.sigma) * wj).sum(-1)).sum(1)
        cols = a_edge[:, -1]
        out.append((ncount[0], ncount[1:].mean(), cols[0], cols[1:].std(), cols[1:].mean()))
    nc, ns, ac, astd, amean = map(np.array, zip(*out))
    return dict(pixels=n, sub_sightlines=k * k, v_lim=v_lim,
                n_ratio_sub_over_centre_total=float(ns.sum() / nc.sum()),
                n_ratio_per_pixel_p5_p50_p95=[float(x) for x in np.percentile(ns / np.maximum(nc, 1e-30), [5, 50, 95])],
                column_av_within_pixel_std_p50_p95=[float(x) for x in np.percentile(astd, [50, 95])],
                column_av_centre_p50_p95=[float(x) for x in np.percentile(ac, [50, 95])])


def monte_carlo(seed=7, shape=(64, 128), v_lim=11.0):
    out = {}
    for vc in (12.5, 14.0):
        cand, faint, extra = SM.generate_v2(SM.SkyModel(seed=seed), v_cand=vc, shape=shape, n_shell=160)
        keep = cand.v <= v_lim
        omega = extra["omega"]
        lum = np.array([0.2126, 0.7152, 0.0722])
        realised = float((faint * omega[:, None, None]).sum((0, 1)) @ lum + (cand.rgb @ lum).sum())
        expected = float((extra["expected"] * omega[:, None, None]).sum((0, 1)) @ lum)
        n = int(keep.sum())
        out[f"V_cand {vc:g}"] = dict(candidates=int(cand.v.size), resolved_n=n, resolved_n_poisson_sigma=math.sqrt(n),
                                     resolved_flux=float((cand.rgb[keep] @ lum).sum()), realised_over_expected=realised / expected,
                                     brightest_v=float(cand.v.min()))
        print("MC", vc, json.dumps(out[f"V_cand {vc:g}"]), flush=True)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    model = SM.SkyModel(seed=7)
    result = dict(note="seed 7 (the production seed); luminosities in V-flux units (10^-0.4 V)")
    result["C_monte_carlo"] = monte_carlo()
    result["B_subpixel"] = subpixel(model)
    print("subpixel", json.dumps(result["B_subpixel"]), flush=True)
    result["A_analytic"] = analytic(model)
    for k, v in result["A_analytic"].items():
        print(k, {c: (round(e["missed_fraction_n"], 6), round(e["missed_fraction_flux"], 6)) for c, e in v.items() if c.startswith("V_cand")}, flush=True)
    (OUT / "cutoff.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
