"""SCIENCE-01/04 sections 2 and 5: what the outer disk changes for the viewer, from the layers of tools/science04_extent.py (CPU).

Pairs: crop (C200c -> C200u: storage only), extent (C200u -> C400, O563, S563: the disk beyond 200 r_g), delay bridge (C200c -> WORKING).
Per state, with solid-angle weights (fractions of the whole sphere, light as sphere means of CIE Y in scene-linear units):
  cover          rendered (disk light > 0) and the float64 reference's sharp cover at the pixel centres (tools/science04_pixels.py)
  light          disk, sky and total; sky light lost; disk light added
  classes        by the reference's thin-disk first crossings, C200 against the larger disk:
                   shared      both first hit the same crossing below 190 r_g (the larger disk changes nothing geometrically there)
                   occulted    C200's first hit is a later crossing (or none), the larger disk's an earlier one (a later image or the sky behind
                               the outer disk); split into 'later image hidden' (C200 had disk light there) and 'sky hidden'
                   new         covered by neither in C200
  shared change  rms and mean of (X - C200) / C200 disk luminance on shared pixels at least 2 pixels from any class edge: anything here is
                 not geometry (extent-dependent profile table, normalisation, D3 filtering)
  display        final 16-bit output as 8-bit codes (/257): mean |difference|, share of the sphere over 10 codes, mean |dL*| (luminance
                 decoded with the sRGB curve: a perceptual guide, not a calibrated colour difference)
  faces          cover and sky light lost in the six 90 degree views (forward = into the hole)
Output: renders/refinements/SCIENCE-01/04/compare/extent.json and crops. Run: python tools/science04_compare.py"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science04_extent as E  # noqa: E402
import science04_pixels as P  # noqa: E402
from journey03_present import FACES, face_of  # noqa: E402

OUT = ROOT / "renders/refinements/SCIENCE-01/04/compare"
CACHE = ROOT / "renders/refinements/SCIENCE-01/04/pixels"
PAIRS = {"crop": ("C200c", "C200u"), "C400": ("C200u", "C400"), "O563": ("C200u", "O563"), "S563": ("C200u", "S563"), "delay bridge": ("C200c", "WORKING")}
OUTER = {"C200c": 200.0, "C200u": 200.0, "C400": 400.0, "O563": 563.0, "S563": 563.0, "WORKING": 200.0}


def load(name, state):
    d = np.load(E.OUT / f"{name}-{state}.npz")
    return d["disk"].astype(np.float32), d["sky"].astype(np.float32), d["final"]


def reference(state, R):
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{state}.npz"
    if f.exists():
        return np.load(f)["radii"].astype(np.float64)
    radii = P.pixel_reference(R, 2048)
    np.savez_compressed(f, radii=radii.astype(np.float32), observer_radius=R)
    return radii


def lstar(code):
    v = code / 255.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    y = lin @ E.L
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def grow(mask, n=2):
    out = mask.copy()
    for _ in range(n):
        out = out | np.roll(out, 1, 0) | np.roll(out, -1, 0) | np.roll(out, 1, 1) | np.roll(out, -1, 1)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    w = np.broadcast_to(E.solid_angle(1024), (1024, 2048))
    faces = face_of(1024, 2048)
    meta = {n: json.loads((E.OUT / f"{n}.json").read_text()) for n in E.CONTROLS if (E.OUT / f"{n}.json").exists()}
    res = {"controls": {n: {k: m[k] for k in ("digest", "changes_to_I8-DEV", "lens_disk", "two_pass_lens", "scene_flag_pass_used")} for n, m in meta.items()}, "states": {}}
    mean = lambda a: float((a * w).mean())  # noqa: E731
    for s in E.states():
        if not all(s in m["states"] for m in meta.values()):
            continue
        R = meta["C200c"]["states"][s]["observer_radius"]
        radii = reference(s, R)
        layers = {n: load(n, s) for n in meta}
        row = {"observer_radius": R, "frame": meta["C200c"]["states"][s]["frame"], "controls": {}, "pairs": {}}
        for n, (disk, sky, final) in layers.items():
            yd, ys = disk @ E.L, sky @ E.L
            o, _ = P.first_hit(radii, OUTER[n])
            row["controls"][n] = {"cover_rendered": mean(yd > 0), "cover_reference_sharp": mean(o >= 0), "mask_agreement": mean((yd > 0) == (o >= 0)),
                                  "disk_light": mean(yd), "sky_light": mean(ys), "total_light": mean(yd + ys)}
        for p, (a, b) in PAIRS.items():
            if a not in layers or b not in layers:
                continue
            (da, sa, fa), (db, sb, fb) = layers[a], layers[b]
            ya, yb, sya, syb = da @ E.L, db @ E.L, sa @ E.L, sb @ E.L
            oa, ra = P.first_hit(radii, OUTER[a])
            ob, rb = P.first_hit(radii, OUTER[b])
            shared = (oa >= 0) & (oa == ob) & (ra < 190.0)
            occ = (ob >= 0) & ((oa < 0) | (ob < oa))
            later_hidden = occ & (oa >= 0)
            sky_hidden = occ & (oa < 0)
            core = shared & ~grow(~shared) & (ya > 0)
            rel = (yb[core] - ya[core]) / ya[core]
            ca, cb = fa.astype(np.float64) / 257.0, fb.astype(np.float64) / 257.0
            dcode = np.abs(ca - cb).max(-1)
            row["pairs"][p] = {
                "classes": {"shared": mean(shared), "later_image_hidden": mean(later_hidden), "sky_hidden": mean(sky_hidden)},
                "sky_light_lost": mean(sya - syb), "disk_light_added": mean(yb - ya), "total_light_change": mean(yb + syb - ya - sya),
                "light_of_hidden_later_images_in_a": mean(ya * later_hidden), "sky_light_behind_new_cover_in_a": mean(sya * sky_hidden),
                "shared_change": {"pixels": int(core.sum()), "mean_rel": float(np.average(rel, weights=w[core])) if core.any() else None,
                                  "rms_rel": float(np.sqrt(np.average(rel ** 2, weights=w[core]))) if core.any() else None,
                                  "p99_abs_rel": float(np.percentile(np.abs(rel), 99)) if core.any() else None},
                "display": {"mean_abs_code": mean(dcode), "over_10_codes": mean(dcode > 10), "over_3_codes": mean(dcode > 3),
                            "mean_abs_dLstar": mean(np.abs(lstar(ca) - lstar(cb)))},
                "faces": {f: {"cover_change": float(((yb > 0).astype(float) - (ya > 0)) [faces == k].dot(w[faces == k]) / w[faces == k].sum()),
                              "sky_light_lost": float(((sya - syb) * w)[faces == k].sum() / w[faces == k].sum()),
                              "sky_light_a": float((sya * w)[faces == k].sum() / w[faces == k].sum()),
                              "over_10_codes": float(((dcode > 10) * w)[faces == k].sum() / w[faces == k].sum())} for k, f in enumerate(FACES)}}
        res["states"][s] = row
        o = row["pairs"].get("O563", {})
        print(s, round(R, 3), {n: round(100 * v["cover_rendered"], 2) for n, v in row["controls"].items()},
              "O563:", o and {"sky lost": round(o["sky_light_lost"], 6), "classes": {k: round(100 * v, 3) for k, v in o["classes"].items()},
                              "shared rms": o["shared_change"]["rms_rel"] and round(o["shared_change"]["rms_rel"], 5), ">10 codes": round(100 * o["display"]["over_10_codes"], 2)}, flush=True)
        (OUT / "extent.json").write_text(json.dumps(res, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
