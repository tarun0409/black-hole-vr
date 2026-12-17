"""SCIENCE-01/02: the later-image map, end to end (RTX 3050).

probe     the production scene shader, from the pixel's own launch direction, reports the first visible crossing: radius, lookback, crossing index,
          disk point, the slice in use, the gradient of the lookback and whether the later map was chosen; against float64 rays. (SCIENCE-01/01's
          shader check was handed the CPU's crossing radius.) Pixels with partial coverage are compared for choice only
null      with the later lookback set equal to the first, the mode equals pivot bit for bit; with the sky or far domains, nothing changes
access    random access, resume after an intervening frame, a fresh renderer, the switch at 60 r_g, negative times, refusal outside the fits
lookup    material at each contributing ray's own emission time, without slices, turns or mapped derivatives: the response map generated at T_em is
          read on the CPU at 9 x 9 independent rays over the sample's footprint and reconstructed to light; against the shader at the same sample
Output: validate/. Run: python tools/science02_validate.py probe|null|access|lookup"""
import json
import sys
from unittest import mock

import numpy as np

import science02_store as store
from journey04_state import L, sha
from science01_delay import CLOCK, OUT, directions, omega, trace, visible
from science01_methods import Bench, one

PATH = OUT / "validate"
STATES = ("60rg", "14rg", "5rg", "2rg", "1.25rg", "0.75rg")


def save(name, data):
    PATH.mkdir(parents=True, exist_ok=True)
    (PATH / name).write_bytes(json.dumps(data, indent=1).encode())


def single(**changes):
    return dict(sampling="point", spatial_samples=1, **changes)


