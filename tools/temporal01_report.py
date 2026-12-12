"""TEMPORAL-01/01: tables and figures from the saved window data (no rendering except `display`, which uses the GL
post-processor). Outputs in renders/refinements/TEMPORAL-01/01/{summary.json, figures/}.

  tables    per window and region: convergence of the nested rules, production error, field reuse, spatial and joint
            errors; temporal first and second differences of the production residual against the reference's own change;
            the spatial difference after a 3 x 3 box (how much is redistribution of light between neighbouring pixels)
  maps      residual and temporal-residual maps (PNG) of the middle frames
  display   the I6 look (glare off: crops are not whole spheres) of production and reference: 10-bit code differences per
            region, and labelled preview crops
Run from the project venv: python tools/temporal01_report.py tables|maps|display"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import temporal01 as T1  # noqa: E402
from cosmic_engine import temporal as T  # noqa: E402

OUT = T1.OUT
WIN = OUT / "windows"
FIG = OUT / "figures"
REGIONS = ("all", "disk", "direct_disk", "higher_order_disk", "stars", "diffuse_sky", "near_black", "shadow_boundary")


def masks_from(bits):
    m = {"all": np.ones(bits.shape, bool)}
    for b, key in enumerate(T1.MASK_BITS):
        m[key] = (bits >> b) & 1 == 1
    return m


def box3(a):
    s = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            s += np.roll(np.roll(a, dy, 0), dx, 1)
    return s / 9.0


def short(v):
    return {k: v[k] for k in ("p99", "p999", "max") if k in v} if isinstance(v, dict) else v


def tables(argv):
    summary = {}
    for wdir in sorted(p for p in WIN.iterdir() if (p / "window.json").exists()):
        rec = json.loads((wdir / "window.json").read_text())
        frames = rec["frames"]
        if not frames:
            continue
        w = {"frames": [f["index"] for f in frames], "radius": [f["state"]["observer_radius"] for f in frames],
             "production_samples": [len(f["production"]["times"]) for f in frames], "r3_strata": [f["production"]["strata"] for f in frames],
             "grid_wall_s": [f["grid_wall_s"] for f in frames], "regions": {}}
        mid = frames[len(frames) // 2]
        for reg, row in mid["regions"].items():
            r = {"pixels": row["masks"], "component_sum_check": row["component_sum_check"], "rules": {}, "errors": {}}
            for rule, res in row["rules"].items():
                r["rules"][rule] = {g: short(res[g]["rel_luminance"]) for g in REGIONS if res.get(g, {}).get("pixels")}
            for key in ("production", "field_reuse", "spatial_2x2_vs_4x4_at_centre", "production_vs_joint", "reference_vs_joint"):
                if key in row:
                    r["errors"][key] = {g: dict(rel=short(row[key][g]["rel_luminance"]), integrated=row[key][g]["integrated_rel"],
                                                chroma_p99=row[key][g]["chroma"].get("p99")) for g in REGIONS if row[key].get(g, {}).get("pixels")}
            # temporal differences over the window's frames
            idx = [f["index"] for f in frames]
            ref = [np.load(wdir / f"{i}-{reg}-ref.npy").astype(np.float64) for i in idx]
            prod = [np.load(wdir / f"{i}-{reg}-prod.npy").astype(np.float64) for i in idx]
            masks = masks_from(np.load(wdir / f"{mid['index']}-{reg}-masks.npy"))
            yref = np.mean([T.luminance(x) for x in ref], axis=0)
            res = [p - q for p, q in zip(prod, ref)]
            r["temporal"] = {"production_residual": T.temporal_differences(res, masks, T1.FLOOR, yref),
                             "reference_own_change": T.temporal_differences(ref, masks, T1.FLOOR, yref)}
            for g in list(r["temporal"]["reference_own_change"]):
                r["temporal"]["reference_own_change"][g].pop("persistent_rel", None)
            # spatial: how much of the 2x2 / 4x4 difference is local redistribution
            mid_i = mid["index"]
            if (wdir / f"{mid_i}-{reg}-joint.npy").exists():
                joint = np.load(wdir / f"{mid_i}-{reg}-joint.npy").astype(np.float64)
                p = np.load(wdir / f"{mid_i}-{reg}-prod.npy").astype(np.float64)
                yb, yj = box3(T.luminance(p)), box3(T.luminance(joint))
                rel = (yb - yj) / np.maximum(yj, T1.FLOOR)
                r["spatial_after_3x3_box"] = {g: short(T.stats(rel[masks[g]])) for g in REGIONS if masks.get(g) is not None and masks[g].any()}
            w["regions"][reg] = r
        summary[wdir.name] = w
        print(wdir.name, "done", flush=True)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))


def colour(v, lo, hi):
    """log10 scale from lo to hi into a dark-blue -> orange -> white ramp (uint8 RGB)."""
    x = np.clip((np.log10(np.maximum(v, 1e-30)) - lo) / (hi - lo), 0, 1)
    stops = np.array([[0, 0, 0], [20, 30, 90], [160, 40, 120], [240, 120, 30], [255, 255, 220]], float)
    pos = np.linspace(0, 1, len(stops))
    return np.stack([np.interp(x, pos, stops[:, c]) for c in range(3)], -1).astype(np.uint8)


def maps(argv):
    from PIL import Image
    FIG.mkdir(parents=True, exist_ok=True)
    for wdir in sorted(p for p in WIN.iterdir() if (p / "window.json").exists()):
        rec = json.loads((wdir / "window.json").read_text())
        if not rec["frames"]:
            continue
        idx = [f["index"] for f in rec["frames"]]
        mid = idx[len(idx) // 2]
        for reg in rec["frames"][0]["regions"]:
            ref = np.load(wdir / f"{mid}-{reg}-ref.npy").astype(np.float64)
            prod = np.load(wdir / f"{mid}-{reg}-prod.npy").astype(np.float64)
            y = np.maximum(T.luminance(ref), T1.FLOOR)
            err = np.abs(T.luminance(prod - ref)) / y
            Image.fromarray(colour(err, -6, 0)).save(FIG / f"{wdir.name}-{reg}-production-residual.png")
            if (wdir / f"{mid}-{reg}-joint.npy").exists():
                joint = np.load(wdir / f"{mid}-{reg}-joint.npy").astype(np.float64)
                Image.fromarray(colour(np.abs(T.luminance(prod - joint)) / np.maximum(T.luminance(joint), T1.FLOOR), -6, 0)).save(
                    FIG / f"{wdir.name}-{reg}-production-vs-joint.png")
            if len(idx) >= 2:
                a = T.luminance(np.load(wdir / f"{idx[1]}-{reg}-prod.npy").astype(np.float64) - np.load(wdir / f"{idx[1]}-{reg}-ref.npy").astype(np.float64))
                b = T.luminance(np.load(wdir / f"{idx[2]}-{reg}-prod.npy").astype(np.float64) - np.load(wdir / f"{idx[2]}-{reg}-ref.npy").astype(np.float64))
                Image.fromarray(colour(np.abs(b - a) / y, -6, 0)).save(FIG / f"{wdir.name}-{reg}-temporal-residual-d1.png")
                ra = T.luminance(np.load(wdir / f"{idx[1]}-{reg}-ref.npy").astype(np.float64))
                rb = T.luminance(np.load(wdir / f"{idx[2]}-{reg}-ref.npy").astype(np.float64))
                Image.fromarray(colour(np.abs(rb - ra) / y, -6, 0)).save(FIG / f"{wdir.name}-{reg}-reference-change-d1.png")
        print(wdir.name, flush=True)


def display(argv):
    """The I6 look without glare on the window crops: 10-bit code differences per region; labelled previews."""
    from dataclasses import replace
    from PIL import Image
    from cosmic_engine import cinema as C
    import moderngl
    ctx = moderngl.create_standalone_context(require=330)
    print(ctx.info["GL_RENDERER"])
    look = replace(C.LOOKS["I6"], glare="off", dither=False)
    post = C.PostProcessor(look, context=ctx, bits=32)
    summary = json.loads((OUT / "summary.json").read_text())
    FIG.mkdir(parents=True, exist_ok=True)
    for wname, w in summary.items():
        wdir = WIN / wname
        idx = w["frames"]
        mid = idx[len(idx) // 2]
        for reg in w["regions"]:
            masks = masks_from(np.load(wdir / f"{mid}-{reg}-masks.npy"))
            codes = {}
            for tag in ("ref", "prod"):
                seq = []
                for i in idx:
                    post.load(np.load(wdir / f"{i}-{reg}-{tag}.npy").astype(np.float32))
                    seq.append(post.show().astype(np.float64)[..., :3] * 1023.0)
                codes[tag] = np.stack(seq)
            d = codes["prod"] - codes["ref"]
            dy = d @ T.LUMA
            row = {}
            for g in REGIONS:
                m = masks.get(g)
                if m is None or not m.any():
                    continue
                v = np.abs(dy[:, m])
                d1 = np.abs(np.diff(dy, axis=0)[:, m])
                row[g] = {"code10_abs_p99": float(np.percentile(v, 99)), "code10_abs_max": float(v.max()),
                          "code10_rounded_changes_fraction": float((np.round(codes["prod"]) != np.round(codes["ref"])).any(-1)[:, m].mean()),
                          "code10_residual_d1_p99": float(np.percentile(d1, 99)),
                          "reference_own_d1_p99": float(np.percentile(np.abs(np.diff(codes["ref"] @ T.LUMA, axis=0)[:, m]), 99))}
            w["regions"][reg]["display_code10"] = row
            k = len(idx) // 2
            pair = np.concatenate([codes["prod"][k], np.full((codes["prod"].shape[1], 8, 3), 512.0), codes["ref"][k]], axis=1)
            Image.fromarray(np.clip(np.round(pair / 1023 * 255), 0, 255).astype(np.uint8)).save(FIG / f"{wname}-{reg}-display-production-vs-reference.png")
            print(wname, reg, json.dumps(row.get("all")), flush=True)
    post.close()
    (OUT / "summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    globals()[sys.argv[1]](sys.argv[2:])
