"""CINEMA-01/03 sections 4, 7, 8, 11-14: focused checks of the final presentation.
  tone      the R1 curve from its definition in float64: joints, derivatives, monotonicity; the GPU against it; saturation
  paths     delivery transforms against plausible displays, BT.1886 black levels, the camera-curve mistake, Quest near-black
  invalid   light with luminance <= 0 removed before the glare: stored frames and the pathological case
  headroom  what the half-float glare levels are asked to hold: before conversion, overflow, underflow, every level, 4K and 8K
  gaussian  the planar Gaussian of the rotation study against the spherical one
  temporal  30 real frames: 8 and 10 bits, dither, encoding, against the unquantised display light
Run from the project venv: python tools/cinema03_study.py [study ...]"""
import json
import math
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, delivery as D  # noqa: E402

OUT = ROOT / "renders/refinements/CINEMA-01/03"
OLD = ROOT / "renders/refinements/CINEMA-01"
I6, R1 = C.LOOKS["I6"], C.LOOKS["R1"]
L = np.array([0.2126, 0.7152, 0.0722])


def curve(c, look=R1, parts=False):
    """The radiant curve (cinema_present.frag, tone 6) in float64: linear, balanced, in-gamut colour to display-linear light."""
    c = np.asarray(c, float); y = c @ L; peak = c.max(-1)
    x = y ** look.alpha * peak ** (1 - look.alpha)
    boost = np.where(x > 0.03, (x / 0.03) ** (look.contrast - 1), 1.0); xb = x * boost
    m0 = xb * (1 + xb / look.white ** 2) / (1 + xb)
    m = np.where(m0 > 0.65, 0.65 + 0.35 * -np.expm1(-(m0 - 0.65) / 0.35), m0)
    s = boost * m / xb
    c, y = c * s[..., None], np.minimum(y * s, 1.0); peak = c.max(-1)
    t = np.clip((peak - look.whiten_from) / (1 - look.whiten_from), 0, 1)
    limit = y + (1 - look.whiten * t * t * (3 - 2 * t)) * (peak - y)
    eased = np.where(limit > 0.8, 0.8 + 0.2 * -np.expm1(-(limit - 0.8) / 0.2), limit)
    k = np.clip((np.maximum(eased, y) - y) / np.maximum(peak - y, 1e-6), 0, 1)
    out = np.clip(y[..., None] + k[..., None] * (c - y[..., None]), 0, 1)
    return (out, dict(x=x, m0=m0, m=m, peak=peak, limit=limit, eased=eased, y=y)) if parts else out


def context():
    import moderngl
    return moderngl.create_standalone_context(require=330)


def show(ctx, x, look, bits=32, **kw):
    p = C.PostProcessor(look, context=ctx, bits=bits, **kw); p.load(np.asarray(x, np.float32)); a = p.show(); p.close()
    return a


