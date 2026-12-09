"""RING-01/02 section 9: worst-case pixel diagnostics.

For a pixel of a reference patch: (1) the thin-ray radiance of each disk crossing along the pixel's middle line,
against the logarithmic distance from the critical point (the strong-deflection coordinate), with the line's
geometric breakpoints and the emitting interval of each crossing, and the positions along x of the sub-samples of
each candidate (S1, final 4 x 4 per S1 sample, iso 16 x 16, anisotropic 512 x 8, graded 128 x 4); (2) the pixel's
value under every candidate and budget against rays per pixel, with the reference and its standard-to-fine
difference. Worst pixels are chosen from tools/ring02_compare.py's images (largest display-code error of the
final-exact configuration on the complete D09 field with frequency factors).
Run from the project venv: python tools/ring02_pixels.py <state> <patch> [i,j ...]
"""
import json
import sys

import numpy as np

import ring02_reference as rr
from ring02_charts import SERIES, Chart, MUTED, TEXT
from ring02_compare import EXPOSURE, adaptive, candidate, load_reference, reference_image
from ring02_candidates import ANISO, GRADED, ISO, OUT as CANDS
from ring02_patchref import OUT as REFS, end_state, patch_definition
from ring01_pixels import display

OUT = REFS.parent / "pixels"
LUMA = rr.LUMA


