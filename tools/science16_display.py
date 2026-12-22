"""SCIENCE-01/16 display analysis of the replay08.py run (RTX 3050) on the /16 maps (tools/science16_maps.py): E with the prescribed source and with the matched controls
A (fully ionised), B (ionisation balance), C (+ H bound-free), D (+ He bound-free) under uniform heating, A and C under the ramp, and the labelled composite, on identical geometry.
  control     the base original, plane, surface and volume against the /15 run (zero differences expected)
  matched     every manifest pair: solid-angle-weighted RGB16/257 maximum-channel differences over 1, 3, 10 codes, mean, maximum and its direction, six disjoint
              cube faces and the separate forward 100 x 100 degree window
  linear      calibrated linear light of the maps: E/E_old, P/P_old, E/P; coverage (unchanged by construction); chromaticity of the mean colour
  evidence    compact lossless RGB16 for the last frame and 1.25 r_g;  views: sheets per state
Usage: python tools/science16_display.py RUN_DIR RUN15_DIR MAPS_DIR OUT_DIR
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

STRUCT = tuple((f"{x}-{t}", f"es_{x}", f"es_{x}{t}", f"plane_{x}{t}" if x == "skin" and t == "C" else None) for x, v in (("skin", ("A", "B", "C", "D", "MA", "MC", "X")), ("skinmu", ("A", "C"))) for t in v)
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
            st["control_vs_15"] = {k: metrics(F[k], G[k], w) for k in ("original", "plane", "es", "volume")}
        for a, b in manifest["pairs"] + [["plane", "original"]]:
            m = D8.stats(code_difference(F[a], F[b]), w, masks)
            st["matched"][a + "_vs_" + b] = m
            for reg, rr in m["regions"].items():
                rows.append([lab, a + "_vs_" + b, reg, rr["solid_angle"], rr["share_over_1"], rr["share_over_10"], rr["within_over_1"], rr["within_over_3"], rr["within_over_10"]])
        cpu = unpack_map(maps / "data" / (lab + ".npz"))
        Y = {k: cpu[k][..., :3] @ LUMA for k in cpu}
        C = {k: cpu[k][..., 3] for k in cpu}
        PY = float((w * Y["plane"]).sum())
        for a, b in manifest["pairs"]:
            d = code_difference(F[a], F[b])
            j, i = np.unravel_index(int(np.argmax(d)), d.shape)
            st["matched"][a + "_vs_" + b]["peak"] = {"codes": float(d[j, i]) / 257, "lon_deg": (i + 0.5) / d.shape[1] * 360 - 180, "lat_deg": 90 - (j + 0.5) / d.shape[0] * 180}
        for name, e, en, pn in STRUCT:
            Eo, En = (float((w * Y[k]).sum()) for k in (e, en))
            st["linear"][name] = {"E/E_old": En / Eo, "E_old/P_old-1": 100 * (Eo / PY - 1), "abs_dE_over_P": float((w * np.abs(Y[en] - Y[e])).sum() / PY)}
            if pn:
                Pn = float((w * Y[pn]).sum())
                st["linear"][name] |= {"P/P_old": Pn / PY, "E/P-1": 100 * (En / Pn - 1)}
            st["coverage"][name] = float(np.max(np.abs(C[en] - C[e])))
            st["chromaticity"][name] = {"E_old": chroma(cpu[e][..., :3], w), "E_new": chroma(cpu[en][..., :3], w)}
        st["chromaticity"]["plane"] = chroma(cpu["plane"][..., :3], w)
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
        rowsv = [("plane, prescribed", "plane"), ("E skin prescribed", "es_skin"), ("E skin A", "es_skinA"), ("E skin B", "es_skinB"), ("E skin C", "es_skinC"), ("E skin C, ramp", "es_skinMC"),
                 ("E skin C composite", "es_skinX"), ("E skinmu C", "es_skinmuC")]
        for nm, k in rowsv:
            u8 = (F[k] >> 8).astype(np.uint8)
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(u8, yaw, pitch, fov=fov, size=300)
        heats = [("skin C vs prescribed", code_difference(F["es_skinC"], F["es_skin"])), ("skin B vs A", code_difference(F["es_skinB"], F["es_skinA"])), ("skin C vs B", code_difference(F["es_skinC"], F["es_skinB"])),
                 ("skin D vs C", code_difference(F["es_skinD"], F["es_skinC"])), ("skin C, ramp vs uniform", code_difference(F["es_skinMC"], F["es_skinC"]))]
        for nm, d in heats:
            hm = heat(d.astype(float))
            for name, yaw, pitch, fov in vws:
                imgs[(nm, name)] = view(hm, yaw, pitch, fov=fov, size=300)
        labels = [n for n, _ in rowsv] + [n for n, _ in heats]
        sheet(imgs, labels, [v[0] for v in vws], "SCIENCE-01/16 %s (R = %.4f, frame %d): RTX display; A fully ionised, B ionisation balance, C with H bound-free, D with He; "
              "heat: max-channel code difference, log (1 blue, 3 teal, 10 yellow, 100 white)"
              % (lab, manifest["states"][lab]["R"], manifest["states"][lab]["frame"]), out / ("views-%s.png" % lab))
        res["states"][lab] = st
        print(lab, "control max %s |" % ({k: round(v["max"], 3) for k, v in st.get("control_vs_15", {}).items()}),
              " ".join("%s E %.3f%s;" % (n, x["E/E_old"], " E/P %.2f->%.2f" % (x["E_old/P_old-1"], x["E/P-1"]) if "E/P-1" in x else "") for n, x in st["linear"].items()), flush=True)
    with open(out / "regions16.csv", "w", newline="") as f:
        c = csv.writer(f)
        c.writerow(["state", "pair", "region", "solid_angle", "share_over_1", "share_over_10", "within_over_1", "within_over_3", "within_over_10"])
        c.writerows(rows)
    (out / "display16.json").write_text(json.dumps(res, indent=1, allow_nan=False), encoding="utf-8")
    return res


if __name__ == "__main__":
    main(*sys.argv[1:5])
