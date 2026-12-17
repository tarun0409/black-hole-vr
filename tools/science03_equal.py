"""SCIENCE-01/03 section 4: is a mode's output the frozen compact benchmark's, bit for bit? Every frame runs through the production renderer.

frozen MODE WIDTH [reverse]    the frames of tools/data/science03_freeze/later.json, in a fresh process: raw RGBA32F accumulation, flag bytes, final
                               pixels, sample clocks and lookbacks. `reverse` renders them last to first (stale fields and tables would show)
window NAME [WIDTH]            contiguous stored frames across a transition, and off-frame exposures that straddle it: separate, then each mode, one
                               renderer at a time; differences are located (stage, pixels, mask, size)
resume                         render_segment at 512: an interrupted and resumed run against an uninterrupted one, PNG by PNG
Output: equal/*.json. Exit 1 on any difference."""
import json
import sys

import numpy as np

from journey04_state import save_json, source_hash
from science03_state import MODES, OUT, ROOT, brackets, config, observe, renderer

FREEZE = ROOT / "tools/data/science03_freeze/later.json"
PATH = OUT / "equal"
SAME = ("linear_rgba32f", "flag", "final", "temporal_samples", "boundary_samples", "sample_disk_times", "lookbacks_M", "later_lookbacks_M", "later_held_after_frame", "flagged_fraction", "finite", "observer_radius", "exposure_shift_s")


def differences(a, b):
    return [k for k in SAME if json.loads(json.dumps(a[k])) != json.loads(json.dumps(b[k]))]


def finish(name, rec, bad):
    rec["different"] = bad
    save_json(PATH / f"{name}.json", rec)
    print(name, "EXACT" if not bad else f"DIFFERENT {bad}")
    sys.exit(bool(bad))


def frozen(mode, width, *order):
    ref = json.loads(FREEZE.read_text())
    want = ref["at_2048x1024" if width == "2048" else "at_7680x3840"]
    names = list(want)[::-1] if "reverse" in order else list(want)
    cfg = config(mode, int(width))
    r, bad = renderer(cfg), []
    rec = {"mode": mode, "width": int(width), "order": names, "digest": cfg.digest(), "frozen_digest": ref[f"digest_{width}x{int(width) // 2}"], "engine_source_16": source_hash(), "gl_renderer": r.renderer, "frames": {}}
    try:
        for n in names:
            got = observe(r, want[n]["frame"])
            d = differences(got, want[n])
            rec["frames"][n] = {**{k: got[k] for k in ("frame", "temporal_samples", "linear_rgba32f", "flag", "final", "finite")}, "different": d}
            bad += [f"{n}: {', '.join(d)}"] if d else []
            print(mode, width, n, got["frame"], got["linear_rgba32f"][:16], "same" if not d else d, flush=True)
    finally:
        r.close()
    finish(f"frozen-{mode}-{width}{'-reverse' if order else ''}", rec, bad)


def windows():
    frames, crossing = brackets()
    around = lambda n, a, b: [float(k) for k in range(frames[n] + a, frames[n] + b)]
    return {"60": [*around("outside-60rg", -2, 1), crossing["60"], crossing["60"] + 0.15, *around("inside-60rg", 0, 3), crossing["60"] - 0.1, float(frames["outside-60rg"])],
            "30": around("outside-30rg", -3, 5), "8-samples": around("first-eight", -3, 4), "16-samples": around("first-sixteen", -3, 3), "5": around("before-5rg", -2, 4),
            "ends": [0.0, 1.0, 2.0, 26997.0, 26998.0, 26999.0, 27000.0, 0.0]}


