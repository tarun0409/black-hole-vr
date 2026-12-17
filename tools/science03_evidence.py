"""SCIENCE-01/03 section 1 (CPU): corrections to what SCIENCE-01/02 said, from its own stored images, which are read and not changed.

primary   the inner disk's first image under pivot and later: the change of the two error scores, the direct difference of the two images, and where
          it comes from. A pixel counts as first-image when its four ray centres all meet the disk at crossing 1; the renderer integrates each
          ray's whole footprint, so the renderer's own luminance by crossing order (shares.npz) says whether a later image reaches into it
clock     the fitted median and the applied schedule; the continuous rate of the applied material time and its value on both sides of 60 and 30
          r_g, analytically and by differences; the rate that the fields of a frame actually show (held within a stratum)
light     second-image light of each rendering, with its denominator and what recombination leaves over. `later` needs `render` first
render    (RTX 3050) the later renderer's luminance by crossing order at the horizon, last frame, 5 and 14 r_g
Output: evidence/*.json. python tools/science03_evidence.py primary"""
import json
import math
import sys

import numpy as np

from journey04_state import L, save_json, sha
from science01_compare import classes, solid_angle
from science03_state import OUT, ROOT

OLD = ROOT / "renders/refinements/SCIENCE-01/02"
PATH = OUT / "evidence"
STATES = ("300rg", "190rg", "60rg", "40rg", "30rg", "20rg", "14rg", "8rg", "5rg", "4rg", "3rg", "2rg", "1.6rg", "1.25rg", "0.75rg")


def stored(state, method):
    """Arrays of a delivered /02 image, after its own manifest's hashes have been checked."""
    with np.load(OLD / "methods/2048" / state / f"{method}.npz") as d:
        m = json.loads(str(d["manifest"]))
        a = {k: d[k] for k in d.files if k != "manifest"}
    assert all(sha(a[k]) == v for k, v in m["arrays_sha256"].items()) and m["config"]["disk_delay"] in ("pivot", "later", "later-full", "")
    return a


def spread(x, w):
    m = (x * w).sum() / w.sum()
    return math.sqrt(((x - m) ** 2 * w).sum() / w.sum())


def primary():
    out, sr = {}, solid_angle()
    for n in STATES:
        with np.load(OLD / f"compare/geometry/{n}.npz") as d:
            order, rho = d["order"], d["rho"]
        pure, _, _, mean, _ = classes(order, rho)
        flat, piv, lat, ref = (stored(n, m)["linear"].astype(np.float64) @ L for m in ("flat", "pivot", "later", "reference"))
        raw = (stored(n, "pivot")["linear"] != stored(n, "later")["linear"]).any(-1)
        y = stored(n, "shares")["luminance"].astype(np.float64)                          # order, domain: the pivot renderer's own split
        on = flat > 1e-6 * flat.max()
        q = on & (pure == 1) & (mean >= 6) & (mean < 17)
        if q.sum() < 60:
            continue
        c = lambda a: a[q] / flat[q]
        later_part, total = y[1:, 0].sum(0)[q], y.sum((0, 1))[q]
        row = {"pixels": int(q.sum()), "pixels_that_differ": int(raw[q].sum()), "pixels_with_light_of_a_later_inner_image": int((later_part > 0).sum()),
               "differ_without_such_light": int((raw[q] & ~(later_part > 0)).sum()), "share_of_this_group's_light_from_later_inner_images": float((later_part * sr[q]).sum() / (total * sr[q]).sum())}
        touched = np.zeros(q.shape, bool)                                                 # a neighbour (8) has a ray centre on another crossing or off the disk
        other = (order != 1).any(0)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                touched |= np.roll(np.roll(other, dy, 0), dx, 1)
        row["differing_pixels_beside_another_crossing_or_the_rim"] = int((raw & q & touched).sum())
        row["differing_pixels_by_mean_radius"] = {k: int((raw & q & (mean >= a) & (mean < b)).sum()) for k, a, b in (("6-7", 6, 7), ("7-16", 7, 16), ("16-17 (D0/D1 overlap)", 16, 17))}
        for label, w in (("light", (sr * flat)[q]), ("solid_angle", sr[q])):
            sd = spread(c(ref), w)
            rms = lambda d: math.sqrt((d ** 2 * w).sum() / w.sum()) / sd
            row[label] = {"pivot": rms(c(piv) - c(ref)), "later": rms(c(lat) - c(ref)), "change_of_score": rms(c(lat) - c(ref)) - rms(c(piv) - c(ref)), "direct_difference_later_pivot": rms(c(lat) - c(piv))}
        ys, xs = np.nonzero(q & raw)
        if len(ys):
            d = np.abs(lat - piv)[ys, xs] / flat[ys, xs]
            worst = []
            for i in np.argsort(-d)[:2]:
                yy, xx = ys[i], xs[i]
                worst.append({"pixel_xy": [int(xx), int(yy)], "contrast_pivot_later_reference": [float(v[yy, xx] / flat[yy, xx]) for v in (piv, lat, ref)], "ray_radii": [float(v) for v in rho[:, yy, xx]], "ray_orders": order[:, yy, xx].tolist(),
                              "orders_of_3x3_neighbours": np.unique(order[:, max(yy - 1, 0):yy + 2, max(xx - 1, 0):xx + 2]).tolist(), "light_by_order": (y[:, :, yy, xx].sum(1) / y[:, :, yy, xx].sum()).tolist(), "light_of_second_crossing_D0": float(y[1, 0, yy, xx] / y[:, :, yy, xx].sum())})
            row["worst"] = worst
            row["median_difference_where_different"] = float(np.median(d))
        out[n] = row
        print(n, {k: v for k, v in row.items() if k != "worst"}, "\n   worst", row.get("worst"), flush=True)
    save_json(PATH / "primary.json", out)


