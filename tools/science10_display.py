"""SCIENCE-01/10 display analysis of the replay08.py run (RTX 3050) on the /10 maps: the grey hydrostatic structure ("solved") and the
RMS-matched Gaussian ("rmsg") against the /09 Gaussian. Adapted from tools/science09_display.py (unchanged).

  control     the Gaussian plane, surface and volume against the /09 run where the state was presented there (zero differences expected)
  matched     every manifest pair: solid-angle-weighted RGB16/257 maximum-channel differences over 1, 3, 10 codes, mean and maximum; the six
              disjoint cube faces (within-view fractions and shares of the total affected area) and the separate 100 x 100 degree forward window
  residual    the change of the signed V - E residual for each profile X: dD = (V_X - E_X) - (V - E) per channel, the same statistics
  linear      calibrated linear light before the display transform (the maps): the signed and absolute change of E and of V, and of V - E, as
              fractions of the plane's light, with the share of |change| by region; the change of E and V coverage (sky) by region
  luminance   nonpositive luminance and negative channels from the runner (glare and sky are the runner's, unchanged)
  evidence    compact lossless RGB16 for the last frame and the peak intermediate state (argument): the Gaussian surface in the runner's packing and every other kind as a
              difference from it modulo 65536 (decode() in tools/science08_display.py)
  views       sheets: down, left, right, front (100 degrees) and a 40-degree forward crop
Usage: python tools/science10_display.py RUN_DIR RUN09_DIR MAPS_DIR OUT_DIR PEAK_STATE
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

INTERVENTIONS = (("solved", "volume_solved", "es_solved"), ("rmsg", "volume_rmsg", "es_rmsg"))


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
            st["control_vs_09"] = {k: metrics(F[k], G[k], w) for k in ("original", "plane", "es", "volume")}
        for a, b in manifest["pairs"] + [["plane", "original"]]:
            m = D8.stats(code_difference(F[a], F[b]), w, masks)
            st["matched"][a + "_vs_" + b] = m
            for reg, rr in m["regions"].items():
                rows.append([lab, a + "_vs_" + b, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"], rr["within_over_10"]])
        D0 = F["volume"].astype(np.int32) - F["es"].astype(np.int32)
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
            for tag, a, b in (("E", e, "es"), ("V", v, "volume")):
                dY = Y[a] - Y[b]
                row[tag] = {"signed_over_P": float((w * dY).sum() / PY), "abs_over_P": float((w * np.abs(dY)).sum() / PY),
                            "share_abs": {k: float((w * np.abs(dY))[m].sum() / max((w * np.abs(dY)).sum(), 1e-300)) for k, m in masks.items()}}
                dc = C[a] - C[b]
                st["coverage"]["%s_%s" % (tag, name)] = {"signed": float((w * dc).sum()), "abs": float((w * np.abs(dc)).sum()),
                                                         "by_region": {k: float((w * dc)[m].sum()) for k, m in masks.items()}}
            dD = (Y[v] - Y[e]) - (Y["volume"] - Y["es"])
            row["D"] = {"signed_over_P": float((w * dD).sum() / PY), "abs_over_P": float((w * np.abs(dD)).sum() / PY),
                        "share_abs": {k: float((w * np.abs(dD))[m].sum() / max((w * np.abs(dD)).sum(), 1e-300)) for k, m in masks.items()}}
            st["linear"][name] = row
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
        rowsv = [("E Gaussian", "es"), ("V Gaussian", "volume"), ("E solved", "es_solved"), ("V solved", "volume_solved"), ("E RMS-matched", "es_rmsg")]
        for nm, k in rowsv:
            u8 = (F[k] >> 8).astype(np.uint8)
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(u8, yaw, pitch, fov=fov, size=300)
        heats = [("V-E Gaussian", code_difference(F["volume"], F["es"])), ("V-E solved", code_difference(F["volume_solved"], F["es_solved"])),
                 ("dE solved", code_difference(F["es_solved"], F["es"])), ("dV solved", code_difference(F["volume_solved"], F["volume"])),
                 ("dE solved-RMS", code_difference(F["es_solved"], F["es_rmsg"])),
                 ("dD solved", np.max(np.abs((F["volume_solved"].astype(np.int32) - F["es_solved"].astype(np.int32)) - D0), -1))]
        for nm, d in heats:
            hm = heat(d.astype(float))
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(hm, yaw, pitch, fov=fov, size=300)
        labels = [n for n, _ in rowsv] + [n for n, _ in heats]
        sheet(imgs, labels, [v[0] for v in vws], "SCIENCE-01/10 %s (R = %.4f, frame %d): RTX display, b = 2.06; heat: max-channel code difference, log (1 blue, 3 teal, "
              "10 yellow, 100 white); solved = grey hydrostatic structure, RMS = Gaussian with the solved RMS height; dD = change of the signed V - E residual"
              % (lab, manifest["states"][lab]["R"], manifest["states"][lab]["frame"]), out / ("views-%s.png" % lab))
        res["states"][lab] = st
        print(lab, "control max %s | V-E over10 %.5f |" % ({k: round(v["max"], 3) for k, v in st.get("control_vs_09", {}).items()}, st["matched"]["volume_vs_es"]["over_10"]),
              " ".join("%s dV %.5f dE %.5f dD %.5f;" % (n, st["matched"][v + "_vs_volume"]["over_10"], st["matched"][e + "_vs_es"]["over_10"], st["residual"][n]["over_10"])
                       for n, v, e in INTERVENTIONS), flush=True)
    with open(out / "regions10.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10"])
        c.writerows(rows)
    (out / "display10.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:6])
