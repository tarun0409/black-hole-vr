"""SCIENCE-01/03 section 2: what the live path does per frame. python tools/science03_live.py MODE [WIDTH] [NAMES...] -> live/MODE-WIDTH.json

For each stored frame (and one exposure that straddles 60 r_g, which no stored frame does): material generations, compact copies, cache hits and
bindings; whether the boundary loop asks for exactly the base field times, in order; what each boundary sample uses (its own camera, observer and
residual lookback, its parent's fields); samples per pixel inside and outside the flag. The frame is first rendered untraced: the trace must not
change it, and warm frames are what the film is made of."""
import json
import sys

import numpy as np

from journey04_state import save_json
from science03_state import OUT, Trace, brackets, clocks, config, observe, renderer, shot

NAMES = ("far-190rg", "outside-60rg", "inside-60rg", "before-eight", "first-eight", "first-sixteen", "horizon", "last")


def events(names):
    frames, crossing = brackets()
    return {**{n: float(frames[n]) for n in names}, "straddles-60rg": crossing["60"], "straddles-60rg-late": crossing["60"] + 0.15}


def describe(tr, meta):
    base = [s for s, _ in tr.scenes if s[0] == "base"]
    edge = [s for s, _ in tr.scenes if s[0] == "boundary"]
    n, spatial = meta["temporal_samples"], 4
    parents = [base[spatial * k][1] for k in range(n)]
    m = len(edge) // spatial // n
    times = [s["disk_time"] for s in meta["sample_states"]]
    c, fall, tl = clocks()
    dur = 0.5 / c.fps
    centre = 0.5 * (meta["sample_film_seconds"][0] + meta["sample_film_seconds"][-1])
    sub = [centre + ((i + 0.5) / (n * m) - 0.5) * dur for i in range(n * m)]
    tau = [tl.proper_time_at(t, fall) for t in sub]
    from science03_state import Trace as T
    at = {k: i for i, k in enumerate(T.UNIFORMS)}
    radius = [s[2][at["observer_radius"]] for s in edge[::spatial]]
    slices = [s[2][at["disk_delay_slice"]][0] for s in edge[::spatial]]
    want = [t - 4 * edge[spatial * i][1][1] / c.material_clock_scale for i, t in enumerate(tau)]
    later = [s[2][at["disk_delay_later_slice"]] for s in edge[::spatial] if s[1][0] is not None]
    later_want = [t - 4 * edge[spatial * i][1][0] / c.material_clock_scale for i, t in enumerate(tau) if edge[spatial * i][1][0] is not None]
    return {"counts": tr.counts, "base_samples": len(base), "boundary_samples": len(edge), "bands_per_base_pass": sorted({q for (s, q) in tr.scenes if s[0] == "base"}),
            "second_map_active_base_times": sum(p[0] is not None for p in parents), "distinct_parent_fields": len(set(parents)),
            "boundary_revisits_the_parents_in_order": [s[1] for s in edge[::spatial]] == [p for p in parents for _ in range(m)], "fields_constant_within_a_sample": all(len({s[1] for s in edge[spatial * i:spatial * (i + 1)]}) == 1 for i in range(n * m)),
            "generator_clock_matches_the_frame": times == sorted(times),
            "boundary_radius_is_its_own": float(np.abs(np.array(radius) / np.array([fall.radius_at_time(t) for t in tau]) - 1).max()),
            "boundary_residual_slice_error_M": float(np.abs(np.array(slices) - want).max()), "boundary_later_slice_error_M": float(np.abs(np.array(later) - later_want).max()) if later else None,
            "copy_weights": {repr(w): tr.copies.count(w) for w in sorted(set(tr.copies))}, "samples_per_pixel": {"outside the flag": len(base), "inside": len(edge)}}


def main(mode, width="1024", *names):
    r = renderer(config(mode, int(width)) if mode != "pivot" else config("separate", int(width), delay="pivot"))
    out = {"digest": r.config.digest(), "mode": mode, "frames": {}}
    try:
        for name, k in events(names or NAMES).items():
            plain = observe(r, k)
            observe(r, k + 1)                                                       # another frame between: the traced one starts from foreign fields
            tr = Trace(r)
            try:
                traced = observe(r, k)
            finally:
                tr.close()
            t, _ = r.exposure_times(k / 60, shot())
            meta = {"temporal_samples": len(t), "sample_film_seconds": t, "sample_states": [r.state(x) for x in t]}
            d = describe(tr, meta)
            d.update(frame=k, radius=plain["observer_radius"], temporal_samples=len(t), trace_changes_nothing=plain == traced, flag=plain["flag"], flagged_fraction=plain["flagged_fraction"], linear=plain["linear_rgba32f"], order_head=tr.order[:40])
            out["frames"][name] = d
            print(mode, name, round(k, 2), len(t), {q: d[q] for q in ("counts", "boundary_revisits_the_parents_in_order", "trace_changes_nothing", "second_map_active_base_times", "boundary_residual_slice_error_M", "boundary_later_slice_error_M", "boundary_radius_is_its_own", "copy_weights")}, flush=True)
    finally:
        r.close()
    save_json(OUT / "live" / f"{mode}-{width}.json", out)


if __name__ == "__main__":
    main(*sys.argv[1:])
