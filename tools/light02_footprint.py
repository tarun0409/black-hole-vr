"""LIGHT-01/02 section 22: frequency and material across pixel footprints with the actual D09 field.

8K pixels of each image order (plus pixels straddling the zero-torque inner edge) are supersampled 12 x 12 with the
independent float64 tracer; every sub-ray reads the film's own field at its disk point (mip level 0, bilinear). Compared
with the reference mean of B(g T(r) (m^p / <m^p>)^1/4):
  centre-g   every sub-ray's emission shifted by the pixel centre's g (the renderer's per-part emission, centre g);
  part-g     the same with g evaluated per part, 1 x 4 parts along the footprint (the proposed refinement);
  filtered   the field averaged over the pixel before the temperature (what a mip level does), centre g.
Run from the project venv: python tools/light02_footprint.py export ; python tools/light02_footprint.py study
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import light01_footprint as L1  # noqa: E402
import light01_frequency as F  # noqa: E402
import light01_geodesic as G  # noqa: E402
from cosmic_engine import spectral as S  # noqa: E402

OUT = ROOT / "renders/refinements/LIGHT-01/02/footprint"
STATES = ("cut-14rg", "photon-sphere", "end")


def export():
    from dataclasses import replace
    from cosmic_engine.flow import TRACER_MEAN, TRACER_SD
    from cosmic_engine.offline import PRESETS, OfflineRenderer
    OUT.mkdir(parents=True, exist_ok=True)
    r = OfflineRenderer(replace(PRESETS["D09"], width=256, height=128), "RTX 3050")
    sig, fe, _, sh = r.flow.settings.parameters
    for s in STATES:
        r.flow.update(r.state(F.film_states()[s][0])["disk_time"], force=True)
        b = r.flow.read_split(0)
        m = (1 - sh) * np.exp(sig * fe * (b[..., 0] - TRACER_MEAN) / TRACER_SD) / r.flow.split_norm[0] + sh * np.maximum(b[..., 1], 0) / r.flow.split_norm[1]
        np.save(OUT / f"field-{s}.npy", m.astype(np.float32))
    (OUT / "field.json").write_text(json.dumps(dict(extent=r.flow.extent)))
    r.close()


def main():
    from light02_outer import temperature, xyz_bb
    ext = json.loads((OUT / "field.json").read_text())["extent"]
    dx = np.cross(F.N_D, [0.0, 1.0, 0.0]); dx /= np.linalg.norm(dx)
    dy = np.cross(F.N_D, dx)
    res = {}
    rng = np.random.default_rng(8)
    for state in STATES:
        t, ro = F.film_states()[state]
        m = np.load(OUT / f"field-{state}.npy")
        n = m.shape[0]
        z = np.load(F.OUT / "distribution" / f"{state}.npz")
        _, _, lon, lat = F.equirect(480, 240)
        cr = z["cross_r"]
        ann = np.isfinite(cr) & (cr >= 6) & (cr <= 18)
        k = np.where(ann.any(1), ann.argmax(1), -1)
        rr = np.where(k >= 0, cr[np.arange(len(k)), np.maximum(k, 0)], 0)
        groups = {f"order {o + 1}": np.nonzero(k == o)[0] for o in (0, 1, 2)}
        groups["inner edge (r < 6.6)"] = np.nonzero((k >= 0) & (rr < 6.6))[0]
        for name, idx in groups.items():
            if idx.size < 4:
                continue
            pick = rng.choice(idx, min(60, idx.size), replace=False)
            lo, la = lon.reshape(-1)[pick], lat.reshape(-1)[pick]
            rays = np.concatenate([L1.sub_rays(a, b) for a, b in zip(lo, la)] + [np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)])
            tr = G.trace(ro, rays, F.N_D, "raindrop", max_crossings=6)
            ok = np.isfinite(tr["cross_r"]) & (tr["cross_r"] >= 6) & (tr["cross_r"] <= 18)
            q = np.where(ok.any(1), ok.argmax(1), -1)
            i = np.arange(len(q))
            r, g, p = (tr[a][i, np.maximum(q, 0)] for a in ("cross_r", "cross_g", "cross_pos"))
            hit = q >= 0
            u, v = ((np.where(hit, p @ e, 0) / ext + 0.5) * n - 0.5 for e in (dx, dy))
            a, b = np.clip(np.floor(u).astype(int), 0, n - 2), np.clip(np.floor(v).astype(int), 0, n - 2)
            fu, fv = u - a, v - b
            mm = (1 - fv) * ((1 - fu) * m[b, a] + fu * m[b, a + 1]) + fv * ((1 - fu) * m[b + 1, a] + fu * m[b + 1, a + 1])
            ns, N = L1.SUB ** 2, len(pick)
            sub = lambda w: w[:N * ns].reshape(N, ns)
            gc, hc = g[N * ns:], hit[N * ns:]
            H = sub(hit) & hc[:, None]
            # 4 strips along the direction in which g changes most across the pixel
            gg = np.where(H, sub(g), np.nan).reshape(N, L1.SUB, L1.SUB)
            along = np.nanstd(np.nanmean(gg, 1), -1) >= np.nanstd(np.nanmean(gg, 2), -1)
            gp = np.empty_like(gg)
            for j in range(N):
                w = gg[j] if along[j] else gg[j].T
                w = np.repeat(np.nanmean(w.reshape(L1.SUB, 4, L1.SUB // 4), (0, 2)), L1.SUB // 4)[None].repeat(L1.SUB, 0)
                gp[j] = w if along[j] else w.T
            for tag, tmax, pw, norm in (("B p=1", 29225.0, 1.0, 1.0), ("B p=2", 29225.0, 2.0, 1 / 2.348), ("C p=1", 16434.0, 1.0, 1.0), ("C p=2", 16434.0, 2.0, 1 / 2.348)):
                T = np.where(sub(hit), temperature(sub(np.where(hit, r, 6)), tmax) * (np.maximum(sub(mm), 1e-6) ** pw * norm) ** 0.25, 0)
                f = lambda gt: np.where(H[..., None], xyz_bb(np.where(H, gt, 100.0)), 0).sum(1)
                ref = f(sub(g) * T)
                use = (H.sum(1) > 0.5 * ns) & (ref[:, 1] > 1e-3 * np.median(ref[H.sum(1) > 0.5 * ns, 1] if (H.sum(1) > 0.5 * ns).any() else 1))
                if use.sum() < 3:
                    continue
                cnt = np.maximum(H.sum(1, keepdims=True), 1)
                mbar = (np.where(H, sub(mm), 0).sum(1, keepdims=True) / cnt)
                Tf = np.where(sub(hit), temperature(sub(np.where(hit, r, 6)), tmax) * (np.maximum(mbar, 1e-6) ** pw * norm) ** 0.25, 0)
                out = {}
                for lab, x in (("centre-g", f(gc[:, None] * T)), ("part-g", f(np.nan_to_num(gp).reshape(N, ns) * T)), ("filtered", f(gc[:, None] * Tf))):
                    e = np.abs(x[use, 1] / ref[use, 1] - 1)
                    out[lab] = dict(p50=float(np.median(e)), p90=float(np.percentile(e, 90)), max=float(e.max()), mean_signed=float((x[use, 1] / ref[use, 1] - 1).mean()), duv_max=float(S.delta_uv(x[use], ref[use]).max()))
                spread = np.nanmax(gg, (1, 2)) / np.nanmin(gg, (1, 2))
                res[f"{state} | {name} | {tag}"] = dict(pixels=int(use.sum()), g_spread_max=float(np.nanmax(spread[use])), **out)
                print(f"{state} | {name} | {tag} n{use.sum()} spread {np.nanmax(spread[use]):.2f}", {l: f"p90 {o['p90']:.4f} max {o['max']:.4f}" for l, o in out.items()}, flush=True)
    # The sky: g depends on the observer's direction only; its change across an 8K pixel, times the steepest visible response.
    for s in ("photon-sphere", "end"):
        ro = F.film_states()[s][1]
        al = np.linspace(0.01, np.pi - 0.01, 4000)
        E = 1 + np.sqrt(2 / ro) * np.cos(al)
        gs = np.where(E > 0.12, 1 / np.maximum(E, 0.12), np.nan)
        d = gs * np.sqrt(2 / ro) * np.sin(al) * (2 * np.pi / 7680)
        vis = gs <= (3.0 if s == "photon-sphere" else 8.3)
        res[f"sky {s}"] = dict(max_relative_g_change_across_pixel=float(np.nanmax(d[vis])))
        print("sky", s, res[f"sky {s}"])
    (OUT / "footprint.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    export() if sys.argv[1] == "export" else main()
