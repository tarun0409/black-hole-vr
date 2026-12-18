"""SCIENCE-01/04: the decision tables. Per-state measures interpolated over the film's 27,000 frames (timeline.csv; linear in ln r between
surveyed observer radii, held at the nearest survey radius beyond them) and averaged with equal weight per frame, beside the per-state values.
Inputs: compare/extent.json (rendered extent controls), height/height-N-SUB.json (geometry; the finest available), timeline.csv.
Run: python tools/science04_summary.py -> renders/refinements/SCIENCE-01/04/summary.json"""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/SCIENCE-01/04"


def over_film(radii, values, r):
    x, v = np.log(np.asarray(radii)), np.asarray(values)
    o = np.argsort(x)
    return float(np.interp(np.log(r), x[o], v[o]).mean())


def main():
    r = np.array([float(row["observer_radius_rg"]) for row in csv.DictReader((OUT / "timeline.csv").open())])
    ext = json.loads((OUT / "compare/extent.json").read_text())
    states = {s: v for s, v in ext["states"].items() if s not in ("interior-1.25rg", "last")} | {s: ext["states"][s] for s in ("interior-1.25rg", "last")}
    rad = [v["observer_radius"] for v in states.values()]
    out = {"frames": int(r.size), "share_of_frames_outside": {f"{x:g} r_g": float((r > x).mean()) for x in (200, 150, 60, 30, 14, 5, 2)}, "extent": {}, "height": {}}
    for p in ("crop", "C400", "O563", "S563", "delay bridge"):
        rows = {s: v["pairs"][p] for s, v in states.items()}
        sky = {s: v["controls"]["C200u" if p != "delay bridge" else "C200c"]["sky_light"] for s, v in states.items()}
        tot = {s: sky[s] + v["controls"]["C200u" if p != "delay bridge" else "C200c"]["disk_light"] for s, v in states.items()}
        m = {"over_10_codes": [rows[s]["display"]["over_10_codes"] for s in states], "over_3_codes": [rows[s]["display"]["over_3_codes"] for s in states],
             "mean_abs_dLstar": [rows[s]["display"]["mean_abs_dLstar"] for s in states], "sky_light_lost_share": [rows[s]["sky_light_lost"] / sky[s] for s in states],
             "total_light_change_share": [rows[s]["total_light_change"] / tot[s] for s in states], "sky_hidden_solid_angle": [rows[s]["classes"]["sky_hidden"] for s in states]}
        out["extent"][p] = {"per_state": {s: {k: v[i] for k, v in m.items()} for i, s in enumerate(states)}, "film_mean": {k: over_film(rad, v, r) for k, v in m.items()}}
    files = sorted((OUT / "height").glob("height-*.json"), key=lambda f: int(f.stem.split("-")[1]))
    h = json.loads(files[-1].read_text())
    out["height"]["source"] = files[-1].name
    hr = [float(R) for R in h["rows"]]
    for e in ("C200", "O563"):
        for k in (1, 4, 7):
            rows = h["rows"]
            m = {"cover_change": [rows[R][f"{e} k={k} sharp"] - rows[R][f"{e} k=0 sharp"] for R in rows],
                 "steady_light_change": [rows[R][f"{e} k={k} steady_light"] / rows[R][f"{e} k=0 steady_light"] - 1 for R in rows],
                 "moved_over_20pct": [rows[R][f"{e} k={k} moved_over_20pct"] for R in rows]}
            out["height"][f"{e} k={k}"] = {"per_radius": {R: {q: v[i] for q, v in m.items()} for i, R in enumerate(rows)},
                                           "film_mean_held_below_3rg": {q: over_film(hr, v, r) for q, v in m.items()}}
    (OUT / "summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({"frames_outside": out["share_of_frames_outside"], **{p: {k: round(v, 4) for k, v in d["film_mean"].items()} for p, d in out["extent"].items()},
                      **{k: {q: round(x, 4) for q, x in v["film_mean_held_below_3rg"].items()} for k, v in out["height"].items() if k != "source"}}, indent=1))


if __name__ == "__main__":
    main()
