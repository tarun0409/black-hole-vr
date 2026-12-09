"""RING-01/03 section 14: orbit-table generation cost, and whether neighbouring observer states can share tables.

For the strong-field passages (16 temporal samples over the production shutter, 180 degrees at 60 FPS) the
observer radius changes within a frame. Compared, for crossings 3-7 of escaping rays (as tools/ring03_validate.py):
  exact      a table built at each sub-frame radius (the production path)
  linear     a linear blend of the two tables built at the shutter's first and last radii
  nearest    the frame-centre table for every sub-frame
against float64 at the sub-frame radius, in disk texels. Also the build-time breakdown per table size.
Run from the project venv: python tools/ring03_reuse.py
"""
import json
import sys
import time

import numpy as np

import ring02_orbit as orb
import ring03_table as T
from ring02_patchref import OUT as REFS

sys.path.insert(0, str(REFS.parents[4]))
from cosmic_engine.infall import InfallTimeline, RadialInfall  # noqa: E402
from lens02_frames import states  # noqa: E402

OUT = REFS.parents[1] / "03" / "tables"
TEXEL = 2.08 * 18 / 4096


def errors(r, tables, pe, meta, rng):
    ac = orb.critical_alpha(r)
    n = 40000
    delta = np.exp(rng.uniform(np.log(1e-11), np.log(0.01), n))
    psi = rng.uniform(0, 2 * np.pi, n)
    phi1 = orb.first_crossing(psi, orb.disk_normal())
    o = orb.Orbits(r, ac - delta, ac)
    out = []
    for k in range(3, 8):
        phi = phi1 + (k - 1) * np.pi
        u64 = o.u_at(phi[:, None])[:, 0]
        on = (phi < o.phi_end) & (u64 > 1 / 18) & (u64 < 1 / 6)
        v, _ = T.lookup_split(tables, pe, meta, delta, phi)
        out.append(np.abs(1 / v[on, 0] - 1 / u64[on]) / TEXEL)
    e = np.concatenate(out)
    return [float(x) for x in np.percentile(e, [50, 95, 100])]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(3)
    fall, tl = RadialInfall(60), InfallTimeline(300)
    result = {"build": {}, "reuse": {}}
    for n_l, n_p in ((128, 512), (256, 1024), (512, 2048)):
        began = time.perf_counter()
        T.build_split(3.0254, n_l=n_l, n_p=n_p, n_s=n_p)
        result["build"][f"{n_l}x({n_p}+{n_p})"] = dict(seconds=time.perf_counter() - began, mbytes=n_l * 2 * n_p * 16 / 2 ** 20)
        print("build", n_l, n_p, f"{time.perf_counter() - began:.1f}s", flush=True)
    for name in ("strong-field", "photon-sphere", "horizon", "interior"):
        t = states()[name]
        duration = 180.0 / 360.0 / 60.0
        times = t - duration / 2 + duration * (np.arange(16) + 0.5) / 16
        radii = [fall.radius_at_time(tl.proper_time_at(x, fall)) for x in times]
        ends = [fall.radius_at_time(tl.proper_time_at(x, fall)) for x in (t - duration / 2, t + duration / 2)]
        tabs = {}
        for r in ends + [radii[len(radii) // 2]]:
            tabs[r] = T.build_split(r)
        entry = {"radius_span": [float(min(radii)), float(max(radii))]}
        for label in ("exact", "linear", "nearest"):
            errs = []
            for r in radii[::5]:
                if label == "exact":
                    tables, pe, meta = T.build_split(r)
                elif label == "nearest":
                    tables, pe, meta = tabs[radii[len(radii) // 2]]
                else:
                    w = (r - ends[0]) / (ends[1] - ends[0])
                    (t0, p0, m0), (t1, p1, m1) = tabs[ends[0]], tabs[ends[1]]
                    # The two grids differ slightly in their y ranges; blend on the first table's grid by lookup.
                    tables, pe, meta = [(1 - w) * a + w * b for a, b in zip(t0, t1)], (1 - w) * p0 + w * p1, m0
                errs.append(errors(r, tables, pe, meta, rng))
            entry[label] = np.max(np.array(errs), 0).tolist()
        result["reuse"][name] = entry
        print(name, json.dumps(entry), flush=True)
        (OUT / "reuse.json").write_text(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
