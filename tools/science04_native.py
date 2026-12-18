"""SCIENCE-01/04 section 5: native 8K confirmations and short aligned sequences of the extent controls (RTX 3050).

native CONTROL   7680 x 3840, one process per control: stored frames 0 (opening, 300 r_g), 4,509 (150 r_g) and 24,975 (horizon); the whole card
                 every ~4 ms (NVML), the driver's available memory and eviction counters, system commit, initialisation and frame times.
                 Hashes of the RGBA32F accumulation and the final RGB16 frame; 640 x 480 lossless crops of the final frame where the 2K study
                 found the most change (the same place for every control). -> native/CONTROL.json, native/CONTROL-STATE.png
sequence CONTROL 2048 x 1024, 30 consecutive stored frames 3,297-3,326 (the observer passing 200 r_g, the outer disk at its largest on the
                 screen), final frames kept: frame-to-frame change for shimmer and popping. -> sequence/CONTROL.npz
Run: python tools/science04_native.py native|sequence CONTROL"""
import hashlib
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_perf as P2  # noqa: E402
import science04_extent as E  # noqa: E402

OUT = ROOT / "renders/refinements/SCIENCE-01/04"
NATIVE = {"opening-300rg": 0, "150rg": 4509, "horizon": 24975}
SEQUENCE = range(3297, 3327)


def crop_places():
    """Top-left corner (8K pixels) of the 640 x 480 window with the most change over 10 codes between C200u and O563 at 2K, per state."""
    out = {}
    for s in NATIVE:
        a, b = (np.load(E.OUT / f"{n}-{s}.npz")["final"].astype(np.float64) / 257.0 for n in ("C200u", "O563"))
        d = (np.abs(a - b).max(-1) > 10).astype(np.float64)
        c = np.cumsum(np.cumsum(np.pad(d, ((1, 0), (1, 0))), 0), 1)
        h, w = 120, 160
        win = c[h:, w:] - c[:-h, w:] - c[h:, :-w] + c[:-h, :-w]
        y, x = np.unravel_index(np.argmax(win), win.shape)
        out[s] = (int(4 * x), int(4 * y))
    return out


def native(name):
    from PIL import Image
    from cosmic_engine import offline as O
    folder = OUT / "native"
    folder.mkdir(parents=True, exist_ok=True)
    places = crop_places()
    card = P2.Card()
    threading.Thread(target=card.run, daemon=True).start()
    time.sleep(1)
    card.mark("before")
    cfg = E.config(name, 7680)
    rec = {"control": name, "digest": cfg.digest(), "commit_before_gib": P2.commit_gib(), "crops_top_left": places, "states": {}}
    a = time.perf_counter()
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    try:
        rec.update(renderer=r.renderer, initialisation_s=time.perf_counter() - a, driver_start=P2.evictions())
        card.mark("after initialisation")
        for s, k in NATIVE.items():
            a = time.perf_counter()
            final, meta = r.render(k / cfg.fps, O.Shot("journey", 0.0, 450.0))
            dt = time.perf_counter() - a
            raw = r.accum.read(alignment=1)
            x, y = places[s]
            Image.fromarray((final[y:y + 480, x:x + 640] >> 8).astype(np.uint8)).save(folder / f"{name}-{s}.png")
            np.save(folder / f"{name}-{s}-crop16.npy", final[y:y + 480, x:x + 640])
            card.mark(f"after {s}")
            rec["states"][s] = {"frame": k, "frame_s": dt, "temporal_samples": meta["temporal_samples"], "linear_rgba32f": hashlib.sha256(raw).hexdigest(),
                                "final": hashlib.sha256(final.tobytes()).hexdigest(), "card_peak_so_far_mib": max(card.samples), "driver": P2.evictions(), "commit_gib": P2.commit_gib()}
            print(name, s, k, round(dt, 1), "card", round(max(card.samples)), P2.evictions(), flush=True)
            del raw, final
        rec["driver_end"] = P2.evictions()            # read while the renderer's context is current
    finally:
        r.close()
    card.mark("end")
    rec.update(card_total_mib=card.total, card_peak_mib=max(card.samples), card_samples=len(card.samples), marks=card.marks, commit_samples_gib=card.commits, commit_end_gib=P2.commit_gib())
    rec["evictions"] = rec["driver_end"]["eviction_count"] - rec["driver_start"]["eviction_count"]
    (folder / f"{name}.json").write_text(json.dumps(rec, indent=1), encoding="utf-8")
    print(name, "peak", round(rec["card_peak_mib"]), "of", rec["card_total_mib"], "evictions", rec["evictions"])


def sequence(name):
    from cosmic_engine import offline as O
    folder = OUT / "sequence"
    folder.mkdir(parents=True, exist_ok=True)
    cfg = E.config(name, 2048)
    r = O.OfflineRenderer(cfg, require_renderer="RTX 3050")
    frames = []
    try:
        for k in SEQUENCE:
            final, _ = r.render(k / cfg.fps, O.Shot("journey", 0.0, 450.0))
            frames.append(final)
    finally:
        r.close()
    np.savez_compressed(folder / f"{name}.npz", frames=np.stack(frames), first=SEQUENCE.start)
    print(name, "frames", len(frames))


if __name__ == "__main__":
    {"native": native, "sequence": sequence}[sys.argv[1]](sys.argv[2])
