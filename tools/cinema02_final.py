"""CINEMA-01/02 sections 21-24: the refined look at full size.
  layers   the disk's own light at 8K (ring_view=disk) for the source-aware artistic grade
  native   native 8K crops, 100-degree views, rear, pole and seam views, whole spheres
  quest    the headset comparison, 7680 x 3840 and 7200 x 3600
  motion   matched 0.5 s clips, I6-DEV against I6-R1, with a reference-based split of the variation
  crossing order 5+ under the refined look;   bench   8K frames
Run from the project venv: python tools/cinema02_final.py <study> ..."""
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, media, spectral as S  # noqa: E402
import cinema01_delivery as D1  # noqa: E402
import cinema02_delivery as D2  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01/02"
OLD = ROOT / "renders/refinements/CINEMA-01/01/frames"
R1 = C.LOOKS["R1"]
L = S.SRGB_TO_XYZ[1]
WARM_DISK = (0.361, 0.364)                          # ARTISTIC: the disk's light adapted to a 4,500 K white
SHOWN = {"A": "I6-DEV (CINEMA-01/01)", "B": "I6-R1, refined", "C": "ARTISTIC: warm disk, natural sky", "D": "I6-R1 with a 2.2 power code"}
STATES = {"distant": (0, 0, 50), "cut-14rg": (0, -10, 100), "photon-sphere": (48, 4, 100), "end": (66, 5, 100)}


def layers():
    for s in STATES:
        f = BASE / f"frames/8k-{s}-disk.npy"
        if not f.exists():
            q = subprocess.run([sys.executable, __file__, "job", "layer", s], capture_output=True, text=True)
            print(s, "ok" if f.exists() else q.stderr[-900:], flush=True)


def layer_job(s):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    import light01_frequency as F
    t = F.film_states()[s][0]; shot = Shot(s, t - 1, t + 1, 0.0, 0.0)
    r = OfflineRenderer(replace(PRESETS["I5-B"], shutter_degrees=0.0, field_reuse="exact", ring_view="disk"), "RTX 3050")
    r.render(t, shot); np.save(BASE / f"frames/8k-{s}-disk.npy", r.scene_linear(t, shot).astype(np.float16)); r.close()


def presented(ctx, s, dither=True):
    x = np.load(OLD / f"8k-{s}.npy").astype(np.float32); out = {}
    p = C.PostProcessor(replace(C.LOOKS["C1"], dither=dither), context=ctx); p.load(x); out["A"] = p.show()
    p.set(replace(R1, dither=dither)); out["B"] = p.show()
    p.set(replace(R1, dither=dither, transfer="power 2.2")); out["D"] = p.show()
    d = np.load(BASE / f"frames/8k-{s}-disk.npy").astype(np.float32)
    y = (d @ C.adaptation(R1.white_xy, 1.0, WARM_DISK).T + (x - d) @ C.adaptation(R1.white_xy, R1.white_strength).T).astype(np.float32)
    p.load(y); p.set(replace(R1, dither=dither, white_xy=None)); out["C"] = p.show()
    p.close()
    return out


def native():
    out = BASE / "native"; out.mkdir(parents=True, exist_ok=True); ctx = D2.context()
    for s, (u, v) in {"distant": (0.5, 0.5), "cut-14rg": (0.44, 0.60), "photon-sphere": (0.63, 0.48), "end": (0.69, 0.47)}.items():
        im = presented(ctx, s); cx, cy = int(u * 7680), int(v * 3840)
        for k in "ABCD":
            if k != "D":
                Image.fromarray(im[k][cy - 512:cy + 512, cx - 512:cx + 512]).save(out / f"{s}-{k}-native.png")
            Image.fromarray(C.view(im[k], *STATES[s], 1500)).resize((1000, 1000), Image.LANCZOS).save(out / f"{s}-{k}-view.png")
            if k in "AB":
                Image.fromarray(im[k]).resize((1920, 960), Image.LANCZOS).save(out / f"{s}-{k}-sphere.png")
                Image.fromarray(C.view(im[k], 180, 0, 100, 1500)).resize((800, 800), Image.LANCZOS).save(out / f"{s}-{k}-rear.png")
        if s == "cut-14rg":
            for n, a in (("seam", (180, -20)), ("zenith", (0, 90)), ("nadir", (0, -90))):
                Image.fromarray(C.view(im["B"], *a, 100, 1500)).resize((800, 800), Image.LANCZOS).save(out / f"{s}-B-{n}.png")