def schedule(r):
    """(fitted median, applied D_l, dD_l/dr) at r, from the stored coefficients; the derivative is analytic."""
    from cosmic_engine import disk_delay as DD
    C = np.polynomial.chebyshev
    a, b = math.log(2.75), math.log(302.0)
    x = lambda q: (2 * math.log(q + 2) - a - b) / (b - a)
    slope = lambda c, q: float(C.chebval(x(q), C.chebder(c))) * 2 / (b - a) / (q + 2)
    fit, first = float(C.chebval(x(r), DD.LATER)), float(DD.pivot(r)[0])
    dfirst = slope(DD.PIVOT[0], r) if r > DD.HOLD else 0.0
    width = math.log(DD.LATER_FROM / DD.LATER_FULL)
    u = min(max(math.log(DD.LATER_FROM / r) / width, 0.0), 1.0)
    s, ds = u * u * (3 - 2 * u), (6 * u * (1 - u)) * (-1 / (r * width))
    return fit, first + s * (fit - first), dfirst + s * (slope(DD.LATER, r) - dfirst) + ds * (fit - first), s


def clock():
    from cosmic_engine.disk_delay import later
    from science03_state import brackets, clocks
    rate = lambda r: 1 + math.sqrt(2 / r) * schedule(r)[2]
    r = np.exp(np.linspace(math.log(0.75), math.log(300), 400001))
    v = np.array([rate(q) for q in r])
    i = int(v.argmin())
    lo, hi = r[i - 1], r[i + 1]                                                        # refine the minimum
    for _ in range(60):
        a, b = lo + (hi - lo) * 0.382, lo + (hi - lo) * 0.618
        lo, hi = (lo, b) if rate(a) < rate(b) else (a, hi)
    out = {"rate": "1 + sqrt(2/r) dD_l/dr: material time per observer proper time, continuous target", "minimum": {"rate": rate(lo), "radius": lo}, "maximum": {"rate": float(v.max()), "radius": float(r[v.argmax()])},
           "fitted_and_applied_M": {f"{q:g}": {"fitted median": schedule(q)[0], "applied": schedule(q)[1], "smoothstep": schedule(q)[3], "rate": rate(q)} for q in (300, 60, 55, 50, 45, 40, 35, 30, 20, 14, 8, 5, 2, 0.75)},
           "applied_equals_the_engine": max(abs(schedule(q)[1] - later(q)) for q in r[::400]), "joins": {}}
    for q in (60.0, 30.0):
        e = 1e-4
        out["joins"][f"{q:g}"] = {"value_jump_M": later(q + 1e-9) - later(q - 1e-9), "rate_outside": rate(q + 1e-9), "rate_inside": rate(q - 1e-9), "rate_outside_by_differences": 1 + math.sqrt(2 / q) * (later(q + e) - later(q)) / e, "rate_inside_by_differences": 1 + math.sqrt(2 / q) * (later(q) - later(q - e)) / e}
    # what the frames hold: one field per base sample, kept for its boundary samples
    c, fall, tl = clocks()
    held = {}
    names, _ = brackets()
    for n in ("far-190rg", "outside-60rg", "inside-60rg", "inside-30rg", "mid-14rg", "before-eight", "first-eight", "first-sixteen", "horizon", "last"):
        k = names[n]
        radius = fall.radius_at_time(tl.proper_time_at(k / 60, fall))
        m = 16 if k >= names["first-sixteen"] else 8 if k >= names["first-eight"] else 4
        base = [k / 60 + ((i + 0.5) / m - 0.5) / 120 for i in range(m)]
        base = [t - max(0.0, base[-1] + 0.5 / m / 120 - 450.0) for t in base] if k == 26999 else base
        tau = np.array([tl.proper_time_at(t, fall) for t in base])
        T = np.array([x - later(fall.radius_at_time(x)) for x in tau])
        half = (tau[1] - tau[0]) / 2
        held[n] = {"frame": k, "radius": radius, "base_samples": m, "observer_step_M": float(tau[1] - tau[0]), "material_step_M": float(T[1] - T[0]), "rate_between_held_fields": [float((np.diff(T) / np.diff(tau)).min()), float((np.diff(T) / np.diff(tau)).max())],
                   "continuous_rate": rate(radius), "largest_age_error_within_a_stratum_M": float(half * abs(rate(radius))), "rate_inside_a_stratum": 0.0}
    out["held_fields"] = held
    save_json(PATH / "clock.json", out)
    print(json.dumps(out, indent=1))


