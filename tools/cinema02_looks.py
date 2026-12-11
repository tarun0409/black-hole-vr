"""CINEMA-01/02: presentation refinements on CINEMA-01/01's stored scene-linear frames (no physical change). Sheets and numbers
in looks/. A candidate's exposure is matched once, at 14 r_g, to the disk's median display luminance in I6-DEV, then held for
every state. Studies: tone, whiten, contrast, balance, green, glare, exposure, warm, combined. Run: python tools/cinema02_looks.py [study ...]"""
import json
import math
import sys
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, spectral as S  # noqa: E402
from cinema01_looks import FOV, L, Legacy, decode, frame, layer, uv  # noqa: E402
from light01_sheets import grid  # noqa: E402
from light02_analyse import box  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01/02"
OUT = BASE / "looks"
DEV = C.LOOKS["C1"]                                        # I6-DEV's look
VIEWS = {"distant": (0, 0, 36), "cut-14rg": (0, -10, FOV), "close-disk": (0, -38, 60), "photon-sphere": (48, 4, FOV), "horizon": (66, 5, FOV), "end": (66, 5, FOV)}


@lru_cache(maxsize=4)
def scene(s):
    d, k = layer(f"4k-{s}-disk"), layer(f"4k-{s}-sky")
    return d + k, d @ L, k @ L


class Show:
    def __init__(self, ctx, bits=8):
        self.p, self.at = C.PostProcessor(DEV, context=ctx, bits=bits), None

    def __call__(self, s, look):
        if self.at != s:
            self.p.load(scene(s)[0]); self.at = s
        self.p.set(replace(look, dither=False))
        return self.p.show()


def match(show, look, s="cut-14rg"):
    """The exposure giving I6-DEV's median disk luminance at 14 r_g."""
    m = scene(s)[1] > 0.05
    want = np.median((decode(show(s, DEV)) @ L)[m])
    lo, hi = -5.0, 4.0
    for _ in range(13):
        ev = 0.5 * (lo + hi)
        lo, hi = (ev, hi) if np.median((decode(show(s, replace(look, exposure_ev=ev))) @ L)[m]) < want else (lo, ev)
    return replace(look, exposure_ev=round(0.5 * (lo + hi), 3))


def stats(img, s):
    x, d, k = scene(s)
    lin = decode(img); y = lin @ L
    m = d > 0.05
    inner = box(m.astype(float), 33) > 0.999
    ly = np.log(np.maximum(y, 1e-5)); lc = ly - box(ly, 33)
    hi, mid = m & (d > np.percentile(d[m], 99)), m & (np.abs(d / np.median(d[m]) - 1) < 0.15)
    ref = uv(np.maximum(x, 0) @ (C.adaptation(DEV.white_xy, DEV.white_strength)).T); now = uv(lin); w = np.array([0.1978, 0.4683])
    star = (d < 1e-6) & (k > 0)
    q = np.percentile(y[m], (5, 50, 95, 99, 99.9))
    return dict(display_Y=dict(zip(("p5", "p50", "p95", "p99", "p99.9"), map(float, q))), span_stops_p5_p99=float(np.log2(q[3] / q[0])), local_contrast=float(lc[inner].std()) if inner.any() else None, at_limit=float((img[m].max(-1) >= 254).mean()),
                saturation_mid=float(np.median(np.linalg.norm(now[mid] - w, axis=-1))), saturation_highlight=float(np.median(np.linalg.norm(now[hi] - w, axis=-1))), disk_over_surroundings=float(q[1] / max(np.median(y[star]), 1e-5)), sky_zero=float((img[star].max(-1) == 0).mean()), sky_median_code=float(np.median(img[star].max(-1))))


def sheet(name, rows, title, size=430, columns=None):
    n = len(rows[0][1])
    grid([Image.fromarray(i).resize((size, size), Image.LANCZOS) for _, r in rows for i in r], [l if k == 0 else "" for l, r in rows for k in range(len(r))], n, title).save(OUT / f"{name}.png")


def compare(name, looks, title, states=("cut-14rg", "close-disk", "photon-sphere", "end"), matched=True, ctx=None, numbers=True):
    show, res, rows = Show(ctx), {}, []
    for lab, look in looks:
        if matched:
            look = match(show, look)
        row = []
        for s in states:
            img = show(s, look); row.append(C.view(img, *VIEWS[s], 900))
            if numbers:
                res[f"{lab} | {s}"] = dict(ev=look.exposure_ev, **stats(img, s))
        rows.append((f"{lab} ({look.exposure_ev:+.2f} EV)", row))
    sheet(name, rows, title)
    show.p.close()
    return res


RAD = replace(DEV, tone="radiant")
BEST = replace(RAD, white=2.0, contrast=1.15, exposure_ev=-0.9, white_strength=0.4)