def quest():
    out = BASE / "quest"; out.mkdir(parents=True, exist_ok=True); ctx = D2.context()
    t0 = time.time()
    for name, size in {"7680x3840": None, "7200x3600": (7200, 3600)}.items():       # one encoder at a time: two at 8K failed once (cause not confirmed, probably memory)
        e = media.Encoder(out / f"cinema-01-02-comparison-{name}-mono-360.mp4", (7680, 3840), 30, "hevc-master", size, True)
        order, n = [], 0
        for s in STATES:
            im = presented(ctx, s)
            for k in "ABCD":
                v = D1.label(im[k], k)
                for _ in range(120):
                    e.write(v)
                order.append(dict(seconds=[n / 30, (n + 120) / 30], place=s, letter=k, look=SHOWN[k])); n += 120
            del im
            print(name, s, round(time.time() - t0), "s", flush=True)
        e.close()
    (out / "quest.json").write_text(json.dumps(dict(order=order, files={f.name: media.probe(f) for f in sorted(out.glob("*.mp4"))}), indent=1))
    for f in sorted(out.glob("*.mp4")):
        q = media.probe(f); print(f.name, q["width"], q["height"], q["profile"], q["level"], q["pix_fmt"], q["bit_rate"], q["duration_s"], len(q["spherical_boxes"]), q["size_bytes"])


