"""SCIENCE-01/07 display analysis: the source slope's effect on the matched RTX presentations (two unchanged replay06.py runs).

Inputs: the runner folders for slope 1.5 and slope 2.06 (both from the same /07 two-basis bake), the /06 runner folder (control), the
/07 map folders. All frames are the runner's lossless RGB16 (unpacked with tools/science06_analysis.py).

  control     /07 slope 2.06 frames against the /06 frames, every model (the reconstructed maps differ from /06 only in binary16
              rounding and a few surface-edge pixels).
  matched     per slope: volume vs surface, volume vs plane, surface vs plane, and the matched CPU plane vs the GPU original (the
              numerical floor), with RGB16/257 maximum-channel differences over 1, 3, 10 codes, mean, max, the six disjoint cube faces
              (their solid-angle-weighted fractions add up to the sphere's) and the 100 x 100 degree forward window separately.
  source      the change of slope within each model: plane, surface and volume at 1.5 against 2.06.
  residual    the paired change of the signed volume-minus-surface residual: D_b = V_b - E_b per channel in RGB16 units and
              dD = D_1.5 - D_2.06; d = max over channels |dD|; the same statistics and faces. In linear light (calibrated maps, before
              sky, glare and display) the integral of |dD_Y| over the sphere relative to the plane's Y.
  luminance   from the runner: nonpositive luminance (Y <= 0, not black) and positive-luminance pixels with a negative channel.
  evidence    compact lossless RGB16 of the surface and volume frames at both slopes for chosen states: the surface at 2.06 in the
              runner's packing and the other three frames as differences from it modulo 65536, packed the same way; decode().
  views       sheets of six 100-degree directions plus a 40-degree forward crop (the near-hole arc).
Usage: python tools/science07_display.py RUN_1.5 RUN_2.06 RUN_06 MAPS_DIR OUT_DIR
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from science06_analysis import (FACES, LUMA, STATES, _undo, code_difference, heat, metrics, pack_rgb16, pixel_weights,  # noqa: E402
                                regional, regions, sheet, unpack_map, unpack_rgb16)

KINDS = ("plane", "es", "volume")
EVIDENCE_STATES = ("last", "5rg")


def residual_metrics(dd, w, masks):
    d = np.max(np.abs(dd), axis=-1)
    out = {**{"over_%d" % k: float((w * (d > 257 * k)).sum()) for k in (1, 3, 10)}, "mean": float((w * d).sum() / 257), "max": float(d.max() / 257)}
    reg = {}
    for name, m in masks.items():
        area = float(w[m].sum())
        reg[name] = {"solid_angle": area, **{"within_over_%d" % k: float((w * (d > 257 * k))[m].sum() / area) for k in (1, 3, 10)},
                     **{"share_over_%d" % k: (float((w * (d > 257 * k))[m].sum() / (w * (d > 257 * k)).sum()) if (d > 257 * k).any() else 0.0) for k in (1, 3, 10)},
                     "mean_codes": float((w * d)[m].sum() / area / 257)}
    out["regions"] = reg
    return out


def face_check(reg, total):
    """The six disjoint faces reconstruct the sphere's fraction: sum over faces of within * solid angle."""
    return {k: abs(sum(reg[f]["within_" + k] * reg[f]["solid_angle"] for f in FACES) - total[k]) for k in ("over_1", "over_3", "over_10")}


def pack_compact(frames):
    """frames: dict of (H, W, 3) uint16 with keys es@2.06, volume@2.06, es@1.5, volume@1.5 -> dict of packed byte planes."""
    base = frames["es@2.06"]
    out = {"es@2.06": pack_rgb16(base)}
    for k, a in frames.items():
        if k == "es@2.06":
            continue
        out[k] = pack_rgb16(((a.astype(np.int64) - base.astype(np.int64)) & 0xFFFF).astype(np.uint16))
    return out


def decode(path):
    """Inverse of pack_compact: the four exact RGB16 frames."""
    with np.load(path, allow_pickle=False) as z:
        base = _undo(z["es@2.06"], 3)
        out = {"es@2.06": base}
        for k in z.files:
            if k != "es@2.06":
                out[k] = ((_undo(z[k], 3).astype(np.int64) + base.astype(np.int64)) & 0xFFFF).astype(np.uint16)
    return out


