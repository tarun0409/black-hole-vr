"""SKY-01/02 section 12: independent population validation (quantities not used for fitting).

Fitted (SKY-01/01): the whole-sky counts at V < 6 and V < 10 only. Tested here against independent published figures:
  latitude dependence   Tycho-2 (to its completeness, V ~ 11.5): about 25 per sq. deg at the galactic poles, 50 at
                        |b| = 30, 150 in the plane (ESO Tycho-2 documentation); V_T < 12: about 55 in the plane, 10 at the
                        poles (Ofek 2008); plane-to-pole ratio about 5.5-6
  naked-eye types       Bright Star Catalogue (V < 6.5, 9,110 stars): 50 O stars (0.55%) and 1,711 B (18.8%)
  extinction            0.7-1.8 mag/kpc in the plane near the Sun (various; the model's input is 0.9)
  centre/anticentre     the model's counts toward the galactic centre and anticentre at |b| < 10 (qualitative: the
                        centre direction is richer at faint magnitudes and more extinguished)
Seed sensitivity: eight seeds of the full model at reduced resolution (128 x 256 x 120, candidates to V = 7):
N(V < 2, 4, 6.5), the brightest star's V, and the O/B shares, mean and spread.
Run from the project venv: python tools/sky02_validate.py
"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cosmic_engine import sky_catalogue as SC  # noqa: E402
from cosmic_engine import sky_model as SM  # noqa: E402

OUT = ROOT / "renders/refinements/SKY-01/02/validate"


def per_sq_deg(direction, mask, lo, hi):
    b = np.degrees(np.arcsin(np.clip(direction[:, 2], -1, 1)))
    sel = mask & (np.abs(b) >= lo) & (np.abs(b) < hi)
    area = 2 * 2 * np.pi * (np.sin(np.radians(hi)) - np.sin(np.radians(lo))) * (180 / np.pi) ** 2
    return float(sel.sum() / area)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    s2 = SC.preset("sky02")
    c = dict(np.load(SC.CACHE / f"candidates-{s2.key()}.npz"))
    d, v, kind = c["direction"], c["v"], c["kind"]
    rep = {"fitted": "whole-sky N(V<6), N(V<10) only (SKY-01/01)"}
    lat = {}
    for lim in (11.5, 12.0):
        m = v < lim
        row = {f"{lo}-{hi}": per_sq_deg(d, m, lo, hi) for lo, hi in ((0, 5), (25, 35), (80, 90))}
        row["plane_to_pole"] = row["0-5"] / row["80-90"]
        lat[f"V<{lim:g}"] = row
    rep["latitude"] = dict(model=lat, reference=dict(tycho2_completeness="pole 25, |b|=30 50, plane 150 per sq. deg (ratio 6)",
                                                     vt12="plane 55, pole 10 per sq. deg (ratio 5.5)"))
    names = [t.name for t in SM.TYPES]
    m = v < 6.5
    o = float((m & (kind == names.index("O"))).sum() / m.sum())
    b = float((m & np.isin(kind, [names.index("B early"), names.index("B late")])).sum() / m.sum())
    rep["naked_eye_v65"] = dict(model=dict(stars=int(m.sum()), O=o, B=b), reference=dict(stars=9110, O=0.0055, B=0.188))
    # Centre and anticentre (|b| < 10, within 30 degrees of longitude), counts at V < 12 and mean extinction.
    l = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 360
    bb = np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1)))
    for name, centre in (("centre", 0.0), ("anticentre", 180.0)):
        dl = np.abs(((l - centre) + 180) % 360 - 180)
        sel = (dl < 30) & (np.abs(bb) < 10) & (v < 12)
        rep[f"{name}_v12"] = dict(stars=int(sel.sum()), mean_av=float(c["av"][sel].mean()), mean_distance_pc=float(c["distance"][sel].mean()))
    # Seed sensitivity.
    seeds = []
    for seed in range(8):
        model = SM.SkyModel(seed=1000 + seed)
        cand, _, _ = SM.generate_v2(model, v_cand=7.0, shape=(128, 256), n_shell=120)
        mm = cand.v < 6.5
        seeds.append(dict(n2=int((cand.v < 2).sum()), n4=int((cand.v < 4).sum()), n65=int(mm.sum()), brightest=float(cand.v.min()),
                          O=float((mm & (cand.kind == names.index("O"))).sum() / mm.sum()),
                          B=float((mm & np.isin(cand.kind, [names.index("B early"), names.index("B late")])).sum() / mm.sum())))
        print("seed", seed, seeds[-1], flush=True)
    arr = {k: np.array([s[k] for s in seeds]) for k in seeds[0]}
    rep["seeds"] = {k: dict(mean=float(a.mean()), std=float(a.std()), min=float(a.min()), max=float(a.max())) for k, a in arr.items()}
    (OUT / "validate.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "seeds"}, indent=1))
    print(json.dumps(rep["seeds"]))


if __name__ == "__main__":
    main()
