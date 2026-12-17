"""JOURNEY-01/04 section 3: presentation B on schedule B's own states, and whether grading stored layers equals production (RTX 3050).

layers   production renders of the film at 300, 150, 60, 14, 3, 2, 1 and 0.75 r_g and the last stored frame: linear disk and sky layers and
         the final 10-bit frame of the same render, with their clock records (journey04_state). Working D3 crop; the JOURNEY-01/03
         textures again at 150, 14 and 2 r_g
grade    presentation B at every state, A and C at 300, 14, 2 and 0.75 r_g from the same layers; the whole-sphere measures of journey03_present
         beside JOURNEY-01/03's isolated-clock values
parity   presentation B from the stored layers against the production frame, at two precisions
join     contrast of the rings beside 52 and 156 r_g, as journey03_join, on schedule-B states
Run them in order, each in its own process (a display-only context must not share one with the renderer's window).
SCIENCE-01/01 repaired this tool (docs/SCIENCE-01-01.md section 1): grade() unpacked two values into three names, and grade, parity and join
read layers without checking their key. It now also takes layers60 (one matched control at 60 r_g for join).
Output: renders/refinements/JOURNEY-01/04/present-v2/ from layers-v2/; present/ and layers/ are the evidence as delivered.
Run: python tools/journey04_present.py layers|layers60|grade|parity|join"""
import json
import sys

import numpy as np
from PIL import Image

from journey04_state import L, OUT, ROOT, TARGETS, Study, disk_points, read_layers, save_json, unit_sky

PATH = OUT / "present-v2"
WIDTH = 4096
STATES = [("crop", k) for k in (*TARGETS, "last-frame")] + [("control", k) for k in ("150rg", "14rg", "2rg")]
OLD = {"300rg": "300rg", "150rg": "150rg", "60rg": "60rg", "14rg": "14rg", "3rg": "photon-sphere", "2rg": "horizon", "1rg": "interior-1rg", "0.75rg": "end-0.75rg"}


def collect(states, out):
    recs = {}
    for v in dict.fromkeys(v for v, _ in states):
        with Study(v, width=WIDTH) as s:
            for n in (n for q, n in states if q == v):
                _, _, rec, _ = s.layers(n)
                recs[f"{v} {n}"] = {**rec, **({} if n == "last-frame" else {"mapping": s.at_radius(TARGETS[n])})}
                print(v, n, round(rec["t"], 4), round(rec["field_time_after_frame"], 5), rec["temporal_samples"], *(f"{k} {h[:16]}" for k, h in rec["sha256"].items()), flush=True)
    save_json(PATH / out, recs)


def layers():
    collect(STATES, "states.json")


def layers60():
    collect([("control", "60rg")], "states-60rg-control.json")


def load(variant, name):
    return read_layers(variant, name, WIDTH)


