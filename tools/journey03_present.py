"""JOURNEY-01/03 sections 8-12: sky gain, authored exposure and a shadow curve judged over the whole sphere (RTX 3050 display pass on
stored C200 layers, tools/journey03_layers.py: disk + gain x sky). The I6 R1 architecture is kept in every candidate.

Candidates (sky gain is fixed within each; exposure is one number for the whole sphere, a function of the observer's radius only):
  A  gain 1.0,  -0.9 EV everywhere (accepted)
  B  gain 0.5,  journey.exposure_path: +0.1 EV at 300 r_g, -0.4 from 30 to 6 r_g, -0.9 at 1 r_g
  C  gain 0.25, +1.1 to -0.9 EV (the JOURNEY-01/02 candidate)
  D  B with the shadow exponent toe = TOE below 2% of display white (zero stays zero; a presentation choice, not light)
  E  the physical hierarchy: the sky 1e-13 of the cinematic one relative to the disk, -0.9 EV (in practice: no sky)
Per state: six 90 degree views (forward = infall direction, rear, left, right, zenith, nadir) and the whole sphere, solid-angle weighted:
mean code, code percentiles, share below the near-black codes 5 / 10 / 16 split into lit directions (scene luminance > 0) and truly
dark ones, stars (local maxima 5 / 10 / 20 codes above the surrounding median), their contrast, diffuse-sky structure (spread of 64-pixel
block medians), disk codes and clipped share, the part of the disk darker than the Milky Way it hides, and the brightest code in
light-free directions (the shadow, compact glare included).
Code thresholds are display diagnostics, not a measurement of what a headset shows (I11).
Run: python tools/journey03_present.py sweep|compare"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import journey03_layers  # noqa: E402,F401  (candidates, states and the layers folder)
import journey02_layers as J2  # noqa: E402
from cosmic_engine.cinema import LOOKS, PostProcessor, view  # noqa: E402
from cosmic_engine.journey import authored_exposure, exposure_path  # noqa: E402

OUT = ROOT / "renders/refinements/JOURNEY-01/03/present"
BASE, L = LOOKS["I6"], J2.L
TOE = 0.75
STATES = ("300rg", "150rg", "60rg", "30rg", "14rg", "photon-sphere", "horizon", "interior-1.5rg", "interior-1rg", "end-0.75rg")
FACES = {"forward": (0, 0), "rear": (180, 0), "left": (-90, 0), "right": (90, 0), "zenith": (0, 90), "nadir": (0, -90)}
CANDIDATES = {
    "A": (1.0, lambda r: -0.9, 1.0), "B": (0.5, exposure_path, 1.0), "C": (0.25, authored_exposure, 1.0),
    "D": (0.5, exposure_path, TOE), "E": (1e-13, lambda r: -0.9, 1.0)}
LABEL = {"A": "A sky x1, -0.9 EV", "B": "B sky x0.5, authored", "C": "C sky x0.25, authored", "D": "D = B + shadow curve", "E": "E physical hierarchy"}


def face_of(h, w):
    """Index of the 90 degree view that contains each equirectangular pixel (forward, rear, left, right, zenith, nadir)."""
    lat = (0.5 - (np.arange(h) + 0.5) / h) * math.pi
    lon = ((np.arange(w) + 0.5) / w - 0.5) * 2 * math.pi
    x, y, z = np.cos(lat)[:, None] * np.sin(lon), np.broadcast_to(np.sin(lat)[:, None], (h, w)), np.cos(lat)[:, None] * np.cos(lon)
    return np.argmax(np.stack([z, -z, -x, x, y, -y]), 0)


def stars(y, sky, t):
    """Local maxima of the 5 x 5 neighbourhood that rise t codes above its median, in directions without disk."""
    pad = np.pad(y, 2, mode="wrap")
    best = np.ones(y.shape, bool)
    ring = []
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            n = pad[2 + dy:2 + dy + y.shape[0], 2 + dx:2 + dx + y.shape[1]]
            best &= y >= n
            if max(abs(dy), abs(dx)) == 2:
                ring.append(n)
    cand = best & sky & (y > min(t))
    idx = np.nonzero(cand)
    med = np.median(np.stack([n[idx] for n in ring]), 0)
    rise = y[idx] - med
    return idx, rise


def measure(img, disk, sky, gain, faces, w):
    y = img.astype(np.float32) @ L
    hit = disk @ L > 0
    lit = (disk + gain * sky) @ L > 0
    out = {}
    idx, rise = stars(y, ~hit, (5, 10, 20))
    b = 64
    H, W = y.shape[0] // b, y.shape[1] // b
    blk = lambda a: a[:H * b, :W * b].reshape(H, b, W, b).transpose(0, 2, 1, 3).reshape(H, W, -1)
    med, free = np.median(blk(y), -1), ~blk(hit | ~lit).any(-1)
    bface = blk(faces)[..., b * b // 2 + b // 2]
    for k, name in enumerate((*FACES, "sphere")):
        m = faces == k if k < 6 else np.ones_like(hit)
        W_ = w[m].sum()
        r = {"mean_code": float((y * w)[m].sum() / W_), "p10_p50_p90": [float(v) for v in np.percentile(y[m][::7], (10, 50, 90))],
             "unlit_fraction": float(w[m & ~lit].sum() / W_)}
        for t in (5, 10, 16):
            r[f"lit_below_{t}"] = float(w[m & lit & (y < t)].sum() / W_)
        on = m[idx]
        for t in (5, 10, 20):
            r[f"stars_{t}"] = int((on & (rise > t)).sum())
        keep = on & (rise > 10)
        r["star_rise_median"] = float(np.median(rise[keep])) if keep.any() else None
        f = free & ((bface == k) if k < 6 else True)
        r["diffuse_sky_codes_p10_p90"] = [float(v) for v in np.percentile(med[f], (10, 90))] if f.sum() > 4 else None
        out[name] = r
    if hit.any():
        out["disk_codes_p5_p50_p95"] = [float(v) for v in np.percentile(y[hit][::5], (5, 50, 95))]
        out["disk_clipped"] = float(w[hit & (img.max(-1) > 250)].sum() / w[hit].sum())
        ys = sky @ L * gain
        f2 = ~blk(hit).any(-1)
        milky = np.percentile(np.median(blk(ys), -1)[f2], 95) if f2.sum() > 10 else 0.0
        out["disk_darker_than_hidden_milky_way"] = float(w[hit & (disk @ L < milky)].sum() / w[hit].sum())
    out["brightest_code_in_light_free_directions"] = float(y[~lit].max()) if (~lit).any() else None
    out["interior_of_shadow_code_p99"] = float(np.percentile(y[~lit], 99)) if (~lit).any() else None
    return out


def show(pp, disk, sky, cand, r):
    gain, ev, toe = cand
    pp.load(disk + gain * sky)
    pp.set(replace(BASE, exposure_ev=ev(r), toe=toe))
    return pp.show()


def strip(img, label, size=200):
    tiles = []
    for name, (yaw, pitch) in FACES.items():
        im = Image.fromarray(view(img, yaw, pitch, fov=90, size=size))
        ImageDraw.Draw(im).text((4, 2), name if name != "forward" else label, fill=(255, 255, 0))
        tiles.append(np.asarray(im))
    return np.concatenate(tiles, 1)


def radius(s):
    return J2.STATES[s]


def sweep():
    """Disk highlight and surrounding sky against the near exposure, to choose B's: gain 0.5, I6."""
    w = np.broadcast_to(J2.solid_angle(2048), (2048, 4096))
    faces, res = face_of(2048, 4096), {}
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for s in ("30rg", "14rg", "photon-sphere", "horizon", "interior-1rg"):
            disk, sky = J2.load("C200", s)
            for gain, ev in ((1.0, -0.9), (0.5, -0.9), (0.5, -0.4), (0.5, 0.1), (0.25, -0.9), (0.25, 0.1)):
                m = measure(show(pp, disk, sky, (gain, lambda r: ev, 1.0), radius(s)), disk, sky, gain, faces, w)
                res[f"{s} g{gain} {ev:+.1f}"] = m
                print(f"{s:14} gain {gain:4} {ev:+.1f} EV: disk codes {[round(v) for v in m['disk_codes_p5_p50_p95']]} clipped {100*m['disk_clipped']:.2f}% | rear mean {m['rear']['mean_code']:.1f} below10 {100*m['rear']['lit_below_10']:.0f}% stars {m['rear']['stars_10']}", flush=True)
    finally:
        pp.close()
    (OUT / "sweep.json").write_bytes(json.dumps(res, indent=1).encode())


