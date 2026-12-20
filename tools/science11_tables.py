"""SCIENCE-01/11: markdown tables for the report from renders/refinements/SCIENCE-01/11/tables/analysis11.json (and the display and
convergence outputs when present). Usage: python tools/science11_tables.py [OUT.md]"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
B = ROOT / "renders/refinements/SCIENCE-01/11"
LAW = {"10-g10": "old Gaussian (/09, RMS H)", "f0b": "f = 0 (/10 structure)", "f25": "f = 0.25", "f50": "f = 0.50", "f70": "f = 0.70", "f80": "f = 0.80",
       "skin70-t10": "skin, f_skin 0.70 above τ ≈ 10", "skin70-t3": "skin, f_skin 0.70 above τ ≈ 3", "skm70": "skin above τ ≈ 10, heights matched to f = 0.70",
       "hg70": "Gaussian, heights matched to f = 0.70", "f70-in40w20": "f = 0.70 inside 40 r_g", "f70-out40w20": "f = 0.70 outside 40-60 r_g",
       "f70-rel": "f = 0.70, relativistic gravity"}
ORDER = ("10-g10", "f0b", "f25", "f50", "f70", "f80", "skin70-t3", "skin70-t10", "skm70", "hg70", "f70-in40w20", "f70-out40w20", "f70-rel")
STATES = ("300rg", "14rg", "3rg", "horizon", "1.25rg", "1rg", "last")


def h(a, n):
    s = a["structure"].get(n)
    if not s or "h_tau1_8_40" not in s:
        return {"10-g10": "3.53–3.72", "hg70": "3.42–3.56", "f0b": "1.06–1.15"}.get(n, "–")
    lo, hi = s["h_tau1_8_40"]
    return f"{lo:.2f}–{hi:.2f}"


def main(out=None):
    a = json.loads((B / "tables/analysis11.json").read_text(encoding="utf-8"))
    L = ["### Film", "", "Percent. fm = frame mean over the 27,000 frames, int = ratio of integrated light, interior = the 2,024 strict-interior frames, last = frame 26,999.", "",
         "| Case | Force law | τ = 1 at 8–40 r_g (H) | V/E−1 fm | int | interior | last | E/P−1 fm | int | interior | last |",
         "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n in ORDER:
        f = a["film"].get(n)
        if f:
            L.append(f"| {n} | {LAW[n]} | {h(a, n)} | {f['frame_mean_V/E-1']:+.4f} | {f['integral_V/E-1']:+.4f} | {f['interior_V/E-1']:+.4f} | {f['last_V/E-1']:+.4f} | "
                     f"{f['frame_mean_E/P-1']:+.3f} | {f['integral_E/P-1']:+.3f} | {f['interior_E/P-1']:+.3f} | {f['last_E/P-1']:+.3f} |")
    L += ["", "### States", "", "E/P − 1 / V/E − 1 (percent) at the key states.", "", "| Case | " + " | ".join(STATES) + " |", "| --- |" + " ---: |" * len(STATES)]
    for n in ORDER:
        st = a["states"].get(n, {})
        L.append(f"| {n} | " + " | ".join((f"{st[k]['E/P-1']:+.2f} / {st[k]['V/E-1']:+.3f}" if k in st else "–") for k in STATES) + " |")
    L += ["", "### Last frame: changes against f0b (paired rays) and origin of the light", "",
          "Percent of P for the changes. no-hit = rays without an E hit; shares by emission radius of the attenuated no-hit light and of the net V − E. Σ abs(V − E)/E: per-ray absolute differences summed, over total E.", "",
          "| Case | dE/P | dV/P | d(V−E)/P | no-hit / V | no-hit / net | no-hit 8–40 | no-hit ≥ 100 | no-hit ≥ 180 | net 8–40 | Σ abs(V − E)/E |",
          "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for n in ORDER:
        r = a["states"].get(n, {}).get("last")
        if not r:
            continue
        g = lambda k, f="%.2f": (f % r[k]) if r.get(k) is not None else "–"
        L.append(f"| {n} | {g('dE/P', '%+.3f')} | {g('dV/P', '%+.3f')} | {g('d(V-E)/P', '%+.3f')} | {g('nohit_share_V', '%.4f')} | {g('nohit_share_net')} | "
                 f"{g('nohit_8_40')} | {g('nohit_ge100')} | {g('nohit_ge180')} | {g('net_8_40')} | {g('abs_VE/E', '%.4f')} |")
    L += ["", "### Sampling: 21 against 41 states (21 − 41, points)", ""]
    for n, d in a["dense"].items():
        x = d["difference_21_minus_41"]
        L.append(f"- {n}: V/E−1 fm {x['frame_mean_V/E-1']:+.5f}, int {x['integral_V/E-1']:+.5f}, interior {x['interior_V/E-1']:+.5f}; "
                 f"E/P−1 fm {x['frame_mean_E/P-1']:+.5f}, int {x['integral_E/P-1']:+.5f}, interior {x['interior_E/P-1']:+.5f}.")
    conv = a.get("convergence", {})
    if conv:
        L += ["", "### Numerics at the key states (setting − main survey, points)", "", "| Case@setting | 14 r_g dV/E | 3 r_g | horizon | last dV/E | last dE/P |",
              "| --- | ---: | ---: | ---: | ---: | ---: |"]
        for n in sorted(conv):
            case = n.split("@")[0]
            base = a["states"].get(case)
            if not base:
                continue
            c = conv[n]
            cell = lambda k: f"{c[k]['V/E-1'] - base[k]['V/E-1']:+.4f}" if k in c and k in base else "–"
            dep = f"{c['last']['E/P-1'] - base['last']['E/P-1']:+.4f}" if "last" in c else "–"
            L.append(f"| {n} | {cell('14rg')} | {cell('3rg')} | {cell('horizon')} | {cell('last')} | {dep} |")
    dp = B / "analysis/display11.json"
    if dp.exists():
        d = json.loads(dp.read_text(encoding="utf-8"))
        cov = json.loads((B / "analysis/coverage11.json").read_text(encoding="utf-8")) if (B / "analysis/coverage11.json").exists() else {}
        P = (("volume_f0b_vs_es_f0b", "V vs E, f = 0"), ("volume_f70_vs_es_f70", "V vs E, f = 0.7"), ("volume_skm70_vs_es_skm70", "V vs E, skin matched"),
             ("volume_hg70_vs_es_hg70", "V vs E, Gaussian matched"), ("es_f70_vs_es_f0b", "E: f = 0.7 vs f = 0"), ("es_f70_vs_es", "E: f = 0.7 vs old Gaussian"),
             ("es_skm70_vs_es_f70", "E: skin matched vs f = 0.7"), ("volume_skm70_vs_volume_f70", "V: skin matched vs f = 0.7"),
             ("volume_hg70_vs_volume_f70", "V: Gaussian matched vs f = 0.7"), ("volume_vs_es", "V vs E, old Gaussian (/09)"))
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
                L.append(f"| change of signed V − E, {n} vs f = 0 | {100 * r['over_1']:.4f} / {100 * r['over_3']:.4f} / {100 * r['over_10']:.4f} | – | {r['max']:.1f} | – | – |")
            lin = st["linear"]
            L += ["", "Linear light (fraction of P): " + "; ".join(f"{n}: dE {lin[n]['E']['signed_over_P']:+.4f}, dV {lin[n]['V']['signed_over_P']:+.4f}, d(V − E) {lin[n]['D']['signed_over_P']:+.4f}"
                                                      for n in ("f70", "skm70", "hg70")) + ".", ""]
    text = "\n".join(L) + "\n"
    if out:
        Path(out).write_text(text, encoding="utf-8", newline="\n")
    return text


if __name__ == "__main__":
    print(main(*sys.argv[1:2]))
