"""SCIENCE-01/01: errors of each emission-time method against the reference, and the pictures.

linear [STATE..]   (CPU) material contrast c = image / ring-mean image, weighted by solid angle and by light, per domain and crossing order:
                   rms(c_method - c_reference) / spread of c_reference, correlation, outliers, mean bias; with the pixels below 90 % one order left out
                   of the strata (they mix images) and counted
display [STATE..]  (RTX 3050 display pass) presentation B on disk + 0.5 sky: 8-bit code errors over the disk, and review pictures at normal
                   brightness with residuals on one fixed scale (8 grey levels per code)
Reads methods/<state>.npz. Output: compare/. Run: python tools/science01_compare.py linear"""
import json
import sys

import numpy as np

from journey04_state import L
from science01_delay import OUT, directions, trace, visible
from science01_methods import METHODS, PATH as METHOD_PATH
from science01_survey import BANDS, NAMES, STATES, observer

PATH = OUT / "compare"
TESTED = METHODS[:-1]


def geometry(name, w=2048):
    """Order, radius and lookback at the four corners' quarter points of every pixel: a pixel belongs to a stratum only if they agree."""
    path = PATH / f"geometry-{name}.npz"
    if path.exists():
        with np.load(path) as d:
            return d["order"], d["rho"], d["w"]
    h = w // 2
    order = rho = None
    for oy, ox in ((0.25, 0.25), (0.75, 0.75)):
        la, lo = (0.5 - (np.arange(h) + oy) / h) * np.pi, ((np.arange(w) + ox) / w - 0.5) * 2 * np.pi
        la, lo = np.repeat(la, w), np.tile(lo, h)
        o, v = visible(trace(observer(name), np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1), kmax=3, step=0.025))
        order, rho = (o, v["rho"]) if order is None else (np.where(order == o, o, -2), 0.5 * (rho + v["rho"]))
    PATH.mkdir(parents=True, exist_ok=True)
    sr = directions(w, h)[1].reshape(h, w)
    np.savez(path, order=order.reshape(h, w).astype(np.int8), rho=rho.reshape(h, w).astype(np.float32), w=sr)
    return order.reshape(h, w), rho.reshape(h, w), sr


def stats(a, ref, w):
    d, wm = a - ref, w / w.sum()
    m = (ref * wm).sum()
    sd = np.sqrt(((ref - m) ** 2 * wm).sum())
    ma = (a * wm).sum()
    sa = np.sqrt(((a - ma) ** 2 * wm).sum())
    i = np.argsort(np.abs(d))
    c = np.cumsum(wm[i])
    return {"rms_over_sd": float(np.sqrt((d ** 2 * wm).sum()) / sd), "correlation": float(((a - ma) * (ref - m) * wm).sum() / (sa * sd)), "mean_bias": float(ma / m - 1), "contrast_ratio": float(sa / ma / (sd / m)),
            "p99_abs_over_sd": float(np.interp(0.99, c, np.abs(d)[i]) / sd), "reference_sd": float(sd)}


def linear(*names):
    out = {}
    for n in names or STATES:
        order, rho, sr = geometry(n)
        with np.load(METHOD_PATH / f"{n}.npz") as d:
            tested = (*TESTED, *(("orders",) if "orders" in d.files else ()))
            im = {m: d[m].astype(np.float64) @ L for m in (*tested, "reference")}
            flat = d["flat"].astype(np.float64) @ L
            info = json.loads(str(d["info"]))
        on = (flat > 1e-6 * flat.max())
        row = {"info": info, "disk_pixels": int(on.sum()), "mixed_order_share_of_light": float((flat * sr)[on & (order < 0)].sum() / (flat * sr)[on].sum()), "all": {}, "strata": {}}
        c = {m: np.where(on, a / np.where(on, flat, 1), 0) for m, a in im.items()}
        for m in tested:
            row["all"][m] = {"solid_angle": stats(c[m][on], c["reference"][on], sr[on]), "light": stats(c[m][on], c["reference"][on], (sr * flat)[on]),
                             "total_light_ratio": float((im[m] * sr)[on].sum() / (im["reference"] * sr)[on].sum())}
        for (a, b), label in zip(BANDS, NAMES):
            for k in range(3):
                q = on & (order == k) & (rho >= a) & (rho < b)
                if q.sum() >= 60:
                    row["strata"][f"{label} order {k + 1}"] = {"pixels": int(q.sum()), "share_of_light": float((flat * sr)[q].sum() / (flat * sr)[on].sum()), **{m: stats(c[m][q], c["reference"][q], sr[q]) for m in tested}}
        out[n] = row
        print(f"\n{n}: light-weighted rms/sd", {m: round(v["light"]["rms_over_sd"], 3) for m, v in row["all"].items()}, "solid angle", {m: round(v["solid_angle"]["rms_over_sd"], 3) for m, v in row["all"].items()}, "mixed", round(row["mixed_order_share_of_light"], 3))
        for s, v in row["strata"].items():
            print(f"   {s:22} {100 * v['share_of_light']:5.1f}% light  " + "  ".join(f"{m} {v[m]['rms_over_sd']:.3f} (r {v[m]['correlation']:+.2f})" for m in tested), flush=True)
    PATH.mkdir(parents=True, exist_ok=True)
    path = PATH / "linear.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    path.write_bytes(json.dumps({**old, **out}, indent=1).encode())


