"""SCIENCE-01/01 and 02: errors of each emission-time method against the time-ordered reference, and the pictures.

geometry [STATE..]  (CPU) all four ray positions of the 2 x 2 pass, traced independently: visible order, radius, misses. SCIENCE-01/01 looked at the
                    (.25, .25) and (.75, .75) positions only and called a pixel pure when those two agreed
shares [STATE..]    luminance by crossing order and domain from the renderer itself (opacity, coverage, blends), ring-mean and actual material; their
                    sum against the whole image
linear [STATE..]    material contrast c = image / ring-mean image. rms(c_method - c_reference) / spread of c_reference, weighted by solid angle and by
                    solid angle x ring-mean light: over every disk pixel, over pure and mixed pixels, and per pure stratum (domain x order) with its
                    coverage; biases and percentiles. The whole-disk light-weighted number is SCIENCE-01/01's
display [STATE..]   (RTX 3050 display pass) presentation B on the whole sphere: 8-bit diagnostic codes (the study display, not the delivery), review sheets
Pixel classes (CPU geometry, four rays): pure order k: all four first meet the annulus at crossing k; mixed orders; partial: some rays miss.
Radially mixed: pure, but its four radii span a band edge. Reads only images whose manifest is the one expected now. Output: compare/.
Run: python tools/science01_compare.py linear"""
import json
import sys

import numpy as np

import science02_store as store
from journey04_state import L, sha
from science01_delay import OUT, directions, trace, visible
from science01_methods import load
from science01_survey import BANDS, NAMES, STATES

PATH = OUT / "compare"
OFFSETS = ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75))             # x, y of the 2 x 2 pass within a pixel
METHODS = ("global", "phase", "pivot", "orders-01", "two-pass", "later-full", "later")
ALL = (*STATES, *store.EXTRA)


def keyed(name, parameters):
    """A CPU cache that knows its inputs: state event, parameters and the tracer's source."""
    cfg = store.config_for("")
    return {"observer": store.event(store.state_time(name, cfg), cfg), "parameters": parameters, "source": sha(np.frombuffer(b"".join((store.TOOLS / f).read_bytes() for f in ("science01_delay.py", "journey01_reach.py")), np.uint8))}


def geometry(name, w=2048, step=0.02):
    """order (4, h, w): visible crossing 1.. at each ray (0: no disk), and rho."""
    key, path = json.dumps(keyed(name, [w, step, OFFSETS])), PATH / f"geometry/{name}.npz"
    if path.exists():
        with np.load(path) as d:
            if str(d["key"]) == key:
                return d["order"], d["rho"]
        print("geometry of", name, "belongs to other inputs: traced again")
    h, order, rho = w // 2, [], []
    r0 = json.loads(key)["observer"]["radius"]
    for ox, oy in OFFSETS:
        la, lo = np.repeat((0.5 - (np.arange(h) + oy) / h) * np.pi, w), np.tile(((np.arange(w) + ox) / w - 0.5) * 2 * np.pi, h)
        o, v = visible(trace(r0, np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1), kmax=4, step=step))
        order.append((o + 1).reshape(h, w).astype(np.int8))
        rho.append(v["rho"].reshape(h, w).astype(np.float32))
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, order=np.stack(order), rho=np.stack(rho), key=key)
    return np.stack(order), np.stack(rho)


def classes(order, rho):
    """Per pixel: the pure order (0 if none), 'mixed orders', 'partial', mean radius and radially mixed."""
    lo, hi = order.min(0), order.max(0)
    pure = np.where((lo == hi) & (lo > 0), lo, 0)
    edges = np.array([b for _, b in BANDS[:-1]])
    band = np.digitize(np.nan_to_num(rho, nan=0.0), edges)
    return pure, (lo > 0) & (lo != hi), (lo == 0) & (hi > 0), np.where(pure > 0, rho.mean(0), np.nan), (pure > 0) & (band.min(0) != band.max(0))


def geometry_report(*names):
    out = {}
    for n in names or ALL:
        order, rho = geometry(n)
        pure, mixed, partial, mean, radial = classes(order, rho)
        old = (order[0] == order[3]) & (order[0] == 2) & (0.5 * (rho[0] + rho[3]) < 17)
        wrong = old & ~((order[1] == 2) & (order[2] == 2))
        out[n] = {"pixels": {"disk": int((order > 0).any(0).sum()), "pure": {str(k): int((pure == k).sum()) for k in (1, 2, 3, 4)}, "mixed_orders": int(mixed.sum()), "partial": int(partial.sum()), "radially_mixed": int(radial.sum())},
                  "old_diagonal_second_image_inner": int(old.sum()), "of_which_another_ray_disagrees": int(wrong.sum())}
        print(n, out[n], flush=True)
    merge("geometry.json", out)