def compare():
    w = np.broadcast_to(J2.solid_angle(2048), (2048, 4096))
    faces, res, sheets = face_of(2048, 4096), {}, {}
    pp = PostProcessor(BASE, buffer="f4")
    try:
        for s in STATES:
            disk, sky = J2.load("C200", s)
            rows = []
            for c, cand in CANDIDATES.items():
                img = show(pp, disk, sky, cand, radius(s))
                m = res.setdefault(s, {})[c] = {"exposure_ev": cand[1](radius(s)), **measure(img, disk, sky, cand[0], faces, w)}
                rows.append(strip(img, f"{s} {LABEL[c]}"))
                q = m["sphere"]
                print(f"{s:14} {c}: " + " ".join(f"{n[:4]} {m[n]['mean_code']:.0f}/{100*m[n]['lit_below_10']:.0f}%/{m[n]['stars_10']}" for n in FACES)
                      + f" | disk {[round(v) for v in m.get('disk_codes_p5_p50_p95', [])]} clip {100*m.get('disk_clipped', 0):.2f}% hidden {100*m.get('disk_darker_than_hidden_milky_way', 0):.0f}% shadow {m['interior_of_shadow_code_p99']}", flush=True)
            Image.fromarray(np.concatenate(rows, 0)).save(OUT / f"sphere-{s}.png")
    finally:
        pp.close()
    (OUT / "compare.json").write_bytes(json.dumps(res, indent=1).encode())


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    {"sweep": sweep, "compare": compare}[sys.argv[1]]()
