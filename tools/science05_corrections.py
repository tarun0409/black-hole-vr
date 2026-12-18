"""SCIENCE-01/05 section 1: the review's corrections to the SCIENCE-01/04 analysis, computed from /04's own stored results (CPU; no rendering).

estimators  The film averages of the extent comparison two ways, from compare/extent.json and timeline.csv (27,000 stored frames):
              mean_of_fractions   each state's fractional change, interpolated linearly in ln(observer radius) at every frame, averaged per frame
                                  (/04's method; held at the nearest surveyed radius beyond the ends)
              ratio_of_integrals  the absolute change and the baseline each interpolated the same way, summed over the frames, then divided
              nearest_state       each frame takes the state nearest in film time (a check of the interpolation)
            The crop pair is measured against C200c, every extent pair against C200u. Also the opening's offset of the sky light lost by the disk
            light added.
s563        The direct O563 -> S563 comparison (only the shading of the outer cover differs) from the stored 2K layers, each file first checked
            against /04's local-files inventory (SHA-256).
native      The native-crop statistics recomputed from the stored RGB16 crops (inventory-checked), full 16 bits; the 2K -> 8K window mapping
            corrected from x4 to x3.75 (2048 -> 7680 on both axes); normalised and angular bounds of each window; 16-bit PNG copies.
Run: python tools/science05_corrections.py -> renders/refinements/SCIENCE-01/05/corrections/"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
S04 = ROOT / "renders/refinements/SCIENCE-01/04"
OUT = ROOT / "renders/refinements/SCIENCE-01/05/corrections"
BASE = {"crop": "C200c", "C400": "C200u", "O563": "C200u", "S563": "C200u", "delay bridge": "C200c"}


def inventory():
    import zipfile
    with zipfile.ZipFile(S04 / "independent-review.zip") as z:
        return {e["file"]: e for e in json.loads(z.read("local-files.json"))}


def verified(rel, inv):
    p = S04 / rel
    h = hashlib.sha256()
    with p.open("rb") as f:
        while b := f.read(1 << 23):
            h.update(b)
    if h.hexdigest() != inv[rel]["sha256"]:
        raise RuntimeError(f"{rel}: not the file /04 measured")
    return p


def timeline():
    rows = list(csv.DictReader((S04 / "timeline.csv").open()))
    return np.array([float(r["t_s"]) for r in rows]), np.array([float(r["observer_radius_rg"]) for r in rows])


def interp(radii, values, r):
    x, v = np.log(np.asarray(radii)), np.asarray(values, float)
    o = np.argsort(x)
    return np.interp(np.log(r), x[o], v[o])


def nearest(times, values, t):
    times, values = np.asarray(times), np.asarray(values, float)
    return values[np.abs(t[:, None] - times[None, :]).argmin(1)]


def estimators():
    t, r = timeline()
    ext = json.loads((S04 / "compare/extent.json").read_text())
    states = ext["states"]
    R = [v["observer_radius"] for v in states.values()]
    T = [v["frame"] / 60.0 for v in states.values()]
    out = {"frames": int(r.size), "states": list(states), "pairs": {}}
    for p, base in BASE.items():
        if not all(p in v["pairs"] for v in states.values()):
            continue
        rows = {s: v["pairs"][p] for s, v in states.items()}
        sky = np.array([v["controls"][base]["sky_light"] for v in states.values()])
        tot = np.array([v["controls"][base]["total_light"] for v in states.values()])
        dsky = -np.array([rows[s]["sky_light_lost"] for s in states])
        dtot = np.array([rows[s]["total_light_change"] for s in states])
        disk_add = np.array([rows[s]["disk_light_added"] for s in states])
        area = np.array([rows[s]["display"]["over_10_codes"] for s in states])
        e = {"baseline": base,
             "over_10_codes": {"mean_of_states_interpolated": float(interp(R, area, r).mean()), "nearest_state": float(nearest(T, area, t).mean())},
             "sky_change": {"mean_of_fractions": float(interp(R, dsky / sky, r).mean()), "ratio_of_integrals": float(interp(R, dsky, r).sum() / interp(R, sky, r).sum()),
                            "nearest_mean_of_fractions": float(nearest(T, dsky / sky, t).mean()), "nearest_ratio_of_integrals": float(nearest(T, dsky, t).sum() / nearest(T, sky, t).sum())},
             "total_change": {"mean_of_fractions": float(interp(R, dtot / tot, r).mean()), "ratio_of_integrals": float(interp(R, dtot, r).sum() / interp(R, tot, r).sum()),
                              "nearest_mean_of_fractions": float(nearest(T, dtot / tot, t).mean()), "nearest_ratio_of_integrals": float(nearest(T, dtot, t).sum() / nearest(T, tot, t).sum())},
             "opening": {"sky_light_lost": float(-dsky[0]), "disk_light_added": float(disk_add[0]), "offset_share": float(disk_add[0] / -dsky[0]) if dsky[0] else None,
                         "disk_added_over_base_disk": float(disk_add[0] / states["opening-300rg"]["controls"][base]["disk_light"]),
                         "total_change_share": float(dtot[0] / tot[0])}}
        out["pairs"][p] = e
    return out


def lstar(code):
    v = code / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    y = lin @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def s563(inv):
    import science04_extent as E
    from journey03_present import FACES, face_of
    w = np.broadcast_to(E.solid_angle(1024), (1024, 2048))
    faces = face_of(1024, 2048)
    mean = lambda a: float((a * w).mean())  # noqa: E731
    ext = json.loads((S04 / "compare/extent.json").read_text())
    t, r = timeline()
    out = {"pair": "O563 -> S563 (outer cover shaded with its mean response from 200-260 instead of 400-486 r_g)", "states": {}}
    for s, v in ext["states"].items():
        a, b = (np.load(verified(f"extent/{n}-{s}.npz", inv)) for n in ("O563", "S563"))
        ya, yb = a["disk"].astype(np.float64) @ E.L, b["disk"].astype(np.float64) @ E.L
        sa, sb = a["sky"].astype(np.float64) @ E.L, b["sky"].astype(np.float64) @ E.L
        ca, cb = a["final"].astype(np.float64) / 257.0, b["final"].astype(np.float64) / 257.0
        d = np.abs(ca - cb).max(-1)
        out["states"][s] = {"observer_radius": v["observer_radius"], "cover_change": mean((yb > 0).astype(float) - (ya > 0)),
                            "disk_light_change_share": mean(yb - ya) / mean(ya), "sky_light_change_share": mean(sb - sa) / mean(sa),
                            "over_3_codes": mean(d > 3), "over_10_codes": mean(d > 10), "max_code": float(d.max()), "mean_abs_dLstar": mean(np.abs(lstar(ca) - lstar(cb))),
                            "faces_over_10_codes": {f: float(((d > 10) * w)[faces == k].sum() / w[faces == k].sum()) for k, f in enumerate(FACES)}}
    R = [v["observer_radius"] for v in out["states"].values()]
    out["film_mean_over_10_codes"] = float(interp(R, [v["over_10_codes"] for v in out["states"].values()], r).mean())
    out["film_mean_over_3_codes"] = float(interp(R, [v["over_3_codes"] for v in out["states"].values()], r).mean())
    return out


def native(inv):
    import science04_extent as E
    from cosmic_engine.media import write_png
    folder = OUT / "native16"
    folder.mkdir(parents=True, exist_ok=True)
    W2, H2, W8, H8 = 2048, 1024, 7680, 3840
    out = {"scale": {"x": W8 / W2, "y": H8 / H2}, "old_scale_used": 4, "states": {}}
    for s in ("opening-300rg", "150rg", "horizon"):
        a, b = (np.load(verified(f"extent/{n}-{s}.npz", inv))["final"].astype(np.float64) / 257.0 for n in ("C200u", "O563"))
        dd = (np.abs(a - b).max(-1) > 10).astype(np.float64)
        c = np.cumsum(np.cumsum(np.pad(dd, ((1, 0), (1, 0))), 0), 1)
        h, w = 120, 160
        win = c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]
        y, x = (int(v) for v in np.unravel_index(np.argmax(win), win.shape))
        old = (4 * x, 4 * y, 640, 480)
        new = (round(3.75 * x, 2), round(3.75 * y, 2), 600, 450)
        bounds = lambda x0, y0, ww, hh: {"normalised": [x0 / W8, y0 / H8, (x0 + ww) / W8, (y0 + hh) / H8],  # noqa: E731
                                         "longitude_deg": [(x0 / W8 - 0.5) * 360, ((x0 + ww) / W8 - 0.5) * 360],
                                         "latitude_deg": [(0.5 - y0 / H8) * 180, (0.5 - (y0 + hh) / H8) * 180]}
        rec = {"window_2k": [x, y, 160, 120], "old_8k_window_used (example)": {"pixels": list(old), **bounds(*old)},
               "2k_window_mapped_at_3.75": {"pixels": list(new), **bounds(*new)}, "pairs": {}}
        crops = {n: np.load(verified(f"native/{n}-{s}-crop16.npy", inv)) for n in ("C200c", "C200u", "O563")}
        for n, arr in crops.items():
            write_png(folder / f"{n}-{s}-16bit.png", arr)
            rec.setdefault("crops", {})[n] = {"file": f"native16/{n}-{s}-16bit.png", "format": "RGB16 PNG, the stored final frame's own values",
                                             "sha256_of_array": hashlib.sha256(np.ascontiguousarray(arr).tobytes()).hexdigest(), "shape": list(arr.shape), "dtype": str(arr.dtype)}
        for p, (na, nb) in {"crop": ("C200c", "C200u"), "O563": ("C200u", "O563")}.items():
            da = np.abs(crops[na].astype(np.float64) - crops[nb].astype(np.float64)).max(-1) / 257.0
            hb = np.abs((crops[na] >> 8).astype(int) - (crops[nb] >> 8).astype(int)).max(-1)
            rec["pairs"][p] = {"pixels": int(da.size), "over_10_codes_16bit": float((da > 10).mean()), "over_3_codes_16bit": float((da > 3).mean()),
                               "max_code_16bit": float(da.max()), "pixels_differing_16bit": int((da > 0).sum()),
                               "over_10_codes_high_byte_only": float((hb > 10).mean()), "pixels_differing_high_byte": int((hb > 0).sum())}
        out["states"][s] = rec
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    inv = inventory()
    res = {"estimators": estimators(), "s563_direct": s563(inv), "native": native(inv)}
    (OUT / "corrections.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    e = res["estimators"]["pairs"]
    print(json.dumps({p: {k: v for k, v in d.items() if k != "baseline"} for p, d in e.items()}, indent=1))
    print("S563 direct film over 10:", res["s563_direct"]["film_mean_over_10_codes"])
    print(json.dumps({s: v["pairs"] for s, v in res["native"]["states"].items()}, indent=1))


if __name__ == "__main__":
    main()
