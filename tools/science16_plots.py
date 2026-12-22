"""SCIENCE-01/16 figures (Pillow; no plotting library is installed) and the compact profile data behind them.
  python tools/science16_plots.py profiles OUT CASE LAW R      profile arrays of models A-D at one radius -> OUT/profile-*.npz
  python tools/science16_plots.py figures PROFILES TABLES OUT  every figure from the saved profiles, coverage16.json and film16.json
Colour is fixed per model (A blue, B orange, C green, D violet) and every model also has its own dash pattern."""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
COL = {"A": "#257de0", "B": "#f47230", "C": "#00a383", "D": "#7a3fc0", "ref": "#777777"}
DASH = {"A": (14, 5), "B": (4, 4), "C": None, "D": (12, 4, 3, 4), "ref": (2, 5)}
NAME = {"A": "A fully ionised", "B": "B ionisation balance", "C": "C + H bound-free", "D": "D + He bound-free"}
TEXT, MUTED, GRID, SC = "#191919", "#666666", "#e6e6e6", 2


def profiles(out, case, law, r):
    import science16_solve as S
    for model in "ABCD":
        c = S.state(case, r, model, law)
        p = S.I.populations(c.rho, c.T, c.cont.lv)
        views = list(S.VIEWS)
        lam = [S.VIEWS[v] for v in views]
        sp = S.spectrum(c, lam, parts=True)
        chi, Sv, ka, _, cont, pp, ks = sp
        tn = S.cum_tau(c, chi)
        x = S.H_PL * cont.nu[None] / (S.KB * c.T[:, None])
        parts, _, _ = cont.parts(c.rho, c.T, "A" if model == "A" else "D", pp)
        st = -np.expm1(-x)
        hm = sum(cont.negative(c.rho, c.T, p).values()) * st
        comp = {k.replace(" ", "_"): (v * st).astype(np.float32) for k, v in parts.items()}
        rt = c.rates(c.J, c.T, 1.0)
        d = {"m": c.m, "dm": c.dm, "z": c.z, "rho": c.rho, "T": c.T, "T12": c.T12, "q": c.q, "tau_old": S.KES * c.m, "tau_es_new": np.concatenate([[0], np.cumsum(0.5 * (ks[1:, 0] + ks[:-1, 0]) * c.dmf)]),
             "nu": c.nu, "ln_width": c.h, "faces": c.faces, "J": c.J, "HII": p["HII"] / (S.I.X_H * p["N"]), "HeII": p["HeII"] / (p["HeI"] + p["HeII"] + p["HeIII"]), "HeIII": p["HeIII"] / (p["HeI"] + p["HeII"] + p["HeIII"]),
             "ne_over_full": ks[:, 0] / S.KES, "kappa_es": ks[:, 0], "views": np.array(views), "view_nm": np.array(lam), "chi_views": chi, "S_views": Sv, "ka_views": ka, "tau_views": tn, "Hminus_views": hm,
             "emission": rt["em"], "absorption": rt["abs"], "compton": rt["compton"], "F0": c.F0, "Teff": c.Teff, "m0": c.m0, "converged": c.converged, "force": force_residual(c, ks)} | {"kappa_" + k: v for k, v in comp.items()}
        Path(out).mkdir(parents=True, exist_ok=True)
        np.savez_compressed(Path(out) / f"profile-{case}-{law}-{model}-{r:.6g}.npz", **{k: (v.astype(np.float32) if isinstance(v, np.ndarray) and v.ndim == 2 and k != "J" else v) for k, v in d.items()})
        print("PROFILE", case, law, model, r, c.converged, flush=True)


def force_residual(c, ks):
    """(gas-pressure gradient + radiation force - force of the /12 flux law) / gravity in the fixed column, from the same terms as science16_solve.check."""
    S = __import__("science16_solve")
    chi, Sv = c.source(c.J, c.T)
    dt = 0.5 * (chi[1:] + chi[:-1]) * c.dmf[:, None]
    Hf = S.C15.formal(dt, chi * c.dm[:, None], Sv, c.mu, c.w)[3]
    p = S.I.full(c.rho, c.T) if c.model == "A" else S.I.populations(c.rho, c.T, c.cont.lv)
    pg = c.rho * S.KB * (c.T * S.I.particles(p) - c.T12) / (S.V.MU_MOL * S.A.MP)
    ar = np.interp(c.m, 0.5 * (c.m[1:] + c.m[:-1]), 4 * math.pi * (c.wn * 0.5 * (chi[1:] + chi[:-1]) * Hf).sum(1) / S.C_L)
    with np.errstate(all="ignore"):
        return (np.gradient(pg, c.m) + ar - S.KES * c.F0 * (1 - c.m / c.m0) / S.C_L) / (c.st["Q"] * np.maximum(c.z, 0))


