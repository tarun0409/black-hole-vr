"""CINEMA-01/03: the I6 development reference at full size.
  visuals   I6-REF: 100-degree views, rear views, native 8K crops, spheres; the artistic warm disk once; and what the three codes
            look like on the three plausible displays (simulated for an sRGB monitor)
  bench     8K frames, I6-R1 against I6-REF, control first and last, one process each
Run from the project venv: python tools/cinema03_final.py visuals|bench"""
import json
import subprocess
import sys
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
from cosmic_engine import cinema as C, delivery as D  # noqa: E402
from cinema02_final import STATES, WARM_DISK  # noqa: E402

BASE = ROOT / "renders/refinements/CINEMA-01"
OUT = BASE / "03"
I6 = C.LOOKS["I6"]


def visuals():
    import moderngl
    out = OUT / "visuals"; out.mkdir(parents=True, exist_ok=True); ctx = moderngl.create_standalone_context(require=330); res = {}
    view = lambda a, *v, n=1000: Image.fromarray(C.view(a, *v, int(n * 1.5))).resize((n, n), Image.LANCZOS)
    for s, (cu, cv) in {"distant": (0.5, 0.5), "cut-14rg": (0.44, 0.60), "photon-sphere": (0.63, 0.48), "end": (0.69, 0.47)}.items():
        x = np.load(BASE / f"01/frames/8k-{s}.npy").astype(np.float32); p = C.PostProcessor(I6, context=ctx); p.load(x); a = p.show(); p.set(C.LOOKS["R1"]); b = p.show()
        d = np.abs(a.astype(np.int16) - b).max(-1); res[s] = dict(pixels_changed_from_I6_R1_8bit=int((d > 0).sum()), largest_change_codes=int(d.max())); print(s, res[s], flush=True)
        view(a, *STATES[s]).save(out / f"{s}-view.png"); view(a, 180, 0, 100, n=800).save(out / f"{s}-rear.png"); Image.fromarray(a).resize((1920, 960), Image.LANCZOS).save(out / f"{s}-sphere.png")
        i, j = int(cu * 7680), int(cv * 3840); Image.fromarray(a[j - 512:j + 512, i - 512:i + 512]).save(out / f"{s}-native.png")
        if s == "cut-14rg":
            k = np.load(BASE / f"02/frames/8k-{s}-disk.npy").astype(np.float32)
            y = (k @ C.adaptation(I6.white_xy, 1.0, WARM_DISK).T + (x - k) @ C.adaptation(I6.white_xy, I6.white_strength).T).astype(np.float32); p.load(y); p.set(replace(I6, white_xy=None)); view(p.show(), *STATES[s]).save(out / f"{s}-ARTISTIC-warm-disk-view.png")
        if s in ("distant", "photon-sphere"):
            n, sheet = 560, Image.new("RGB", (3 * 560, 3 * 560)); draw = ImageDraw.Draw(sheet); font = ImageFont.load_default(20); p.load(x)
            for r, (t, tn) in enumerate((("srgb", "sRGB code"), ("power 2.2", "1/2.2 code"), ("power 2.4", "1/2.4 code"))):
                p.set(replace(I6, transfer=t)); q = np.asarray(view(p.show(), *((0, 0, 50) if s == "distant" else (180, 0, 100)), n=n)) / 255
                for c, (g, gn) in enumerate((("srgb", "sRGB display"), ("power 2.2", "2.2 display"), ("power 2.4", "2.4 display"))):
                    sheet.paste(Image.fromarray(np.round(255 * D.encode(D.decode(q, g), "srgb")).astype(np.uint8)), (n * c, n * r)); draw.text((n * c + 10, n * r + 8), f"{tn} on a {gn}", fill=(190, 190, 190), font=font)
            sheet.save(out / f"codes-on-displays-{'film-start' if s == 'distant' else 'photon-sphere-rear'}.png")
        p.close(); del x, a, b
    (out / "visuals.json").write_text(json.dumps(res, indent=1))


def bench_job(state, kind, f):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from light01_hdr import Sampler, gpu_memory_mib
    import light01_frequency as F
    base = gpu_memory_mib(); s = Sampler(); s.start(); cfg = PRESETS["I6-REF"] if kind == "I6-REF" else replace(PRESETS["I6-R1"], output_bits=10) if "10-bit" in kind else PRESETS["I6-R1"]
    r = OfflineRenderer(cfg, "RTX 3050", profile=True); t = F.film_states()[state][0]; shot = Shot(state, t - 1, t + 1, 0.0, 0.0); r.render(t, shot); w = []
    for _ in range(2):
        b = time.perf_counter(); _, m = r.render(t, shot); w.append((time.perf_counter() - b, m["timing"]["display_s"], m["timing"]["readback_s"]))
    d, finish = r.view.display, r.ctx.finish; d.glare_levels(); finish(); b = time.perf_counter()
    for _ in range(5): d.glare_levels()
    finish(); glare = 200 * (time.perf_counter() - b); a = min(w)
    Path(f).write_text(json.dumps(dict(state=state, preset=kind, digest=cfg.digest(), warm_s=a[0], display_s=a[1], readback_s=a[2], glare_ms=glare, gpu_increase_mib=s.peak - base, renderer=r.renderer))); s.running = False; r.close()


def bench():
    out, rows = OUT / "bench", []; out.mkdir(parents=True, exist_ok=True)
    for st in ("cut-14rg", "photon-sphere"):
        for k in ("I6-R1", "I6-R1 10-bit", "I6-REF", "I6-R1 again"):
            f = out / f"{st}-{k.replace(' ', '-')}.json"; q = subprocess.run([sys.executable, __file__, "job", st, k, str(f)], capture_output=True, text=True)
            if q.returncode: print("FAILED", st, k, q.stderr[-1200:]); continue
            rows.append(json.loads(f.read_text())); print({a: (round(b, 3) if isinstance(b, float) else b) for a, b in rows[-1].items()}, flush=True)
    (out / "bench.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "job":
        bench_job(*sys.argv[2:])
    else:
        for a in sys.argv[1:]:
            print("==", a, flush=True); globals()[a]()
