"""SCIENCE-01/09 report tables from the analysis outputs (markdown on stdout).

Usage: python tools/science09_tables.py TABLES_DIR ANALYSIS_DIR
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

KEY = ("opening-300rg", "300rg", "14rg", "5rg", "horizon", "1.25rg", "last")
CASES = ("ti1", "to20", "tio", "ti025", "to5", "to1")


def pct(x, n=4):
    return ("%+." + str(n) + "f") % (100 * x)


def main(tables, analysis):
    s = json.loads((Path(tables) / "summary09.json").read_text(encoding="utf-8"))
    d = json.loads((Path(analysis) / "display09.json").read_text(encoding="utf-8"))
    print("### Factorial (percent of P0; i = inner, o = outer, x = interaction)\n")
    print("| family | state | (V-E)/P0 Q0 | i | o | x | V/E-1 Q0 | i | o | x | abs dD i | abs dD o |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for f, r in s["factorial"].items():
        for lab in ("300rg", "horizon", "1.25rg", "last"):
            if lab not in r["rows"]:
                continue
            w = r["rows"][lab]
            a, b = w["(V-E)/P0"], w["V/E-1"]
            print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %.4f | %.4f |" % (
                f, lab, pct(a["Q0"], 3), pct(a["dQi"]), pct(a["dQo"]), pct(a["interaction"], 5), pct(b["Q0"], 3), pct(b["dQi"]), pct(b["dQo"]),
                pct(b["interaction"], 5), 100 * w["|dD|/P0"]["i"], 100 * w["|dD|/P0"]["o"]))
    print("\n### Tapers against matched sharp displacements and source-off controls (percent of P0)\n")
    print("| taper | state | taper dV | dE | dD | sharp dV | dE | dD | sharp + black inner wall dD | source-off dV | dE |")
    print("|---|---|---|---|---|---|---|---|---|---|---|")
    for t, c in s["controls"].items():
        for lab in ("300rg", "horizon", "1.25rg", "last"):
            row = c["rows"].get(lab)
            if not row:
                continue
            tp, sh, bw, so = row["taper"], row.get("displacement"), row.get("displacement_black_wall"), row.get("source_off")
            print("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                t, lab, pct(tp["V"]), pct(tp["E"]), pct(tp["D"]), pct(sh["V"], 3) if sh else "", pct(sh["E"]) if sh else "", pct(sh["D"], 3) if sh else "",
                pct(bw["D"]) if bw else "n/a", pct(so["V"]) if so else "", pct(so["E"]) if so else ""))
    print("\n### Film (percentage points against the matching baseline; 21 states)\n")
    print("| case | frame mean V/E | integrated V/E | strict interior V/E | early exterior (V-E)/P |")
    print("|---|---|---|---|---|")
    for n, c in sorted(s["film_changes"].items()):
        print("| %s | %s | %s | %s | %s |" % (n, pct(c["frame_mean_V/E"]), pct(c["integral_V/E"]), pct(c["interior_frame_mean_V/E"]),
                                           pct(c["early_exterior_frame_mean_(V-E)/P"])))
    print("\n### Display: fraction of the frame over 1 / 3 / 10 codes, mean and max (codes), forward 100 degree window over 10\n")
    print("| state | change | within E | within V | signed V-E residual | forward100 within V over 10 |")
    print("|---|---|---|---|---|---|")
    for lab, st in d["states"].items():
        m = st["matched"]
        for c in CASES:
            e, v, r = m.get("es_%s_vs_es" % c), m.get("volume_%s_vs_volume" % c), st["residual"].get(c)
            if not e:
                continue
            fm = lambda q: "%.5f / %.5f / %.5f, %.3f, %.0f" % (q["over_1"], q["over_3"], q["over_10"], q["mean"], q["max"])
            print("| %s | %s | %s | %s | %s | %.2e |" % (lab, c, fm(e), fm(v), fm(r), v["regions"]["forward100"]["within_over_10"]))
        vb = m["volume_vs_es"]
        print("| %s | V vs E (base) | | | %.5f / %.5f / %.5f, %.3f, %.0f | |" % (lab, vb["over_1"], vb["over_3"], vb["over_10"], vb["mean"], vb["max"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