def tone(ctx):
    looks = [("I6-DEV balanced", DEV), ("accepted curve on luminance", replace(DEV, tone="shoulder-luminance"))]
    looks += [(f"accepted curve, alpha {a}", replace(RAD, alpha=a, white=0.0, whiten=0.0)) for a in (0.5, 0.65, 0.8, 1.0)]
    looks += [(f"extended, alpha {a}, white 3", replace(RAD, alpha=a, white=3.0, whiten=0.0)) for a in (0.5, 0.65, 0.8, 1.0)]
    looks += [(f"extended, alpha 0.8, white {w}", replace(RAD, white=w, whiten=0.0)) for w in (1.5, 2.0, 5.0)]
    return compare("tone", looks, "Tone: 14 r_g | close disk | photon sphere | film end", ctx=ctx)


def balance(ctx):
    """Adaptation strength, and interpolating the white point's chromaticity instead of the cone gains."""
    xy, d = np.array(DEV.white_xy), np.array([0.3127, 0.3290])
    res = {}
    for base in ("I5-B", "I5-C"):
        looks = [(f"strength {s:.0%}", replace(BEST, white_strength=s)) for s in (0.0, 0.25, 0.4, 0.5, 0.65, 1.0)]
        if base == "I5-B":
            looks += [(f"white point moved {s:.0%}", replace(BEST, white_xy=tuple(d + s * (xy - d)), white_strength=1.0)) for s in (0.25, 0.5)]
            res |= compare("balance", looks, "White balance: 14 r_g | close disk | horizon | film start", states=("cut-14rg", "close-disk", "horizon", "distant"), matched=False, ctx=ctx)
        else:
            rows, show = [], Show(ctx)
            for lab, look in looks:
                row = []
                for s in ("cut-14rg", "close-disk"):
                    show.p.load(load_c(s)); show.p.set(replace(look, dither=False)); row.append(C.view(show.p.show(), *VIEWS[s], 900))
                rows.append((lab, row))
            sheet("balance-I5-C", rows, "White balance on I5-C (16,434 K): 14 r_g | close disk"); show.p.close()
    for a in (0.25, 0.5):
        m1, m2 = C.adaptation(tuple(xy), a), C.adaptation(tuple(d + a * (xy - d)), 1.0)
        disk = S.XYZ_TO_SRGB @ np.array([xy[0] / xy[1], 1, (1 - xy.sum()) / xy[1]])
        ch = lambda m: S.chromaticity(S.SRGB_TO_XYZ @ (m @ disk)).tolist()
        res[f"disk white after {a:.0%}: cone gains / moved white point"] = dict(gains=ch(m1), moved=ch(m2))
    return res


def load_c(s):
    p = BASE / f"frames/I5-C-{s}.npy"
    return np.load(p).astype(np.float32)


def whiten(ctx):
    looks = [("I6-DEV", DEV)] + [(f"whiten {w} from {f}", replace(RAD, white=2.0, whiten=w, whiten_from=f)) for w, f in ((0.0, 0.6), (0.35, 0.6), (0.7, 0.6), (0.7, 0.4), (1.0, 0.6))]
    return compare("whiten", looks, "Highlight desaturation (extended curve, alpha 0.8, white 2): 14 r_g | close disk | photon sphere | film end", ctx=ctx)


def contrast(ctx):
    looks = [("I6-DEV", DEV)] + [(f"white {w}, contrast {g}", replace(RAD, white=w, contrast=g)) for w, g in ((2.0, 1.0), (2.0, 1.1), (2.0, 1.15), (2.0, 1.2), (2.0, 1.3))]
    return compare("contrast", looks, "Dark-surround contrast (extended curve, alpha 0.8): 14 r_g | close disk | photon sphere | film end", ctx=ctx)


def locus_distance(xyz):
    """Signed distance from the Planckian locus in u'v' (positive: greener) and the nearest temperature."""
    t = np.geomspace(1500, 1e6, 1200); lam = S.grid(2.0)
    f = lambda c: np.stack([4 * c[..., 0], 9 * c[..., 1]], -1) / (c[..., 0] + 15 * c[..., 1] + 3 * c[..., 2])[..., None]
    loc = f(S.xyz(lam, S.planck_lam(lam, t[:, None]))); q = f(np.atleast_2d(xyz))
    d = np.linalg.norm(q[:, None] - loc, axis=-1); i = d.argmin(1)
    tan = np.gradient(loc, axis=0)[i]; side = tan[:, 0] * (q - loc[i])[:, 1] - tan[:, 1] * (q - loc[i])[:, 0]
    return np.where(q[:, 1] > loc[i][:, 1], 1, -1) * d.min(1), t[i]