def probe(width=1024):
    from cosmic_engine import disk_delay as DD
    real, images = DD.defines, {}
    for n in (1, 2, 3):
        with mock.patch.object(DD, "defines", lambda argv, n=n: real(argv) + f"#define DISK_DELAY_PROBE {n}\n"):
            b = Bench(width, mode="later", **single())
        try:
            for s in STATES:
                images[s, n] = b.linear(store.state_time(s, b.s.cfg)).astype(np.float64) / 2 ** b.s.cfg.exposure       # the scene shader scales all light by it
        finally:
            cfg = b.s.cfg
            b.close()
    out = {}
    for s in STATES:
        r0 = store.event(store.state_time(s, cfg), cfg)["radius"]
        res = trace(r0, directions(width, width // 2)[0], kmax=4, step=0.01)
        order, v = visible(res)
        a, p, g = (images[s, n].reshape(-1, 3) for n in (1, 2, 3))
        # full coverage by one crossing: the probe returns that crossing's numbers unscaled, so its index is an integer
        index = a[:, 2]
        whole = (order >= 0) & (np.abs(index - np.round(index)) < 2e-5) & (index > 0.5) & (v["rho"] > 6.6) & (v["rho"] < 195)
        row = {"observer_radius": r0, "disk_pixels": int((order >= 0).sum()), "compared": int(whole.sum())}
        for k in (1, 2, 3):
            m = whole & (order == k - 1)
            if m.sum() < 20:
                continue
            same = np.round(index[m]) == k
            D, rho = v["D"][m], v["rho"][m]
            point = np.hypot(p[m, 0] - rho * np.cos(v["psi"][m]), p[m, 1] - rho * np.sin(v["psi"][m]))
            held = DD.later(r0) if k >= 2 else float(DD.pivot(r0)[0])
            grad = np.hypot(g[m, 0] - v["gx"][m], g[m, 1] - v["gy"][m])
            q = lambda e: [float(x) for x in np.percentile(np.abs(e)[same], (50, 99, 100))]
            row[f"crossing {k}"] = {"pixels": int(m.sum()), "index_disagrees": int((~same).sum()), "radius_error_p50_p99_max": q(a[m, 0] - rho), "lookback_error_M_p50_p99_max": q(a[m, 1] - D), "phase_error_rad_p99_max": q((a[m, 1] - D) * omega(rho))[1:],
                                    "point_error_rg_p50_p99_max": q(point), "gradient_error_p50_p99_max": q(grad), "slice_error_M_max": q(p[m, 2] - held)[2], "later_map_chosen": float(g[m, 2].mean())}
        edge = (order >= 0) & ~whole
        row["partial_or_edge_pixels"] = int(edge.sum())
        out[s] = row
        print(s, {k: v for k, v in row.items() if not isinstance(v, dict)}, *(f"\n    {k}: {v}" for k, v in row.items() if isinstance(v, dict)), flush=True)
    save("probe.json", out)


def null():
    from cosmic_engine import disk_delay as DD
    out, states = {}, ("300rg", "14rg", "2rg", "last-frame")
    im = {}
    for mode in ("pivot", "later"):
        b = Bench(1024, mode=mode, sampling="production")
        try:
            for s in states:
                t = store.state_time(s, b.s.cfg)
                im[mode, s] = b.linear(t)
                if mode == "later":
                    # the second map made and read, but at the first images' own time (the selector alone is tested)
                    b.base.later_map.time = None
                    with mock.patch.object(DD, "later", lambda r: float(DD.pivot(r)[0]) * (1 + 1e-16) + 0.0):
                        im["same age", s] = b.linear(t)
                    b.r.flow.time = None
                    real = b.base.update

                    def forced(flow, disk_time, tiles):
                        real(flow, disk_time, tiles)
                        held = flow.time
                        b.base.later_map.time = None
                        b.base.later_map.update(flow, held, tiles)
                        b.base.later_held = held
                    b.base.update = forced
                    im["same age, second map", s] = b.linear(t)
                    b.base.update = real
        finally:
            b.close()
    for s in states:
        row = {k: {"identical": bool((im[k, s] == im["pivot", s]).all()), "max_relative": float(np.abs(im[k, s] - im["pivot", s]).max() / im["pivot", s].max())} for k in ("same age", "same age, second map", "later")}
        out[s] = row
        print(s, row, flush=True)
    save("null.json", out)


def access():
    from cosmic_engine import disk_delay as DD
    out = {}
    b = Bench(512, mode="later", sampling="production")
    try:
        cfg, seen = b.s.cfg, {}
        order = ("300rg", "45rg", "14rg", "2rg", "last-frame")
        for s in order:
            seen[s] = sha(b.linear(store.state_time(s, cfg)))
        b.linear(store.state_time("8rg", cfg))
        out["again_in_reverse_after_another_frame"] = {s: sha(b.linear(store.state_time(s, cfg))) == seen[s] for s in reversed(order)}
        # the switch: just outside 60 r_g the first map serves every image; just inside, a second map at almost the same time
        t = store.state_time("60rg", cfg)
        frames = {}
        for k in (-2, -1, 0, 1, 2):
            f = round(t * 60) + k
            b.linear(f / 60)
            T = b.r.state(f / 60)["proper_time"]
            R = b.r.fall.radius_at_time(T)
            frames[f] = {"radius": R, "second_map_in_use": b.base.later_held is not None, "later_minus_first_M": DD.later(R) - float(DD.pivot(R)[0])}
        out["frames_at_60rg"] = frames
        out["opening_second_map_in_use"] = (b.linear(0.0), b.base.later_held is not None)[1]
    finally:
        b.close()
    b = Bench(512, mode="later", sampling="production")
    try:
        out["fresh_renderer_identical"] = {s: sha(b.linear(store.state_time(s, b.s.cfg))) == seen[s] for s in ("14rg", "last-frame", "45rg")}
    finally:
        b.close()
    refused = {}
    for name, changes in (("fall from 400 r_g", dict(fall_start=400.0, journey="", video_minutes=7.5)), ("compact disk", dict(disk_extent=0.0, disk_domain_crop="", disk_domain_sizes="")), ("O563 cover", dict(disk_extent=563.0, disk_outer_smooth="400,486", disk_outer_ramp=100.0, disk_domain_crop="")),
                          ("another field reuse", dict(field_reuse="adaptive"))):
        try:
            Bench(64, mode="later", **changes).close()
            refused[name] = False
        except ValueError as e:
            refused[name] = str(e)
    out["refused"] = refused
    print(json.dumps(out, indent=1))
    save("access.json", out)


# ------------------------------------------------------------------ material read at the rays' own emission times
def bilinear(a, x, y):
    i, j = np.floor(x - 0.5).astype(int), np.floor(y - 0.5).astype(int)
    fx, fy = (x - 0.5 - i)[..., None], (y - 0.5 - j)[..., None]
    n = a.shape[0]
    i0, i1, j0, j1 = (np.clip(k, 0, n - 1) for k in (i, i + 1, j, j + 1))
    return a[j0, i0] * (1 - fx) * (1 - fy) + a[j0, i1] * fx * (1 - fy) + a[j1, i0] * (1 - fx) * fy + a[j1, i1] * fx * fy


def lookup(count="24", sub=9):
    """Samples (single rays of the 2 x 2 pattern) wholly on the inner domain, 6.8 < rho < 15.5, first and second crossings."""
    from cosmic_engine.disk_material import reconstruct
    from cosmic_engine.offline import PRESETS
    from cosmic_engine.spectral_gpu import temperature_profile
    W, rng, out = 2048, np.random.default_rng(11), {}
    prof, pr = temperature_profile()
    benches = {}
    for mode in ("pivot", "later"):
        b = Bench(W, mode=mode, sampling="point")
        b.r.offsets = lambda: [(-0.25, 0.25)]                       # the upper-left ray of the pattern (pixel offsets, y up), full footprint of the pass
        try:
            for s in ("14rg", "5rg", "2rg", "0.75rg"):
                t = store.state_time(s, b.s.cfg)
                T, R = b.r.state(t)["proper_time"], b.r.state(t)["observer_radius"]
                if mode == "pivot":
                    with b.flat():
                        benches[s, "flat"] = b.linear(t) @ L
                benches[s, mode] = b.linear(t) @ L
                if mode != "pivot":
                    continue
                h = W // 2
                la, lo = (0.5 - (np.arange(h) + 0.25) / h) * np.pi, ((np.arange(W) + 0.25) / W - 0.5) * 2 * np.pi
                A, O = np.repeat(la, W), np.tile(lo, h)
                order, v = visible(trace(R, np.stack([np.cos(A) * np.sin(O), np.sin(A), -np.cos(A) * np.cos(O)], -1)[::11], kmax=2, step=0.02))
                idx = np.arange(0, W * h, 11)
                rows = []
                for k in (0, 1):
                    m = np.nonzero((order == k) & (v["rho"] > 6.8) & (v["rho"] < 15.5))[0]
                    for j in rng.choice(m, min(int(count), len(m)), replace=False):
                        y, x = divmod(int(idx[j]), W)
                        o = ((np.arange(sub) + 0.5) / sub - 0.5) * 0.5          # the sample's share of the pixel: half its width
                        oy, ox = (q.ravel() for q in np.meshgrid(o, o, indexing="ij"))
                        a, l = (0.5 - (y + 0.25 + oy) / h) * np.pi, ((x + 0.25 + ox) / W - 0.5) * 2 * np.pi
                        _, q = visible(trace(R, np.stack([np.cos(a) * np.sin(l), np.sin(a), -np.cos(a) * np.cos(l)], -1), kmax=2, step=0.01))
                        if not np.isfinite(q["rho"]).all():
                            continue
                        # one generation at the centre's emission time; each sub-ray's own small remainder is an exact rigid turn of its ring
                        D = float(v["D"][j])
                        b.r.flow.update(CLOCK * (T - D) / 4, tiles=4)
                        b.r.flow.radiance.update(b.r.flow)
                        f = b.r.flow
                        tex = np.frombuffer(f.radiance.map.read(alignment=1), np.float16).reshape(4096, 4096, 4)
                        psi = q["psi"] + omega(q["rho"]) * (q["D"] - D)
                        u, w = (c / f.extent * 4096 + 2048 for c in (q["rho"] * np.cos(psi), q["rho"] * np.sin(psi)))
                        mean = bilinear(tex, u, w).astype(np.float64).mean(0)
                        rho, g = float(v["rho"][j]), float(v["g"][j])
                        t_seen = PRESETS["I8-DEV"].disk_t_peak * float(np.interp(rho, pr, prof)) * g
                        rows.append({"pixel": [x, y], "crossing": k + 1, "rho": rho, "D_M": D, "age_spread_over_footprint_M": float(np.ptp(q["D"])), "independent": float(reconstruct(mean, t_seen)[0]), "flat_independent": float(reconstruct(np.ones(4), t_seen)[0])})
                benches[s, "rows"] = rows
                b.r.flow.time = b.r.flow.radiance.time = None
                print(s, len(rows), "samples", flush=True)
        finally:
            b.close()
    for s in ("14rg", "5rg", "2rg", "0.75rg"):
        rows, out[s] = benches[s, "rows"], {}
        for r in rows:
            x, y = r["pixel"]
            r["contrast_independent"] = r["independent"] / r["flat_independent"]
            for m in ("pivot", "later"):
                r[f"contrast_{m}"] = float(benches[s, m][y, x] / benches[s, "flat"][y, x])
        for k in (1, 2):
            q = [r for r in rows if r["crossing"] == k]
            if q:
                i = np.array([r["contrast_independent"] for r in q])
                out[s][f"crossing {k}"] = {"samples": len(q), "spread": float(i.std()), **{m: {"rms": float(np.sqrt(np.mean((np.array([r[f"contrast_{m}"] for r in q]) - i) ** 2))), "max": float(np.abs(np.array([r[f"contrast_{m}"] for r in q]) - i).max())} for m in ("pivot", "later")}}
        out[s]["rows"] = rows
        print(s, {k: v for k, v in out[s].items() if k != "rows"}, flush=True)
    save("lookup.json", out)


if __name__ == "__main__":
    {"probe": probe, "null": null, "access": access, "lookup": lookup}[sys.argv[1]](*sys.argv[2:])
