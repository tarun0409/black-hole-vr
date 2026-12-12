"""TEMPORAL-01/02 sections 8-10: schedule, R3 and boundary-refinement candidates on the reference windows (native 8K crops).

Per frame (same 129-sample exact-field grid and 64-sample reference as TEMPORAL-01/01; one crop layout per window):
  production       the frozen control (schedule 4/8/16, R3 strata, bound 1 texel)
  exact4/8/16      exact-field midpoint rules from the grid
  r3-4, r3-4-q     4 samples with R3 strata at the 1-texel bound and at a quarter texel (rendered with their stratum fields)
  refine-*         4 exact-field base samples; pixels whose base-sample luminance range exceeds tau (widened one pixel)
                   take the 32-sample (m = 8) or 16-sample (m = 4) exact-field midpoint (the GPU implementation reuses each
                   base stratum's field for its sub-samples; validated separately on full frames)
Every frame's arrays are kept (reference, candidates, component masks) for the display analysis.
Run from the project venv: python tools/temporal02_windows.py [WINDOW]"""
from __future__ import annotations

import json
import sys
import time as clock
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01 as T1  # noqa: E402
from cosmic_engine import temporal as T  # noqa: E402

OUT = ROOT / "renders/refinements/TEMPORAL-01/02/windows"
PLAN = dict(T1.window_plan())
PLAN.update({"max-material-80s": (4798, 5, ["centre"]), "fast-light-214s": (12838, 5, ["centre", "ring"]),
             "step-8to16": (12994, 5, ["ring"]), "max-shadow-motion": (13713, 5, ["ring"]), "max-aberration": (13948, 5, ["ring", "seam"])})
TAUS = (0.05, 0.1)


def strata_times(s, times, bound):
    """R3 field times (one per stratum) for a given texel bound (OfflineRenderer.field_updates with another bound)."""
    from dataclasses import replace
    old = s.r.config
    s.r.config = replace(old, field_texel_bound=bound)
    try:
        return s.r.field_updates(times)
    finally:
        s.r.config = old


def render_with_strata(s, times, field_times, flat):
    duration = s.cfg.shutter_degrees / 360.0 / s.cfg.fps
    m = len(field_times)
    start = 0.5 * (times[0] + times[-1]) - 0.5 * duration
    acc = None
    for x in times:
        ft = field_times[min(m - 1, max(0, int((x - start) / duration * m)))]
        imgs = s.instant(x, flat, field_t=ft)
        acc = imgs if acc is None else [a + b for a, b in zip(acc, imgs)]
    return [a / len(times) for a in acc]


def dilate(m):
    o = m.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            o |= np.roll(np.roll(m, dy, 0), dx, 1)
    return o


def run(name):
    first, count, regions = PLAN[name]
    out = OUT / name
    out.mkdir(parents=True, exist_ok=True)
    s = T1.CropSampler()
    n = T.GRID
    duration = s.cfg.shutter_degrees / 360.0 / s.cfg.fps
    middle = first + count // 2
    layout = {reg: T1.crops_for(reg, s.r.state(middle / 60.0, s.shot)["observer_radius"]) for reg in regions}
    flat = [c for reg in regions for c in layout[reg]]
    spans, k = [], 0
    for reg in regions:
        spans.append((reg, k, k + len(layout[reg])))
        k += len(layout[reg])
    joined = lambda imgs: {reg: np.concatenate(imgs[a:b], axis=1) for reg, a, b in spans}
    record = {"window": name, "crops": layout, "frames": [], "renderer": s.r.renderer, "grid": n}
    try:
        for index in range(first, first + count):
            t = index / 60.0
            began = clock.perf_counter()
            fr = {"index": index, "t": t, "state": s.r.state(t, s.shot)}
            prod, info = s.production(t, flat)
            fr["production"] = info
            times4, _ = s.r.exposure_times(t, s.shot)
            times4 = [0.5 * (times4[0] + times4[-1]) + ((i + 0.5) / 4 - 0.5) * duration for i in range(4)]
            r3 = {}
            for tag, bound in (("r3-4", 1.0), ("r3-4-q", 0.25)):
                ft = strata_times(s, times4, bound)
                r3[tag] = joined(render_with_strata(s, times4, ft, flat))
                fr[tag + "_strata"] = len(ft)
            centre = 0.5 * (times4[0] + times4[-1])
            grid = T.grid_times(centre, duration, n)
            accs = {reg: T.RuleAccumulator(n, names=("mid1", "mid4", "mid8", "mid16", "mid32", "mid64")) for reg in regions}
            base = {reg: [] for reg in regions}
            for j in accs[regions[0]].needed():
                img = joined(s.instant(float(grid[j]), flat))
                for reg in regions:
                    accs[reg].add(j, img[reg])
                    if j in (16, 48, 80, 112):
                        base[reg].append(T.luminance(img[reg]).astype(np.float32))
            comps = {v: joined(s.instant(centre, flat, view=v)) for v in ("order-1", "order-2", "order-3", "order-4", "order-5+", "stars", "diffuse")}
            fate = joined(s.instant(centre, flat, view="classification", spatial=1))
            s.set_state(centre, view="normal")
            pj = joined(prod)
            for reg in regions:
                a = accs[reg]
                np.save(out / f"{index}-{reg}-ref.npy", a.result("mid64").astype(np.float32))
                cands = {"production": pj[reg], "exact4": a.result("mid4"), "exact8": a.result("mid8"), "exact16": a.result("mid16"),
                         "r3-4": r3["r3-4"][reg], "r3-4-q": r3["r3-4-q"][reg]}
                yb = np.stack(base[reg])
                spread_abs = yb.max(0) - yb.min(0)
                mean = T.luminance(a.result("mid4"))
                for tau in TAUS:
                    flag = dilate(spread_abs > tau * np.maximum(mean, T1.FLOOR))
                    for mm, rule in ((4, "mid16"), (8, "mid32")):
                        cands[f"refine-t{tau}-x{mm}"] = np.where(flag[..., None], a.result(rule), a.result("mid4"))
                    fr.setdefault("flagged_fraction", {})[f"{reg}-t{tau}"] = float(flag.mean())
                for cname, v in cands.items():
                    np.save(out / f"{index}-{reg}-{cname}.npy", np.asarray(v, np.float32))
                higher = sum(comps[v][reg] for v in ("order-2", "order-3", "order-4", "order-5+"))
                captured = (fate[reg][..., 0] > 0.5 * 2 ** s.cfg.exposure) & (fate[reg][..., 1] < 0.5 * 2 ** s.cfg.exposure)
                masks = T.region_masks(T.Components(total=a.result("mid1"), order1=comps["order-1"][reg], higher=higher,
                                                    stars=comps["stars"][reg], diffuse=comps["diffuse"][reg]), T1.FLOOR, captured)
                bits = np.zeros(masks["all"].shape, np.uint8)
                for b, key in enumerate(T1.MASK_BITS):
                    if key in masks:
                        bits |= masks[key].astype(np.uint8) << b
                np.save(out / f"{index}-{reg}-masks.npy", bits)
            fr["wall_s"] = clock.perf_counter() - began
            record["frames"].append(fr)
            (out / "window.json").write_text(json.dumps(record, indent=1))
            print(name, index, f"{fr['wall_s']:.0f}s", fr.get("flagged_fraction"), flush=True)
    finally:
        s.close()


if __name__ == "__main__":
    for w in (sys.argv[1:] or list(PLAN)):
        run(w)
