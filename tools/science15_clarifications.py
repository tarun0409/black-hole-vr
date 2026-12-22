"""SCIENCE-01/15: the /14 review figures recomputed from the saved /14 records -> OUT/clarifications14.json.
  audit   surface flux and integrated local imbalance over the 312 table diagnostics; the largest fraction of the power either control moves
  film    skin70-C0.1 last frame E_new/E0 and E/P - 1 for both controls (kept as separate measures)
  V       V/E - 1 at both states from the /14 draws: the /14 estimate (weights of the cached tracer, ratio to the re-integrated ray); the direct total with
          the /14 path; with the converged path and the /14 table reading (redo-lnS files); with the converged path and the corrected table reading
          (redo files); and the prescribed re-integration against the cached total"""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
S14, S15 = (ROOT / "renders/refinements/SCIENCE-01" / n for n in ("14", "15"))


def repaired():
    B, O = S14 / "cpu/vsample", S15 / "v14"
    res = {}
    for case in ("none-C1", "skin70-C0.1", "skinmu-C0.1"):
        for state in ("1.25rg", "last"):
            s = {t: json.loads((B / t / f"{case}-{state}.json").read_text(encoding="utf-8")) for t in ("rho", "ramp")}
            out = {}
            for k in range(4):
                new, lnS = (json.loads((O / f"{n}-{case}-{state}-{k}.json").read_text(encoding="utf-8"))["rays"] for n in ("redo", "redo-lnS"))
                acc = dict.fromkeys(("prescribed_14path", "prescribed", *(f"{q}_{t}" for q in ("ratio14", "direct_14path", "direct_path_only", "direct") for t in s)), 0.0)
                for h, e in s["rho"]["strata"].items():
                    j = [i for i, r in enumerate(new) if r["stratum"] == h]
                    if not j:
                        continue
                    f = lambda src, q: np.array([src[i][q] for i in j])
                    V0, Vh = f(new, "V0"), e["V0_share"] * s["rho"]["V0_total"]
                    for t in s:
                        old = s[t]["repeats"][k]["rays"]
                        c = np.clip([old[i]["E_new"] / old[i]["E0"] if old[i]["E0"] > 0 else 0 for i in j], 0, 1.5)
                        K, v14 = s[t]["strata"][h]["control_total"], f(old, "V_new")
                        for q, v in (("ratio14", v14 / f(old, "V_old")), ("direct_14path", v14 / V0), ("direct_path_only", f(lnS, "V_new_" + t) / V0), ("direct", f(new, "V_new_" + t) / V0)):
                            acc[f"{q}_{t}"] += K + Vh * (v - c).mean()
                    acc["prescribed_14path"] += Vh * (f(s["rho"]["repeats"][k]["rays"], "V_old") / V0).mean()
                    acc["prescribed"] += Vh * (f(new, "V_old") / V0).mean()
                for q, v in acc.items():
                    out.setdefault(q, []).append(100 * (v / (s[q.split("_")[-1]]["E_new_total"] if q[0] != "p" else s["rho"]["E0_total"]) - 1))
            out["ramp_minus_rho"] = [a - b for a, b in zip(out["direct_ramp"], out["direct_rho"])]
            r = {q: [float(np.mean(v)), float(np.std(v, ddof=1) / 2)] for q, v in out.items()}
            res[f"{case}-{state}"] = r | {"cached_V0/E0-1": s["rho"]["V0/E0-1"]}
            print("%-12s %-6s" % (case, state), {q: ("%+.3f +- %.3f" % tuple(v) if isinstance(v, list) else round(v, 3)) for q, v in res[f"{case}-{state}"].items()}, flush=True)
    return res


def main(out):
    rows = []
    for law in ("rho", "ramp"):
        for f in sorted((S14 / "source" / law).glob("*.json")):
            d = json.loads(f.read_text(encoding="utf-8"))["diagnostics"]
            rows += [(law, f.stem, e) for e in d["main"] + d["held"]]
    imb = np.array([e["int_abs_imbalance/F0"] for _, _, e in rows])
    te = np.array([e["Teff"] for _, _, e in rows])
    w = rows[int(imb.argmax())]
    mv = [x[law]["moved_fraction"] for f in (S14 / "feasibility").glob("scan-*.json") for x in json.loads(f.read_text(encoding="utf-8")) for law in ("rho", "ramp")]
    res = {"audit": {"entries": len(rows), "max_surface_error": float(max(abs(e["Fsurf/F0"] - 1) for _, _, e in rows)), "imbalance_above_1e-3": int((imb > 1e-3).sum()),
                     "of_which_Teff_ge_1e4": int(((imb > 1e-3) & (te >= 1e4)).sum()), "worst": {"value": float(imb.max()), "law": w[0], "case": w[1], "r": w[2]["r"]},
                     "max_moved_fraction": float(max(mv))}}
    s = json.loads((S14 / "tables/film14.json").read_text(encoding="utf-8"))
    res["film"] = {law: {"E_new/E0": s[law]["skin70-C0.1"]["states"]["last"]["Enew/E0"], "E/P-1": s[law]["skin70-C0.1"]["states"]["last"]["E/P new"]} for law in ("rho", "ramp")}
    res["V"] = repaired()
    res["table_reading"] = {f.stem[7:]: json.loads(f.read_text(encoding="utf-8")) for f in sorted((S15 / "v14").glob("tables-*.json"))}
    for case in ("none-C1", "skin70-C0.1", "skinmu-C0.1"):
        for state in ("last", "1.25rg"):
            res["V"][f"{case}-{state}"]["support"] = json.loads((S15 / f"v14/support-{case}-{state}.json").read_text(encoding="utf-8"))["photon_ring_edge"]
        res["V"][f"{case}-population"] = json.loads((S15 / f"v14/population-{case}-last.json").read_text(encoding="utf-8"))
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "clarifications14.json").write_text(json.dumps(res, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps({k: res[k] for k in ("audit", "film")}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else S15 / "clarifications")
