"""JOURNEY-01/04 section 5: the ending by viewing geometry, on schedule B.

geometry  (CPU) the captured cone's half-angle at every stored frame of the last 45 s, and its cover of: circular cones of 88 and 100 degrees,
          rectangular pinhole views of 90 x 90, 100 x 90 (horizontal x vertical), 100 x 100 and the preview's own forward rectangle (74 degrees
          vertical, 16:9, so 106.5 horizontal). A rectangle is dark only when the half-angle reaches its corner, atan(hypot(tan H/2, tan V/2)).
          Pixel fractions are of the flat view; solid-angle fractions of the sphere it shows. The small shadow at 300 r_g is checked
          against the analytic cap, not by sampling.
frames    (RTX 3050) production frames every second from 6:45 to the last stored frame, and at exactly 2, 1.5, 1.25, 1 and 0.75 r_g
light     (CPU) fractions above 5, 10 and 16 codes (glare included) for each view direction and size; the times where the lit area of the forward
          view falls through 5% and 1%, bracketed by the sampled frames; the storyboard
Three things are kept apart: critical-curve geometry (directions that come from the hole), source visibility (any light, glare included) and display
thresholds. None is a headset measurement. Output: renders/refinements/JOURNEY-01/04/ending/. Run: ... geometry|frames|light"""
import json
import math
import sys

import numpy as np
from PIL import Image, ImageDraw

from journey04_state import L, OUT, Study, save_json

PATH = OUT / "ending"
VIEWS = {"90x90": (90.0, 90.0), "100x90": (100.0, 90.0), "100x100": (100.0, 100.0), "preview 106.5x74": (2 * math.degrees(math.atan(math.tan(math.radians(37)) * 16 / 9)), 74.0)}
CONES = (88.0, 100.0)
RADII = {"2rg": 2.0, "1.5rg": 1.5, "1.25rg": 1.25, "1rg": 1.0, "0.75rg": 0.75}
SECONDS = (405, 407, 410, 413, *range(415, 450))
TURNS = {"forward": 0, "left 45": -45, "right 45": 45, "left 90": -90, "right 90": 90, "rear": 180}


def dark_half(r):
    import lens01_reference as ref
    return 180.0 - math.degrees(math.acos(ref.critical_cosine(float(r), True)))


def corner(h, v):
    return math.degrees(math.atan(math.hypot(math.tan(math.radians(h / 2)), math.tan(math.radians(v / 2)))))


def flat(h, v, n=801):
    """Angle from the view's centre and solid-angle weight of every pixel of an n x n' pinhole view."""
    tx, ty = math.tan(math.radians(h / 2)), math.tan(math.radians(v / 2))
    m = int(round(n * ty / tx))
    x = ((np.arange(n) + 0.5) / n * 2 - 1) * tx
    y = ((np.arange(m) + 0.5) / m * 2 - 1) * ty
    q = np.hypot(x[None], y[:, None])
    return np.degrees(np.arctan(q)), (1 + q * q) ** -1.5


def outside_pixels(h, v, alpha):
    """Exact-ish share of flat pixels outside a centred cone, by columns (no pixel grid)."""
    tx, ty, rad = math.tan(math.radians(h / 2)), math.tan(math.radians(v / 2)), math.tan(math.radians(min(alpha, 89.9)))
    x = (np.arange(200000) + 0.5) / 200000 * tx
    inside = np.minimum(np.sqrt(np.maximum(rad * rad - x * x, 0)), ty).mean() / ty
    return float(1 - inside)