def merge(name, out):
    PATH.mkdir(parents=True, exist_ok=True)
    p = PATH / name
    p.write_bytes(json.dumps({**(json.loads(p.read_text()) if p.exists() else {}), **out}, indent=1).encode())


def solid_angle(w=2048):
    return directions(w, w // 2)[1].reshape(w // 2, w)


def shares(*names):
    out = {}
    sr = solid_angle()
    for n in names or ALL:
        row = {}
        for kind, method, whole in (("ring mean", "shares-flat", "flat"), ("actual material", "shares", "pivot")):
            y = load(n, method)["luminance"].astype(np.float64)                       # order, domain, h, w
            full = load(n, whole)["linear"].astype(np.float64) @ L
            s = (y * sr).sum((2, 3))
            total = (full * sr).sum()
            row[kind] = {"by_order_and_domain": (s / s.sum()).tolist(), "by_order": (s.sum(1) / s.sum()).tolist(), "second_crossing_inner_domain": float(s[1, 0] / s.sum()), "sum_over_whole": float(s.sum() / total),
                         "largest_pixel_error_over_peak": float(np.abs(y.sum((0, 1)) - full).max() / full.max())}
        out[n] = row
        a = row["actual material"]
        print(n, "orders", np.round([100 * v for v in row["ring mean"]["by_order"]], 3), "| actual", np.round([100 * v for v in a["by_order"]], 3), "| second crossing, D0:", round(100 * row["ring mean"]["second_crossing_inner_domain"], 3), round(100 * a["second_crossing_inner_domain"], 3),
              "| sum/whole", round(a["sum_over_whole"], 7), "max pixel", f"{a['largest_pixel_error_over_peak']:.1e}", flush=True)
    merge("shares.json", out)


def stats(a, ref, w):
    d, wm = a - ref, w / w.sum()
    m = (ref * wm).sum()
    sd = np.sqrt(((ref - m) ** 2 * wm).sum())
    ma = (a * wm).sum()
    sa = np.sqrt(((a - ma) ** 2 * wm).sum())
    i = np.argsort(np.abs(d))
    c = np.cumsum(wm[i])
    e = np.abs(d)[i]
    return {"rms_over_sd": float(np.sqrt((d ** 2 * wm).sum()) / sd), "correlation": float(((a - ma) * (ref - m) * wm).sum() / (sa * sd)), "mean_bias": float(ma / m - 1), "contrast_ratio": float(sa / ma / (sd / m)),
            "p50_p99_p999_over_sd": [float(np.interp(q, c, e) / sd) for q in (0.5, 0.99, 0.999)], "max_over_sd": float(e[-1] / sd), "reference_sd": float(sd)}


def available(n):
    out = []
    for m in METHODS:
        try:
            load(n, m)
            out.append(m)
        except FileNotFoundError:
            pass
    return out


def linear(*names, reference="reference"):
    out, sr = {}, solid_angle()
    for n in names or ALL:
        order, rho = geometry(n)
        pure, mixed, partial, mean, radial = classes(order, rho)
        tested = available(n)
        flat = load(n, "flat")["linear"].astype(np.float64) @ L
        on = flat > 1e-6 * flat.max()
        c = {m: np.where(on, load(n, m)["linear"].astype(np.float64) @ L / np.where(on, flat, 1), 0) for m in (*tested, reference)}
        wl = sr * flat
        both = lambda q, m: {"solid_angle": stats(c[m][q], c[reference][q], sr[q]), "light": stats(c[m][q], c[reference][q], wl[q])}
        cover = lambda q: {"pixels": int(q.sum()), "share_of_disk_solid_angle": float(sr[q].sum() / sr[on].sum()), "share_of_disk_light": float(wl[q].sum() / wl[on].sum())}
        row = {"reference": reference, "denominator": "spread of c_reference over the same pixels with the same weights", "groups": {}, "strata": {}}
        for label, q in (("whole disk", on), ("pure pixels", on & (pure > 0)), ("mixed or partial pixels", on & (pure == 0))):
            if q.sum() > 60:
                row["groups"][label] = {**cover(q), **{m: both(q, m) for m in tested}}
        for (a, b), label in zip(BANDS, NAMES):
            for k in (1, 2, 3, 4):
                q = on & (pure == k) & (mean >= a) & (mean < b)
                if q.sum() >= 60:
                    row["strata"][f"{label} order {k}"] = {**cover(q), "radially_mixed_pixels": int((q & radial).sum()), **{m: both(q, m) for m in tested}}
        row["total_light_ratio"] = {m: float((load(n, m)["linear"].astype(np.float64) @ L * sr)[on].sum() / (load(n, reference)["linear"].astype(np.float64) @ L * sr)[on].sum()) for m in tested}
        out[n] = row
        g = row["groups"]
        print(f"\n{n}: whole disk, light", {m: round(g['whole disk'][m]["light"]["rms_over_sd"], 4) for m in tested}, "| solid angle", {m: round(g['whole disk'][m]["solid_angle"]["rms_over_sd"], 4) for m in tested})
        for s, v in {**{k: g[k] for k in g if k != "whole disk"}, **row["strata"]}.items():
            print(f"   {s:24} {100 * v['share_of_disk_light']:5.1f}% light {v['pixels']:7} px  light " + " ".join(f"{m} {v[m]['light']['rms_over_sd']:.3f}" for m in tested) + "  | sr " + " ".join(f"{v[m]['solid_angle']['rms_over_sd']:.3f}" for m in tested), flush=True)
    merge("linear.json" if reference == "reference" else f"linear-{reference}.json", out)


VIEWS = {"300rg": (0, 0, 30), "190rg": (0, 0, 40), "60rg": (0, 0, 60), "40rg": (0, 0, 70), "30rg": (0, 0, 80), "20rg": (0, 0, 90), "14rg": (0, 0, 100), "8rg": (0, 0, 110), "5rg": (0, 0, 110), "4rg": (45, -20, 90), "3rg": (55, 0, 90), "2rg": (55, 0, 90),
         "1.6rg": (60, 0, 90), "1.25rg": (70, 0, 90), "0.75rg": (70, 0, 90), "last-frame": (70, 0, 90)}


def display(*names):
    from dataclasses import replace

    from PIL import Image, ImageDraw
    from journey03_present import BASE, CANDIDATES
    from cosmic_engine.cinema import PostProcessor, view
    _, ev, toe = CANDIDATES["B"]
    out, sr = {}, solid_angle()
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for n in names or ALL:
            tested = available(n)
            sky, cfg = load(n, "sky")["linear"], store.config_for("")
            flat = load(n, "flat")["linear"] @ L
            R = store.event(store.state_time(n, cfg), cfg)["radius"]
            on = flat > 1e-6 * flat.max()
            second = classes(*geometry(n))[0] == 2
            code = {}
            for m in (*tested, "reference"):
                pp.load(load(n, m)["linear"] + sky)
                pp.set(replace(BASE, exposure_ev=ev(R), toe=toe))
                code[m] = pp.show()
            ref, row = code["reference"].astype(np.float32), {}
            for m in tested:
                e = np.abs((code[m].astype(np.float32) - ref) @ L)
                group = lambda q: {"rms": float(np.sqrt((e[q] ** 2 * sr[q]).sum() / sr[q].sum())), "p99_p999": [float(v) for v in np.percentile(e[q], (99, 99.9))], "max": float(e[q].max()), "share_above_10": float(sr[q & (e > 10)].sum() / sr[q].sum())}
                row[m] = {"disk": group(on), **({"second image": group(on & second)} if (on & second).sum() > 60 else {}), "off disk rms": float(np.sqrt((e[~on] ** 2).mean()))}
            out[n] = row
            print(n, {m: (round(v["disk"]["rms"], 3), round(v["disk"]["share_above_10"], 5), round(v.get("second image", {"rms": float("nan")})["rms"], 3)) for m, v in row.items()}, flush=True)
            yaw, pitch, fov = VIEWS[n]
            cols = [m for m in ("reference", "later", "two-pass", "pivot", "global") if m in code]
            top = [view(code[m], yaw, pitch, fov=fov, size=440) for m in cols]
            bottom = [np.zeros_like(top[0])] + [np.clip(8 * np.abs(t.astype(int) - top[0]), 0, 255).astype(np.uint8) for t in top[1:]]
            sheet = Image.fromarray(np.concatenate([np.concatenate(top, 1), np.concatenate(bottom, 1)], 0))
            dr = ImageDraw.Draw(sheet)
            for i, m in enumerate(cols):
                dr.text((i * 440 + 6, 4), f"{n}  {m}" if i == 0 else m, fill=(255, 255, 0))
                dr.text((i * 440 + 6, 444), "" if i == 0 else "|difference| x 8", fill=(255, 255, 0))
            sheet.save(PATH / f"view-{n}.png")
    finally:
        pp.close()
    merge("display.json", out)


if __name__ == "__main__":
    {"geometry": geometry_report, "shares": shares, "linear": linear, "display": display}[sys.argv[1]](*sys.argv[2:])
