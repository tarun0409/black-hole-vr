"""TEMPORAL-01/01: static SVG charts for the report (no plotting library is installed). One measure per chart (no dual
axes); categorical slots of the reference palette in fixed order; legend plus direct labels for up to four series.
Run from the project venv: python tools/temporal01_charts.py"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "renders/refinements/TEMPORAL-01/01"
FIG = OUT / "figures"
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600")
TEXT, MUTED, GRID = "#191919", "#666666", "#e3e3e3"


def chart(path, title, series, xlabel, ylabel, logy=False, logx=False, width=760, height=300, markers=False, xticks=None):
    """series: list of (name, [(x, y), ...]); y values <= 0 are dropped on log axes."""
    left, right, top, bottom = 70, 130, 36, 46
    pts = [(x, y) for _, s in series for x, y in s if y is not None and not (isinstance(y, float) and math.isnan(y)) and (y > 0 or not logy)]
    if not pts:
        return
    fx = (lambda v: math.log10(v)) if logx else (lambda v: v)
    fy = (lambda v: math.log10(v)) if logy else (lambda v: v)
    xs, ys = [fx(x) for x, _ in pts], [fy(y) for _, y in pts]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    if logy:
        y0, y1 = math.floor(y0), math.ceil(y1)
    else:
        pad = 0.05 * (y1 - y0 or 1)
        y0, y1 = (0.0 if y0 >= 0 else y0 - pad), y1 + pad
    if x1 == x0:
        x1 = x0 + 1
    if y1 == y0:
        y1 = y0 + 1
    pw, ph = width - left - right, height - top - bottom
    X = lambda v: left + (fx(v) - x0) / (x1 - x0) * pw
    Y = lambda v: top + ph - (fy(v) - y0) / (y1 - y0) * ph
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{width}" height="{height}" fill="#ffffff"/>',
           f'<text x="{left}" y="20" font-size="14" fill="{TEXT}" font-weight="600">{title}</text>']
    # y grid and ticks
    if logy:
        ticks = [10 ** k for k in range(int(y0), int(y1) + 1)]
    else:
        step = 10 ** math.floor(math.log10((y1 - y0) / 4 or 1))
        while (y1 - y0) / step > 6:
            step *= 2
        ticks = [y0 + k * step for k in range(int((y1 - y0) / step) + 1)]
        ticks = [round(t / step) * step for t in ticks]
    for t in ticks:
        if (fy(t) if t > 0 or not logy else None) is None:
            continue
        yy = Y(t)
        out.append(f'<line x1="{left}" x2="{left + pw}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="{GRID}" stroke-width="1"/>')
        label = (f"1e{int(round(math.log10(t)))}" if logy else (f"{t:g}"))
        out.append(f'<text x="{left - 6}" y="{yy + 4:.1f}" font-size="11" text-anchor="end" fill="{MUTED}">{label}</text>')
    # x ticks
    if xticks is None:
        if logx:
            xticks = [10 ** k for k in range(math.floor(x0), math.ceil(x1) + 1)]
        else:
            step = 10 ** math.floor(math.log10((x1 - x0) / 5 or 1))
            while (x1 - x0) / step > 8:
                step *= 2
            xticks = [math.ceil(x0 / step) * step + k * step for k in range(int((x1 - x0) / step) + 1)]
    for t in xticks:
        if logx and t <= 0:
            continue
        xx = X(t)
        if left - 1 <= xx <= left + pw + 1:
            out.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{top + ph}" y2="{top + ph + 4}" stroke="{MUTED}"/>')
            out.append(f'<text x="{xx:.1f}" y="{top + ph + 17}" font-size="11" text-anchor="middle" fill="{MUTED}">{t:g}</text>')
    out.append(f'<line x1="{left}" x2="{left + pw}" y1="{top + ph}" y2="{top + ph}" stroke="{MUTED}"/>')
    out.append(f'<text x="{left + pw / 2}" y="{height - 8}" font-size="12" text-anchor="middle" fill="{MUTED}">{xlabel}</text>')
    out.append(f'<text x="14" y="{top + ph / 2}" font-size="12" text-anchor="middle" fill="{MUTED}" transform="rotate(-90 14 {top + ph / 2})">{ylabel}</text>')
    for k, (name, s) in enumerate(series):
        c = SERIES[k % len(SERIES)]
        good = [(x, y) for x, y in s if y is not None and not (isinstance(y, float) and math.isnan(y)) and (y > 0 or not logy)]
        if not good:
            continue
        d = " ".join(f"{'M' if i == 0 else 'L'}{X(x):.1f},{Y(y):.1f}" for i, (x, y) in enumerate(good))
        out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="2" stroke-linejoin="round"/>')
        if markers:
            for x, y in good:
                out.append(f'<circle cx="{X(x):.1f}" cy="{Y(y):.1f}" r="4" fill="{c}" stroke="#ffffff" stroke-width="2"/>')
        if len(series) > 1:
            lx, ly = good[-1]
            out.append(f'<text x="{X(lx) + 8:.1f}" y="{Y(ly) + 4:.1f}" font-size="11" fill="{TEXT}">{name}</text>')
    if len(series) > 1:                                  # legend
        for k, (name, _) in enumerate(series):
            yy = top + 6 + 16 * k
            out.append(f'<rect x="{left + pw + 60}" y="{yy - 8}" width="10" height="10" rx="2" fill="{SERIES[k % len(SERIES)]}"/>')
            out.append(f'<text x="{left + pw + 74}" y="{yy + 1}" font-size="11" fill="{TEXT}">{name}</text>')
    out.append("</svg>")
    Path(path).write_text("\n".join(out), encoding="utf-8")


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    survey = OUT / "survey/survey.json"
    if survey.exists():
        rows = json.loads(survey.read_text())["rows"]
        t = [r["t"] for r in rows]
        chart(FIG / "survey-luminance.svg", "Mean scene luminance over the sphere (scene units)", [("mean", list(zip(t, [r["mean_luminance"] for r in rows])))],
              "film time (s)", "luminance", logy=True)
        chart(FIG / "survey-quadrature.svg", "Estimated temporal error, p99 relative (vs 8-sample midpoint), 2048 x 1024",
              [(n, list(zip(t, [r["quadrature_vs_mid8"][n]["p99"] for r in rows]))) for n in ("mid1", "mid2", "mid4")], "film time (s)", "relative error", logy=True)
        chart(FIG / "survey-frame-change.svg", "Frame-to-frame change, p99 relative (instantaneous), 2048 x 1024",
              [("frame to frame", list(zip(t, [r["frame_to_frame"]["p99_rel"] for r in rows]))), ("within one exposure", list(zip(t, [r["in_exposure"]["p99_rel"] for r in rows])))],
              "film time (s)", "relative change", logy=True)
        chart(FIG / "survey-shares.svg", "Share of the sphere's light by component",
              [(k.replace("_", " "), list(zip(t, [max(r["share"][k], 1e-6) for r in rows]))) for k in ("direct_disk", "higher_order", "stars", "diffuse")],
              "film time (s)", "share", logy=True)
    cost = OUT / "survey/cost-8k.json"
    if cost.exists():
        rows = json.loads(cost.read_text())["rows"]
        chart(FIG / "cost-pass.svg", "One full 8K scene pass (one spatial sample), seconds", [("pass", [(r["t"], r["pass_s"]) for r in rows])],
              "film time (s)", "seconds", markers=True)
    obs = OUT / "observer/observer.json"
    if obs.exists():
        s = json.loads(obs.read_text())["series_every_second"]
        chart(FIG / "observer-radius.svg", "Observer radius (r_g)", [("radius", list(zip(s["t"], s["r"])))], "film time (s)", "r / r_g", logy=True)
        chart(FIG / "observer-clock.svg", "Proper time per film second (d tau / dt)", [("rate", list(zip(s["t"], s["dtau_dt"])))], "film time (s)", "d tau / dt")
        chart(FIG / "observer-motion.svg", "Motion per film frame at 8K (pixels)",
              [("shadow edge", list(zip(s["t"], s["shadow_px_per_frame"]))), ("distant star, largest", list(zip(s["t"], s["aberration_px_per_frame"])))],
              "film time (s)", "pixels per frame", logy=True)
        chart(FIG / "observer-material.svg", "Inner-edge material displacement per exposure (field texels)", [("texels", list(zip(s["t"], s["material_texels_per_exposure"])))],
              "film time (s)", "texels", logy=True)
    summ = OUT / "summary.json"
    if summ.exists():
        data = json.loads(summ.read_text())
        for wname, w in data.items():
            for reg, r in w["regions"].items():
                series = []
                for g in ("all", "disk", "stars", "diffuse_sky"):
                    pts = [(int(k[3:]), v[g]["p99"]) for k, v in r["rules"].items() if k.startswith("mid") and g in v]
                    if pts:
                        series.append((g.replace("_", " "), sorted(pts)))
                chart(FIG / f"convergence-{wname}-{reg}.svg", f"{wname}, {reg}: p99 relative error of n-sample midpoint vs 64", series,
                      "temporal samples n", "relative error", logy=True, logx=True, markers=True, xticks=[1, 2, 4, 8, 16, 32])
    print("charts in", FIG)


if __name__ == "__main__":
    main()