def geometry():
    from journey04_clock import timeline
    tl, _, c = timeline()
    k = np.arange(405 * 60, 27000)
    t = k / 60
    r = np.array([tl.radius_at(x) for x in t])
    half = np.array([dark_half(x) for x in r])
    end = dark_half(0.75)
    out = {"frames": [int(k[0]), int(k[-1])], "every_frame": {"frame": k.tolist(), "radius": r.round(6).tolist(), "dark_half_angle_deg": half.round(5).tolist()}, "endpoint_half_angle_deg": end, "last_frame_half_angle_deg": float(half[-1]), "cones": {}, "views": {},
           "journey03_definition": "its '100 degree view' and '88 degree view' were dark when the half-angle reached 50 and 44 degrees: circular cones, equivalently the central horizontal span, not a rectangle"}
    first = lambda a: "before 405 s" if half[0] >= a else (float(np.interp(a, half, t)) if half[-1] >= a else None)
    for cone in CONES:
        x = first(cone / 2)
        out["cones"][f"{cone:g}"] = {"fully_dark_from_s": x, "seconds_to_the_end": None if x is None else 450 - x, "dark_share_of_cone_solid_angle": {f"{q:g}": float(min(1, (1 - math.cos(math.radians(np.interp(q, t, half)))) / (1 - math.cos(math.radians(cone / 2))))) for q in (405, 416.25, 420, 430, 440, 449.98)}}
    for name, (h, v) in VIEWS.items():
        ang, w = flat(h, v)
        rows = {}
        for R in (2.0, 1.5, 1.25, 1.0, 0.75):
            a = dark_half(R)
            rows[f"{R:g}"] = {"pixels_outside_cone": outside_pixels(h, v, a), "solid_angle_outside_cone": float(w[ang > a].sum() / w.sum())}
        out["views"][name] = {"horizontal_deg": h, "vertical_deg": v, "projection": "pinhole (flat)", "corner_deg": corner(h, v), "central_row_dark_from_s": first(h / 2), "central_column_dark_from_s": first(v / 2), "fully_dark_from_s": first(corner(h, v)),
                              "fully_dark_at_the_endpoint": end >= corner(h, v), "by_radius": rows}
        print(name, {q: (round(x, 3) if isinstance(x, float) else x) for q, x in out["views"][name].items() if q != "by_radius"}, {a: round(b["pixels_outside_cone"] * 100, 2) for a, b in rows.items()}, flush=True)
    print("cones", {a: (round(b["fully_dark_from_s"], 2), round(b["seconds_to_the_end"], 2)) for a, b in out["cones"].items()}, "end", round(end, 3))
    # the small shadow far away: analytic cap against what a coarse survey can resolve
    out["small_shadow"] = {}
    for R in (300.0, 150.0, 60.0, 14.0):
        a, ring = dark_half(R), math.degrees(math.acos(1 - 1 / 360))          # its 360 rings of equal solid angle: the innermost one
        cap = (1 - math.cos(math.radians(a))) / 2
        out["small_shadow"][f"{R:g}"] = {"half_angle_deg": a, "analytic_share_of_sphere": cap, "journey03_survey_innermost_ring_deg": ring, "journey03_survey": "unresolved: no ray inside the cap" if ring > a else "resolved"}
        print(R, out["small_shadow"][f"{R:g}"])
    save_json(PATH / "geometry.json", out)


def frames():
    PATH.mkdir(parents=True, exist_ok=True)
    recs = {}
    with Study("crop") as s:
        todo = [(f"t{x}", float(x)) for x in SECONDS] + [("last", s.last_frame / 60)] + [(n, s.at_radius(R)["t"]) for n, R in RADII.items()]
        for n, t in todo:
            img, meta = s.eight(t)
            Image.fromarray(img).save(PATH / f"frame-{n}.png")
            rec = s.record(t, meta)
            recs[n] = {k: rec[k] for k in ("t", "frame", "radius", "digest", "field_time_after_frame", "temporal_samples", "exposure_ev", "exposure_shift_s")}
            print(n, round(t, 3), round(rec["radius"], 4), flush=True)
            save_json(PATH / "frames.json", recs)


def rect(img, yaw, h, v, width):
    """view() takes the vertical field of view and the aspect ratio."""
    from cosmic_engine.cinema import view
    aspect = math.tan(math.radians(h / 2)) / math.tan(math.radians(v / 2))
    return view(img, yaw, 0, fov=v, size=int(round(width / aspect)), aspect=aspect)