def window(name, width="2048"):
    rows, bad = {}, []
    for mode in MODES:
        r = renderer(config(mode, int(width)))
        try:
            for i, k in enumerate(windows()[name]):
                rec, raw, flag, final = observe(r, k, keep=True)
                path = PATH / "tmp" / f"{name}-{i}.npz"
                if mode == "separate":
                    path.parent.mkdir(parents=True, exist_ok=True)
                    np.savez(path, raw=np.frombuffer(raw, np.uint32), flag=np.frombuffer(flag, np.uint8), final=final)
                    rows[str(i)] = {"frame": k, "radius": rec["observer_radius"], "later_held": rec["later_held_after_frame"], "separate": rec}
                    continue
                d = differences(rec, rows[str(i)]["separate"])
                rows[str(i)][mode] = {k2: rec[k2] for k2 in ("linear_rgba32f", "flag", "final")} | {"different": d}
                if d:
                    bad.append(f"{mode} {k}: {d}")
                    with np.load(path) as z:
                        rows[str(i)][mode]["where"] = locate(z, raw, flag, final, int(width))
        finally:
            r.close()
        print(name, mode, "same" if not [b for b in bad if b.startswith(mode + " ")] else bad, flush=True)
    for p in (PATH / "tmp").glob(f"{name}-*.npz"):
        p.unlink()
    finish(f"window-{name}-{width}", {"window": name, "width": int(width), "engine_source_16": source_hash(), "frames": rows}, bad)


def locate(z, raw, flag, final, width):
    """First stage that differs, how many pixels, inside or outside the mask, and the largest difference."""
    a, b = z["raw"].reshape(-1, width, 4), np.frombuffer(raw, np.uint32).reshape(-1, width, 4)
    mask = np.frombuffer(flag, np.uint8).reshape(-1, width) > 127
    off = (a != b).any(-1)
    y, x = np.nonzero(off)
    return {"flag_pixels": int((z["flag"] != np.frombuffer(flag, np.uint8)).sum()), "linear_pixels": int(off.sum()), "inside_mask": int((off & mask).sum()), "outside_mask": int((off & ~mask).sum()),
            "largest_linear": float(np.abs(a.view(np.float32) - b.view(np.float32)).max()), "first_pixels_bottom_up": [[int(p), int(q)] for p, q in zip(x[:5], y[:5])], "final_pixels": int((z["final"] != final).any(-1).sum())}


def resume():
    import hashlib
    import shutil
    from cosmic_engine import offline as O
    from science03_state import shot
    bad, rec = [], {"engine_source_16": source_hash()}
    files = lambda p: {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.glob("*.png"))}
    for a in (8330, 19871):
        folder = PATH / "resume"
        shutil.rmtree(folder, ignore_errors=True)
        sets = {}
        for mode in MODES:
            cfg = config(mode, 512)
            O.render_segment(cfg, shot(), range(a, a + 4), folder / f"{mode}-whole", "RTX 3050")
            cut = folder / f"{mode}-cut"
            O.render_segment(cfg, shot(), range(a, a + 2), cut, "RTX 3050")                  # stops half-way; a new renderer continues
            (cut / f"frame_{a + 1:06d}.json").write_text("{")                                # a sidecar cut short: that frame is done again
            again = O.render_segment(cfg, shot(), range(a, a + 4), cut, "RTX 3050")
            sets[mode] = (files(folder / f"{mode}-whole"), files(cut), again["rendered"], again["skipped"])
            foreign = O.render_segment(config("separate" if mode != "separate" else "combined", 512), shot(), range(a, a + 1), cut, "RTX 3050")
            rec[f"{a} {mode}"] = {"png": sets[mode][0], "resumed": sets[mode][2:4], "another_mode's_frames_are_not_reused": foreign["rendered"] == 1}
            if sets[mode][0] != sets["separate"][0] or sets[mode][1] != sets[mode][0] or sets[mode][2:4] != (3, 1) or foreign["rendered"] != 1:
                bad.append(f"{a} {mode}")
            print(a, mode, "bad" if bad else "same", sets[mode][2:4], flush=True)
        shutil.rmtree(folder)
    finish("resume-512", rec, bad)


if __name__ == "__main__":
    {"frozen": frozen, "window": window, "resume": resume}[sys.argv[1]](*sys.argv[2:])