def tone(ctx):
    res = {}
    # joints of the scalar curve, for neutral light
    f = lambda x: curve(np.asarray(x, float)[..., None] * np.ones(3), parts=True)
    def root(key, level, lo=1e-3, hi=50):
        for _ in range(200):
            mid = math.sqrt(lo * hi); lo, hi = (mid, hi) if float(f([mid])[1][key][0]) < level else (lo, mid)
        return lo
    joints = {"contrast starts (x = 0.03)": 0.03, "shoulder starts (0.65)": root("m0", 0.65), "desaturation starts (peak 0.6)": root("peak", 0.6), "channel limit starts (0.8)": root("limit", 0.8)}
    res["joints"] = {}
    for n, x0 in joints.items():
        g = lambda q: f([x0 * math.exp(q)])[0][0, 1]
        e, h = 1e-9, 1e-4
        slope = lambda s: (math.log(g(s * 2 * h)) - math.log(g(s * h))) / (s * h)
        second = lambda s: ((math.log(g(s * 3 * h)) - 2 * math.log(g(s * 2 * h)) + math.log(g(s * h))) / h ** 2)
        res["joints"][n] = dict(light=x0, displayed=g(0.0), jump_in_value=abs(g(e) - g(-e)) / g(0.0), log_slope_below=slope(-1), log_slope_above=slope(1), log_curvature_below=second(-1), log_curvature_above=second(1))
        print(n, json.dumps(res["joints"][n]))
    # monotone in brightness for every hue: luminance and each channel
    v = np.geomspace(1e-6, 1e4, 40001); rng = np.random.default_rng(0); worst = 0.0; falls = []
    for k in range(400):
        h = rng.random(3) ** 2 + 1e-4; h /= h @ L; o = curve(v[:, None] * h); q = 255 * D.encode(o, "srgb")
        worst = min(worst, float(np.diff(o @ L).min())); falls.append(float((np.maximum.accumulate(q, 0) - q).max()))
    res["monotone"] = dict(hues=400, smallest_luminance_step=worst, hues_where_a_channel_falls_by_more_than_one_8bit_code=int((np.array(falls) > 1).sum()), largest_fall_8bit_codes=max(falls), median_fall=float(np.median(falls))); print(res["monotone"])
    # a disk-coloured ramp and the disk's own range, GPU against the definition
    for n, h in {"neutral": np.ones(3), "disk (blue-white)": np.array([0.83, 0.98, 1.65]), "warm star": np.array([1.6, 0.9, 0.3]), "saturated blue": np.array([0.05, 0.1, 9.0])}.items():
        x = np.geomspace(1e-5, 1e3, 4096)[:, None] * (h / (h @ L)); img = np.repeat(x[None], 2048, 0)
        a = D.decode(show(ctx, img, replace(I6, glare="off", white_xy=None, exposure_ev=0.0, dither=False))[1000], "srgb"); c = curve(x)
        code = D.encode(c, "srgb"); first = lambda q, t: float((x @ L)[np.argmax(q >= t)]) if (q >= t).any() else None
        res[f"gpu against definition, {n}"] = dict(largest_difference=float(np.abs(a - c).max()), largest_channel=float(c.max()),
            luminance_where_a_channel_reads_white=dict(eight_bit=first(code.max(-1), 254.5 / 255), ten_bit=first(code.max(-1), 1022.5 / 1023), ten_bit_limited_range=first(code.max(-1), 875.5 / 876), float32=first(c.max(-1).astype(np.float32), 1.0)),
            luminance_where_all_read_white_8bit=first(code.min(-1), 254.5 / 255)); print(n, json.dumps(res[f"gpu against definition, {n}"]))
    # the film's frames: pixels that read white
    from cinema01_looks import frame, layer
    for s in ("distant", "cut-14rg", "photon-sphere", "horizon", "end"):
        a = np.clip(show(ctx, frame(s), replace(I6, dither=False)), 0, 1); d = layer(f"4k-{s}-disk") @ L; k = layer(f"4k-{s}-sky") @ L; disk = (d > k) & (d > 1e-3)
        res[f"frame {s}"] = {f"{b}-bit": dict(disk_any_channel_white=float((a[disk].max(-1) >= 1 - 0.5 / q).mean()), disk_all_white=float((a[disk].min(-1) >= 1 - 0.5 / q).mean()), frame_any_channel_white=float((a.max(-1) >= 1 - 0.5 / q).mean())) for b, q in ((8, 255), (10, 1023))}
        res[f"frame {s}"]["disk_8bit_code_254_or_255 (CINEMA-01/02's measure)"] = float((show(ctx, frame(s), replace(I6, dither=False), 8)[disk].max(-1) >= 254).mean())
        res[f"frame {s}"]["largest_display_linear"] = float(D.decode(a.max(), "srgb")); print(s, json.dumps(res[f"frame {s}"]))
    # the slope step at x = 0.03 on a smooth ramp: how far is a C1 version (the step spread over one stop)?
    x = np.geomspace(0.005, 0.2, 4001); t = np.clip(np.log2(x / 0.03) + 0.5, 0, 1)
    soft = np.where(x < 0.03 * 2 ** -0.5, 0, np.where(x > 0.03 * 2 ** 0.5, np.log(x / 0.03), math.log(2) * t * t / 2)) * 0.15
    hard = np.where(x > 0.03, np.log(x / 0.03), 0) * 0.15; m = lambda b: (lambda q: q * (1 + q / 4) / (1 + q))(x * np.exp(b))
    res["smooth contrast start instead"] = dict(largest_change_codes_10bit=float(1023 * np.abs(D.encode(m(soft), "srgb") - D.encode(m(hard), "srgb")).max())); print(res["smooth contrast start instead"])
    return res


