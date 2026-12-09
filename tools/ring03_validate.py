"""RING-01/03 sections 4-7: orbit-table lookups against the independent float64 closed form, per crossing.

For each observer (the film states, the film end and intermediate radii not used for the reach table) and table
configuration: rays log-uniform in delta = alpha_c - alpha over [1e-11, 3 x reach] (the graded band and beyond),
orbital planes uniform in psi, crossings k = 1..7 at phi_k = phi_1(psi) + (k - 1) pi (the renderer's rule).
Reported per crossing, over crossings that the float64 orbit puts on the disk (6-18 r_g):
  radius error |r_table - r_64| p50 / p95 / max in disk texels (0.0091 r_g), the worst location (delta, phi)
  classification: on-disk / off-disk disagreements, termination (phi_k < phi_end) disagreements
  derivative errors: w = du/dalpha and v = d^2u/dalpha^2, relative, p95 (finite differences of the closed form)
Separately, the input-coordinate path: delta computed as in the GPU (float32 strip distance x float32 scale)
against float64, and the resulting radius error.
Run from the project venv: python tools/ring03_validate.py
"""
import json
import sys
import time

import numpy as np

import ring02_orbit as orb
import ring03_table as T
from ring02_patchref import OUT as REFS

OUT = REFS.parent.parent / "03" / "tables"
TEXEL = 2.08 * 18 / 4096
RADII = {"distant": 59.917, "intermediate-30": 29.857, "cut-14rg": 13.863, "intermediate-8": 8.0, "strong-field": 4.897,
         "photon-sphere": 3.0254, "intermediate-2.5": 2.5, "horizon": 2.0104, "intermediate-1.5": 1.5,
         "interior": 0.9879, "end": 0.75}
CONFIGS = {"split 256x(1024+1024)": dict(split=True, n_l=256, n_p=1024, n_s=1024),
           "split 512x(2048+2048)": dict(split=True, n_l=512, n_p=2048, n_s=2048),
           "split 128x(512+512)": dict(split=True, n_l=128, n_p=512, n_s=512),
           "shear 256x2048": dict(n_l=256, n_y=2048, mode="shear"), "plain 512x4096": dict(n_l=512, n_y=4096, mode="plain")}


def derivs(r, ac, delta, phi, h=1e-3):
    l = np.log(delta)
    f = lambda ll: orb.Orbits(r, ac - np.exp(ll), ac).u_at(phi[:, None])[:, 0] if False else None
    u = [orb.Orbits(r, ac - np.exp(l + s * h), ac) for s in (-1, 0, 1)]
    vals = [o.u_at(phi[:, None])[:, 0] for o in u]
    d1 = (vals[2] - vals[0]) / (2 * h)
    d2 = (vals[2] - 2 * vals[1] + vals[0]) / h ** 2
    return -d1 / delta, (d2 - d1) / delta ** 2


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(REFS.parents[4]))
    from cosmic_engine.lens import graded_reach
    normal = orb.disk_normal()
    result = {}
    rng = np.random.default_rng(7)
    for name in names or list(RADII):
        r = RADII[name]
        ac = orb.critical_alpha(r)
        reach = graded_reach(r)
        n = 60000
        delta = np.exp(rng.uniform(np.log(1e-11), np.log(min(3 * reach, 0.045)), n))
        psi = rng.uniform(0, 2 * np.pi, n)
        phi1 = orb.first_crossing(psi, normal)
        o = orb.Orbits(r, ac - delta, ac)
        entry = {"observer_radius": r}
        for cname, cfg in CONFIGS.items():
            began = time.perf_counter()
            split = cfg.get("split", False)
            if split:
                tab, pe, meta = T.build_split(r, **{k: v for k, v in cfg.items() if k != "split"})
            else:
                tab, pe, meta = T.build(r, **cfg)
            build_s = time.perf_counter() - began
            ce = {"build_s": build_s, "bytes_float32": int(sum(x.size for x in (tab if split else [tab])) * 4 + pe.size * 4)}
            for k in range(1, 8):
                phi = phi1 + (k - 1) * np.pi
                u64 = o.u_at(phi[:, None])[:, 0]
                valid64 = phi < o.phi_end
                r64 = np.where(valid64 & (u64 > 0), 1 / np.where(u64 > 0, u64, 1), np.inf)
                on64 = (r64 >= 6) & (r64 <= 18)
                v, pend = (T.lookup_split if split else T.lookup)(tab, pe, meta, delta, phi)
                validt = phi < pend
                rt = np.where(validt & (v[:, 0] > 0), 1 / np.where(v[:, 0] > 0, v[:, 0], 1), np.inf)
                ont = (rt >= 6) & (rt <= 18)
                if not on64.any():
                    continue
                err = np.abs(rt - r64)[on64]
                w = int(np.argmax(np.where(on64, np.abs(rt - r64), -1)))
                row = dict(on_disk=int(on64.sum()), texels_p50_p95_max=[float(x) / TEXEL for x in np.percentile(err, [50, 95, 100])],
                           worst_delta=float(delta[w]), worst_phi=float(phi[w]),
                           on_disk_disagreements=int((on64 != ont).sum()), termination_disagreements=int((valid64 != validt).sum()),
                           disagreements_beyond_edge_band=int(((on64 != ont) & (np.minimum(np.abs(r64 - 6), np.abs(r64 - 18)) > 0.01)).sum()))
                if cname == "split 256x(1024+1024)":
                    sel = np.flatnonzero(on64)[:4000]
                    w64, v64 = derivs(r, ac, delta[sel], phi[sel])
                    dl = delta[sel]
                    wt, vt = -v[sel, 2] / dl, (v[sel, 3] - v[sel, 2]) / dl ** 2
                    row["w_rel_p95"] = float(np.percentile(np.abs(wt / w64 - 1), 95))
                    row["v_rel_p95"] = float(np.percentile(np.abs(vt / v64 - 1), 95))
                ce[f"crossing {k}"] = row
            entry[cname] = ce
            print(name, cname, f"{build_s:.1f}s", {k: [round(x, 3) for x in v["texels_p50_p95_max"]] + [v["on_disk_disagreements"], v["termination_disagreements"]]
                                                 for k, v in ce.items() if k.startswith("crossing")}, flush=True)
        # Input-coordinate path: delta as the GPU forms it (float32 strip offset times float32 |d alpha / du|).
        scale = np.float32(4.1e-4)
        offs = (delta / 4.1e-4).astype(np.float32)
        d32 = (offs * scale).astype(np.float64)
        entry["input_delta_relative_p95_max"] = [float(x) for x in np.percentile(np.abs(d32 / delta - 1), [95, 100])]
        result[name] = entry
        (OUT / "validate.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
