"""RING-01/03 section 18: frame cost of the table modes at 1080p (1920 x 960), warm and cold, with the table build.

One process per configuration and state (as the 8K tool), D09-S1-R3, point-strip footprint, production shutter and
schedule (4 temporal samples at 14 r_g, 16 in the strong-field passages). Cold = first frame: shader compile,
field and, for table modes, the frame's orbit tables (built in parallel); warm = the same frame again (tables
cached). Also GPU memory in use (nvidia-smi, whole device; the idle desktop baseline is recorded) and the
process's peak working set. --sustained renders 24 consecutive film frames at 60 FPS through the horizon passage
with line-emission-xgt-exact (a fresh set of 16 tables per frame), each frame timed and checked finite.
The 8K figures come from tools/ring03_frames.py.
Run from the project venv: python tools/ring03_bench.py
"""
from dataclasses import replace
import json
import subprocess
import sys
import time

import ring02_frames as F
from ring03_frames import CONFIGS, OUT as FRAMES

OUT = FRAMES.parent / "bench"
STATES = ("cut-14rg", "photon-sphere", "horizon", "interior")


def gpu_memory_mib():
    out = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    return float(out.stdout.split()[0])


def peak_working_set_mib():
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                    ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                    ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                    ("PeakPagefileUsage", ctypes.c_size_t)]
    c = Counters()
    c.cb = ctypes.sizeof(c)
    k32 = ctypes.WinDLL("kernel32")
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.K32GetProcessMemoryInfo.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    k32.K32GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
    return c.PeakWorkingSetSize / 2 ** 20


def sustained():
    import numpy as np
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t0 = F.film_time("horizon")
    cfg = replace(PRESETS["D09-S1-R3"], width=1920, height=960, lens_footprint="point-strip", lens_disk=CONFIGS["xgt"])
    r = OfflineRenderer(cfg, "RTX 3050")
    frames = []
    try:
        shot = Shot("sustained", t0 - 1.0, t0 + 2.0, 0.0, 0.0)
        for f in range(24):
            t = t0 + f / 60.0
            began = time.perf_counter()
            rgb, meta = r.render(t, shot)
            wall = time.perf_counter() - began
            finite = bool(np.isfinite(r.scene_linear(t, shot)).all()) if f in (0, 23) else None
            frames.append(dict(frame=f, wall_s=wall, finite=finite, gpu_mib=gpu_memory_mib()))
            print("sustained", f, f"{wall:.2f}s", flush=True)
        out = dict(frames=frames, renderer=meta["renderer"], table_stats=dict(getattr(r, "orbit_table_stats", {})),
                   peak_working_set_mib=peak_working_set_mib())
        (OUT / "sustained-horizon-xgt.json").write_text(json.dumps(out, indent=1))
    finally:
        r.close()


def run(name, config):
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    t = F.film_time(name)
    cfg = replace(PRESETS["D09-S1-R3"], width=1920, height=960, lens_footprint="point-strip", lens_disk=CONFIGS[config])
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        shot = Shot(name, t - 1.0, t + 1.0, 0.0, 0.0)
        began = time.perf_counter()
        r.render(t, shot)
        cold = time.perf_counter() - began
        stats = dict(getattr(r, "orbit_table_stats", {}))
        walls = []
        for _ in range(2):
            began = time.perf_counter()
            _, meta = r.render(t, shot)
            walls.append(time.perf_counter() - began)
        out = dict(cold_s=cold, warm_s=min(walls), table_stats_cold=stats, temporal_samples=meta["temporal_samples"],
                   renderer=meta["renderer"], timing=meta["timing"], gpu_mib_after=gpu_memory_mib(),
                   peak_working_set_mib=peak_working_set_mib())
        (OUT / f"{name}-{config}.json").write_text(json.dumps(out, indent=1))
        print(name, config, f"warm {min(walls):.2f}s cold {cold:.2f}s", stats, flush=True)
    finally:
        r.close()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "idle.json").write_text(json.dumps(dict(gpu_mib_idle=gpu_memory_mib())))
    for name in STATES:
        for config in CONFIGS:
            if not (OUT / f"{name}-{config}.json").exists():
                subprocess.run([sys.executable, __file__, "--run", name, config], check=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--run":
        run(*sys.argv[2:4])
    elif len(sys.argv) > 1 and sys.argv[1] == "--sustained":
        OUT.mkdir(parents=True, exist_ok=True)
        sustained()
    else:
        main()
