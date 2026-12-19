"""SCIENCE-01/06 analysis of the RTX display replay (tools/science06/replay06.py output) and the prepared CPU maps.

Reads the replay folder (results.json and STATE-rgb16.npz) and the map folder (STATE.npz, manifest.json), and writes analysis.json,
regions.csv and matched views. Independent of the runner: the RGB16 and map packings are undone here with separate code, the display
metrics are recomputed from the unpacked RGB16 and compared with the runner's, and the regional and directional splits are new.

  directions  top-down equirectangular, 2048 x 1024: longitude ((i + 0.5) / 2048 - 0.5) 2 pi, latitude (0.5 - (j + 0.5) / 1024) pi;
              forward +z, right +x, up +y (the conventions of cosmic_engine.cinema.view).
  weights     per-pixel solid angle, proportional to cos(latitude), summing to one over the sphere.
  regions     six cube faces by the dominant component (front, back, left, right, up, down) and the 100 x 100 degree forward square of
              the preview (|x/z|, |y/z| <= tan 50 degrees, z > 0).
  metrics     d = max over channels of |a - b| in RGB16 units; over_k = solid-angle fraction with d > 257 k; mean and max in codes (d/257).
Usage: python tools/science06_analysis.py REPLAY_DIR MAP_DIR OUT_DIR
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
STATES = ("14rg", "8rg", "5rg", "horizon", "last")
KINDS = ("plane", "es", "volume")
PAIRS = (("volume", "plane"), ("es", "plane"), ("volume", "es"), ("plane", "original"))
FACES = ("front", "back", "left", "right", "up", "down")
LUMA = np.array([0.2126, 0.7152, 0.0722])
H, W = 1024, 2048


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 23), b""):
            h.update(block)
    return h.hexdigest()


def _undo(planes, channels):
    """(2, C, H, W) little-endian byte planes of left-differenced 16-bit words -> (H, W, C) words."""
    if planes.dtype != np.uint8 or planes.shape != (2, channels, H, W):
        raise ValueError("unexpected packing %s %s" % (planes.dtype, planes.shape))
    words = planes[0].astype(np.uint32) | (planes[1].astype(np.uint32) << 8)
    words = np.cumsum(words, axis=2) & 0xFFFF
    return np.moveaxis(words.astype(np.uint16), 0, -1)


def pack_rgb16(frame):
    """Inverse of _undo for (H, W, 3) uint16: the runner's lossless layout."""
    d = np.moveaxis(frame, -1, 0).astype(np.int64)
    d[:, :, 1:] = d[:, :, 1:] - d[:, :, :-1]
    d &= 0xFFFF
    return np.stack([(d & 0xFF).astype(np.uint8), (d >> 8).astype(np.uint8)])


def unpack_rgb16(path):
    with np.load(path, allow_pickle=False) as z:
        return {k: _undo(z[k], 3) for k in z.files}


def unpack_map(path):
    """Prepared CPU map: binary16 linear sRGB (calibrated) and coverage -> float32 (H, W, 4)."""
    with np.load(path, allow_pickle=False) as z:
        return {k: _undo(z[k], 4).view(np.float16).astype(np.float32) for k in z.files}


def directions():
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * math.pi
    lat = (0.5 - (np.arange(H) + 0.5) / H) * math.pi
    lon, lat = np.meshgrid(lon, lat)
    return np.stack([np.sin(lon) * np.cos(lat), np.sin(lat), np.cos(lon) * np.cos(lat)], -1)


def pixel_weights():
    w = np.cos((0.5 - (np.arange(H) + 0.5) / H) * math.pi)
    return np.repeat((w / (w.sum() * W))[:, None], W, axis=1)


def regions(d=None):
    d = directions() if d is None else d
    a = np.abs(d)
    k = a.argmax(-1)
    s = np.take_along_axis(d, k[..., None], -1)[..., 0] > 0
    out = {"front": (k == 2) & s, "back": (k == 2) & ~s, "right": (k == 0) & s, "left": (k == 0) & ~s, "up": (k == 1) & s, "down": (k == 1) & ~s}
    t = math.tan(math.radians(50))
    z = np.maximum(d[..., 2], 1e-12)
    out["forward100"] = (d[..., 2] > 0) & (np.abs(d[..., 0]) <= t * z) & (np.abs(d[..., 1]) <= t * z)
    return out