def light():
    recs = json.loads((PATH / "frames.json").read_text())
    res, series = {}, {}
    open_img = lambda n: np.asarray(Image.open(PATH / f"frame-{n}.png"))
    for n in RADII:
        img = open_img(n)
        for direction, yaw in TURNS.items():
            for name in ("90x90", "100x100"):
                h, v = VIEWS[name]
                y = rect(img, yaw, h, v, 800).astype(np.float32) @ L
                tx, ty = math.tan(math.radians(h / 2)), math.tan(math.radians(v / 2))
                q = np.hypot(((np.arange(y.shape[1]) + 0.5) / y.shape[1] * 2 - 1)[None] * tx, ((np.arange(y.shape[0]) + 0.5) / y.shape[0] * 2 - 1)[:, None] * ty)
                w = (1 + q * q) ** -1.5
                res.setdefault(n, {}).setdefault(direction, {})[name] = {"pixels_above": {str(c): float((y > c).mean()) for c in (5, 10, 16)}, "solid_angle_above": {str(c): float(((y > c) * w).sum() / w.sum()) for c in (5, 10, 16)}, "mean_code": float(y.mean())}
        print(n, {d: [round(100 * x) for x in q["90x90"]["pixels_above"].values()] for d, q in res[n].items()}, flush=True)
    order = sorted((v["t"], n) for n, v in recs.items())
    for name, (h, v) in VIEWS.items():
        for c in (5, 10, 16):
            f = np.array([(rect(open_img(n), 0, h, v, 400).astype(np.float32) @ L > c).mean() for _, n in order])
            t = np.array([x for x, _ in order])
            row = {"t": t.tolist(), "lit_share": f.tolist(), "crossings": {}}
            for level in (0.05, 0.01):
                below = np.nonzero(f < level)[0]
                i = int(below[0]) if len(below) and (f[below[0]:] < level).all() else None
                row["crossings"][f"{100 * level:g}%"] = None if not i else {"between_s": [float(t[i - 1]), float(t[i])], "interpolated_s": float(t[i - 1] + (f[i - 1] - level) / (f[i - 1] - f[i]) * (t[i] - t[i - 1]))}
            series[f"{name} above {c}"] = row
            print(name, c, row["crossings"], "last", round(float(f[-1]), 4), flush=True)
    save_json(PATH / "light.json", {"matched_frames": res, "forward_over_time": series, "note": "codes of the 8-bit display value, glare included; lit shares are of flat pixels in forward_over_time"})
    # storyboard: real schedule times, forward and one lateral view in step
    rows = []
    notes = {410: "possible viewing invitation (review note only)"}
    for x in (405, 410, 415, 420, 423, 426, 430, 434, 438, 442, 446, "last"):
        n = x if x == "last" else f"t{x}"
        img, rec = open_img(n), recs[n]
        a, b = rect(img, 0, 100, 90, 460), rect(img, 55, 100, 90, 460)
        pano = np.asarray(Image.fromarray(img).resize((2 * a.shape[0], a.shape[0]), Image.LANCZOS))
        row = Image.fromarray(np.concatenate([a, b, pano], 1))
        d = ImageDraw.Draw(row)
        stamp = f"{int(rec['t']) // 60}:{rec['t'] % 60:05.2f}  frame {rec['frame']:.0f}  r = {rec['radius']:.3f} r_g  dark half-angle {dark_half(rec['radius']):.1f}"
        d.text((6, 4), stamp + "   forward 100 x 90", fill=(255, 255, 0))
        d.text((a.shape[1] + 6, 4), "55 deg to the right, 100 x 90", fill=(255, 255, 0))
        if x in notes:
            d.text((6, 20), notes[x], fill=(0, 255, 255))
        rows.append(np.asarray(row))
    half = len(rows) // 2
    Image.fromarray(np.concatenate([np.concatenate(rows[:half], 0), np.concatenate(rows[half:], 0)], 1)).save(PATH / "storyboard-ending.png")


if __name__ == "__main__":
    {"geometry": geometry, "frames": frames, "light": light}[sys.argv[1]]()