def green(ctx):
    """The greenish sky at the horizon, stage by stage."""
    from cosmic_engine import atmospheres as AT, spectral_sky as Q
    x, d, k = scene("horizon")
    x = x.astype(np.float64)
    c1 = x @ C.adaptation(DEV.white_xy, 0.5).T
    m = (d < 1e-4) & (k > 0.15) & (c1[..., 1] > 1.04 * c1[..., 0]) & (c1[..., 1] > 1.04 * c1[..., 2])
    bright = (d < 1e-4) & (k > 0.15)
    res = {"selection": dict(green_pixels=int(m.sum()), of_bright_sky=float(m.sum() / bright.sum()), negative_component=float((x[m].min(-1) < 0).mean()))}
    w = x[m].sum(0)
    stage = lambda n, rgb: res.__setitem__(n, dict(rgb=(rgb / rgb.max()).round(4).tolist(), xy=S.chromaticity(S.SRGB_TO_XYZ @ rgb).round(4).tolist(), distance_from_blackbody_duv=float(locus_distance(S.SRGB_TO_XYZ @ rgb)[0][0]), nearest_T=float(locus_distance(S.SRGB_TO_XYZ @ rgb)[1][0])))
    stage("1 physical", w)
    for a in (0.25, 0.4, 0.5, 1.0):
        stage(f"2 adapted {a:.0%} (cone gains)", C.adaptation(DEV.white_xy, a) @ w)
    xy, d65 = np.array(DEV.white_xy), np.array([0.3127, 0.3290])
    stage("2 adapted 50% (moved white point)", C.adaptation(tuple(d65 + 0.5 * (xy - d65))) @ w)
    show = Show(ctx, bits=32)
    for lab, look in (("3 exposure only (no tone, no glare)", replace(DEV, tone="linear", glare="off", exposure_ev=-3.0)), ("4 + balanced tone (I6-DEV, no glare)", replace(DEV, glare="off")), ("5 I6-DEV", DEV), ("6 refined, no whitening", replace(BEST, whiten=0.0)), ("7 refined", BEST)):
        out = show("horizon", look).astype(np.float64)
        lin = np.where(out <= 0.04045, out / 12.92, ((np.maximum(out, 0) + 0.055) / 1.055) ** 2.4)
        stage(lab, lin[m].sum(0))
        a = lin[bright]; res[lab]["green_share_of_bright_sky"] = float(((a[:, 1] > 1.04 * a[:, 0]) & (a[:, 1] > 1.04 * a[:, 2])).mean())
    show.p.close()
    # the stars' own light at the frequency ratios there
    for n, (cls, t) in {"M giant 3,600 K": (1, 3600.0), "K giant 4,700 K": (1, 4700.0), "A dwarf 8,800 K": (0, 8800.0)}.items():
        for g in (2.0, 3.0, 4.0, 5.0):
            dd, tt = locus_distance(Q.lookup(cls, t, 0.3, g)[None])
            res[f"{n}, g = {g:g}"] = dict(distance_from_blackbody_duv=float(dd[0]), nearest_T=float(tt[0]))
    return res


def glare(ctx):
    GL = {"off": 0.0, "3%": 0.5, "4.5%": 0.75, "6%": 1.0, "8%": 8 / 6}
    looks = [(k, replace(BEST, glare="off" if v == 0 else "compact", glare_scale=v or 1.0)) for k, v in GL.items()]
    looks += [("6%, more core (0.65, 0.25, 0.10)", replace(BEST, glare="core")), ("6%, more halo (0.35, 0.35, 0.30)", replace(BEST, glare="halo"))]
    C.GLARE.update(core=(0.06, ((0.15, 0.65), (0.45, 0.25), (1.35, 0.10))), halo=(0.06, ((0.15, 0.35), (0.45, 0.35), (1.35, 0.30))))
    show, res, rows = Show(ctx), {}, []
    for lab, look in looks:
        row = []
        for s in ("distant", "cut-14rg", "photon-sphere", "end"):
            img = show(s, look); row.append(C.view(img, *VIEWS[s], 900))
            x, d, k = scene(s); hole = (x @ L) == 0; code = img[hole].max(-1)
            q = dict(shadow_median=float(np.median(code)), shadow_p99=float(np.percentile(code, 99)), **{a: b for a, b in stats(img, s).items() if a in ("local_contrast", "at_limit")})
            if s == "photon-sphere":
                o = layer(f"4k-{s}-order-3") @ L; m = o > 0.3 * np.percentile(o[o > 0], 99)
                near = np.zeros_like(m)
                for r in (6, 10, 14):
                    near |= np.roll(m, r, 1) | np.roll(m, -r, 1)
                y = decode(img) @ L
                q["third_order_contrast"] = float(y[m].mean() / max(np.percentile(y[near & ~m], 25), 1e-5))
            if s == "distant":                                   # how far the brightest star's halo stays above 3 codes over the sky
                y = np.where(d < 1e-6, k, 0); j, i = np.unravel_index(y.argmax(), y.shape); a = img[j, i:i + 60].max(-1).astype(int); b = np.median(img[j - 60:j + 60, i - 60:i + 60].max(-1))
                q["brightest_star_halo_deg"] = float((np.argmax(a < b + 3) if (a < b + 3).any() else 60) * 360 / 3840)
            res[f"{lab} | {s}"] = q
        rows.append((lab, row))
    sheet("glare", rows, "Glare (refined look): film start | 14 r_g | photon sphere | film end")
    show.p.close()
    return res