def code_difference(a, b):
    return np.max(np.abs(a.astype(np.int32) - b.astype(np.int32)), axis=-1)


def metrics(a, b, w):
    d = code_difference(a, b)
    return {**{"over_%d" % k: float((w * (d > 257 * k)).sum()) for k in (1, 3, 10)}, "mean": float((w * d).sum() / 257), "max": float(d.max() / 257)}


def regional(a, b, w, masks):
    """Per region: its solid angle, the share of the sphere's over-k area that lies in it, and the fraction of the region over k."""
    d = code_difference(a, b)
    out = {}
    for name, m in masks.items():
        area = float(w[m].sum())
        row = {"solid_angle": area}
        for k in (1, 3, 10):
            over = w * (d > 257 * k)
            tot = float(over.sum())
            row["share_over_%d" % k] = float(over[m].sum() / tot) if tot else 0.0
            row["within_over_%d" % k] = float(over[m].sum() / area) if area else 0.0
        row["mean_codes"] = float((w * d)[m].sum() / area / 257) if area else 0.0
        out[name] = row
    return out


def heat(d):
    """Code difference -> 8-bit RGB on a logarithmic ramp: 0.5 code dark, 1 blue, 3 teal, 10 yellow, 100+ white."""
    x = np.clip(np.log10(np.maximum(d / 257.0, 1e-3)) + 0.3, 0, 2.3) / 2.3
    stops = np.array([[0, 0, 0], [30, 60, 160], [20, 150, 150], [240, 210, 40], [255, 255, 255]], float)
    pos = np.array([0, 0.13, 0.34, 0.57, 1.0])
    out = np.stack([np.interp(x, pos, stops[:, c]) for c in range(3)], -1)
    return np.round(out).astype(np.uint8)


VIEWS = (("front", 0, 0), ("left", -90, 0), ("right", 90, 0), ("back", 180, 0), ("up", 0, 90), ("down", 0, -90))