def grade():
    from dataclasses import replace

    from journey03_present import BASE, CANDIDATES, FACES, LABEL, face_of, measure, strip
    import journey02_layers as J2
    from cosmic_engine.cinema import PostProcessor
    PATH.mkdir(parents=True, exist_ok=True)
    w = np.broadcast_to(J2.solid_angle(WIDTH // 2), (WIDTH // 2, WIDTH))
    faces, res = face_of(WIDTH // 2, WIDTH), {}
    old = json.loads((ROOT / "renders/refinements/JOURNEY-01/03/present/compare.json").read_text())
    eight = PostProcessor(BASE, buffer="f4")
    try:
        for v, n in STATES:
            disk, sky, rec, _ = load(v, n)
            unit = unit_sky(sky, rec)
            R, rows = rec["radius"], []
            for c in ("A", "B", "C") if v == "crop" and n in ("300rg", "14rg", "2rg", "0.75rg") else ("B",):
                gain, ev, toe = CANDIDATES[c]
                eight.load(disk + gain * unit)
                eight.set(replace(BASE, exposure_ev=ev(R), toe=toe))
                img = eight.show()
                m = res.setdefault(f"{v} {n}", {})[c] = {"exposure_ev": ev(R), **measure(img, disk, unit, gain, faces, w)}
                if v == "crop" and n in OLD:
                    q = old[OLD[n]][c]
                    m["journey03_isolated_clock"] = {"rear_stars_5_10_20": [q["rear"][f"stars_{t}"] for t in (5, 10, 20)], "disk_clipped": q.get("disk_clipped"),
                                                     "disk_darker_than_hidden_milky_way": q.get("disk_darker_than_hidden_milky_way"), "sphere_mean_code": q["sphere"]["mean_code"], "sphere_lit_below_10": q["sphere"]["lit_below_10"]}
                rows.append(strip(img, f"{n} {LABEL[c]}"))
                r = m["rear"]
                print(f"{v} {n} {c} {ev(R):+.2f} EV: rear stars {[r[f'stars_{t}'] for t in (5, 10, 20)]} near-black<10 {100 * m['sphere']['lit_below_10']:.0f}% mean {m['sphere']['mean_code']:.1f} clip {100 * m.get('disk_clipped', 0):.2f}% hidden "
                      f"{100 * m.get('disk_darker_than_hidden_milky_way', 0):.0f}% | /03 {m.get('journey03_isolated_clock')}", flush=True)
            Image.fromarray(np.concatenate(rows, 0)).save(PATH / f"sphere-{v}-{n}.png")
    finally:
        eight.close()
    save_json(PATH / "grade.json", res)


def parity():
    """Stored layers through the study display against the production frame of the same render. `study` keeps the glare levels and the frame in
    32-bit float; `production precision` uses the production's half-float glare levels and rounds the dithered code to a half float, as
    its frame buffer does, to nearest or toward zero. Reported separately: equality of the stored 16-bit values, equality of their upper ten
    bits (v >> 6: a property of the stored integer, not of the delivery, whose quantizer is ffmpeg's conversion to 10-bit Y'CbCr), and the
    error in 16-bit steps and in units of 64."""
    from dataclasses import replace

    from journey03_present import BASE, CANDIDATES
    from cosmic_engine.cinema import PostProcessor
    gain, ev, toe = CANDIDATES["B"]
    res = {}
    for name, buffer in (("study", "f4"), ("production precision", "f2"), ("production precision, rounded toward zero", "f2")):
        pp = PostProcessor(BASE, buffer=buffer, bits=10)
        try:
            for v, n in STATES:
                disk, sky, rec, final = load(v, n)
                pp.load(disk + sky)
                pp.set(replace(BASE, exposure_ev=ev(rec["radius"]), toe=toe))
                got = np.clip(pp.show(), 0, 1)
                if buffer == "f2":
                    h = got.astype(np.float16)                        # numpy rounds to nearest
                    if name.endswith("toward zero"):
                        h = np.where(h.astype(np.float32) > got, np.nextafter(h, np.float16(0)), h)
                    got = h.astype(np.float32)
                code = np.round(got * 65535).astype(np.int64)
                d = np.abs(code - final.astype(np.int64)).astype(np.float64)
                p = {"identical_16bit": float((d == 0).mean()), "different_16bit_values": int((d > 0).sum()), "identical_upper_10_bits": float(((code >> 6) == (final.astype(np.int64) >> 6)).mean()),
                     "max_16bit_steps": float(d.max()), "rms_16bit_steps": float(np.sqrt((d ** 2).mean())), "max_units_of_64": float(d.max() / 64), "exposure_ev_layers": ev(rec["radius"]), "exposure_ev_production": rec["exposure_ev"]}
                res.setdefault(f"{v} {n}", {})[name] = p
                print(v, n, name, p, flush=True)
                if n in ("14rg", "0.75rg") and v == "crop":
                    Image.fromarray(np.clip(d.max(-1) * 4, 0, 255).astype(np.uint8)).resize((1024, 512), Image.BOX).save(PATH / f"parity-difference-{n}-{name.replace(',', '').replace(' ', '-')}.png")
        finally:
            pp.close()
    save_json(PATH / "parity.json", res)


def join():
    H, W = WIDTH // 4, WIDTH // 2
    edges = np.exp(np.linspace(np.log(10), np.log(200), 31))
    lat = (0.5 - (np.arange(H) + 0.5) / H) * np.pi
    lon = ((np.arange(W) + 0.5) / W - 0.5) * 2 * np.pi
    out = {}
    for n in ("300rg", "150rg", "60rg"):
        for v in ("crop", "control") if n in ("150rg", "60rg") else ("crop",):
            disk, _, rec, _ = load(v, n)
            y = (disk @ L).reshape(H, 2, W, 2).mean((1, 3))
            yy, xx = np.nonzero(y > 0)
            rho = disk_points(rec["radius"], xx + 0.5, yy + 0.5, W, H, step=0.05)[0]
            az = np.arctan2(np.cos(lat[yy]) * np.sin(lon[xx]), np.sin(lat[yy]))
            val, rows = y[yy, xx], []
            for a, b in zip(edges, edges[1:]):
                q = (rho >= a) & (rho < b)
                if q.sum() < 400:
                    continue
                z, lr, g = az[q], np.log(rho[q] / a), val[q]
                X = np.stack([np.ones_like(z), np.cos(z), np.sin(z), np.cos(2 * z), np.sin(2 * z), lr, lr * np.cos(z), lr * np.sin(z)], 1)
                fit = np.exp(X @ np.linalg.lstsq(X, np.log(np.maximum(g, g[g > 0].min())), rcond=None)[0])
                ratio = g / fit
                rows.append({"r": float(np.sqrt(a * b)), "pixels": int(q.sum()), "contrast": float(ratio.std() / ratio.mean())})
            out[f"{v} {n}"] = {"t": rec["t"], "disk_time": rec["field_time_after_frame"], "traced": float(np.isfinite(rho).mean()), "rings": rows}
            print(v, n, " ".join(f"{k['r']:.0f}:{k['contrast']:.2f}" for k in rows), flush=True)
    save_json(PATH / "join.json", out)


if __name__ == "__main__":
    {"layers": layers, "layers60": layers60, "grade": grade, "parity": parity, "join": join}[sys.argv[1]]()