VIEWS = {"300rg": (0, 0, 30), "190rg": (0, 0, 40), "60rg": (0, 0, 60), "30rg": (0, 0, 80), "14rg": (0, 0, 100), "5rg": (0, 0, 110), "3rg": (55, 0, 90), "2rg": (55, 0, 90), "1.25rg": (70, 0, 90), "0.75rg": (70, 0, 90), "last-frame": (70, 0, 90)}


def display(*names):
    from dataclasses import replace

    from PIL import Image, ImageDraw
    from journey03_present import BASE, CANDIDATES
    from cosmic_engine.cinema import PostProcessor, view
    _, ev, toe = CANDIDATES["B"]
    out = {}
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for n in names or STATES:
            with np.load(METHOD_PATH / f"{n}.npz") as d:
                im, sky = {m: d[m] for m in METHODS}, d["sky"]
                flat = d["flat"] @ L
            R = observer(n)
            on = flat > 1e-6 * flat.max()
            sr = directions(2048, 1024)[1].reshape(1024, 2048)
            code = {}
            for m in METHODS:
                pp.load(im[m] + sky)
                pp.set(replace(BASE, exposure_ev=ev(R), toe=toe))
                code[m] = pp.show()
            ref = code["reference"].astype(np.float32)
            row = {}
            for m in TESTED:
                e = np.abs((code[m].astype(np.float32) - ref) @ L)
                row[m] = {"rms_codes_disk": float(np.sqrt((e[on] ** 2 * sr[on]).sum() / sr[on].sum())), "p99_codes_disk": float(np.percentile(e[on], 99)), "max_codes": float(e.max()), "share_of_disk_above_10_codes": float(sr[on & (e > 10)].sum() / sr[on].sum()),
                          "rms_codes_off_disk": float(np.sqrt((e[~on] ** 2).mean()))}
            out[n] = row
            print(n, {m: (round(v["rms_codes_disk"], 2), round(v["p99_codes_disk"], 1), round(v["share_of_disk_above_10_codes"], 4)) for m, v in row.items()}, flush=True)
            yaw, pitch, fov = VIEWS[n]
            top = [view(code[m], yaw, pitch, fov=fov, size=440) for m in ("reference", "pivot", "phase", "global")]
            bottom = [np.full_like(top[0], 0)] + [np.clip(8 * np.abs(t.astype(int) - top[0]), 0, 255).astype(np.uint8) for t in top[1:]]
            sheet = Image.fromarray(np.concatenate([np.concatenate(top, 1), np.concatenate(bottom, 1)], 0))
            dr = ImageDraw.Draw(sheet)
            for i, label in enumerate((f"{n}  time-ordered reference", "pivoted slices", "phase only", "global slice (I8)")):
                dr.text((i * 440 + 6, 4), label, fill=(255, 255, 0))
                dr.text((i * 440 + 6, 444), "" if i == 0 else "|difference| x 8", fill=(255, 255, 0))
            sheet.save(PATH / f"view-{n}.png")
    finally:
        pp.close()
    (PATH / "display.json").write_bytes(json.dumps(out, indent=1).encode())


if __name__ == "__main__":
    {"linear": linear, "display": display}[sys.argv[1]](*sys.argv[2:])
