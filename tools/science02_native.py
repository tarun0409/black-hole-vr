"""SCIENCE-01/02: native 8K-density patches (640 x 480 of the 7680 x 3840 sphere), matched events.

render             point sampling, every method, two ladder spacings; and production sampling (shutter, 2 x 2, 32 boundary samples) for the decisive
                   later-image patches: pivot, later, later-full, two-pass and the ladder at 2 M
measure            (CPU + display pass) linear contrast and flux, edge-inclusive; displayed codes with the whole sphere's glare: the patch is set into the
                   2048-wide sphere of the same event, enlarged, so its surroundings are right to the glare's resolution; review sheets
crop               a small lossless numerical crop at the horizon with masks, weights, flat, reference and methods (compare/horizon-crop.npz)
Run: python tools/science02_native.py render"""
import json
import sys

import numpy as np

import science02_store as store
from journey04_state import L
from science01_delay import OUT, trace, visible
from science01_methods import Bench, PATH, images, load, plan

PATCHES = {"60rg": ("first image, inner disk", [3520, 1680, 640, 480]), "14rg": ("D0/D1 transition", [1920, 2920, 640, 480]), "5rg": ("second image over the shadow", [3240, 2120, 640, 480]),
           "2rg": ("horizon, second image and edges", [4040, 2380, 640, 480]), "last-frame": ("second image at the end", [2740, 2640, 640, 480])}
POINT = ("global", "pivot", "later", "later-full", "two-pass", "flat", "sky", "reference-double", "reference", "reference-half")
PRODUCTION = ("pivot", "later", "later-full", "two-pass", "flat", "reference-double")
DECISIVE = ("5rg", "2rg", "last-frame")


def render():
    for s, (_, p) in PATCHES.items():
        images(7680, "point", ",".join(POINT), s, patch=p)


def production():
    for s in DECISIVE:
        images(7680, "production", ",".join(PRODUCTION), s, patch=PATCHES[s][1])


def rays(state, patch):
    """Visible order at the four rays of every patch pixel (float64)."""
    cfg = store.config_for("")
    r0 = store.event(store.state_time(state, cfg), cfg)["radius"]
    x0, y0, w, h = patch
    out, rho = [], []
    for ox, oy in ((0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)):
        la = np.repeat((0.5 - (y0 + np.arange(h) + oy) / 3840) * np.pi, w)
        lo = np.tile(((x0 + np.arange(w) + ox) / 7680 - 0.5) * 2 * np.pi, h)
        o, v = visible(trace(r0, np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1), kmax=4, step=0.01))
        out.append((o + 1).reshape(h, w))
        rho.append(v["rho"].reshape(h, w))
    return np.stack(out), np.stack(rho)


def measure():
    from dataclasses import replace

    from PIL import Image, ImageDraw
    from journey03_present import BASE, CANDIDATES
    from science01_compare import classes, stats
    from cosmic_engine.cinema import PostProcessor
    ev, out = CANDIDATES["B"][1], {}
    pp = PostProcessor(BASE, buffer="f2")
    try:
        for s, (what, p) in PATCHES.items():
            order, rho = rays(s, p)
            pure, mixed, partial, mean, _ = classes(order, rho)
            cfg = store.config_for("")
            R = store.event(store.state_time(s, cfg), cfg)["radius"]
            for sampling, methods, refs in (("point", ("global", "pivot", "later", "later-full", "two-pass"), ("reference-half", "reference", "reference-double")), ("production", ("pivot", "later", "later-full", "two-pass"), ("reference-double",))):
                if sampling == "production" and s not in DECISIVE:
                    continue
                get = lambda m: load(s, m, 7680, sampling, p)["linear"].astype(np.float64)
                flat = get("flat") @ L
                on = flat > 1e-6 * flat.max()
                y = {m: get(m) @ L for m in (*methods, *refs)}
                ref = y[refs[0]]
                row = {"what": what, "patch": p, "reference": refs[0], "regions": {}}
                for label, q in (("disk", on), ("first image", on & (pure == 1)), ("inner second image", on & (pure == 2) & (mean < 17)), ("mixed or partial", on & (pure == 0)), ("D0/D1 blend, first image", on & (pure == 1) & (mean > 16) & (mean < 18))):
                    if q.sum() < 100:
                        continue
                    c = {m: a[q] / flat[q] for m, a in y.items()}
                    row["regions"][label] = {"pixels": int(q.sum()), "share_of_patch_light": float(flat[q].sum() / flat[on].sum()), **{m: {**stats(c[m], c[refs[0]], flat[q]), "flux_ratio": float(y[m][q].sum() / ref[q].sum()), "linear_rms_over_mean": float(np.sqrt(((y[m] - ref)[q] ** 2).mean()) / ref[q].mean())} for m in (*methods, *refs[1:])}}
                # display: the native patch inside the full 8K sphere of its own event and method (the 2,048-wide sphere, enlarged), so that glare
                # reaches it from everywhere
                sky, codes = load(s, "sky", 7680, "point", p)["linear"].astype(np.float32), {}
                x0, y0, w, h = p
                around = {m: load(s, m if m in ("global", "pivot", "later", "later-full", "two-pass") else "reference")["linear"] + load(s, "sky")["linear"] for m in (*methods, refs[0])}
                for m in (*methods, refs[0]):
                    canvas = np.stack([np.asarray(Image.fromarray(around[m][..., k]).resize((7680, 3840), Image.BILINEAR)) for k in range(3)], -1)
                    canvas[y0:y0 + h, x0:x0 + w] = get(m).astype(np.float32) + sky
                    pp.load(canvas)
                    pp.set(replace(BASE, exposure_ev=ev(R)))
                    codes[m] = pp.show()[y0:y0 + h, x0:x0 + w].copy()
                del around
                rc = codes[refs[0]].astype(np.float32)
                row["codes"] = {}
                for m in methods:
                    e = np.abs((codes[m].astype(np.float32) - rc) @ L)
                    second = on & (pure == 2) & (mean < 17)
                    g = lambda q: {"rms": float(np.sqrt((e[q] ** 2).mean())), "p99_p999": [float(v) for v in np.percentile(e[q], (99, 99.9))], "max": float(e[q].max()), "share_above_10": float((e[q] > 10).mean())}
                    row["codes"][m] = {"disk": g(on), **({"inner second image": g(second)} if second.sum() > 100 else {}), **({"first image": g(on & (pure == 1))} if (on & (pure == 1)).sum() > 100 else {})}
                out[f"{s} {sampling}"] = row
                print(f"\n{s} {sampling} ({what}) against {refs[0]}")
                for label, q in row["regions"].items():
                    print(f"   {label:26} {q['pixels']:7} px {100 * q['share_of_patch_light']:5.1f}% light  " + "  ".join(f"{m} {q[m]['rms_over_sd']:.4f}" for m in (*methods, *refs[1:])))
                print("   codes", {m: {k: (round(v["rms"], 2), round(v["share_above_10"], 4), round(v["max"])) for k, v in q.items()} for m, q in row["codes"].items()}, flush=True)
                cols = [m for m in (refs[0], "later", "later-full", "pivot", "global") if m in codes]
                low = [np.zeros_like(rc, np.uint8)] + [np.clip(8 * np.abs(codes[m].astype(int) - codes[refs[0]]), 0, 255).astype(np.uint8) for m in cols[1:]]
                im = Image.fromarray(np.concatenate([np.concatenate([codes[m] for m in cols], 1), np.concatenate(low, 1)], 0))
                dr = ImageDraw.Draw(im)
                for i, m in enumerate(cols):
                    dr.text((i * w + 8, 6), f"{s} {sampling}: {m}" if i == 0 else m, fill=(255, 255, 0))
                    dr.text((i * w + 8, h + 6), "" if i == 0 else "|difference| x 8", fill=(255, 255, 0))
                (OUT / "compare").mkdir(parents=True, exist_ok=True)
                im.save(OUT / f"compare/native-{s}-{sampling}.png")
    finally:
        pp.close()
    (OUT / "compare/native.json").write_bytes(json.dumps(out, indent=1).encode())