LIGHT = ("14rg", "5rg", "2rg", "last-frame")


def render():
    """Luminance by crossing order and domain of the later renderer, one exposure time and 2 x 2 rays as in /02, at 2048 x 1024."""
    import science01_methods as M
    import science02_store as S
    out, sr = {}, solid_angle()
    b = M.Bench(2048, mode="later")
    try:
        for n in LIGHT:
            t, d = S.state_time(n, b.s.cfg), b.base
            whole = b.linear(t) @ L.astype(np.float64)
            parts = np.zeros((4, 4))
            total = np.zeros(whole.shape)
            for o in (1, 2, 3, 4):
                for k in range(4):
                    d.image, d.left = 10 + o, tuple(0.0 if q == k else -1.0 for q in range(4))
                    y = b.linear(t) @ L.astype(np.float64)
                    total += y
                    parts[o - 1, k] = (y * sr).sum()
            d.image, d.left = 0, (0.0,) * 4
            x = float((whole * sr).sum())
            out[n] = {"by_order_of_captured": (parts.sum(1) / parts.sum()).tolist(), "second_crossing_inner_domain_of_captured": float(parts[1, 0] / parts.sum()), "captured_orders_1_to_4_over_whole": float(parts.sum() / x),
                      "largest_pixel_residual_over_peak": float(np.abs(total - whole).max() / whole.max()), "by_order_and_domain_of_whole": (parts / x).tolist()}
            print(n, out[n], flush=True)
    finally:
        b.close()
    save_json(PATH / "later-shares.json", out)


def light():
    """One table: ring-mean, pivot material and later material, each over its own captured orders 1 to 4."""
    old, new = json.loads((OLD / "compare/shares.json").read_text()), json.loads((PATH / "later-shares.json").read_text())
    out = {}
    for n in LIGHT:
        out[n] = {"denominator": "that rendering's own light in crossing orders 1 to 4, solid angle weighted, 2048 x 1024, one exposure time"}
        for label, k in (("ring mean", "ring mean"), ("pivot material", "actual material")):
            v = old[n][k]
            out[n][label] = {"second_crossing": v["by_order"][1], "of_which_D0": v["second_crossing_inner_domain"], "captured_over_whole": v["sum_over_whole"], "largest_pixel_residual_over_peak": v["largest_pixel_error_over_peak"]}
        v = new[n]
        out[n]["later material"] = {"second_crossing": v["by_order_of_captured"][1], "of_which_D0": v["second_crossing_inner_domain_of_captured"], "captured_over_whole": v["captured_orders_1_to_4_over_whole"], "largest_pixel_residual_over_peak": v["largest_pixel_residual_over_peak"]}
        print(n, json.dumps(out[n], indent=1))
    save_json(PATH / "light.json", out)


if __name__ == "__main__":
    {k: globals()[k] for k in ("primary", "clock", "render", "light")}[sys.argv[1]](*sys.argv[2:])