def motion():
    """Per-pixel variation (second difference over four times the mean, p99) on the disk, for both looks, 8-bit output;
    and how much of it is the scene's own: the same measure on the scene-linear light, and the curve's local slope."""
    out = BASE / "motion"; out.mkdir(parents=True, exist_ok=True); ctx = D2.context(); res = {}
    for s in ("distant", "close-disk", "horizon", "end"):
        xs = D2.clip_frames(s); m = np.mean([x @ L for x in xs], 0) > 0.05
        d2 = lambda v: np.abs(v[:-2] - 2 * v[1:-1] + v[2:])[:, m] / (4 * v.mean(0)[m])
        scene = np.stack([x @ L for x in xs]); row = dict(scene_linear_p99=float(np.percentile(d2(scene), 99)))
        for lab, look in (("I6-DEV", C.LOOKS["C1"]), ("I6-R1", R1)):
            lin = {}
            for kind, lk in (("full", look), ("no dither", replace(look, dither=False)), ("no glare, no dither", replace(look, glare="off", dither=False))):
                p = C.PostProcessor(lk, context=ctx); v = []
                d = out / s / lab
                for k, x in enumerate(xs):
                    p.load(x); a = p.show(); v.append((D2.srgb_inv(a / 255.0) @ L).astype(np.float32))
                    if kind == "full":
                        d.mkdir(parents=True, exist_ok=True); Image.fromarray(a).save(d / f"{k:03d}.png")
                p.close(); lin[kind] = np.stack(v)
            a = lin["no dither"]
            with np.errstate(divide="ignore", invalid="ignore"):
                gain = np.median(np.abs(np.diff(np.log(np.maximum(a, 1e-5)), axis=0))[:, m] / np.maximum(np.abs(np.diff(np.log(np.maximum(scene, 1e-6)), axis=0))[:, m], 1e-4))
            mean = [float(np.average(q, weights=np.cos((0.5 - (np.arange(960) + 0.5) / 960) * np.pi)[:, None] * np.ones(1920))) for q in lin["full"]]
            row[lab] = dict({k: float(np.percentile(d2(v), 99)) for k, v in lin.items()}, curve_slope_median=float(gain), whole_frame_step_max=float(np.abs(np.diff(mean) / np.array(mean[:-1])).max()))
        res[s] = row; print(s, json.dumps(row), flush=True)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "60", "-i", str(out / s / "I6-DEV/%03d.png"), "-framerate", "60", "-i", str(out / s / "I6-R1/%03d.png"), "-filter_complex", "vstack=inputs=2", "-c:v", "libx264", "-crf", "15", "-pix_fmt", "yuv420p", str(out / f"{s}.mp4")], check=True)
    import cinema01_bloom as B
    import math
    p = C.PostProcessor(R1, context=ctx); new = []
    for k in range(16):
        s, _ = B.star(7680, 3840, 0.0, math.radians(360 / 7680 * k / 8), 1e-4, 0.03); p.load(np.repeat(s[..., None], 3, 2).astype(np.float32)); g = p.scattered()[1][1][..., 0]; new.append(float(g[g.shape[0] // 2, g.shape[1] // 2 + 4]))
    p.close(); res["drifting star"] = dict(largest_jump=float(np.abs(np.diff(new, 2)).max() / np.mean(new))); print("drifting star", res["drifting star"])
    (out / "motion.json").write_text(json.dumps(res, indent=1))


def crossing():
    from cinema01_looks import frame, layer
    ctx, res = D2.context(), {}
    p = C.PostProcessor(replace(R1, dither=False), context=ctx)
    for s in ("horizon", "end"):
        x, o = frame(s), layer(f"4k-{s}-order-5")
        for lab, look in (("I6-DEV", C.LOOKS["C1"]), ("I6-R1", R1)):
            p.set(replace(look, dither=False)); show = lambda q: (p.load(q), p.show().astype(int))[1]; a = show(x)
            res[f"{s} {lab}"] = {n: dict(max_codes=int((d := np.abs(show(x + f * o) - a)).max()), pixels_over_2=int((d.max(-1) > 2).sum())) for n, f in (("removed", -1.0), ("20% too bright", 0.2))}; print(s, lab, res[f"{s} {lab}"])
    p.close(); (BASE / "crossing.json").write_text(json.dumps(res, indent=1))


def bench_job(state, kind, out):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_hdr import Sampler, gpu_memory_mib
    import light01_frequency as F
    base = gpu_memory_mib(); s = Sampler(); s.start()
    r = OfflineRenderer({"I6-DEV": PRESETS["I6-DEV"], "I6-R1": PRESETS["I6-R1"], "I6-R1 10-bit": replace(PRESETS["I6-R1"], output_bits=10), "I6-DEV again": PRESETS["I6-DEV"]}[kind], "RTX 3050", profile=True)
    t = F.film_states()[state][0]; shot = Shot(state, t - 1, t + 1, 0.0, 0.0); r.render(t, shot); w = []
    for _ in range(2):
        b = time.perf_counter(); _, m = r.render(t, shot); w.append((time.perf_counter() - b, m["timing"]["display_s"], m["timing"]["readback_s"]))
    d, finish = r.view.display, r.ctx.finish
    parts = {}
    for n, f in (("glare", d.glare_levels), ("whole display", lambda: d.present_scene(r.frame))):
        f(); finish(); b = time.perf_counter()
        for _ in range(5):
            f()
        finish(); parts[n + "_ms"] = 200 * (time.perf_counter() - b)
    a = min(w); Path(out).write_text(json.dumps(dict(state=state, preset=kind, warm_s=a[0], display_s=a[1], readback_s=a[2], **parts, gpu_increase_mib=s.peak - base, renderer=r.renderer))); s.running = False; r.close()


def bench():
    out, rows = BASE / "bench", []; out.mkdir(parents=True, exist_ok=True)
    for st in ("cut-14rg", "photon-sphere"):
        for k in ("I6-DEV", "I6-R1", "I6-R1 10-bit", "I6-DEV again"):
            f = out / f"{st}-{k.replace(' ', '-')}.json"
            if not f.exists():
                q = subprocess.run([sys.executable, __file__, "job", "bench", st, k, str(f)], capture_output=True, text=True)
                if not f.exists():
                    print("FAILED", st, k, q.stderr[-1200:]); continue
            rows.append(json.loads(f.read_text())); print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in rows[-1].items() if a != "renderer"}, flush=True)
    (out / "bench.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "job":
        {"layer": layer_job, "bench": bench_job}[sys.argv[2]](*sys.argv[3:])
    else:
        for a in sys.argv[1:]:
            print("==", a, flush=True); globals()[a]()