def crop(size=96):
    """The reviewer's crop: 96 x 96 native pixels at the horizon where first, second and mixed pixels meet, every number lossless."""
    s, p = "2rg", PATCHES["2rg"][1]
    order, rho = rays(s, p)
    from science01_compare import classes, stats
    pure, mixed, partial, mean, _ = classes(order, rho)
    second = (pure == 2) & (mean < 17)
    best = max(((int(second[b:b + size, a:a + size].sum()) * (1 if (pure[b:b + size, a:a + size] == 0).sum() > 200 else 0), a, b) for a in range(0, p[2] - size, 8) for b in range(0, p[3] - size, 8)))
    _, a, b = best
    cut = (slice(b, b + size), slice(a, a + size))
    get = lambda m: load(s, m, 7680, "point", p)["linear"][cut]
    names = ("global", "pivot", "two-pass", "later-full", "later", "reference", "reference-half", "flat", "sky")
    y = 0.5 - (p[1] + b + np.arange(size) + 0.5) / 3840
    weight = np.repeat((np.cos(y * np.pi) * (np.pi / 3840) * (2 * np.pi / 7680))[:, None], size, 1)
    arrays = {m.replace("-", "_"): get(m) for m in names}
    flat = arrays["flat"].astype(np.float64) @ L
    want = {m: stats((arrays[m].astype(np.float64) @ L / flat)[second[cut]], (arrays["reference_half"].astype(np.float64) @ L / flat)[second[cut]], (weight * flat)[second[cut]])["rms_over_sd"] for m in ("global", "pivot", "later", "later_full")} if (flat[second[cut]] > 0).all() else {}
    note = {"state": s, "top_left_8k_pixel": [p[0] + a, p[1] + b], "size": size, "luma": L.tolist(), "order": "visible crossing of the four rays (x, y offsets .25/.75), 0 none", "rho": "their radii (r_g)", "inner_second": "all four second crossings, mean radius < 17",
            "recompute": "c = (image . luma) / (flat . luma); over inner_second with weight solid_angle x (flat . luma): rms(c_method - c_reference_half) / weighted spread of c_reference_half", "expected_light_weighted": want,
            "manifest": plan(s, "later", 7680, "point", p)[0]}
    np.savez_compressed(OUT / "compare/horizon-crop.npz", order=order[:, cut[0], cut[1]].astype(np.int8), rho=rho[:, cut[0], cut[1]].astype(np.float32), inner_second=second[cut], mixed_or_partial=(mixed | partial)[cut], solid_angle=weight, **arrays, note=json.dumps(note))
    print("crop", note["top_left_8k_pixel"], int(second[cut].sum()), "second-image pixels; expected", want)


if __name__ == "__main__":
    {"render": render, "production": production, "measure": measure, "crop": crop}[sys.argv[1]](*sys.argv[2:])