def exposure(ctx):
    looks = [("I6-DEV", DEV)] + [(f"refined {e:+.2f}", replace(BEST, exposure_ev=e)) for e in (-1.25, -0.9, -0.75, -0.5, -0.25, 0.0)]
    return compare("exposure", looks, "Exposure added to the scene's own -0.5 EV: film start | 14 r_g | photon sphere | horizon | film end", states=("distant", "cut-14rg", "photon-sphere", "horizon", "end"), matched=False, ctx=ctx)


def warm(ctx):
    """ARTISTIC: one matrix for light emitted by the disk, another for the sky, applied to the two contributions before they
    are added (so every image order, edge and occultation is treated alike), then the refined look."""
    show, rows, res = Show(ctx), [], {}
    disk_m = {"refined (no grade)": None, "C3 on everything": "C3", "disk to 4,500 K white, sky 40%": (0.361, 0.364), "disk to 5,500 K white, sky 40%": (0.332, 0.341)}
    sky_m = C.adaptation(BEST.white_xy, 0.4)
    for lab, t in disk_m.items():
        row = []
        for s in ("distant", "cut-14rg", "photon-sphere", "end"):
            a, b = layer(f"4k-{s}-disk").astype(np.float64), layer(f"4k-{s}-sky").astype(np.float64)
            if t is None:
                y = (a + b) @ sky_m.T
            elif t == "C3":
                y = (a + b) @ C.adaptation(BEST.white_xy, 1.0, C.WARM).T
            else:
                y = a @ C.adaptation(BEST.white_xy, 1.0, t).T + b @ sky_m.T
            show.p.load(y.astype(np.float32)); show.at = None; show.p.set(replace(BEST, white_xy=None, dither=False)); img = show.p.show()
            row.append(C.view(img, *VIEWS[s], 900))
            m = (a @ L) > 0.05; lin = decode(img); k = (a @ L < 1e-6) & (b @ L > np.percentile((b @ L)[b @ L > 0], 99))
            res[f"{lab} | {s}"] = dict(disk_xy=S.chromaticity(S.SRGB_TO_XYZ @ lin[m].mean(0)).tolist(), bright_sky_xy=S.chromaticity(S.SRGB_TO_XYZ @ lin[k].mean(0)).tolist())
        rows.append((lab, row))
    sheet("warm", rows, "ARTISTIC grades by light source: film start | 14 r_g | photon sphere | film end")
    show.p.close()
    return res


def combined(ctx):
    steps = [("I6-DEV", DEV), ("+ curve (white 2, soft limit)", replace(DEV, tone="radiant", white=2.0)), ("+ dark-surround contrast 1.15", replace(BEST, white_strength=0.5)), ("+ 40% white balance", BEST)]
    res = compare("combined", steps, "Step by step: film start | 14 r_g | close disk | photon sphere | horizon | film end", states=tuple(VIEWS), matched=False, ctx=ctx)
    show, rows = Show(ctx), []
    for lab, look in (("I6-DEV", DEV), ("refined", BEST)):
        row = []
        for f, v in (("edge-on-cut-14rg", (0, 0, FOV)), ("I5-C-cut-14rg", VIEWS["cut-14rg"]), ("I5-C-close-disk", VIEWS["close-disk"])):
            show.p.load(np.load(BASE / f"frames/{f}.npy").astype(np.float32)); show.at = None; show.p.set(replace(look, dither=False)); row.append(C.view(show.p.show(), *v, 900))
        rows.append((lab, row))
    sheet("others", rows, "Nearly edge-on (85 degrees, diagnostic) | I5-C at 14 r_g | I5-C close", size=600); show.p.close()
    return res


def main(names):
    import moderngl
    OUT.mkdir(parents=True, exist_ok=True)
    ctx = moderngl.create_standalone_context(require=330)
    for n in names or [k for k in globals() if k in ("tone", "whiten", "contrast", "balance", "green", "glare", "exposure", "warm", "combined")]:
        r = globals()[n](ctx)
        (OUT / f"{n}.json").write_text(json.dumps(r, indent=1)); print("==", n)
        for k, v in r.items():
            print(k, json.dumps(v, default=float)[:700])


if __name__ == "__main__":
    main(sys.argv[1:])
