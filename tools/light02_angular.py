"""LIGHT-01/02 sections 14-15: angular convergence and filtering of the diffuse spectral representation.

Reference: the direct mixture (atmospheres, temperature floors, resolved spread, G21 infrared) at every pixel centre of
the generator's own 1024 x 512 map. Candidates, all evaluated at those pixels on the same source model:
  table W x H  LIGHT-01/01's form: ln Y, x, y tabulated per direction and interpolated bilinearly, times the
               full-resolution rest luminance (256 x 128, 512 x 256);
  linear K     observed radiance = sum_k a_k(direction) b_k(g): the mixture is linear in its populations, so K linear
               coefficient maps carry it; filtering them is filtering the radiance itself.
Footprints: for boxes of n x n pixels and 1 x n strips the filtered truth <Y P> is compared with <Y> P(centre) (01's
approximation) and with the filtered linear maps.
Also reports LIGHT-01/01's table as built (its point samples, pole pooling) against its own direct mixture.
Run from the project venv: python tools/light02_angular.py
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
from cosmic_engine import sky_catalogue as SC, sky_model as SM, spectral as S, spectral_sky as Q  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/angular"
G_TEST = (0.4, 0.5, 0.7, 1.5, 2.0, 3.0, 4.0, 6.0, 8.2)


def pixel_directions(h, w):
    b, l = (0.5 - (np.arange(h) + 0.5) / h) * np.pi, (np.arange(w) + 0.5) / w * 2 * np.pi
    l, b = np.meshgrid(l, b)
    return np.stack([np.cos(b) * np.cos(l), np.cos(b) * np.sin(l), np.sin(b)], -1), l, b


def bilinear(tab, h, w):
    """A galactic equirectangular table (h0, w0, ...) at the (h, w) pixel centres."""
    h0, w0 = tab.shape[:2]
    u, v = (np.arange(w) + 0.5) / w * w0 - 0.5, np.clip((np.arange(h) + 0.5) / h * h0 - 0.5, 0, h0 - 1)
    u0, v0 = np.floor(u).astype(int), np.minimum(v.astype(int), h0 - 2)
    fu, fv = (u - u0).reshape((1, -1) + (1,) * (tab.ndim - 2)), (v - v0).reshape((-1, 1) + (1,) * (tab.ndim - 2))
    r = lambda i: (1 - fu) * tab[i][:, u0 % w0] + fu * tab[i][:, (u0 + 1) % w0]
    return (1 - fv) * r(v0) + fv * r(v0 + 1)


def stats(x, ref, sel, weight):
    e = (x[..., 1] / ref[..., 1] - 1)[sel]
    du = S.delta_uv(x, ref)[sel]
    a = np.abs(e)
    w = (weight * ref[..., 1])[sel]
    return dict(p50=float(np.median(a)), p95=float(np.percentile(a, 95)), p99=float(np.percentile(a, 99)), max=float(a.max()),
                flux_bias=float((e * w).sum() / w.sum()), duv_p99=float(np.percentile(du, 99)), duv_max=float(du.max()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    res = {}
    for seed in (7, 11):
        st = SC.preset("sky02gs")
        model = SM.SkyModel(st.galaxy, seed=seed)
        t0 = time.time()
        basis = Q.type_basis()                                             # (types, A, g nodes, 3)
        h, w = 512, 1024
        d, l, b = pixel_directions(h, w)
        flat = d.reshape(-1, 3)
        pick = np.random.default_rng(1).choice(len(flat), 6000, replace=False)
        cs = Q.mixture_weights(model, flat[pick], st.v_lim)                  # the basis sees 1% of the directions
        bt = np.stack([Q.at_g(basis, g) for g in (1.0,) + G_TEST], 2).reshape(cs.shape[1], -1)
        fits = {k: Q.linear_basis(cs, basis, k) for k in (4, 6, 8, 10)}
        proj = np.concatenate([bt] + [P for _, P in fits.values()], 1).astype(np.float32)
        got = np.concatenate([Q.mixture_weights(model, flat[i:i + 16384], st.v_lim) @ proj for i in range(0, len(flat), 16384)])
        x = got[:, :bt.shape[1]].reshape(h, w, -1, 3).astype(float)
        coef, at = {}, bt.shape[1]
        for k in fits:
            coef[k], at = got[:, at:at + k].astype(float), at + k
        print(f"seed {seed}: basis and weights {time.time() - t0:.0f} s", flush=True)
        rest = x[:, :, 0, 1]
        ref = x[:, :, 1:] / rest[..., None, None]
        omega = np.cos(b)
        regions = {"all": np.ones((h, w), bool), "plane |b|<5": np.abs(b) < np.radians(5), "centre 20 deg": np.hypot((l + np.pi) % (2 * np.pi) - np.pi, b) < np.radians(20),
                   "poles |b|>60": np.abs(b) > np.radians(60)}
        gy = np.abs(np.log(ref[:, 1:, 6, 1] / ref[:, :-1, 6, 1]))
        regions["steepest 5% (g 4)"] = np.pad(gy > np.percentile(gy, 95), ((0, 0), (0, 1)))
        out = {}
        # point-sampled tables on the 01 layout (galactic frame here; the same spacing)
        for h0, w0 in ((128, 256), (256, 512)):
            dd = pixel_directions(h0, w0)[0].reshape(-1, 3)
            c0 = Q.mixture_weights(model, dd, st.v_lim)
            y = (c0 @ bt.astype(np.float32)).reshape(h0, w0, -1, 3).astype(float)
            y = y[:, :, 1:] / y[:, :, :1, 1:2]
            xi = S.chromaticity(y)
            t = bilinear(np.concatenate([np.log(y[..., 1:2]), xi], -1), h, w)
            X = np.stack([t[..., 1] / t[..., 2], np.ones_like(t[..., 0]), (1 - t[..., 1] - t[..., 2]) / t[..., 2]], -1) * np.exp(t[..., :1])
            out[f"table {w0}x{h0}"] = X
        for k, (B, _) in fits.items():
            a = coef[k]
            X = np.stack([(a @ Q.at_g(B, g)).reshape(h, w, 3) for g in G_TEST], 2) / rest[..., None, None]
            out[f"linear {k}"] = X
        rows = {}
        for n, X in out.items():
            rows[n] = {r: {str(g): stats(X[:, :, i], ref[:, :, i], s, omega) for i, g in enumerate(G_TEST)} for r, s in regions.items()}
            print(n.ljust(14), " | ".join(f"{r}: p99 {max(v['p99'] for v in q.values()):.3f} max {max(v['max'] for v in q.values()):.2f} bias {max((abs(v['flux_bias']) for v in q.values())):.4f} duv99 {max(v['duv_p99'] for v in q.values()):.4f}" for r, q in rows[n].items()), flush=True)
        res[f"seed {seed}"] = rows
        if seed == 7:
            foot = {}
            for name, (ny, nx) in (("3x3", (3, 3)), ("9x9", (9, 9)), ("27x27", (27, 27)), ("strip 1x27", (1, 27)), ("strip 81x1", (81, 1))):
                def box(q):
                    ky, kx = ny // 2, nx // 2
                    p = np.pad(np.pad(q, ((ky, ky), (0, 0)) + ((0, 0),) * (q.ndim - 2), mode="edge"), ((0, 0), (kx, kx)) + ((0, 0),) * (q.ndim - 2), mode="wrap")
                    c = np.cumsum(np.cumsum(np.pad(p, ((1, 0), (1, 0)) + ((0, 0),) * (q.ndim - 2)), 0), 1)
                    return (c[ny:, nx:] - c[:-ny, nx:] - c[ny:, :-nx] + c[:-ny, :-nx]) / (ny * nx)
                true = box(ref * rest[..., None, None])
                yb = box(rest)
                sel = np.zeros((h, w), bool); sel[45:-45] = True
                f = {}
                for n, X in (("centre factor x filtered rest", out["table 256x128"] * yb[..., None, None]), ("ideal centre factor", ref * yb[..., None, None]),
                             ("linear 8, filtered", box(out["linear 8"] * rest[..., None, None]))):
                    q = {str(g): stats(X[:, :, i], true[:, :, i], sel, omega) for i, g in enumerate(G_TEST)}
                    f[n] = q
                foot[name] = f
                print("footprint", name, {n: f"p99 {max(v['p99'] for v in q.values()):.3f} max {max(v['max'] for v in q.values()):.2f}" for n, q in f.items()}, flush=True)
            res["footprints"] = foot
    (OUT / "angular.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