def graded_positions(xc, x0, n, dmin=1e-3):
    import importlib.util
    spec = importlib.util.spec_from_file_location("t", str(REFS.parents[4] / "tests/test_ring02.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    cells = np.array([mod.graded_cell(x0, xc, i, n, dmin) for i in range(n)])
    return cells.mean(1)


def worst_pixels(stem, count=3):
    loaded = load_reference(stem)
    c = np.load(CANDS / f"{stem}.npz")
    ref, _ = loaded
    r_img, _ = reference_image(ref, "H", True)
    rules = adaptive(c, "H", True, c["probe"])
    img = rules["final-exact"][0]
    codes = np.abs(display(img @ LUMA * EXPOSURE) - display(r_img @ LUMA * EXPOSURE))
    order = np.argsort(codes.ravel())[::-1][:count]
    return [(int(k % 32), int(k // 32), float(codes.ravel()[k])) for k in order]


def profile_chart(name, label, i, j, scene, emission, state, defn):
    ref = rr.Reference(state["observer_radius"], rr.Patch(defn["alpha"], defn["psi"]))
    x0, y = i - 16, j - 16 + 0.5
    xc = float(ref.critical_x(np.array([y]))[0])
    side = 1.0 if (np.isfinite(xc) and x0 + 1 <= xc) else (-1.0 if np.isfinite(xc) and x0 >= xc else 1.0)
    # Escaping side: alpha < alpha_c, i.e. x < xc in the patch frame (x grows with alpha).
    lo, hi = np.log10(max(1e-6, (xc - (x0 + 1)) if xc > x0 + 1 else 1e-6)), np.log10(max(xc - x0, 1e-5)) if np.isfinite(xc) else 0.0
    t = np.linspace(lo, hi, 5000)
    xs = xc - 10.0 ** t
    a, p = ref.patch.angles(xs, np.full_like(xs, y))
    curves = {}
    for k in range(1, rr.KMAX + 1):
        rec = ref.records(a, p, k)
        live = rec["weight"] > 0
        if not live.any():
            continue
        e = np.zeros((xs.size, 3))
        e[live] = emission(state, "F", rec["point"][live], rec["radius"][live]) + emission(state, "G", rec["point"][live], rec["radius"][live])
        e[live] = rr.shifted(e[live], rec["g"][live])
        curves[k] = (rec["weight"][:, None] * e) @ LUMA
    bps = ref.breakpoints(x0, y, xc, 40)[0]
    peak = max((v.max() for v in curves.values()), default=1.0)
    chart = Chart(1100, 520, f"{name} {label} pixel ({i}, {j}): thin-ray radiance of each disk crossing along the middle line",
                  "log10 distance from the critical point (pixels), escaping side", "radiance / peak",
                  (lo, hi), (-0.45, 1.05), right=160)
    chart.axes(np.arange(np.ceil(lo), np.floor(hi) + 1), [0, 0.25, 0.5, 0.75, 1.0])
    for n, (k, v) in enumerate(sorted(curves.items())):
        chart.line(t, v / peak, SERIES[n % len(SERIES)], label=f"crossing {k}")
    for b in bps:
        if b < xc:
            chart.vline(np.log10(max(xc - b, 1e-12)), colour="#bdbdbd")
    rows = {"S1 (2 x 2)": (np.array([0.25, 0.75]),), "final 4x4 per S1": ((np.arange(8) + 0.5) / 8,),
            "iso 16x16 per S1": ((np.arange(32) + 0.5) / 32,), "aniso 512 x 8": ((np.arange(512) + 0.5) / 512,),
            "graded 128 x 4": (graded_positions(xc, x0, 128) - x0,)}
    for r, (lab, (pos,)) in enumerate(rows.items()):
        yy = -0.08 - 0.08 * r
        d = xc - (x0 + pos)
        d = d[d > 0]
        for v in np.log10(d):
            px, py = chart.xy(v, yy)
            if chart.box[0] <= px <= chart.box[2]:
                chart.d.line([(px, py - 4), (px, py + 4)], fill=TEXT, width=1)
        chart.d.text((chart.box[2] + 8, chart.xy(lo, yy)[1]), lab, fill=MUTED, font=chart.fs, anchor="lm")
    chart.legend()
    return chart


def convergence_chart(name, label, i, j, stem):
    ref, _ = load_reference(stem)
    fine = load_reference(stem, "fine")
    c = np.load(CANDS / f"{stem}.npz")
    r = float(reference_image(ref, "H", True)[0][j, i] @ LUMA)
    unc = abs(float(reference_image(fine[0], "H", True)[0][j, i] @ LUMA) - r) if fine else None
    val = lambda m: float(candidate(c, m, "H", True)[j, i] @ LUMA)
    series = {"isotropic K x K per S1": [(4 * k * k, val(f"iso-{k}")) for k in ISO],
              "anisotropic (alpha-dense)": [(a * b, val(f"aniso-{a}x{b}")) for a, b in ANISO],
              "graded in log distance": [(a * b, val(f"graded-{a}x{b}")) for a, b in GRADED]}
    single = {"S1 economical-exact": (4, val("economical-exact")), "thin rays 2048 x 8": (16384, val("point-2048x8"))}
    errs = [abs(v / r - 1) for s in series.values() for _, v in s] + [abs(v / r - 1) for _, v in single.values()]
    ylo = max(1e-5, min(e for e in errs if e > 0) / 2)
    chart = Chart(900, 520, f"{name} {label} pixel ({i}, {j}): error against the reference (D09, frequency factors)",
                  "rays per pixel", "|candidate / reference - 1|", (2, 3e4), (ylo, max(errs) * 2), xlog=True, ylog=True)
    chart.axes([4, 16, 64, 256, 1024, 4096, 16384], [10.0 ** e for e in range(int(np.floor(np.log10(ylo))), int(np.ceil(np.log10(max(errs) * 2))) + 1)],
               yfmt="{:.0e}")
    if unc:
        chart.hband(ylo, max(unc / r, ylo * 1.01))
    for n, (lab, pts) in enumerate(series.items()):
        x, y = zip(*pts)
        chart.line(x, [abs(v / r - 1) for v in y], SERIES[n], label=lab)
    for n, (lab, (x, v)) in enumerate(single.items()):
        px, py = chart.xy(x, max(abs(v / r - 1), ylo))
        chart.d.rectangle([px - 5, py - 5, px + 5, py + 5], fill=SERIES[3 + n])
        chart.legend_items.append((lab, SERIES[3 + n]))
    chart.legend()
    return chart, dict(reference=r, standard_vs_fine=unc, **{lab: pts for lab, pts in series.items()},
                       **{lab: v for lab, v in single.items()})


def main(name, label, pixels):
    from lens02_frames import states
    from lens03_disk import DiskScene
    from ring02_emission import Emission
    OUT.mkdir(parents=True, exist_ok=True)
    stem = f"{name}-{label}"
    if not pixels:
        pixels = [(i, j) for i, j, _ in worst_pixels(stem)]
    scene = DiskScene()
    emission = Emission(scene)
    result = {}
    try:
        state = end_state() if name == "end" else scene.renderer.state(states()[name])
        defn = patch_definition(name, label)
        for i, j in pixels:
            profile_chart(name, label, i, j, scene, emission, state, defn).save(OUT / f"{stem}-{i}-{j}-profile.png")
            chart, data = convergence_chart(name, label, i, j, stem)
            chart.save(OUT / f"{stem}-{i}-{j}-convergence.png")
            result[f"{i},{j}"] = data
            print(stem, (i, j), json.dumps(data)[:300], flush=True)
        (OUT / f"{stem}.json").write_text(json.dumps(result, indent=1))
    finally:
        emission.close()
        scene.close()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], [tuple(int(v) for v in s.split(",")) for s in sys.argv[3:]])
