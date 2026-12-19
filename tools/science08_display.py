"""SCIENCE-01/08 display analysis of the replay08.py run (RTX 3050), the /08 maps and the neighbouring-frame CPU maps.

  control     baseline plane, surface, volume and the original against the /07 slope-2.06 run (5 r_g, horizon, last)
  matched     every manifest pair: RGB16/257 maximum-channel differences over 1, 3, 10 codes, mean, max; the six disjoint cube faces (whose
              solid-angle-weighted fractions add up to the sphere's) and the 100 x 100 degree forward window separately
  variants    the signed volume-minus-surface residual of each variant against the baseline's: dD = (V - E)_variant - (V - E)_base per
              channel, the same statistics and regions
  hybrid      hybrid vs volume and vs surface; the hit boundary: on pixel pairs that straddle a change of the surface's sub-pixel coverage,
              the jump of the hybrid against the volume's and the surface's (codes); in linear light (maps) |Hy - V| by face
  temporal    linear light over neighbouring playback frames (26,995-26,999 and 26,039-26,043, CPU maps, no display): the frame-to-frame
              change of each model's total and the solid-angle fraction whose calibrated luminance changes by more than 1% of the
              state's mean disk luminance between consecutive frames, for V and the hybrid
  luminance   nonpositive luminance and positive-luminance pixels with a negative channel, from the runner
  evidence    compact lossless RGB16 for the last frame and 1.25 r_g: the baseline surface in the runner's packing, the other kinds as
              differences from it modulo 65536 (decode() in tools/science07_display.py, with any set of keys)
  views       sheets: down, left, right, front (100 degrees) and a 40-degree forward crop
Usage: python tools/science08_display.py RUN_DIR RUN07_206_DIR MAPS_DIR OUT_DIR
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from science06_analysis import (FACES, LUMA, code_difference, heat, metrics, pack_rgb16, pixel_weights, regional, regions, sheet, unpack_map,  # noqa: E402
                                unpack_rgb16)
import science08_maps as M  # noqa: E402

STATES = ("5rg", "horizon", "1.25rg", "last")
EVIDENCE = ("last", "1.25rg")
VARIANT_RESIDUALS = (("p15", "volume_p15", "es_p15"), ("p3", "volume_p3", "es_p3"), ("p15m", "volume_p15m", "es_p15m"))
NEIGHBOURS = {"last": ("f26995", "f26996", "f26997", "f26998", "f26999"), "1.25rg": ("f26039", "f26040", "1.25rg", "f26042", "f26043")}


def stats(d, w, masks):
    out = {**{"over_%d" % k: float((w * (d > 257 * k)).sum()) for k in (1, 3, 10)}, "mean": float((w * d).sum() / 257), "max": float(d.max() / 257)}
    reg = {}
    for name, m in masks.items():
        area = float(w[m].sum())
        reg[name] = {"solid_angle": area, **{"within_over_%d" % k: float((w * (d > 257 * k))[m].sum() / area) for k in (1, 3, 10)},
                     **{"share_over_%d" % k: (float((w * (d > 257 * k))[m].sum() / (w * (d > 257 * k)).sum()) if (d > 257 * k).any() else 0.0) for k in (1, 3, 10)}}
    out["regions"] = reg
    out["face_reconstruction_error"] = {k: abs(sum(reg[f]["within_" + k] * reg[f]["solid_angle"] for f in FACES) - out[k]) for k in ("over_1", "over_3", "over_10")}
    return out


def boundary(frames, cover_e):
    """Jumps across horizontally or vertically adjacent pixels whose surface coverage differs (straddling the hit boundary)."""
    res = {}
    for axis in (0, 1):
        a = np.take(cover_e, range(cover_e.shape[axis] - 1), axis)
        b = np.take(cover_e, range(1, cover_e.shape[axis]), axis)
        m = np.abs(a - b) > 0.2
        for k in ("hybrid", "volume", "es"):
            f = frames[k].astype(np.int32)
            j = np.max(np.abs(np.diff(f, axis=axis)), axis=-1)
            res.setdefault(k, []).append(j[m])
    out = {"pairs": int(sum(x.size for x in res["hybrid"]))}
    for k, parts in res.items():
        j = np.concatenate(parts) / 257
        out[k] = {"mean": float(j.mean()) if j.size else 0.0, "p99": float(np.percentile(j, 99)) if j.size else 0.0, "max": float(j.max()) if j.size else 0.0}
    hj = np.concatenate(res["hybrid"]) / 257
    vj = np.concatenate(res["volume"]) / 257
    ej = np.concatenate(res["es"]) / 257
    out["hybrid_exceeds_both_by_10"] = float(np.mean(hj > np.maximum(vj, ej) + 10)) if hj.size else 0.0
    out["hybrid_exceeds_both_by_3"] = float(np.mean(hj > np.maximum(vj, ej) + 3)) if hj.size else 0.0
    return out


def temporal(maps):
    res = {}
    w = pixel_weights()
    for lab, seq in NEIGHBOURS.items():
        Y = {}
        for f in seq:
            fl = M.fields(maps, "base", f)
            Y[f] = {k: M.model_of(fl, k)[0][..., 1] for k in ("volume", "hybrid", "es")}
        ref = float((w * Y[seq[2]]["volume"]).sum())   # the sphere-mean calibrated V luminance per pixel
        rows = []
        for a, b in zip(seq[:-1], seq[1:]):
            row = {"frames": [a, b]}
            for k in ("volume", "hybrid", "es"):
                d = np.abs(Y[b][k] - Y[a][k])
                tot_a, tot_b = (w * Y[a][k]).sum(), (w * Y[b][k]).sum()
                row[k] = {"total_change": float(tot_b / tot_a - 1), "frac_over_1pc_of_mean": float((w * (d > 0.01 * ref)).sum())}
            rows.append(row)
        res[lab] = rows
    return res


def pack_compact(frames, base):
    out = {base: pack_rgb16(frames[base])}
    for k, a in frames.items():
        if k != base:
            out[k] = pack_rgb16(((a.astype(np.int64) - frames[base].astype(np.int64)) & 0xFFFF).astype(np.uint16))
    return out


def decode(path, base="es"):
    from science06_analysis import _undo
    with np.load(path, allow_pickle=False) as z:
        b = _undo(z[base], 3)
        return {k: (b if k == base else ((_undo(z[k], 3).astype(np.int64) + b.astype(np.int64)) & 0xFFFF).astype(np.uint16)) for k in z.files}


def main(run, run07, maps, out):
    from cosmic_engine.cinema import view
    run, run07, maps, out = map(Path, (run, run07, maps, out))
    out.mkdir(parents=True, exist_ok=True)
    w, masks = pixel_weights(), regions()
    r = json.loads((run / "results.json").read_text(encoding="utf-8"))
    manifest = json.loads((maps / "data" / "manifest.json").read_text(encoding="utf-8"))
    res = {"run": run.name, "renderer": r["renderer"], "driver": r["driver"], "states": {}, "temporal": temporal(maps)}
    rows = []
    for lab in STATES:
        F = unpack_rgb16(run / (lab + "-rgb16.npz"))
        st = {"matched": {}, "variants": {}, "linear": {}}
        if lab in ("5rg", "horizon", "last"):
            G = unpack_rgb16(run07 / (lab + "-rgb16.npz"))
            st["control_vs_07"] = {k: metrics(F[k], G[k], w) for k in ("original", "plane", "es", "volume")}
        for a, b in manifest["pairs"] + [["plane", "original"]]:
            m = stats(code_difference(F[a], F[b]), w, masks)
            st["matched"][a + "_vs_" + b] = m
            for reg, rr in m["regions"].items():
                rows.append([lab, a + "_vs_" + b, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"], rr["within_over_10"]])
        D0 = F["volume"].astype(np.int32) - F["es"].astype(np.int32)
        for name, v, e in VARIANT_RESIDUALS:
            dd = (F[v].astype(np.int32) - F[e].astype(np.int32)) - D0
            st["variants"][name] = stats(np.max(np.abs(dd), -1), w, masks)
            st["variants"][name]["mean_signed_luma_codes"] = float((w * ((dd @ LUMA) / 257)).sum())
        cpu = unpack_map(maps / "data" / (lab + ".npz"))
        Y = {k: cpu[k][..., :3] @ LUMA for k in cpu}
        PY = float((w * Y["plane"]).sum())
        for a, b in (("volume", "es"), ("hybrid", "volume"), ("hybrid", "es"), ("volume_p15", "es_p15"), ("hybrid_p15", "volume_p15"), ("volume_p3", "es_p3")):
            dY = Y[a] - Y[b]
            st["linear"][a + "-" + b] = {"signed_over_P": float((w * dY).sum() / PY), "abs_over_P": float((w * np.abs(dY)).sum() / PY),
                                         "share_abs": {k: float((w * np.abs(dY))[m].sum() / (w * np.abs(dY)).sum()) for k, m in masks.items()}}
        st["boundary"] = boundary(F, cpu["es"][..., 3])
        st["luminance"] = {k: {q: r["states"][lab]["linear"][k][q] for q in ("nonpositive_nonblack_Y", "negative_Y", "out_of_gamut_positive_Y", "negative_channels")}
                           for k in ("original",) + tuple(manifest["kinds"])}
        st["unrecoverable_cover"] = {k: r["states"][lab]["linear"][k]["unrecoverable_cover"] for k in manifest["kinds"]}
        st["without_sky"] = {k: r["states"][lab]["without_sky"][k]["over_10"] for k in ("volume_vs_es", "hybrid_vs_volume")}
        st["additive"] = {k: r["states"][lab]["additive"][k]["over_10"] for k in ("volume_vs_es", "hybrid_vs_volume")}
        if lab in EVIDENCE:
            keep = ("es", "volume", "hybrid", "plane", "es_p15", "volume_p15", "hybrid_p15")
            dest = out / ("compact-rgb16-%s.npz" % lab)
            np.savez_compressed(dest, **pack_compact({k: F[k] for k in keep}, "es"))
            back = decode(dest)
            st["compact_evidence"] = {"file": dest.name, "bytes": dest.stat().st_size, "round_trip_exact": all(np.array_equal(back[k], F[k]) for k in keep)}
        imgs = {}
        vws = (("down", 0, -90, 100), ("left", -90, 0, 100), ("right", 90, 0, 100), ("front", 0, 0, 100), ("front40", 0, 0, 40))
        rowsv = [("E", "es"), ("V", "volume"), ("hybrid", "hybrid"), ("E p1.5", "es_p15"), ("V p1.5", "volume_p15")]
        for nm, k in rowsv:
            u8 = (F[k] >> 8).astype(np.uint8)
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(u8, yaw, pitch, fov=fov, size=300)
        dD = np.max(np.abs((F["volume_p15"].astype(np.int32) - F["es_p15"].astype(np.int32)) - D0), -1)
        for nm, d in (("V-E", code_difference(F["volume"], F["es"])), ("hybrid-V", code_difference(F["hybrid"], F["volume"])), ("dD p1.5", dD)):
            hm = heat(d.astype(float))
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(hm, yaw, pitch, fov=fov, size=300)
        labels = [n for n, _ in rowsv] + ["V-E", "hybrid-V", "dD p1.5"]
        sheet(imgs, labels, [v[0] for v in vws], "SCIENCE-01/08 %s (R = %.4f, frame %d): RTX display, b = 2.06; heat: max-channel code difference, log (1 blue, 3 teal, 10 yellow, 100 white); "
              "dD p1.5 = change of the signed V - E residual, heavier tail vs Gaussian" % (lab, manifest["states"][lab]["R"], manifest["states"][lab]["frame"]), out / ("views-%s.png" % lab))
        res["states"][lab] = st
        print(lab, "V-E over10 %.5f | Hy-V over10 %.5f | dD p15 over10 %.5f | boundary pairs %d hybrid>both+10 %.4f | control %s" % (
            st["matched"]["volume_vs_es"]["over_10"], st["matched"]["hybrid_vs_volume"]["over_10"], st["variants"]["p15"]["over_10"], st["boundary"]["pairs"],
            st["boundary"]["hybrid_exceeds_both_by_10"], {k: round(v["max"], 3) for k, v in st.get("control_vs_07", {}).items()}), flush=True)
    with open(out / "regions08.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10"])
        c.writerows(rows)
    (out / "display08.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:5])