# ---------------------------------------------------------------- drawing
def font(size, bold=False):
    from PIL import ImageFont
    for f in (("segoeuib.ttf", "arialbd.ttf") if bold else ("segoeui.ttf", "arial.ttf")):
        try:
            return ImageFont.truetype(f, size * SC)
        except OSError:
            pass
    return ImageFont.load_default(size * SC)


def dashed(d, pts, fill, width, dash):
    if dash is None:
        d.line(pts, fill=fill, width=width, joint="curve")
        return
    pat = [x * SC for x in dash]
    k, left, on = 0, pat[0], True
    for (x0, y0), (x1, y1) in zip(pts[:-1], pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        s = 0.0
        while L - s > 1e-9:
            t = min(left, L - s)
            if on:
                a, b = s / L, (s + t) / L
                d.line([(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a), (x0 + (x1 - x0) * b, y0 + (y1 - y0) * b)], fill=fill, width=width)
            s, left = s + t, left - t
            if left <= 1e-9:
                k, on = (k + 1) % len(pat), not on
                left = pat[k]


def ticks(a, b, log):
    if log:
        e0, e1 = math.ceil(math.log10(a) - 1e-9), math.floor(math.log10(b) + 1e-9)
        if e1 - e0 < 2:                                                       # narrow log range: 1, 2, 3, 5 within the decades
            return [m * 10.0 ** e for e in range(e0 - 1, e1 + 1) for m in (1, 2, 3, 5) if a * 0.999 <= m * 10.0 ** e <= b * 1.001]
        s = max(1, math.ceil((e1 - e0) / 6))
        return [10.0 ** e for e in range(e0, e1 + 1, s)]
    step = 10 ** math.floor(math.log10((b - a) / 3))
    step *= min((1, 2, 5, 10), key=lambda k: abs((b - a) / (step * k) - 4.5))
    return [k * step for k in range(math.ceil(a / step - 1e-9), math.floor(b / step + 1e-9) + 1)]


def label(v, log):
    if log and (v >= 1e5 or v < 1e-2):
        e = int(round(math.log10(v)))
        return "10" + "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(c)] if c != "-" else "⁻" for c in str(e))
    return ("%g" % round(v, 10)).replace("-", "−")


def figure(path, title, panels, cols, key, w=430, h=300, note=None):
    """panels: dicts with title, lines [(x, y, style)], xlabel, ylabel, xlog, ylog, xlim, ylim, spans [(x0, x1, colour)], vlines [(x, text)], hline. key: [(style, name)]."""
    from PIL import Image, ImageDraw
    rows = math.ceil(len(panels) / cols)
    W, H = cols * w + 16, rows * h + 78 + (20 if note else 0)
    im = Image.new("RGB", (W * SC, H * SC), "white")
    d = ImageDraw.Draw(im)
    f_t, f_p, f_s = font(15, True), font(12, True), font(11)
    d.text((16 * SC, 10 * SC), title, fill=TEXT, font=f_t)
    x = 16 * SC
    for s, n in key:
        dashed(d, [(x, 48 * SC), (x + 30 * SC, 48 * SC)], COL.get(s, s), 2 * SC + 1, DASH.get(s))
        d.text((x + 36 * SC, 40 * SC), n, fill=TEXT, font=f_s)
        x += (36 + 22) * SC + int(d.textlength(n, font=f_s))
    if note:
        d.text((16 * SC, (H - 22) * SC), note, fill=MUTED, font=f_s)
    for i, p in enumerate(panels):
        X0, Y0 = (16 + (i % cols) * w + 52) * SC, (66 + (i // cols) * h + 24) * SC
        X1, Y1 = X0 + (w - 74) * SC, Y0 + (h - 72) * SC
        (xa, xb), xlog, ylog = p["xlim"], p.get("xlog", True), p.get("ylog", False)
        lines = [(np.asarray(a, float), np.asarray(b, float), s) for a, b, s in p["lines"]]
        if "ylim" in p:
            ya, yb = p["ylim"]
        else:
            v = np.concatenate([b[(a >= xa) & (a <= xb) & np.isfinite(b)] for a, b, _ in lines])
            v = v[v > 0] if ylog else v
            ya, yb = (v.min() / 1.3, v.max() * 1.3) if ylog else (v.min() - 0.06 * np.ptp(v), v.max() + 0.06 * np.ptp(v))
        fx = lambda v: X0 + (X1 - X0) * ((np.log(v / xa) / math.log(xb / xa)) if xlog else (v - xa) / (xb - xa))
        fy = lambda v: Y1 - (Y1 - Y0) * ((np.log(np.maximum(v, 1e-300) / ya) / math.log(yb / ya)) if ylog else (v - ya) / (yb - ya))
        for a, b, c in p.get("spans", ()):
            if b > xa and a < xb:
                d.rectangle([float(fx(max(a, xa))), Y0, float(fx(min(b, xb))), Y1], fill=c)
        for t in ticks(ya, yb, ylog):
            y = float(fy(t))
            d.line([(X0, y), (X1, y)], fill=GRID, width=SC)
            s = label(t, ylog)
            d.text((X0 - 6 * SC - d.textlength(s, font=f_s), y - 8 * SC), s, fill=MUTED, font=f_s)
        for t in ticks(xa, xb, xlog):
            q = float(fx(t))
            d.line([(q, Y1), (q, Y1 + 4 * SC)], fill=MUTED, width=SC)
            s = label(t, xlog)
            d.text((q - d.textlength(s, font=f_s) / 2, Y1 + 5 * SC), s, fill=MUTED, font=f_s)
        d.line([(X0, Y1), (X1, Y1)], fill=MUTED, width=SC)
        if p.get("hline") is not None:
            d.line([(X0, float(fy(p["hline"]))), (X1, float(fy(p["hline"])))], fill="#9a9a9a", width=SC)
        for q, s in p.get("vlines", ()):
            if xa < q < xb:
                dashed(d, [(float(fx(q)), Y0), (float(fx(q)), Y1)], "#9a9a9a", SC, (3, 3))
                d.text((float(fx(q)) + 4 * SC, Y0 + 2 * SC), s, fill=MUTED, font=f_s)
        clip = Image.new("RGB", im.size, "white")
        mask = Image.new("L", im.size, 0)
        dc, dm = ImageDraw.Draw(clip), ImageDraw.Draw(mask)
        for a, b, s in lines:
            k = np.isfinite(b) & (a >= xa * (0.98 if xlog else 1) - (0 if xlog else 1e-9)) & (a <= xb * (1.02 if xlog else 1) + (0 if xlog else 1e-9)) & ((b > 0) | (not ylog))
            for seg in np.split(np.flatnonzero(k), np.flatnonzero(np.diff(np.flatnonzero(k)) > 1) + 1):
                if seg.size > 1:
                    pts = list(zip(fx(a[seg]).tolist(), np.clip(fy(b[seg]), Y0 - 4000, Y1 + 4000).tolist()))
                    dashed(dc, pts, COL.get(s, s), 2 * SC, DASH.get(s))
                    dashed(dm, pts, 255, 2 * SC, DASH.get(s))
        box = (X0, Y0, X1, Y1)
        im.paste(clip.crop(box), (X0, Y0), mask.crop(box))
        d.text((X0 - 40 * SC, Y0 - 22 * SC), p["title"], fill=TEXT, font=f_p)
        d.text(((X0 + X1) / 2 - d.textlength(p["xlabel"], font=f_s) / 2, Y1 + 21 * SC), p["xlabel"], fill=MUTED, font=f_s)
    im = im.resize((W, H), Image.LANCZOS)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    im.save(path, optimize=True)


def load(d, case, law, r):
    return {m: dict(np.load(Path(d) / f"profile-{case}-{law}-{m}-{r:.6g}.npz")) for m in "ABCD"}


def contribution(p, k, u=0.5):
    """Share of the emergent intensity per ln m."""
    t, S = p["tau_views"][:, k].astype(float), p["S_views"][:, k].astype(float)
    w = 0.5 * (S[1:] + S[:-1]) * (np.exp(-np.minimum(t[:-1] / u, 700)) - np.exp(-np.minimum(t[1:] / u, 700)))
    return np.sqrt(p["m"][1:] * p["m"][:-1]) * 0.034, w / w.sum() / np.diff(np.log(p["m"]))


def figures(prof, tables, out):
    case, out = "skin70-C0.1", Path(out)
    RR = (6.3, 14.149450944479696, 68.37623628738322)
    P = {r: load(prof, case, "uniform", r) for r in RR}
    keyM = [(m, NAME[m]) for m in "ABCD"]
    X = "electron depth of the fixed column, 0.034 m"
    tt = lambda r: "%s r_g, T_eff %s K" % (("%.4g" % r), format(int(P[r]["A"]["Teff"]), ","))
    lim = (1e-3, 100)
    figure(out / "fig-temperature.png", "Temperature by depth, skin70-C0.1, uniform heating (kK)", [{"title": tt(r), "lines": [(P[r][m]["tau_old"], P[r][m]["T"] / 1e3, m) for m in "ABCD"], "xlabel": X, "xlim": lim, "ylog": True,
           "ylim": (4, 200)} for r in RR], 3, keyM)
    pop = []
    for r in RR:
        c = P[r]["C"]
        b = P[r]["B"]
        pop.append({"title": tt(r), "lines": [(b["tau_old"], b["ne_over_full"], "B"), (c["tau_old"], c["ne_over_full"], "C"), (b["tau_old"], b["HII"], "#c0392b"), (c["tau_old"], c["HeIII"], "D")], "xlabel": X, "xlim": lim, "ylim": (0, 1.05), "hline": 1.0})
    figure(out / "fig-ionisation.png", "Free electrons over the fully ionised value, and ion fractions", pop, 3, [("B", "electrons, B"), ("C", "electrons, C"), ("#c0392b", "H⁺ fraction, B"), ("D", "He²⁺ fraction, C")])
    op = []
    for r in RR:
        c = P[r]["C"]
        for k, n in ((0, "550 nm"), (1, "2 µm")):
            g = lambda q: c[q][:, k] if q in c else None
            ff = sum(c[q][:, k] for q in c if q.startswith("kappa_") and "ff" in q)
            hb, he = g("kappa_H_bf"), sum(c[q][:, k] for q in c if q.startswith("kappa_He") and "ff" not in q)
            op.append({"title": "%.4g r_g, %s" % (r, n), "lines": [(c["tau_old"], v / 0.034, s) for v, s in ((c["kappa_es"], "ref"), (ff, "A"), (hb, "C"), (he, "D"), (g("Hminus_views"), "B"))], "xlabel": X, "xlim": lim, "ylog": True, "ylim": (1e-5, 30)})
    op = [op[0], op[2], op[4], op[1], op[3], op[5]]
    figure(out / "fig-opacity.png", "Opacity in model C over 0.034 m²/kg", op, 3, [("ref", "electron scattering"), ("A", "free-free"), ("C", "H bound-free"), ("D", "He bound-free (not in C)"), ("B", "H⁻ (not in C)")])
    cp = []
    for r in RR:
        ls = []
        for m in "ABC":
            c = P[r][m]
            ls += [(c["tau_old"], np.cumsum(c["compton"] * c["dm"]) / c["F0"], m)]
        cp.append({"title": tt(r), "lines": ls, "xlabel": X, "xlim": (1e-3, 1000), "hline": 0.0})
    cp += [{"title": "absolute, " + tt(r), "lines": [(P[r][m]["tau_old"], np.cumsum(np.abs(P[r][m]["compton"]) * P[r][m]["dm"]) / P[r][m]["F0"], m) for m in "ABC"], "xlabel": X, "xlim": (1e-3, 1000)} for r in RR]
    figure(out / "fig-compton.png", "Compton exchange accumulated from the surface, in units of F0 (top signed, positive cools the gas; bottom absolute)", cp, 3, keyM[:3])
    figure(out / "fig-force.png", "Vertical force left unbalanced in the fixed column, over gravity (positive: the column would expand)", [{"title": tt(r), "lines": [(P[r][m]["tau_old"], P[r][m]["force"], m) for m in "ABC"], "xlabel": X, "xlim": (1e-2, 100),
           "ylim": (-0.4, 0.4), "hline": 0.0} for r in RR], 3, keyM[:3])
    v = [str(x) for x in P[RR[0]]["C"]["views"]]
    cc = [{"title": "%s, %.4g r_g" % ({"obs550 g4.4": "2.42 µm (550 nm at g = 4.4)", "obs550 g7": "3.85 µm (g = 7)"}.get(n, n + " nm"), r), "lines": [(*contribution(P[r][m], v.index(n)), m) for m in "ABC"], "xlabel": X, "xlim": (1e-2, 30)}
          for n in ("550", "obs550 g4.4", "obs550 g7") for r in RR]
    figure(out / "fig-contribution.png", "Where the escaping light comes from (share per ln m, angle cosine 0.5)", cc, 3, keyM[:3], h=250)
    edge = [{"title": "%s side of the %s edge, %.4g r_g" % ("blue" if s == "-" else "red", e, r), "lines": [(*contribution(P[r][m], v.index(e + s)), m) for m in "ABC"], "xlabel": X, "xlim": (1e-2, 30)} for e in ("Balmer", "Paschen") for s in "-+" for r in RR[1:]]
    figure(out / "fig-contribution-edges.png", "The same at the two sides of the Balmer (364.6 nm) and Paschen (820.4 nm) edges", edge, 4, keyM[:3], h=250, w=380)
    if not (Path(tables) / "coverage16.json").exists():
        return
    cov = json.loads((Path(tables) / "coverage16.json").read_text(encoding="utf-8"))
    dom = cov["domains"]
    ph = lambda c, l, m: [e for e in cov["physical"][f"{c}-{l}-{m}"] if e["ok"]]
    ser = lambda es, f: ([e["r"] for e in es], [f(e) for e in es])
    Xr, rl = "radius, r_g", (6.0, 200)
    sp = lambda c: [(dom[c]["credible"][0], dom[c]["credible"][1], "#eef7f3")]
    figure(out / "fig-bands.png", "Observed band over the prescribed source at angle cosine 0.5 (uniform heating). Shaded: credible domain", [{"title": f"{c}, g = {g}", "lines": [(*ser(ph(c, "uniform", m), lambda e: e["band"][g]), m) for m in "ABCD"], "xlabel": Xr, "xlim": rl,
           "ylim": (0, 1.6), "hline": 1.0, "spans": sp(c)} for c in dom for g in ("1", "4.4", "7")], 3, keyM, h=250, note="Only numerically accepted radii are drawn.")
    figure(out / "fig-coverage.png", "What model C leaves out, weighted by the escaping light (worst of four views)", [{"title": c, "lines": [(*ser(ph(c, "uniform", "C"), lambda e: max(e["H-"], 1e-6)), "B"), (*ser(ph(c, "uniform", "C"), lambda e: max(e["cool7000"], 1e-6)), "#c0392b"),
           (*ser(ph(c, "uniform", "C"), lambda e: max(e["He/ka"], 1e-6)), "D")], "xlabel": Xr, "xlim": rl, "ylog": True, "ylim": (1e-4, 2), "hline": 0.1, "spans": sp(c)} for c in dom], 3,
           [("B", "H⁻ share of absorption"), ("#c0392b", "light from gas below 7,000 K"), ("D", "He bound-free over absorption (solved in D)")])
    skin = "skin70-C0.1"
    figure(out / "fig-heating.png", "Heating law, skin70-C0.1: band over uniform heating (angle cosine 0.5)", [{"title": f"g = {g}", "lines": [(*ratio_of(cov, skin, l, m, g), s) for l, m, s in (("ramp", "A", "A"), ("ramp", "C", "C"), ("rho", "C", "D"))], "xlabel": Xr, "xlim": rl, "ylim": (0.4, 1.3), "hline": 1.0, "spans": sp(skin)}
           for g in ("1", "4.4", "7")], 3, [("A", "ramp, model A"), ("C", "ramp, model C"), ("D", "ρ, model C")])


def ratio_of(cov, case, law, model, g):
    a = {round(e["r"], 6): e for e in cov["physical"][f"{case}-{law}-{model}"] if e["ok"]}
    b = {round(e["r"], 6): e for e in cov["physical"][f"{case}-uniform-{model}"] if e["ok"]}
    r = sorted(set(a) & set(b))
    return r, [a[x]["band"][g] / b[x]["band"][g] for x in r]


if __name__ == "__main__":
    a = sys.argv
    if a[1] == "profiles":
        profiles(a[2], a[3], a[4], float(a[5]))
    else:
        figures(a[2], a[3], a[4])