def sheet(images, rows, cols, label, out):
    from PIL import Image, ImageDraw
    s = next(iter(images.values())).shape[0]
    pad, top = 4, 18
    canvas = Image.new("RGB", (90 + cols.__len__() * (s + pad), top + 16 + len(rows) * (s + pad)), (16, 16, 16))
    dr = ImageDraw.Draw(canvas)
    dr.text((4, 2), label, fill=(230, 230, 230))
    for j, c in enumerate(cols):
        dr.text((90 + j * (s + pad) + 4, top), c, fill=(200, 200, 200))
    for i, r in enumerate(rows):
        dr.text((4, top + 16 + i * (s + pad) + s // 2), r, fill=(200, 200, 200))
        for j, c in enumerate(cols):
            canvas.paste(Image.fromarray(images[(r, c)]), (90 + j * (s + pad), top + 16 + i * (s + pad)))
    canvas.save(out)


def main(replay, maps, out):
    sys.path[:0] = [str(ROOT)]
    from cosmic_engine.cinema import view
    replay, maps, out = Path(replay), Path(maps), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    res = json.loads((replay / "results.json").read_text(encoding="utf-8"))
    manifest = json.loads((maps / "manifest.json").read_text(encoding="utf-8"))
    w, masks = pixel_weights(), regions()
    report = {"replay": str(replay.name), "renderer": res.get("renderer"), "driver": res.get("driver"), "weights_sum": float(w.sum()),
              "region_solid_angles": {k: float(w[m].sum()) for k, m in masks.items()}, "states": {}}
    rows = []
    for label in STATES:
        frames = unpack_rgb16(replay / (label + "-rgb16.npz"))
        with np.load(replay / (label + "-rgb16.npz"), allow_pickle=False) as z:
            lossless = all(np.array_equal(pack_rgb16(frames[k]), z[k]) for k in z.files)
        st = res["states"][label]
        rec = {"lossless_repack": bool(lossless), "frames": sorted(frames), "metrics": {}, "runner_agreement": {}, "regions": {}}
        for a, b in PAIRS:
            m = metrics(frames[a], frames[b], w)
            key = a + "_vs_" + b
            rec["metrics"][key] = m
            runner = st["matched_plane_vs_original"] if key == "plane_vs_original" else st["matched"][key]
            rec["runner_agreement"][key] = max(abs(m[k] - runner[k]) for k in m)
            rec["regions"][key] = regional(frames[a], frames[b], w, masks)
            for reg, r in rec["regions"][key].items():
                rows.append([label, key, reg, r["solid_angle"], r["share_over_1"], r["share_over_10"], r["within_over_1"], r["within_over_3"],
                             r["within_over_10"], r["mean_codes"]])
        # linear-light directional split of the calibrated disk luminance change (CPU maps, before sky, glare and display)
        cpu = unpack_map(maps / (label + ".npz"))
        if sha256(maps / (label + ".npz")) != manifest["states"][label]["sha256"]:
            raise RuntimeError("map hash mismatch " + label)
        lin = {}
        for a, b in PAIRS[:3]:
            dy = np.abs((cpu[a][..., :3] - cpu[b][..., :3]) @ LUMA) * w
            tot = float(dy.sum())
            base_y = float((w * (cpu["plane"][..., :3] @ LUMA)).sum())
            lin[a + "_vs_" + b] = {"abs_dY_over_plane_Y": tot / base_y, **{"share_" + k: float(dy[m].sum() / tot) for k, m in masks.items()}}
        rec["linear_split"] = lin
        rec["cover"] = {k: {"mean": float((w * cpu[k][..., 3]).sum()), **{reg: float((w * cpu[k][..., 3])[m].sum()) for reg, m in masks.items()}} for k in KINDS}
        report["states"][label] = rec
        # matched views (8-bit from the RGB16 >> 8, as the runner's PNGs) and code-difference heat maps
        if label in ("last", "5rg", "14rg", "horizon"):
            imgs = {}
            for kind in ("original",) + KINDS:
                u8 = (frames[kind] >> 8).astype(np.uint8)
                for name, yaw, pitch in VIEWS:
                    imgs[(kind, name)] = view(u8, yaw, pitch, fov=100, size=320)
            for a, b in PAIRS[:3]:
                hm = heat(code_difference(frames[a], frames[b]).astype(float))
                for name, yaw, pitch in VIEWS:
                    imgs[(a + "-" + b, name)] = view(hm, yaw, pitch, fov=100, size=320)
            sheet(imgs, ["original", "plane", "es", "volume", "volume-plane", "es-plane", "volume-es"], [v[0] for v in VIEWS],
                  "SCIENCE-01/06 %s (R = %.4f, frame %d): RTX display, matched CPU disk; heat: max-channel code difference, log (1 blue, 3 teal, 10 yellow, 100 white)"
                  % (label, st["R"], st["frame"]), out / ("views-" + label + ".png"))
    with open(out / "regions.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10", "mean_codes"])
        c.writerows(rows)
    z = replay.with_suffix(".zip")
    if z.exists():
        with zipfile.ZipFile(z) as zz:
            names = zz.namelist()
            report["zip"] = {"name": z.name, "entries": len(names), "crc_ok": zz.testzip() is None, "sha256": sha256(z),
                             "matches_folder": sorted(n for n in names if n != "manifest.json") == sorted(p.name for p in replay.iterdir())}
    (out / "analysis.json").write_text(json.dumps(report, indent=1, allow_nan=False), encoding="utf-8")
    return report


if __name__ == "__main__":
    r = main(*sys.argv[1:4])
    for s, v in r["states"].items():
        print(s, "lossless", v["lossless_repack"], "runner agreement", max(v["runner_agreement"].values()),
              "forward100 share of volume-plane over 10: %.4f" % v["regions"]["volume_vs_plane"]["forward100"]["share_over_10"])
    print(r.get("zip"))
