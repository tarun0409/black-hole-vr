"""RING-01/02: markdown tables for docs/RING-01-02.md from the result files (prints to stdout or writes a folder).
Run from the project venv: python tools/ring02_tables.py [output folder]
"""
import json
from pathlib import Path
import sys

from ring02_patchref import OUT as REFS

BASE = REFS.parent
STATES = ("distant", "cut-14rg", "strong-field", "photon-sphere", "horizon", "interior", "end")
LABEL = {"distant": "60 r_g (59.917)", "cut-14rg": "14 r_g (13.863)", "strong-field": "5 r_g (4.897)",
         "photon-sphere": "photon-sphere vicinity (3.025)", "horizon": "horizon (2.010)", "interior": "1 r_g (0.988)",
         "end": "film end (0.750)"}


def load(kind, stem):
    p = BASE / kind / f"{stem}.json"
    return json.loads(p.read_text()) if p.exists() else None


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" if i == 0 else "---:" for i in range(len(head))) + " |"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out) + "\n"


def uncertainty(patch="k3"):
    rows = []
    for st in STATES:
        d = load("compare", f"{st}-{patch}")
        if not d:
            continue
        cells = [LABEL[st]]
        for src in ("A-nofreq", "E-nofreq", "H-freq"):
            v = d["sources"][src].get("reference standard vs fine")
            if not v:
                cells.append("n/a")
                continue
            o = v.get("order-3") or v["lit"]
            cells.append(f"{100 * o['pixel_p95']:.3f}% / {100 * o['pixel_max']:.2f}% / {v['lit']['codes_max']:.2f}")
        rows.append(cells)
    return table(["Observer (actual r, r_g)", "A uniform: pixel p95 / max / codes max", "E filaments", "H complete D09, frequency"], rows)


def candidates(src="H-freq", patch="k3", methods=None, metric="pixel"):
    methods = methods or ["economical-exact", "rule final-exact", "iso-16", "iso-32", "aniso-512x8", "graded-128x4",
                          "graded-256x8", "point-2048x8"]
    rows = []
    for st in STATES:
        d = load("compare", f"{st}-{patch}")
        if not d:
            continue
        e = d["sources"][src]
        cells = [LABEL[st]]
        for m in methods:
            v = e.get(m)
            if not v:
                cells.append("n/a")
                continue
            o = v.get("order-3") or v["lit"]
            cells.append(f"{100 * o['pixel_p95']:.1f}% / {o['codes_max']:.0f}")
        rows.append(cells)
    return table(["Observer"] + [m.replace("rule ", "") for m in methods], rows)


def order_bias(src="H-freq", patch="k3"):
    rows = []
    for st in STATES:
        d = load("compare", f"{st}-{patch}")
        if not d:
            continue
        e = d["sources"][src]
        cells = [LABEL[st]]
        for m in ("economical-exact", "iso-4", "iso-16", "aniso-128x4", "graded-128x4"):
            b = e[m].get("order_flux_bias", {})
            cells.append(" / ".join(f"{100 * b[k]:+.0f}%" if b.get(k) is not None else "-" for k in ("order-3", "order-4", "order-5+")))
        rows.append(cells)
    return table(["Observer", "economical-exact", "final 4 x 4 per S1 (iso-4)", "iso-16", "aniso-128x4", "graded-128x4"], rows)


def orders():
    d = json.loads((BASE / "orders/orders.json").read_text())
    rows = []
    for st in STATES:
        e = d.get(f"{st}-k3")
        if not e:
            continue
        cells = [LABEL[st]]
        for k in ("3", "4", "5+"):
            c = e[f"crossing {k}"]
            cells.append(f"{100 * c['flux_share']:.2f}% / {c['pixel_share_max']:.2f} / {c['removal_codes_max']:.0f} / {c['removal_pixels_over_4']}")
        w = e.get("emitting_width_px_median")
        cells.append(" / ".join(f"{w[str(k)]:.3g}" for k in (3, 4, 5)) if isinstance(w, dict) else "n/a")
        rows.append(cells)
    return table(["Observer", "crossing 3: flux share / max pixel share / removal codes max / pixels > 4",
                  "crossing 4", "crossing 5+", "emitting width (px), crossings 3 / 4 / 5"], rows)


def main(out=None):
    parts = {"uncertainty": uncertainty(), "candidates_H": candidates(), "candidates_A": candidates("A-nofreq"),
             "candidates_E": candidates("E-nofreq"), "order_bias_H": order_bias(), "order_bias_A": order_bias("A-nofreq")}
    try:
        parts["orders"] = orders()
    except FileNotFoundError:
        pass
    for k, v in parts.items():
        if out:
            Path(out).mkdir(parents=True, exist_ok=True)
            (Path(out) / f"{k}.md").write_text(v, encoding="utf-8")
        else:
            print(f"## {k}\n{v}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
