"""Summarize the DISK-01/04 RTX manifests into tables and static charts.

Run after `flow04.py review`. Reads renders/refinements/DISK-01/04/<size>-<seed>-<case>/manifest.json
and writes summary.json, summary.md and chart PNGs beside them. --preliminary also redraws the
CPU-only B continuum charts from B-continuum.json."""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from flow04_stats import OUT, RADII, TIMES

# Validated categorical order (light surface): blue, orange, aqua, yellow. Slots 2-4 are
# below 3:1 contrast on white, so every line carries a direct label and the legend.
SERIES = ((37, 125, 224), (244, 114, 48), (0, 184, 148), (242, 166, 0))
TEXT, TEXT2, GRID, AXIS = (25, 25, 25), (102, 102, 102), (232, 232, 232), (190, 190, 190)
MAIN = ("B", "F", "G", "H")


def font(size):
    for name in ("segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def nice_ticks(lo, hi, count=5):
    span = hi - lo
    step = 10**np.floor(np.log10(span/count))
    for factor in (1, 2, 2.5, 5, 10):
        if span/(step*factor) <= count:
            step *= factor
            break
    start = np.ceil(lo/step)*step
    return [float(v) for v in np.arange(start, hi+step*0.001, step)]


def chart(path, title, subtitle, series, xlabel, ylabel, *, log_y=False, log_x=False, reference=None,
          y_range=None):
    """Static line chart: 2px lines, 8px markers for sparse series, legend and direct labels."""
    width, height = 1000, 560
    left, right, top, bottom = 96, width-190, 112, height-72
    canvas = Image.new("RGB", (width, height), "white")
    draw = ImageDraw.Draw(canvas)
    title_font, body, small = font(20), font(14), font(13)
    draw.text((24, 16), title, fill=TEXT, font=title_font)
    draw.text((24, 46), subtitle, fill=TEXT2, font=small)
    x = 24
    for (name, _), color in zip(series, SERIES, strict=False):
        draw.line((x, 82, x+22, 82), fill=color, width=3)
        draw.text((x+28, 73), name, fill=TEXT, font=body)
        x += 40 + draw.textlength(name, font=body)
    points = [(px, py) for _, pts in series for px, py in pts
              if py is not None and (py > 0 or not log_y) and (px > 0 or not log_x)]
    if not points:
        canvas.save(path)
        return
    xs, ys = np.array(points, dtype=float).T
    fy = np.log10 if log_y else (lambda v: v)
    fx = np.log10 if log_x else (lambda v: v)
    if y_range:
        ylo, yhi = (fy(v) for v in y_range)
    else:
        ylo, yhi = fy(ys).min(), fy(ys).max()
        if reference is not None:
            ylo, yhi = min(ylo, fy(reference)), max(yhi, fy(reference))
        pad = 0.06*max(yhi-ylo, 1e-9)
        ylo, yhi = ylo-pad, yhi+pad
        if not log_y and ys.min() >= 0:
            ylo = max(ylo, 0)
    xlo, xhi = fx(xs).min(), fx(xs).max()

    def to_px(px, py):
        return (left + (fx(px)-xlo)/(xhi-xlo)*(right-left), bottom - (fy(py)-ylo)/(yhi-ylo)*(bottom-top))

    yticks = ([10**e for e in range(int(np.floor(ylo)), int(np.ceil(yhi))+1) if ylo <= e <= yhi]
              if log_y else nice_ticks(ylo, yhi))
    if log_y and len(yticks) < 3:
        yticks = [10**e*m for e in range(int(np.floor(ylo)), int(np.ceil(yhi))+1) for m in (1, 2, 5)
                  if ylo <= np.log10(10**e*m) <= yhi]
    for v in yticks:
        _, y = to_px(10**xlo if log_x else xlo, v)
        draw.line((left, y, right, y), fill=GRID, width=1)
        draw.text((left-10, y), f"{v:g}", fill=TEXT2, font=small, anchor="rm")
    xticks = ([10**e*m for e in range(int(np.floor(xlo)), int(np.ceil(xhi))+1) for m in (1, 2, 5)
               if xlo <= np.log10(10**e*m) <= xhi+1e-9] if log_x else nice_ticks(xlo, xhi))
    for v in xticks:
        xx, _ = to_px(v, 10**ylo if log_y else ylo)
        draw.line((xx, bottom, xx, bottom+5), fill=AXIS, width=1)
        draw.text((xx, bottom+9), f"{v:g}", fill=TEXT2, font=small, anchor="mt")
    draw.line((left, bottom, right, bottom), fill=AXIS, width=1)
    draw.text(((left+right)/2, height-26), xlabel, fill=TEXT2, font=body, anchor="mm")
    draw.text((24, top-24), ylabel, fill=TEXT2, font=small)
    if reference is not None:
        _, y = to_px(10**xlo if log_x else xlo, reference)
        for xx in range(left, right, 12):
            draw.line((xx, y, min(xx+6, right), y), fill=TEXT2, width=1)
    labels = []
    for (name, pts), color in zip(series, SERIES, strict=False):
        segment, last = [], None
        valid = [(px, py) for px, py in pts if py is not None and (py > 0 or not log_y)]
        for px, py in pts:
            if py is None or (log_y and py <= 0):
                if len(segment) > 1:
                    draw.line(segment, fill=color, width=2, joint="curve")
                segment = []
                continue
            segment.append(to_px(px, py))
        if len(segment) > 1:
            draw.line(segment, fill=color, width=2, joint="curve")
        if len(valid) <= 12:
            for px, py in valid:
                cx, cy = to_px(px, py)
                draw.ellipse((cx-5, cy-5, cx+5, cy+5), fill="white")
                draw.ellipse((cx-4, cy-4, cx+4, cy+4), fill=color)
        if valid:
            last = to_px(*valid[-1])
            labels.append([last[1], name, color, last])
    # Direct labels at the right edge, nudged apart vertically.
    labels.sort()
    for i in range(1, len(labels)):
        labels[i][0] = max(labels[i][0], labels[i-1][0]+18)
    for y, name, color, (lx, ly) in labels:
        draw.line((lx, ly, right+12, y), fill=AXIS, width=1)
        draw.ellipse((right+12, y-4, right+20, y+4), fill=color)
        draw.text((right+26, y), name, fill=TEXT, font=body, anchor="lm")
    canvas.save(path)


def load(out):
    runs = {}
    for path in sorted(out.glob("*-*-*/manifest.json")):
        d = json.loads(path.read_text())
        runs[(d["n"], d["seed"], d["case"])] = d
    return runs


def metrics(d):
    s = d["series"]
    snap = {x["t"]: x for x in d["snapshots"]}

    def window(a, b, key):
        return float(np.median([x[key] for x in s if a <= x["t"] <= b]))
    rings, fold = d["rings"], d["band_fold"]
    clip = d.get("clips", {}).get("296", {}).get("prediction_mae_u8")
    late_sd = np.array([x["sd"] for x in s if x["t"] >= 12])
    return {
        "contrast_sd_12_60": window(12, 60, "sd"), "contrast_sd_240_300": window(240, 300, "sd"),
        # Whole-annulus contrast varies only if renewal pulses globally.
        "global_contrast_cv_12_300": float(late_sd.std()/late_sd.mean()),
        "mean_drift_0_300": s[-1]["mean"]-s[0]["mean"],
        "gradient_per_rg_t0": s[0]["gradient_rms_per_rg"], "gradient_per_rg_t60": s[60]["gradient_rms_per_rg"],
        "gradient_per_rg_t300": s[300]["gradient_rms_per_rg"],
        "radial_len_12rg": {t: snap[t]["annuli"][1]["radial_e_length_rg"] for t in (3, 60, 300)},
        "azimuthal_len_12rg_t300": snap[300]["annuli"][1]["azimuthal_e_length_rg"],
        "pattern_to_keplerian": {r: rings[r]["pattern_to_keplerian"] for r in ("7.5", "12.0", "16.5")},
        "memory_s_12rg": rings["12.0"]["memory_s_keplerian"],
        "memory_s_12rg_pattern": rings["12.0"]["memory_s_pattern"],
        "comoving_12rg": rings["12.0"]["comoving_keplerian"],
        "patch_contrast_cv": d["patch_contrast_cv"],
        "band_fold": {k: {"band": fold[k]["peak_to_peak"], "null_max": max(fold[k]["null_peak_to_peak"])}
                      for k in ("mean", "variance", "angular_gradient", "radial_gradient")},
        "clip_296s_prediction_mae_u8": clip,
        "velocity_rms_ratio_12rg": d["velocity_ratio_by_radius"]["300"]["12.0"]["rms"],
        "gpu_ms": {k: v["gpu_median_ms"] for k, v in d["timings"].items()},
        "state_MiB": d["state_bytes"]/2**20, "capture_wall_s": d["capture_wall_s"],
        "bounds": {"min": min(x["minimum"] for x in d["snapshots"]), "max": max(x["maximum"] for x in d["snapshots"]),
                   "negative_pixels": sum(x["negative_pixels"] for x in d["snapshots"]),
                   "above_one_pixels": sum(x["above_one_pixels"] for x in d["snapshots"])},
        "replay_12s_identical": d["replay_12s_identical"],
    }


def spatial_patch_cv(path, band=1):
    from flow04 import PATCH_SECTORS, patch_labels
    raw = np.load(path).astype(np.float32)
    step = max(1, raw.shape[0]//512)
    sub, labels = raw[::step, ::step], patch_labels(raw.shape[0], step)
    valid = labels >= 0
    count = np.bincount(labels[valid])
    mean = np.bincount(labels[valid], sub[valid])/count
    sd = np.sqrt(np.maximum(np.bincount(labels[valid], sub[valid]**2)/count - mean**2, 0))
    chosen = sd[band*PATCH_SECTORS:(band+1)*PATCH_SECTORS]
    return float(chosen.std()/chosen.mean())


def fmt(v, digits=3):
    if v is None:
        return "—"
    if isinstance(v, float):
        return f"{v:.{digits}g}"
    return str(v)


def seed_range(values, digits=3):
    values = [v for v in values if v is not None]
    if not values:
        return "—"
    lo, mid, hi = min(values), float(np.median(values)), max(values)
    return fmt(mid, digits) if np.isclose(lo, hi, rtol=1e-3) else f"{fmt(mid, digits)} ({fmt(lo, digits)}–{fmt(hi, digits)})"


def tables(runs, out):
    lines = ["# DISK-01 / 04 · RTX summary", "",
             "Generated by `tools/summarize_flow04.py` from the per-case manifests. 2048² unless noted.",
             "Main cases show the median over seeds 42, 137 and 917 with the range in brackets; "
             "ablations and sweeps use seed 42.", ""]
    reference = list(dict.fromkeys(k[2] for k in runs if k[0] == 2048 and k[1] == 42))
    def per_case(case, getter):
        if case in MAIN:
            return seed_range([getter(metrics(d)) for (n, s, c), d in runs.items() if n == 2048 and c == case])
        d = runs.get((2048, 42, case))
        return fmt(getter(metrics(d))) if d else "—"
    rows = [
        ("Contrast sd, 12–60 s", lambda m: m["contrast_sd_12_60"]),
        ("Contrast sd, 240–300 s", lambda m: m["contrast_sd_240_300"]),
        ("Gradient RMS per r_g, 60 s", lambda m: m["gradient_per_rg_t60"]),
        ("Gradient RMS per r_g, 300 s", lambda m: m["gradient_per_rg_t300"]),
        ("Radial 1/e length at 12 r_g, 60 s (r_g)", lambda m: m["radial_len_12rg"][60]),
        ("Radial 1/e length at 12 r_g, 300 s (r_g)", lambda m: m["radial_len_12rg"][300]),
        ("Pattern / Keplerian speed, 7.5 r_g", lambda m: m["pattern_to_keplerian"]["7.5"]),
        ("Pattern / Keplerian speed, 12 r_g", lambda m: m["pattern_to_keplerian"]["12.0"]),
        ("Pattern / Keplerian speed, 16.5 r_g", lambda m: m["pattern_to_keplerian"]["16.5"]),
        ("Comoving memory at 12 r_g (s)", lambda m: m["memory_s_12rg"]),
        ("Comoving correlation at 12 r_g, 10 s lag", lambda m: m["comoving_12rg"]["10"]),
        ("Patch contrast CV over time, 9–12.5 r_g", lambda m: m["patch_contrast_cv"]["9-12.5"]),
        ("Whole-annulus contrast CV over time", lambda m: m["global_contrast_cv_12_300"]),
        ("Band fold, radial gradient (band / null max)",
         lambda m: m["band_fold"]["radial_gradient"]["band"]/m["band_fold"]["radial_gradient"]["null_max"]),
        ("Band fold, variance (band / null max)",
         lambda m: m["band_fold"]["variance"]["band"]/m["band_fold"]["variance"]["null_max"]),
        ("296 s clip error, differential (u8)",
         lambda m: m["clip_296s_prediction_mae_u8"]["differential"] if m["clip_296s_prediction_mae_u8"] else None),
        ("296 s clip error, rigid 0.42 rad/s (u8)",
         lambda m: m["clip_296s_prediction_mae_u8"]["rigid_source_0.42"] if m["clip_296s_prediction_mae_u8"] else None),
        ("Curl velocity / circular, RMS at 12 r_g", lambda m: m["velocity_rms_ratio_12rg"]),
        ("GPU update median (ms)", lambda m: m["gpu_ms"]["update"]),
        ("GPU cached display median (ms)", lambda m: m["gpu_ms"]["display"]),
        ("Owned state (MiB)", lambda m: m["state_MiB"]),
    ]
    for group in (MAIN, ("B", "F-short", "F", "F-long"), ("G-zero", "G-weak", "G", "G-strong"),
                  ("B", "G-zero", "H-limiter", "H-source", "H")):
        present = [c for c in group if c in reference]
        if not present:
            continue
        lines += ["| Metric | " + " | ".join(present) + " |", "| --- |" + " ---: |"*len(present)]
        for label, getter in rows:
            lines.append(f"| {label} | " + " | ".join(per_case(c, getter) for c in present) + " |")
        lines.append("")
    if (out/"resolution.json").exists():
        resolution = json.loads((out/"resolution.json").read_text())
        lines += ["## 2K / 4K at 300 s, seed 42", "",
                  "| Case | 4K box-filtered vs 2K, MAE (u8) | 4K within-2×2 RMS (u8) | 2K gradient per r_g | 4K gradient per r_g |",
                  "| --- | ---: | ---: | ---: | ---: |"]
        for case, values in resolution.items():
            g2 = runs.get((2048, 42, case))
            g4 = runs.get((4096, 42, case))
            lines.append(f"| {case} | {values['downsampled_mae_u8']:.2f} | {values['within_2x2_rms_u8']:.2f} | "
                         f"{fmt(metrics(g2)['gradient_per_rg_t300']) if g2 else '—'} | "
                         f"{fmt(metrics(g4)['gradient_per_rg_t300']) if g4 else '—'} |")
        lines.append("")
    lines += ["## Local contrast: change over time versus variation across the disk", "",
              "Seed 42, 2048², the 9–12.5 r_g band of 16 fixed sectors. Temporal CV is each sector's local-sd "
              "variation over 12–300 s, averaged over sectors. Spatial CV is the variation between sectors in the "
              "saved 300 s raw field. Similar values mean the temporal change is ordinary renewal of random "
              "structure rather than synchronized pulsing.", "",
              "| Case | Temporal CV | Spatial CV at 300 s |", "| --- | ---: | ---: |"]
    for case in MAIN:
        d = runs.get((2048, 42, case))
        raw = out/f"2048-42-{case}/t300-raw-f16.npy"
        if d and raw.exists():
            lines.append(f"| {case} | {d['patch_contrast_cv']['9-12.5']:.3f} | {spatial_patch_cv(raw):.3f} |")
    precision = out/"precision/precision.json"
    if precision.exists():
        p = json.loads(precision.read_text())
        lines += ["", "## State precision ablation", "",
                  f"Seed {p['seed']}, {p['n']}², five minutes. Only the state texture format differs. "
                  f"R16F runs reproduce the main review state: {p['r16f_matches_main_review']}.", "",
                  "| Case and format | Mean 0 s | Mean 300 s | Contrast sd 60 s | Contrast sd 300 s | "
                  "Gradient per r_g 60 s | Gradient per r_g 300 s | Update GPU ms | State MiB |",
                  "| --- |" + " ---: |"*8]
        for name, r in p["runs"].items():
            s = r["series"]
            lines.append(f"| {name} | {s[0]['mean']:.3f} | {s[300]['mean']:.3f} | {s[60]['sd']:.3f} | "
                         f"{s[300]['sd']:.3f} | {s[60]['gradient_rms_per_rg']:.3f} | {s[300]['gradient_rms_per_rg']:.3f} | "
                         f"{r['update_gpu_median_ms']:.3f} | {r['state_bytes']/2**20:g} |")
    lines += ["", "## Bounds and replay", "",
              "Minimum and maximum cover the whole texture, whose exterior is 0. Out-of-range counts are texels "
              "below 0 or above 1 at the nine snapshots.", "",
              "| Run | Min | Max | Negative px | Above-one px | Replay 12 s | Wall s |",
              "| --- | ---: | ---: | ---: | ---: | --- | ---: |"]
    for (n, s, c), d in sorted(runs.items()):
        m = metrics(d)
        b = m["bounds"]
        lines.append(f"| {n}-{s}-{c} | {b['min']:.3f} | {b['max']:.3f} | {b['negative_pixels']} | "
                     f"{b['above_one_pixels']} | {m['replay_12s_identical']} | {m['capture_wall_s']:.0f} |")
    (out/"summary.md").write_text("\n".join(lines)+"\n", encoding="utf-8")


def charts(runs, out):
    ref = {c: d for (n, s, c), d in runs.items() if n == 2048 and s == 42}
    def time_series(cases, key):
        return [(c, [(x["t"], x[key]) for x in ref[c]["series"]]) for c in cases if c in ref]
    chart(out/"chart-contrast.png", "Field contrast over five minutes",
          "Standard deviation of the raw tracer inside 6.3–17.5 r_g · seed 42 · 2048² · sampled every simulated second",
          time_series(MAIN, "sd"), "Simulation time (s)", "Tracer standard deviation")
    chart(out/"chart-detail.png", "Fine detail over five minutes",
          "RMS texel-to-texel gradient of the raw tracer, per r_g · seed 42 · 2048² · log scale",
          time_series(MAIN, "gradient_rms_per_rg"), "Simulation time (s)", "Gradient RMS per r_g", log_y=True)
    chart(out/"chart-diffusion.png", "Transport ablation: same circular flow, different transport",
          "B evaluates the rotation analytically · G-zero is semi-Lagrangian R16F · H-limiter adds bounded MacCormack · seed 42",
          time_series(("B", "G-zero", "H-limiter"), "gradient_rms_per_rg"), "Simulation time (s)",
          "Gradient RMS per r_g", log_y=True)
    chart(out/"chart-g-sweep.png", "Curl-perturbation sweep (advected, no renewal)",
          "Raw tracer standard deviation · amplitudes 0, 0.03, 0.075, 0.15 · seed 42",
          time_series(("G-zero", "G-weak", "G", "G-strong"), "sd"), "Simulation time (s)", "Tracer standard deviation")
    radial = [(c, [(x["t"], x["annuli"][1]["radial_e_length_rg"]) for x in ref[c]["snapshots"] if x["t"] > 0])
              for c in MAIN if c in ref]
    chart(out/"chart-radial-length.png", "Radial correlation length at 12 r_g",
          "First 1/e crossing of the radial autocorrelation · seed 42 · gaps mean longer than the 0.7 r_g window · 2048² texel = 0.018 r_g",
          radial, "Simulation time (s)", "Radial 1/e length (r_g)", log_y=True, log_x=True)
    speeds = [(c, [(float(r), v["pattern_to_keplerian"]) for r, v in ref[c]["rings"].items()]) for c in MAIN if c in ref]
    chart(out/"chart-pattern-speed.png", "Pattern speed relative to the orbital speed",
          "Cross-correlation of rings one second apart, median of three windows, 12–300 s · dashed line = Keplerian · seed 42",
          speeds, "Radius (r_g)", "Measured / Keplerian angular speed", reference=1.0)
    lifetime = [(c, [(int(l), v) for l, v in ref[c]["rings"]["12.0"]["comoving_keplerian"].items()])
                for c in ("B", "F-short", "F", "F-long") if c in ref]
    chart(out/"chart-memory.png", "How long structure persists while it orbits (12 r_g)",
          "Correlation of a ring with its own earlier state advanced at the Keplerian rate · 12–300 s · seed 42",
          lifetime, "Lag (s)", "Comoving correlation", log_x=True, reference=1/np.e)


def preliminary(out):
    rows = json.loads((out/"B-continuum.json").read_text())
    def median_at(r, t, k):
        samples = [x[k] for x in rows if x["time"] == t and x["radius"] == r]
        return float(np.median(samples)) if samples and all(v is not None for v in samples) else None
    for key, label in (("radial_e_length_rg", "Radial"), ("azimuthal_e_length_rg", "Azimuthal")):
        series = [(f"r = {r:g} r_g", [(t, median_at(r, t, key)) for t in TIMES]) for r in RADII]
        chart(out/f"B-{label.lower()}-correlation.png", f"B exact tracer · {label} correlation length",
              "CPU evaluation of the analytic mapping · median of three seeds · log scale", series,
              "Time (simulation seconds)", "1/e correlation length (r_g)", log_y=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--preliminary", action="store_true")
    args = parser.parse_args()
    if args.preliminary:
        preliminary(args.out)
    runs = load(args.out)
    if not runs:
        return
    summary = {f"{n}-{s}-{c}": metrics(d) for (n, s, c), d in sorted(runs.items())}
    (args.out/"summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False), encoding="utf-8")
    tables(runs, args.out)
    charts(runs, args.out)


if __name__ == "__main__":
    main()
