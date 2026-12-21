"""SCIENCE-01/12: markdown tables for the report from renders/refinements/SCIENCE-01/12/tables/analysis12.json and the display output.
Usage: python tools/science12_tables.py [OUT.md]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "renders/refinements/SCIENCE-01/12"
LAW = {"10-g10": "old Gaussian (/09)", "11-f0b": "no support, C = 1, /11 blending", "none-C1": "no support, C = 1", "11-f70": "f = 0.70, C = 1, /11 blending",
       "f70-C1": "f = 0.70, C = 1", "11-skin70-t10": "skin, C = 1, /11 blending", "skin70-C1": "skin, C = 1", "11-skm70": "skin matched, /11 blending",
       "skm70-C1": "skin matched, C = 1", "11-f70-in40w20": "f = 0.70 inside 40 r_g, /11 blending", "f70in-C1": "f = 0.70 inside 40 r_g, C = 1",
       "none-C0.1": "no support, C = 0.1", "f70-C0.1": "f = 0.70, C = 0.1", "skin70-C0.1": "skin, C = 0.1", "none-C0.04": "no support, C = 0.04",
       "f70-C0.04": "f = 0.70, C = 0.04", "skin70-C0.04": "skin, C = 0.04", "f70-Cin0.1": "f = 0.70, C = 0.1 inside 15 r_g only",
       "skinmu-C0.1": "skin at fixed fractional column, C = 0.1"}
ORDER = tuple(LAW)
STATES = ("300rg", "14rg", "5rg", "2rg", "horizon", "1.25rg", "1rg", "last")


def main(out=None):
    a = json.loads((B / "tables/analysis12.json").read_text(encoding="utf-8"))
    L = ["### Film", "", "Percent. fm = frame mean over the 27,000 frames, int = ratio of integrated light, interior = the 2,024 strict-interior frames, last = frame 26,999.", "",
         "| Case | Description | V/E−1 fm | int | interior | last | E/P−1 fm | int | interior | last |", "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n in ORDER:
        f = a["film"].get(n)
        if f:
            L.append(f"| {n} | {LAW[n]} | {f['frame_mean_V/E-1']:+.4f} | {f['integral_V/E-1']:+.4f} | {f['interior_V/E-1']:+.4f} | {f['last_V/E-1']:+.4f} | "
                     f"{f['frame_mean_E/P-1']:+.3f} | {f['integral_E/P-1']:+.3f} | {f['interior_E/P-1']:+.3f} | {f['last_E/P-1']:+.3f} |")
    L += ["", "### Film changes against the reference case (points)", "", "| Case | against | V/E−1 fm | interior | last | E/P−1 fm | interior | last |",
          "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n in ORDER:
        c = a["film_changes"].get(n)
        if c:
            L.append(f"| {n} | {c['against']} | {c['frame_mean_V/E-1']:+.5f} | {c['interior_V/E-1']:+.5f} | {c['last_V/E-1']:+.5f} | {c['frame_mean_E/P-1']:+.4f} | "
                     f"{c['interior_E/P-1']:+.4f} | {c['last_E/P-1']:+.4f} |")
    L += ["", "### States", "", "E/P − 1 / V/E − 1 (percent).", "", "| Case | " + " | ".join(STATES) + " |", "| --- |" + " ---: |" * len(STATES)]
    for n in ORDER:
        st = a["states"].get(n, {})
        if st:
            L.append(f"| {n} | " + " | ".join((f"{st[k]['E/P-1']:+.2f} / {st[k]['V/E-1']:+.3f}" if k in st else "–") for k in STATES) + " |")
    L += ["", "### Last frame: paired changes and the origin of the light", "",
          "Changes in percent of P against the reference case (paired rays where the surveys were paired). No-hit = rays without an E hit. Shares of the attenuated no-hit light and of the net V − E by emission radius.", "",
          "| Case | dE/P | dV/P | d(V−E)/P | no-hit V/P | no-hit / net | no-hit 6–8 | 8–15 | 15–40 | ≥ 100 | net 6–8 | 8–15 | 15–40 | ≥ 100 |",
          "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n in ORDER:
        r = a["states"].get(n, {}).get("last")
        if not r:
            continue
        g = lambda k, f="%.2f": (f % r[k]) if r.get(k) is not None else "–"
        L.append(f"| {n} | {g('dE/P', '%+.4f')} | {g('dV/P', '%+.4f')} | {g('d(V-E)/P', '%+.4f')} | {g('nohit_V/P', '%.4f')} | {g('nohit_share_net')} | {g('nohit_6_8')} | "
                 f"{g('nohit_8_15')} | {g('nohit_15_40')} | {g('nohit_ge100')} | {g('net_6_8')} | {g('net_8_15')} | {g('net_15_40')} | {g('net_ge100')} |")
    if a["dense"]:
        L += ["", "### Sampling: 21 against 41 states (21 − 41, points)", ""]
        for n, d in a["dense"].items():
            x = d["difference_21_minus_41"]
            L.append(f"- {n}: V/E−1 fm {x['frame_mean_V/E-1']:+.5f}, interior {x['interior_V/E-1']:+.5f}; E/P−1 fm {x['frame_mean_E/P-1']:+.5f}, interior {x['interior_E/P-1']:+.5f}.")
    conv = a.get("convergence", {})
    if conv:
        L += ["", "### Numerics at the key states (setting − main survey, points)", "", "| Case@setting | 14 r_g dV/E | 3 r_g | horizon | last dV/E | last dE/P |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for n in sorted(conv):
            base = a["states"].get(n.split("@")[0])
            if not base:
                continue
            c = conv[n]
            cell = lambda k: f"{c[k]['V/E-1'] - base[k]['V/E-1']:+.4f}" if k in c and k in base else "–"
            dep = f"{c['last']['E/P-1'] - base['last']['E/P-1']:+.4f}" if "last" in c else "–"
            L.append(f"| {n} | {cell('14rg')} | {cell('3rg')} | {cell('horizon')} | {cell('last')} | {dep} |")
    dp = B / "analysis/display12.json"
    if dp.exists():
        d = json.loads(dp.read_text(encoding="utf-8"))
        cov = json.loads((B / "analysis/coverage12.json").read_text(encoding="utf-8")) if (B / "analysis/coverage12.json").exists() else {}
        P = (("volume_f70c1_vs_es_f70c1", "V vs E, f = 0.7, C = 1"), ("volume_f70cr_vs_es_f70cr", "V vs E, f = 0.7, C low"), ("volume_skinc1_vs_es_skinc1", "V vs E, skin, C = 1"),
             ("volume_skincr_vs_es_skincr", "V vs E, skin, C low"), ("es_f70cr_vs_es_f70c1", "E across C, f = 0.7"), ("volume_f70cr_vs_volume_f70c1", "V across C, f = 0.7"),
             ("es_skincr_vs_es_skinc1", "E across C, skin"), ("volume_skincr_vs_volume_skinc1", "V across C, skin"), ("es_skinc1_vs_es_f70c1", "E: skin vs f = 0.7, C = 1"),
             ("es_skincr_vs_es_f70cr", "E: skin vs f = 0.7, C low"), ("volume_skinmu_vs_es_skinmu", "V vs E, skin at fixed column fraction, C low"),
             ("es_skinmu_vs_es_skinc1", "E: column-fraction skin vs skin, C = 1"), ("volume_vs_es", "V vs E, old Gaussian (/09)"))
        L += ["", "### Display (RTX 3050)", "", f"{d['renderer']}, driver {d['driver']}. Fraction of the sphere over 1 / 3 / 10 RGB16/257 maximum-channel codes (percent), "
              "mean and max (codes), within the forward 100° window over 10 (percent of the window), and the share of the over-10 area where sky coverage changes.", ""]
        for lab, st in d["states"].items():
            L += [f"**{lab}**", "", "| Pair | over 1 / 3 / 10 | mean | max | forward 100°, over 10 | coverage share |", "| --- | --- | ---: | ---: | ---: | ---: |"]
            for k, nm in P:
                m = st["matched"][k]
                c = cov.get(lab, {}).get(k, {}).get("share_with_coverage_change")
                L.append(f"| {nm} | {100 * m['over_1']:.4f} / {100 * m['over_3']:.4f} / {100 * m['over_10']:.4f} | {m['mean']:.3f} | {m['max']:.1f} | "
                         f"{100 * m['regions']['forward100']['within_over_10']:.5f} | {'–' if c is None else f'{100 * c:.0f}%'} |")
            for n, r in st["residual"].items():
                L.append(f"| change of signed V − E with C, {n} | {100 * r['over_1']:.4f} / {100 * r['over_3']:.4f} / {100 * r['over_10']:.4f} | – | {r['max']:.1f} | – | – |")
            lin = st["linear"]
            L += ["", "Linear light with the column (fraction of P): " + "; ".join(f"{n}: dE {lin[n]['E']['signed_over_P']:+.4f}, dV {lin[n]['V']['signed_over_P']:+.4f}, "
                                                                          f"d(V − E) {lin[n]['D']['signed_over_P']:+.4f}" for n in ("f70", "skin", "skinmu")) + ".", ""]
    text = "\n".join(L) + "\n"
    if out:
        Path(out).write_text(text, encoding="utf-8", newline="\n")
    return text


if __name__ == "__main__":
    print(main(*sys.argv[1:2]))