def main(run15, run206, run06, maps, out):
    from cosmic_engine.cinema import view
    run15, run206, run06, maps, out = map(Path, (run15, run206, run06, maps, out))
    out.mkdir(parents=True, exist_ok=True)
    w, masks = pixel_weights(), regions()
    res = {"runs": {}, "states": {}}
    for name, run in (("1.5", run15), ("2.06", run206), ("06", run06)):
        r = json.loads((run / "results.json").read_text(encoding="utf-8"))
        res["runs"][name] = {"folder": run.name, "renderer": r.get("renderer"), "driver": r.get("driver"), "commit": r.get("commit"), "maps": r.get("maps"),
                             "runner": r.get("runner")}
    rows = []
    for label in STATES:
        F = {"1.5": unpack_rgb16(run15 / (label + "-rgb16.npz")), "2.06": unpack_rgb16(run206 / (label + "-rgb16.npz")),
             "06": unpack_rgb16(run06 / (label + "-rgb16.npz"))}
        st = {"control_07_vs_06": {k: metrics(F["2.06"][k], F["06"][k], w) for k in ("original",) + KINDS}, "matched": {}, "source": {},
              "residual": {}, "luminance": {}}
        for b in ("1.5", "2.06"):
            st["matched"][b] = {}
            for a, c in (("volume", "es"), ("volume", "plane"), ("es", "plane"), ("plane", "original")):
                m = metrics(F[b][a], F[b][c], w)
                m["regions"] = regional(F[b][a], F[b][c], w, masks)
                m["face_reconstruction_error"] = face_check(m["regions"], m)
                st["matched"][b][a + "_vs_" + c] = m
                for reg, rr in m["regions"].items():
                    rows.append([label, b, a + "_vs_" + c, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"],
                                 rr["within_over_3"], rr["within_over_10"], rr["mean_codes"]])
            r = json.loads(((run15 if b == "1.5" else run206) / "results.json").read_text(encoding="utf-8"))["states"][label]
            st["luminance"][b] = {k: {"nonpositive_nonblack_Y": r["linear"][k]["nonpositive_nonblack_Y"], "negative_Y": r["linear"][k]["negative_Y"],
                                      "positive_Y_with_negative_channel": r["linear"][k]["out_of_gamut_positive_Y"],
                                      "negative_channels": r["linear"][k]["negative_channels"], "negative_Y_magnitude": r["linear"][k]["negative_Y_magnitude"],
                                      "mean_Y": r["linear"][k]["mean_Y"]} for k in ("original",) + KINDS}
        for k in KINDS:
            m = metrics(F["1.5"][k], F["2.06"][k], w)
            m["regions"] = regional(F["1.5"][k], F["2.06"][k], w, masks)
            st["source"][k] = m
            for reg, rr in m["regions"].items():
                rows.append([label, "1.5-2.06", k, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"],
                             rr["within_over_10"], rr["mean_codes"]])
        D = {b: F[b]["volume"].astype(np.int32) - F[b]["es"].astype(np.int32) for b in ("1.5", "2.06")}
        dd = D["1.5"] - D["2.06"]
        st["residual"]["display"] = residual_metrics(dd, w, masks)
        st["residual"]["display"]["face_reconstruction_error"] = face_check(st["residual"]["display"]["regions"], st["residual"]["display"])
        # signed sums: does the slope change make the volume brighter or dimmer than the surface, on screen
        st["residual"]["display"]["mean_signed_codes_maxchannel_luma"] = float((w * ((dd @ np.array([0.2126, 0.7152, 0.0722])) / 257)).sum())
        # linear light, calibrated maps (before sky, glare and display)
        cpu = {b: unpack_map(maps / ("slope-" + b) / "data" / (label + ".npz")) for b in ("1.5", "2.06")}
        Y = {b: {k: cpu[b][k][..., :3] @ LUMA for k in KINDS} for b in cpu}
        PY = float((w * Y["2.06"]["plane"]).sum())
        dY = (Y["1.5"]["volume"] - Y["1.5"]["es"]) - (Y["2.06"]["volume"] - Y["2.06"]["es"])
        lin = {"abs_dD_Y_over_plane_Y": float((w * np.abs(dY)).sum() / PY), "signed_dD_Y_over_plane_Y": float((w * dY).sum() / PY)}
        for b in ("1.5", "2.06"):
            d = Y[b]["volume"] - Y[b]["es"]
            lin["abs_VE_Y_over_plane_Y@" + b] = float((w * np.abs(d)).sum() / PY)
            lin["signed_VE_Y_over_plane_Y@" + b] = float((w * d).sum() / PY)
            lin["redistributed_VE_over_plane_Y@" + b] = float(((w * np.abs(d)).sum() - abs((w * d).sum())) / 2 / PY)
            lin["share_abs_VE@" + b] = {k: float((w * np.abs(d))[m].sum() / (w * np.abs(d)).sum()) for k, m in masks.items()}
        lin["share_abs_dD"] = {k: float((w * np.abs(dY))[m].sum() / (w * np.abs(dY)).sum()) for k, m in masks.items()}
        st["residual"]["linear"] = lin
        res["states"][label] = st
        # compact lossless evidence
        if label in EVIDENCE_STATES:
            fr = {"es@2.06": F["2.06"]["es"], "volume@2.06": F["2.06"]["volume"], "es@1.5": F["1.5"]["es"], "volume@1.5": F["1.5"]["volume"]}
            dest = out / ("compact-rgb16-%s.npz" % label)
            np.savez_compressed(dest, **pack_compact(fr))
            back = decode(dest)
            res["states"][label]["compact_evidence"] = {"file": dest.name, "bytes": dest.stat().st_size,
                                                        "round_trip_exact": all(np.array_equal(back[k], fr[k]) for k in fr)}
        # views
        imgs = {}
        vws = (("front", 0, 0, 100), ("left", -90, 0, 100), ("right", 90, 0, 100), ("back", 180, 0, 100), ("up", 0, 90, 100), ("down", 0, -90, 100),
               ("front40", 0, 0, 40))
        for b in ("2.06", "1.5"):
            for k in ("es", "volume"):
                u8 = (F[b][k] >> 8).astype(np.uint8)
                for name, yaw, pitch, fov in vws:
                    imgs[("%s %s" % (k, b), name)] = view(u8, yaw, pitch, fov=fov, size=300)
            hm = heat(code_difference(F[b]["volume"], F[b]["es"]).astype(float))
            for name, yaw, pitch, fov in vws:
                imgs[("V-E %s" % b, name)] = view(hm, yaw, pitch, fov=fov, size=300)
        hm = heat(np.max(np.abs(dd), axis=-1).astype(float))
        for name, yaw, pitch, fov in vws:
            imgs[("dD 1.5-2.06", name)] = view(hm, yaw, pitch, fov=fov, size=300)
        rlab = ["es 2.06", "volume 2.06", "es 1.5", "volume 1.5", "V-E 2.06", "V-E 1.5", "dD 1.5-2.06"]
        sheet(imgs, rlab, [v[0] for v in vws],
              "SCIENCE-01/07 %s: RTX display, limb slope 2.06 vs 1.5; heat: max-channel code difference, log (1 blue, 3 teal, 10 yellow, 100 white); "
              "dD = change of the signed volume-minus-surface residual" % label, out / ("views-slopes-%s.png" % label))
        print(label, "V/E over10 2.06 %.5f 1.5 %.5f | dD over1 %.5f over10 %.6f max %.1f | control max %s" % (
            st["matched"]["2.06"]["volume_vs_es"]["over_10"], st["matched"]["1.5"]["volume_vs_es"]["over_10"], st["residual"]["display"]["over_1"],
            st["residual"]["display"]["over_10"], st["residual"]["display"]["max"], max(v["max"] for v in st["control_07_vs_06"].values())), flush=True)
    with open(out / "regions07.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "slope", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10", "mean_codes"])
        c.writerows(rows)
    (out / "display07.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:6])
