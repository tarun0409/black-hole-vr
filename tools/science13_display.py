"""SCIENCE-01/13 display analysis of the replay08.py run (RTX 3050) on the /13 maps: the old (prescribed) E and plane against the same
geometry with the solved spectra (suffix n) for the f = 0.7 C = 1, skin70 C = 0.1 and skin70-mu C = 0.1 structures.

  control     the base plane, surface and volume against the /12 run (zero differences expected)
  matched     every manifest pair: solid-angle-weighted RGB16/257 maximum-channel differences over 1, 3, 10 codes, by region
  linear      calibrated linear light (the maps): the change of E and of the plane with the spectra, as fractions of the plane's light; the
              ratio E_new/P_new against E_old/P_old; E_new across structures; chromaticity (x, y of the light-weighted mean colour)
  coverage    E coverage is unchanged by construction (the spectra change only the source); checked
  evidence    compact lossless RGB16 for the last frame and 1.25 r_g
  views       sheets: down, left, right, front (100 degrees) and a 40-degree forward crop
Usage: python tools/science13_display.py RUN_DIR RUN12_DIR MAPS_DIR OUT_DIR
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from science06_analysis import LUMA, code_difference, heat, metrics, pixel_weights, regions, sheet, unpack_map, unpack_rgb16  # noqa: E402
import science08_display as D8  # noqa: E402

STRUCT = (("f70", "es_f70", "es_f70n", "plane_f70n"), ("skin", "es_skin", "es_skinn", "plane_skinn"), ("skinmu", "es_skinmu", "es_skinmun", "plane_skinmun"))
EVIDENCE = ("last", "1.25rg")
M_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])


def chroma(rgb, w):
    X = (w[..., None] * rgb).reshape(-1, 3).sum(0) @ M_XYZ.T
    return [float(X[0] / X.sum()), float(X[1] / X.sum())]


def main(run, run12, maps, out):
    from cosmic_engine.cinema import view
    run, run12, maps, out = map(Path, (run, run12, maps, out))
    out.mkdir(parents=True, exist_ok=True)
    w, masks = pixel_weights(), regions()
    r = json.loads((run / "results.json").read_text(encoding="utf-8"))
    manifest = json.loads((maps / "data" / "manifest.json").read_text(encoding="utf-8"))
    res = {"run": run.name, "renderer": r["renderer"], "driver": r["driver"], "states": {}}
    rows = []
    for lab in manifest["states"]:
        F = unpack_rgb16(run / (lab + "-rgb16.npz"))
        st = {"matched": {}, "linear": {}, "coverage": {}, "chromaticity": {}}
        if (run12 / (lab + "-rgb16.npz")).exists():
            G = unpack_rgb16(run12 / (lab + "-rgb16.npz"))
            st["control_vs_12"] = {k: metrics(F[k], G[k], w) for k in ("original", "plane", "es", "volume")}
        for a, b in manifest["pairs"] + [["plane", "original"]]:
            m = D8.stats(code_difference(F[a], F[b]), w, masks)
            st["matched"][a + "_vs_" + b] = m
            for reg, rr in m["regions"].items():
                rows.append([lab, a + "_vs_" + b, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"], rr["within_over_10"]])
        cpu = unpack_map(maps / "data" / (lab + ".npz"))
        Y = {k: cpu[k][..., :3] @ LUMA for k in cpu}
        C = {k: cpu[k][..., 3] for k in cpu}
        PY = float((w * Y["plane"]).sum())
        for name, e, en, pn in STRUCT:
            dE, dP = Y[en] - Y[e], Y[pn] - Y["plane"]
            Eo, En, Pn = (float((w * Y[k]).sum()) for k in (e, en, pn))
            st["linear"][name] = {"dE_signed_over_P": float((w * dE).sum() / PY), "dE_abs_over_P": float((w * np.abs(dE)).sum() / PY),
                                  "dP_signed_over_P": float((w * dP).sum() / PY), "E_old/P_old-1": 100 * (Eo / PY - 1), "E_new/P_new-1": 100 * (En / Pn - 1),
                                  "E_new/E_old": En / Eo, "P_new/P_old": Pn / PY,
                                  "dE_share_abs": {k: float((w * np.abs(dE))[m].sum() / max((w * np.abs(dE)).sum(), 1e-300)) for k, m in masks.items()}}
            st["coverage"][name] = float(np.max(np.abs(C[en] - C[e])))
            st["chromaticity"][name] = {"E_old": chroma(cpu[e][..., :3], w), "E_new": chroma(cpu[en][..., :3], w), "P_new": chroma(cpu[pn][..., :3], w)}
        st["chromaticity"]["plane"] = chroma(cpu["plane"][..., :3], w)
        for a, b in (("es_skinn", "es_f70n"), ("es_skinmun", "es_skinn"), ("es_skin", "es_f70"), ("es_skinmu", "es_skin")):
            d = Y[a] - Y[b]
            st["linear"][a + "_vs_" + b] = {"signed_over_P": float((w * d).sum() / PY), "abs_over_P": float((w * np.abs(d)).sum() / PY)}
        st["luminance"] = {k: {q: r["states"][lab]["linear"][k][q] for q in ("nonpositive_nonblack_Y", "negative_Y", "out_of_gamut_positive_Y", "negative_channels")}
                           for k in ("original",) + tuple(manifest["kinds"])}
        if lab in EVIDENCE:
            keep = tuple(manifest["kinds"])
            dest = out / ("compact-rgb16-%s.npz" % lab)
            np.savez_compressed(dest, **D8.pack_compact({k: F[k] for k in keep}, "es"))
            back = D8.decode(dest)
            st["compact_evidence"] = {"file": dest.name, "bytes": dest.stat().st_size, "kinds": list(keep),
                                      "round_trip_exact": all(np.array_equal(back[k], F[k]) for k in keep)}
        imgs = {}
        vws = (("down", 0, -90, 100), ("left", -90, 0, 100), ("right", 90, 0, 100), ("front", 0, 0, 100), ("front40", 0, 0, 40))
        rowsv = [("plane, prescribed", "plane"), ("E f=0.7 prescribed", "es_f70"), ("E f=0.7 solved spectra", "es_f70n"), ("E skin C0.1 prescribed", "es_skin"),
                 ("E skin C0.1 solved", "es_skinn"), ("E skinmu C0.1 prescribed", "es_skinmu"), ("E skinmu C0.1 solved", "es_skinmun"), ("plane skin solved", "plane_skinn")]
        for nm, k in rowsv:
            u8 = (F[k] >> 8).astype(np.uint8)
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(u8, yaw, pitch, fov=fov, size=300)
        heats = [("dE f=0.7 (spectra)", code_difference(F["es_f70n"], F["es_f70"])), ("dE skin (spectra)", code_difference(F["es_skinn"], F["es_skin"])),
                 ("dE skinmu (spectra)", code_difference(F["es_skinmun"], F["es_skinmu"])), ("E solved skin vs f=0.7", code_difference(F["es_skinn"], F["es_f70n"])),
                 ("E solved skinmu vs skin", code_difference(F["es_skinmun"], F["es_skinn"]))]
        for nm, d in heats:
            hm = heat(d.astype(float))
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(hm, yaw, pitch, fov=fov, size=300)
        labels = [n for n, _ in rowsv] + [n for n, _ in heats]
        sheet(imgs, labels, [v[0] for v in vws], "SCIENCE-01/13 %s (R = %.4f, frame %d): RTX display, b = 2.06; solved = old x band ratio of the solved free-free spectrum "
              "to the prescribed source at (r, mu, g); heat: max-channel code difference, log (1 blue, 3 teal, 10 yellow, 100 white)"
              % (lab, manifest["states"][lab]["R"], manifest["states"][lab]["frame"]), out / ("views-%s.png" % lab))
        res["states"][lab] = st
        print(lab, "control max %s |" % ({k: round(v["max"], 3) for k, v in st.get("control_vs_12", {}).items()}),
              " ".join("%s E/P %.2f->%.2f E %.3f P %.3f;" % (n, x["E_old/P_old-1"], x["E_new/P_new-1"], x["E_new/E_old"], x["P_new/P_old"]) for n, x in
                       ((n, st["linear"][n]) for n, *_ in STRUCT)), flush=True)
    with open(out / "regions13.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10"])
        c.writerows(rows)
    (out / "display13.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:5])
