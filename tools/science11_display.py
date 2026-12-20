"""SCIENCE-01/11 display analysis of the replay08.py run (RTX 3050) on the /11 maps: constant support f = 0.7 ("f70"), the skin law matched
to its depth-one heights ("skm70") and the Gaussian at the same heights ("hg70"), each against the zero-force structure ("f0b", the /10
table with aligned blending). Adapted from tools/science10_display.py (unchanged).

  control     the Gaussian plane, surface and volume against the /10 run where the state was presented there (zero differences expected)
  matched     every manifest pair: solid-angle-weighted RGB16/257 maximum-channel differences over 1, 3, 10 codes, mean and maximum; the six
              disjoint cube faces (within-view fractions and shares of the total affected area) and the separate 100 x 100 degree forward window
  residual    the change of the signed V - E residual for each profile X: dD = (V_X - E_X) - (V_f0b - E_f0b) per channel, the same statistics
  linear      calibrated linear light before the display transform (the maps), against f0b: the signed and absolute change of E and of V, and of V - E, as
              fractions of the plane's light, with the share of |change| by region; the change of E and V coverage (sky) by region
  luminance   nonpositive luminance and negative channels from the runner (glare and sky are the runner's, unchanged)
  evidence    compact lossless RGB16 for the last frame and the peak intermediate state (argument): the Gaussian surface in the runner's packing and every other kind as a
              difference from it modulo 65536 (decode() in tools/science08_display.py)
  views       sheets: down, left, right, front (100 degrees) and a 40-degree forward crop
Usage: python tools/science11_display.py RUN_DIR RUN10_DIR MAPS_DIR OUT_DIR PEAK_STATE
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from science06_analysis import FACES, LUMA, code_difference, heat, metrics, pixel_weights, regions, sheet, unpack_map, unpack_rgb16  # noqa: E402
import science08_display as D8  # noqa: E402

INTERVENTIONS = tuple((x, "volume_" + x, "es_" + x) for x in ("f70", "skm70", "hg70"))
REF = ("f0b", "volume_f0b", "es_f0b")


def main(run, run08, maps, out, peak):
    from cosmic_engine.cinema import view
    run, run08, maps, out = map(Path, (run, run08, maps, out))
    EVIDENCE = ("last", peak)
    out.mkdir(parents=True, exist_ok=True)
    w, masks = pixel_weights(), regions()
    r = json.loads((run / "results.json").read_text(encoding="utf-8"))
    manifest = json.loads((maps / "data" / "manifest.json").read_text(encoding="utf-8"))
    res = {"run": run.name, "renderer": r["renderer"], "driver": r["driver"], "states": {}}
    rows = []
    for lab in manifest["states"]:
        F = unpack_rgb16(run / (lab + "-rgb16.npz"))
        st = {"matched": {}, "residual": {}, "linear": {}, "coverage": {}}
        if (run08 / (lab + "-rgb16.npz")).exists():
            G = unpack_rgb16(run08 / (lab + "-rgb16.npz"))
            st["control_vs_10"] = {k: metrics(F[k], G[k], w) for k in ("original", "plane", "es", "volume")}
        for a, b in manifest["pairs"] + [["plane", "original"]]:
            m = D8.stats(code_difference(F[a], F[b]), w, masks)
            st["matched"][a + "_vs_" + b] = m
            for reg, rr in m["regions"].items():
                rows.append([lab, a + "_vs_" + b, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"], rr["within_over_10"]])
        D0 = F[REF[1]].astype(np.int32) - F[REF[2]].astype(np.int32)
        for name, v, e in INTERVENTIONS:
            dd = (F[v].astype(np.int32) - F[e].astype(np.int32)) - D0
            st["residual"][name] = D8.stats(np.max(np.abs(dd), -1), w, masks)
            st["residual"][name]["mean_signed_luma_codes"] = float((w * ((dd @ LUMA) / 257)).sum())
            for reg, rr in st["residual"][name]["regions"].items():
                rows.append([lab, "dD_" + name, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"], rr["within_over_10"]])
        cpu = unpack_map(maps / "data" / (lab + ".npz"))
        Y = {k: cpu[k][..., :3] @ LUMA for k in cpu}
        C = {k: cpu[k][..., 3] for k in cpu}
        PY = float((w * Y["plane"]).sum())
        for name, v, e in INTERVENTIONS:
            row = {}
            for tag, a, b in (("E", e, REF[2]), ("V", v, REF[1])):
                dY = Y[a] - Y[b]
                row[tag] = {"signed_over_P": float((w * dY).sum() / PY), "abs_over_P": float((w * np.abs(dY)).sum() / PY),
                            "share_abs": {k: float((w * np.abs(dY))[m].sum() / max((w * np.abs(dY)).sum(), 1e-300)) for k, m in masks.items()}}
                dc = C[a] - C[b]
                st["coverage"]["%s_%s" % (tag, name)] = {"signed": float((w * dc).sum()), "abs": float((w * np.abs(dc)).sum()),
                                                         "by_region": {k: float((w * dc)[m].sum()) for k, m in masks.items()}}
            dD = (Y[v] - Y[e]) - (Y[REF[1]] - Y[REF[2]])
            row["D"] = {"signed_over_P": float((w * dD).sum() / PY), "abs_over_P": float((w * np.abs(dD)).sum() / PY),
                        "share_abs": {k: float((w * np.abs(dD))[m].sum() / max((w * np.abs(dD)).sum(), 1e-300)) for k, m in masks.items()}}
            st["linear"][name] = row
        for x in ("f0b", "f70", "skm70", "hg70"):
            dY = Y["volume_" + x] - Y["es_" + x]
            st["linear"][x + "_V-E"] = {"signed_over_P": float((w * dY).sum() / PY), "abs_over_P": float((w * np.abs(dY)).sum() / PY)}
        dY = Y["volume"] - Y["es"]
        st["linear"]["base_V-E"] = {"signed_over_P": float((w * dY).sum() / PY), "abs_over_P": float((w * np.abs(dY)).sum() / PY)}
        st["luminance"] = {k: {q: r["states"][lab]["linear"][k][q] for q in ("nonpositive_nonblack_Y", "negative_Y", "out_of_gamut_positive_Y", "negative_channels")}
                           for k in ("original",) + tuple(manifest["kinds"])}
        st["unrecoverable_cover"] = {k: r["states"][lab]["linear"][k]["unrecoverable_cover"] for k in manifest["kinds"]}
        st["without_sky"] = {k: r["states"][lab]["without_sky"][k]["over_10"] for k in r["states"][lab]["without_sky"]}
        if lab in EVIDENCE:
            keep = tuple(manifest["kinds"])
            dest = out / ("compact-rgb16-%s.npz" % lab)
            np.savez_compressed(dest, **D8.pack_compact({k: F[k] for k in keep}, "es"))
            back = D8.decode(dest)
            st["compact_evidence"] = {"file": dest.name, "bytes": dest.stat().st_size, "kinds": list(keep),
                                      "round_trip_exact": all(np.array_equal(back[k], F[k]) for k in keep)}
        imgs = {}
        vws = (("down", 0, -90, 100), ("left", -90, 0, 100), ("right", 90, 0, 100), ("front", 0, 0, 100), ("front40", 0, 0, 40))
        rowsv = [("E zero force", "es_f0b"), ("V zero force", "volume_f0b"), ("E f=0.7", "es_f70"), ("V f=0.7", "volume_f70"), ("V skin, matched", "volume_skm70"),
                 ("V Gaussian, matched", "volume_hg70")]
        for nm, k in rowsv:
            u8 = (F[k] >> 8).astype(np.uint8)
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(u8, yaw, pitch, fov=fov, size=300)
        heats = [("V-E f=0.7", code_difference(F["volume_f70"], F["es_f70"])), ("V-E skin", code_difference(F["volume_skm70"], F["es_skm70"])),
                 ("V-E Gaussian matched", code_difference(F["volume_hg70"], F["es_hg70"])), ("dE f=0.7", code_difference(F["es_f70"], F["es_f0b"])),
                 ("dE skin - f=0.7", code_difference(F["es_skm70"], F["es_f70"])), ("dV skin - f=0.7", code_difference(F["volume_skm70"], F["volume_f70"]))]
        for nm, d in heats:
            hm = heat(d.astype(float))
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(hm, yaw, pitch, fov=fov, size=300)
        labels = [n for n, _ in rowsv] + [n for n, _ in heats]
        sheet(imgs, labels, [v[0] for v in vws], "SCIENCE-01/11 %s (R = %.4f, frame %d): RTX display, b = 2.06; heat: max-channel code difference, log (1 blue, 3 teal, "
              "10 yellow, 100 white); f=0.7 = constant added support; skin = support above tau ~ 10 matched to the f=0.7 depth-one heights; Gaussian matched = the same heights"
              % (lab, manifest["states"][lab]["R"], manifest["states"][lab]["frame"]), out / ("views-%s.png" % lab))
        res["states"][lab] = st
        print(lab, "control max %s |" % ({k: round(v["max"], 3) for k, v in st.get("control_vs_10", {}).items()}),
              " ".join("%s V-E %.5f dD %.5f;" % (n, st["matched"][v + "_vs_" + e]["over_10"], st["residual"][n]["over_10"]) for n, v, e in INTERVENTIONS), flush=True)
    with open(out / "regions11.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10"])
        c.writerows(rows)
    (out / "display11.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:6])