def paths(ctx):
    res = {"definitions": {n: vars(d) for n, d in D.DELIVERY.items()}}
    v = np.array([0.0005, 0.001, 0.002, 0.005, 0.01, 0.05, 0.18, 0.5, 0.9]); shows = ("srgb", "power 2.2", "power 2.4", "inverse camera")
    mid = lambda f: float(np.log(f(0.5) / f(0.05)) / math.log(10))
    res["error_stops"] = {}
    for n, d in D.DELIVERY.items():
        for q in shows:
            out = D.decode(D.encode(v, d.transfer), q); res["error_stops"][f"{n} on {q}"] = dict(stops=dict(zip(map(str, v), np.round(np.log2(np.maximum(out, 1e-12) / v), 3).tolist())), midtone_exponent=mid(lambda z: float(D.decode(D.encode(z, d.transfer), q))))
        w = {str(x): max(abs(res["error_stops"][f"{n} on {q}"]["stops"][str(x)]) for q in shows[:3]) for x in (0.002, 0.01, 0.05)}; res.setdefault("worst_of_srgb_2.2_2.4", {})[n] = w; print(n, "worst", w)
    res["8-bit code levels of display light"] = {str(x): {n: round(255 * float(D.encode(x, d.transfer)), 1) for n, d in D.DELIVERY.items()} for x in v}
    # BT.1886 at other blacks: what an ideal-black 2.4 code becomes, and what the matched inverse would do
    res["bt1886_black"] = {f"{b} cd/m2": dict(ideal_black_code_shows={str(x): float(D.bt1886(D.encode(x, "power 2.4"), black=b) / 100) for x in v}, matched_code_8bit={str(x): round(255 * float(D.bt1886_inverse(100 * x, black=b)), 1) for x in v}) for b in (0.0, 0.01, 0.05, 0.1)}
    # the mistake: camera curve on display-referred light, shown on BT.1886 - and the look's own contrast on top
    z = np.geomspace(0.02, 0.6, 100); sl = lambda f: float(np.polyfit(np.log(z), np.log(f(z)), 1)[0])
    cam = sl(lambda q: D.decode(D.camera(q), "power 2.4")); res["camera_curve_then_bt1886"] = dict(end_to_end_exponent=cam, times_the_looks_1_15=1.15 * cam, light_at_0_01=float(D.decode(D.camera(0.01), "power 2.4")), light_at_0_18=float(D.decode(D.camera(0.18), "power 2.4")))
    print(res["camera_curve_then_bt1886"])
    # YouTube converts an sRGB tag to BT.709: if it re-encodes sRGB light with the BT.709 camera curve
    res["if_srgb_tag_is_converted_with_the_camera_curve"] = {q: dict(zip(map(str, v), np.round(np.log2(D.decode(D.camera(v), q) / v), 2).tolist())) for q in ("srgb", "power 2.2", "power 2.4")}
    # Meta: LCD headsets do not separate levels below 13/255, "0.0015 of 1" linear
    res["meta_near_black"] = {q: float(D.decode(13 / 255, q)) for q in shows[:3]}; print("13/255:", res["meta_near_black"])
    from cinema01_looks import frame, layer
    for s in ("distant", "cut-14rg", "photon-sphere", "horizon", "end"):
        a = np.clip(show(ctx, frame(s), replace(I6, dither=False)), 0, 1).astype(float); lin = D.decode(a, "srgb"); y = lin @ L
        h, w = y.shape; om = np.cos((np.arange(h) + 0.5) / h * np.pi - np.pi / 2)[:, None] * np.ones(w); sky = (layer(f"4k-{s}-disk") @ L) < 1e-6
        back = sky.copy(); back[:, w // 4:3 * w // 4] = False; row = {}
        for reg, m in (("sky", sky), ("rear sky", back)):
            for n in ("srgb-bt709", "bt1886", "power22"):
                low = D.encode(y, D.DELIVERY[n].transfer)[m] < 13 / 255; row[f"{reg}, {n}"] = dict(area_below_13=float(om[m][low].sum() / om[m].sum()), light_below_13=float((om * y)[m][low].sum() / (om * y)[m].sum()))
        res[f"below 13/255 {s}"] = row; print(s, json.dumps(row["sky, srgb-bt709"]), json.dumps(row["sky, power22"]))
    return res


def invalid(ctx):
    from cinema01_looks import frame
    res = {}
    for s in ("distant", "cut-14rg", "photon-sphere", "horizon", "interior", "end"):
        x = frame(s).astype(np.float32); y = x.astype(float) @ L; bad = y < 0
        base, ok = replace(R1, dither=False), replace(I6, dither=False)
        a, b = show(ctx, x, base).astype(float), show(ctx, x, ok).astype(float); e = 1023 * np.abs(a - b).max(-1)
        m = C.adaptation(I6.white_xy, I6.white_strength); after = (x.astype(float) @ m.T) @ L
        a8, b8 = show(ctx, x, replace(R1), 8), show(ctx, x, replace(I6), 8)
        p = C.PostProcessor(I6, context=ctx); p.load(x); p.show(); raw = np.frombuffer(p.display.targets[0][1].read(), np.float32).reshape(*x.shape[:2], 4)[::-1, :, :3]; kept = bool(np.array_equal(raw, x)); p.close()
        res[s] = dict(invalid_pixels=int(bad.sum()), zero_pixels=int((y == 0).sum()), most_negative=float(y.min()), share_of_light=float(-y[bad].sum() / y.sum()), valid_with_negative_component=int(((x.min(-1) < 0) & (y > 0)).sum()),
                      valid_but_negative_after_balance=int(((y > 0) & (after <= 0)).sum()), largest_change_10bit_codes=float(e.max()), pixels_changed_over_1_code=int((e > 1).sum()), changed_elsewhere_over_1=int(((e > 1) & ~bad).sum()), pixels_changed_8bit=int((a8 != b8).any(-1).sum()),
                      black_pixels=dict(before=int((b.max(-1) * 0 + a.max(-1) <= 0).sum()), after=int((b.max(-1) <= 0).sum())), scene_target_unchanged_by_the_display=kept); print(s, json.dumps(res[s]), flush=True)
    for w in (3840, 7680):
        z = np.full((w // 2, w, 3), 1e-3); j, i = w // 4, w // 2; z[j, i] = -5.0; clean = z.copy(); clean[j, i] = 0
        n = {k: show(ctx, q, replace(lk, dither=False)) for k, q, lk in (("before", z, R1), ("after", z, I6), ("never there", clean, R1))}; r = slice(j - 60, j + 61), slice(i - 60, i + 61)
        res[f"one pixel of -5 in 0.001, {w}"] = dict(black_before=int((n["before"][r].max(-1) == 0).sum()), black_after=int((n["after"][r].max(-1) == 0).sum()), darkened_before=int((n["before"][r].max(-1) < 0.999 * n["never there"][5, 5].max()).sum()), identical_to_never_there=bool(np.array_equal(n["after"], n["never there"]))); print(w, res[f"one pixel of -5 in 0.001, {w}"])
    return res


def stored(ctx, x, look, headroom):
    """What each glare level is asked to store: the float32 passes with the half-float scale, read before any conversion."""
    p = C.PostProcessor(replace(look, dither=False), context=ctx, bits=32, buffer="f4", headroom=headroom); p.load(np.asarray(x, np.float32)); d = p.display; d.storage_scale = 1.0 / headroom
    a = p.show(); out = {}
    for name, t in [(f"halved 1/{k[1]}" if k[0] == "a" else f"longitude 1/{k[1]}", t) for k, (_, t) in d.scratch.items()] + [(f"gathered {q[0]:.2f} deg", lv["out"][0][1]) for q, lv in zip(C.GLARE[look.glare][1], d.levels)]:
        v = np.abs(np.frombuffer(t.read(), np.float32).reshape(-1, 4)[:, :3]); nz = v[v > 0]
        out[name] = dict(size=list(t.size), largest=float(v.max()), over_65504=int((v >= 65520).sum()), lost_to_zero=int((nz < 2.0 ** -25).sum()), low_precision=int(((nz < 2.0 ** -14) & (nz >= 2.0 ** -25)).sum()), smallest=float(nz.min()) if nz.size else 0.0, of=int(v.size))
    p.close()
    return out, a


def headroom(ctx):
    from cinema01_looks import frame
    res = {}
    def stress(n, w):
        h = w // 2; x = np.full((h, w), 1e-3, np.float32); rng = np.random.default_rng(2); j, i = round(h * 0.47), round(w * 0.495)
        if n == "single 5,000,000": x[j, i] = 5e6
        elif n == "single 500,000": x[j, i] = 5e5
        elif n == "pair of 5,000,000, touching": x[j, i:i + 2] = 5e6
        elif n == "40 stars of 18,067 in 12 x 12": np.add.at(x, (j + rng.integers(0, 12, 40), i + rng.integers(0, 12, 40)), 18067.0)
        return np.repeat(x[..., None], 3, 2)
    jobs = [(f"{n}, {w} wide", lambda n=n, w=w: stress(n, w)) for w in (3840, 7680) for n in ("40 stars of 18,067 in 12 x 12", "single 500,000", "single 5,000,000", "pair of 5,000,000, touching")]
    jobs += [(f"film frame {s}, 3840 wide", lambda s=s: frame(s)) for s in ("distant", "cut-14rg", "photon-sphere", "horizon", "end")]
    jobs += [(f"film frame {s}, 7680 wide", lambda s=s: np.load(OLD / ("01" if s != "horizon" else "02") / f"frames/8k-{s}.npy")) for s in ("distant", "photon-sphere", "horizon", "end")]
    for name, make in jobs:
        x = np.asarray(make(), np.float32); row = dict(scene_maximum=float(x.max()))
        for hr in (8.0, 64.0):
            lv, ref = stored(ctx, x, I6, hr); p = C.PostProcessor(replace(I6, dither=False), context=ctx, bits=32, headroom=hr); p.load(x); e = 1023 * np.abs(p.show() - ref).max(-1); half = p.display.glare_peak(); p.close()
            row[f"headroom {hr:g}"] = dict(largest_before_conversion=max(v["largest"] for v in lv.values()), in_level=max(lv, key=lambda k: lv[k]["largest"]), overflowing_values=sum(v["over_65504"] for v in lv.values()), stored_maximum_over_limit=half, values_lost_to_zero=sum(v["lost_to_zero"] for v in lv.values()), low_precision_values=sum(v["low_precision"] for v in lv.values()), values=sum(v["of"] for v in lv.values()),
                                               largest_display_change_10bit=float(e.max()), pixels_over_half_code=int((e > 0.5).sum()), levels=lv)
        res[name] = row; print(name, json.dumps({k: ({q: z for q, z in v.items() if q != "levels"} if isinstance(v, dict) else v) for k, v in row.items()}), flush=True)
    return res


def gaussian(ctx):
    """G(theta) = exp(-theta^2 / 2 s^2): its normalisation on the sphere, and the planar convolution rule s^2 = a^2 + b^2."""
    res = {}
    t = np.linspace(0, math.radians(30), 600001); dt = t[1] - t[0]; integ = lambda f: float(2 * math.pi * ((f[1:] + f[:-1]) / 2).sum() * dt)
    ell = np.arange(0, 6001); u = np.unique(np.concatenate([np.linspace(0, 12, 2401)]))
    for s in (0.15, 0.45, 1.35):
        S = math.radians(s); g = np.exp(-0.5 * (t / S) ** 2) * np.sin(t); flat = 2 * math.pi * S * S
        full = integ(g); coded = flat * (1 - S * S / 3)
        # exact spherical convolution of the halo with a star spot of 0.1 degrees, by Legendre transform on a Gauss grid
        from numpy.polynomial.legendre import leggauss
        z, w = leggauss(6000); th = np.arccos(z); n = min(6000, int(8 / math.radians(0.1))); b = math.radians(0.1)
        A, B, M = (np.exp(-0.5 * (th / q) ** 2) for q in (S, b, math.hypot(S, b))); A, B, M = (q / (2 * math.pi * (w * q).sum()) for q in (A, B, M))
        p0, p1 = np.ones_like(z), z.copy(); c = np.zeros_like(z); keep = (th < 4 * math.hypot(S, b))
        for l in range(n):
            q = p0 if l == 0 else p1; c += (2 * l + 1) / (4 * math.pi) * (2 * math.pi * (w * A * q).sum()) * (2 * math.pi * (w * B * q).sum()) * q
            if l >= 1:
                p0, p1 = p1, ((2 * l + 1) * z * p1 - l * p0) / (l + 1)
        e = np.abs(c - M)[keep] / M.max(); res[f"{s} deg"] = dict(sphere_over_plane_normalisation=full / flat, coded_normalisation_error=coded / full - 1, planar_rule_largest_error_over_peak=float(e.max())); print(s, res[f"{s} deg"])
    return res


def temporal(ctx):
    """Every stage against the unquantised display light of the same frames: display-linear luminance and code values."""
    import cinema02_delivery as D2
    (OUT / "temporal").mkdir(parents=True, exist_ok=True); D2.OUT = OUT / "temporal"; res = {}
    folder = OLD / "02/frames"
    for s in ("distant", "horizon", "close-disk", "end"):
        xs = [np.load(folder / f"clip-{s}/{k:03d}.npy").astype(np.float32) for k in range(30)]; scene = np.stack([x @ L.astype(np.float32) for x in xs])
        def run(look, bits):
            p = C.PostProcessor(look, context=ctx, bits=bits); o = []
            for x in xs:
                p.load(x); a = p.show(); o.append(a.astype(np.float32) / 255 if bits == 8 else a)
            p.close(); return np.stack(o)
        ref = run(replace(I6, dither=False), 32); lin = lambda a: np.stack([(D.decode(np.clip(q, 0, 1), "srgb") @ L).astype(np.float32) for q in a]); rl = lin(ref); mean = rl.mean(0)
        disk = scene.mean(0) > 0.05; dark = ~disk & (mean > 1e-4); d2 = lambda v: v[:-2] - 2 * v[1:-1] + v[2:]
        half = lambda a: np.clip(a, 0, 1).astype(np.float16).astype(np.float32)                 # the renderer's 10-bit frame buffer is half float
        q10 = lambda a: np.stack([np.round(half(q) * 1023) / np.float32(1023) for q in a])
        f10, n10, f8, n8 = run(I6, 10), None, run(I6, 8), run(replace(I6, dither=False), 8); n10 = q10(ref); f10q = q10(f10)
        u16 = lambda a: [np.round(half(q) * 65535).astype(np.uint16) for q in a]; u8 = lambda a: [np.round(q * 255).astype(np.uint8) for q in a]
        video = {}
        for n, src, b in (("10-bit, dither, decoded", u16(f10), 10), ("10-bit, no dither, decoded", u16(ref), 10), ("8-bit, dither, decoded", u8(f8), 8), ("8-bit, no dither, decoded", u8(n8), 8)):
            f = D2.encode(src, f"{s}-" + n.replace(", ", "-").replace(" ", "-"), b); video[n] = np.concatenate([np.clip(D2.decoded(f, k, 6), 0, 1).astype(np.float32) for k in range(0, 30, 6)]); video[n + " Mbit/s"] = D2.info(f)["mbps"]
        row = {"scene_linear": {}, "pixels": dict(disk=int(disk.sum()), dark=int(dark.sum()))}
        for reg, m in (("disk", disk), ("dark", dark)):
            rs, rd = np.abs(d2(scene)[:, m]) / (4 * scene.mean(0)[m] + 1e-9), np.abs(d2(rl)[:, m]) / (4 * mean[m] + 1e-9); row["scene_linear"][reg] = float(np.percentile(rs, 99))
            for n, a in {"unquantised display": ref, "8-bit, no dither": n8, "8-bit, dither": f8, "10-bit, no dither": n10, "10-bit, dither": f10q, **{k: v for k, v in video.items() if isinstance(v, np.ndarray)}}.items():
                al = lin(a); own = np.abs(d2(al)[:, m]) / (4 * mean[m] + 1e-9); resid = np.abs(d2(al - rl)[:, m]) / (4 * mean[m] + 1e-9); g = np.diff(a[..., 1] - ref[..., 1], axis=0)[:, m]
                row.setdefault(n, {})[reg] = dict(variation_p99=float(np.percentile(own, 99)), residual_p99=float(np.percentile(resid, 99)), residual_rms=float(np.sqrt((resid ** 2).mean())), added_flicker_8bit_codes=float(255 * np.sqrt((g ** 2).mean())), error_8bit_codes=float(255 * np.sqrt(((a[..., 1] - ref[..., 1])[:, m] ** 2).mean())))
        row["mbps"] = {k: v for k, v in video.items() if not isinstance(v, np.ndarray)}; res[s] = row
        print(s, row["pixels"], "scene", row["scene_linear"])
        for n in row:
            if n not in ("pixels", "scene_linear", "mbps"): print("  ", n, json.dumps(row[n]), flush=True)
    return res


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True); ctx = context(); print(ctx.info["GL_RENDERER"])
    for n in sys.argv[1:] or ("tone", "paths", "invalid", "headroom", "gaussian", "temporal"):
        print("==", n, flush=True); r = globals()[n](ctx); (OUT / f"{n}.json").write_text(json.dumps(r, indent=1))
