"""TEMPORAL-01/02: analysis of the validation windows (tools/temporal02_windows.py) -> renders/.../02/windows-summary.json.

Per window, region, candidate (all frames): scene-linear guarded relative luminance error at the floor (0.0028), at a tenth
and at ten times it, and absolute error; the I6 look without glare (crops are not spheres) in 10-bit codes: p95, p99, p99.9,
maximum, pixels above 1 and 4 codes and their angular extent; the same for boundary, higher-order, stars, disk, near-black
and bright (display code above 900) pixels; first and second frame differences of the display residual.
Run from the project venv: python tools/temporal02_report.py [WINDOW ...]"""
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

BASE = ROOT / "renders/refinements/TEMPORAL-01/02"
WIN = BASE / "windows"
PX_DEG2 = (360.0 / 7680) ** 2
REGIONS = ("all", "shadow_boundary", "higher_order_disk", "direct_disk", "stars", "diffuse_sky", "near_black", "bright")


def masks(bits, ref_codes):
    m = {"all": np.ones(bits.shape, bool)}
    for b, key in enumerate(T1.MASK_BITS):
        m[key] = (bits >> b) & 1 == 1
    m["bright"] = ref_codes.max(-1) > 900
    return m


def pct(v, q):
    return float(np.percentile(v, q)) if v.size else None


def main(names):
    from dataclasses import replace
    import moderngl
    from cosmic_engine import cinema as C
    ctx = moderngl.create_standalone_context(require=330)
    print(ctx.info["GL_RENDERER"])
    post = C.PostProcessor(replace(C.LOOKS["I6"], glare="off", dither=False), context=ctx, bits=32)

    def codes(x):
        post.load(np.asarray(x, np.float32))
        return post.show().astype(np.float64)[..., :3] * 1023.0
    path = BASE / "windows-summary.json"
    summary = json.loads(path.read_text()) if path.exists() else {}
    for wdir in sorted(WIN.iterdir()):
        if names and wdir.name not in names:
            continue
        rec = json.loads((wdir / "window.json").read_text())
        idx = [f["index"] for f in rec["frames"]]
        if len(idx) < 3:
            continue
        out = {"frames": idx, "radius": [f["state"]["observer_radius"] for f in rec["frames"]],
               "production_samples": [len(f["production"]["times"]) for f in rec["frames"]],
               "flagged_fraction": [f.get("flagged_fraction") for f in rec["frames"]], "regions": {}}
        for reg in rec["crops"]:
            cands = sorted({p.name.split(f"-{reg}-", 1)[1][:-4] for p in wdir.glob(f"{idx[0]}-{reg}-*.npy")} - {"ref", "masks"})
            refs = [np.load(wdir / f"{i}-{reg}-ref.npy").astype(np.float64) for i in idx]
            rcodes = [codes(r) for r in refs]
            ms = [masks(np.load(wdir / f"{i}-{reg}-masks.npy"), rc) for i, rc in zip(idx, rcodes)]
            row = {}
            for c in cands:
                scene, disp = {g: [] for g in REGIONS}, {g: [] for g in REGIONS}
                resid = []
                for k, i in enumerate(idx):
                    x = np.load(wdir / f"{i}-{reg}-{c}.npy").astype(np.float64)
                    e = T.luminance(x - refs[k])
                    yr = T.luminance(refs[k])
                    dc = (codes(x) - rcodes[k]) @ T.LUMA
                    resid.append(dc)
                    for g in REGIONS:
                        mk = ms[k].get(g)
                        if mk is None or not mk.any():
                            continue
                        scene[g].append(np.stack([np.abs(e[mk]), np.abs(e[mk]) / np.maximum(yr[mk], T1.FLOOR),
                                                  np.abs(e[mk]) / np.maximum(yr[mk], 0.1 * T1.FLOOR), np.abs(e[mk]) / np.maximum(yr[mk], 10 * T1.FLOOR)]))
                        disp[g].append(np.abs(dc[mk]))
                r = {}
                for g in REGIONS:
                    if not scene[g]:
                        continue
                    s = np.concatenate(scene[g], axis=1)
                    d = np.concatenate(disp[g])
                    r[g] = {"pixels_per_frame": int(d.size / len(idx)), "abs_lum_p99": pct(s[0], 99), "rel_p99": pct(s[1], 99),
                            "rel_p99_floor_x0.1": pct(s[2], 99), "rel_p99_floor_x10": pct(s[3], 99),
                            "code10_p95": pct(d, 95), "code10_p99": pct(d, 99), "code10_p999": pct(d, 99.9), "code10_max": float(d.max()),
                            "pixels_over_1_code_per_frame": float((d > 1).sum() / len(idx)), "pixels_over_4_codes_per_frame": float((d > 4).sum() / len(idx)),
                            "deg2_over_1_code_per_frame": float((d > 1).sum() / len(idx) * PX_DEG2)}
                rs = np.stack(resid)
                d1 = np.abs(np.diff(rs, axis=0))
                d2 = np.abs(rs[:-2] - 2 * rs[1:-1] + rs[2:])
                r["temporal"] = {"d1_code10_p99": pct(d1, 99), "d1_code10_max": float(d1.max()), "d2_code10_p99": pct(d2, 99),
                                 "boundary_d1_code10_p99": pct(np.concatenate([np.abs(rs[k + 1] - rs[k])[ms[k + 1]["shadow_boundary"]] for k in range(len(idx) - 1)]), 99)
                                 if all("shadow_boundary" in m_ and m_["shadow_boundary"].any() for m_ in ms) else None}
                row[c] = r
            out["regions"][reg] = row
            print(wdir.name, reg, {c: (round(row[c]["all"]["code10_p99"], 3), round(row[c]["all"]["code10_max"], 1),
                                       round((row[c].get("shadow_boundary") or {}).get("code10_p99") or 0, 2)) for c in row}, flush=True)
        summary[wdir.name] = out
        path.write_text(json.dumps(summary, indent=1))
    post.close()


if __name__ == "__main__":
    main(sys.argv[1:])
