"""SCIENCE-01/02: time and memory of the later images' map at native 8K, matched stored frames (RTX 3050). One configuration per process.

run i8|pivot|later|later-full [profile]   initialisation, a warm-up frame, then three consecutive stored frames at each place: complete elapsed
        time including readback. Whole-card memory every ~4 ms through NVML from before the renderer exists, with marks at each allocation stage;
        the driver's eviction counters (GL_NVX_gpu_memory_info) before and after; process and system commit; page faults. `profile` ends every
        stage in glFinish and adds the second map's generation and copy as their own stage
compare                                   (CPU) the tables, estimates of the new allocation, projected film hours
Output: perf/. Run: python tools/science02_perf.py run later"""
import ctypes
import json
import sys
import threading
import time

import numpy as np

from journey04_perf import commit_gib
from journey04_state import Study, save_json
from science01_delay import OUT

PATH = OUT / "perf"
MODES = {"i8": "", "pivot": "pivot", "later": "later", "later-full": "later-full"}
RADII = (299.0, 60.5, 45.0, 14.0, 5.2, 5.03, 4.97, 2.0, 0.76)                       # 60.5 / 45: without and with a second map; 5.03 / 4.97: beside the hold


class Memory(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulonglong) for n in ("total", "free", "used")]


class Card:
    """nvmlDeviceGetMemoryInfo in a loop: the whole card, desktop included."""

    def __init__(self):
        self.dll = ctypes.WinDLL("nvml.dll")
        assert self.dll.nvmlInit_v2() == 0
        self.handle = ctypes.c_void_p()
        assert self.dll.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(self.handle)) == 0
        self.samples, self.marks, self.commits, self.stop = [], {}, [], threading.Event()
        self.total = self.read()[1]

    def read(self):
        m = Memory()
        assert self.dll.nvmlDeviceGetMemoryInfo(self.handle, ctypes.byref(m)) == 0
        return m.used / 2 ** 20, m.total / 2 ** 20

    def run(self):
        k = 0
        while not self.stop.wait(0.004):
            self.samples.append(self.read()[0])
            k += 1
            if k % 100 == 0:
                self.commits.append(commit_gib()[0])

    def mark(self, name):
        self.marks[name] = {"now_mib": self.read()[0], "peak_so_far_mib": max(self.samples, default=0.0), "samples": len(self.samples)}


def evictions():
    from pyglet import gl
    out = {}
    for name, code in (("dedicated_kib", 0x9047), ("available_kib", 0x9049), ("eviction_count", 0x904A), ("evicted_kib", 0x904B)):
        v = gl.GLint()
        gl.glGetIntegerv(code, v)
        out[name] = v.value
    gl.glGetError()
    return out


def run(name, mode=""):
    import temporal01_encode as E1
    profile, card = mode == "profile", Card()
    thread = threading.Thread(target=card.run, daemon=True)
    thread.start()
    time.sleep(1)
    card.mark("before")
    before = commit_gib()
    file = PATH / f"{name}{'-profile' if profile else ''}.json"
    rec = {"configuration": name, "synchronised": profile, "card_total_mib": card.total, "system_commit_before_gib": before[0], "system_commit_limit_gib": before[1], "states": {}}
    from cosmic_engine import disk_delay as DD
    real = DD.LaterMap.__init__

    def init(self, context, flow, full):
        context.finish()
        card.mark("before the second map")
        real(self, context, flow, full)
        self.framebuffer.use()
        self.framebuffer.clear()
        context.finish()
        card.mark("after the second map")
    DD.LaterMap.__init__ = init
    spent = {"s": 0.0, "updates": 0}
    if profile:
        update = DD.LaterMap.update

        def timed(self, flow, t, tiles):
            if self.time == t:
                return
            self.context.finish()
            a = time.perf_counter()
            update(self, flow, t, tiles)
            self.context.finish()
            spent["s"] += time.perf_counter() - a
            spent["updates"] += 1
        DD.LaterMap.update = timed
    a = time.perf_counter()
    with Study("crop", width=7680, profile=profile, disk_delay=MODES[name]) as s:
        rec.update(digest=s.cfg.digest(), gl_renderer=s.r.renderer, gl_version=s.r.ctx.info["GL_VERSION"], initialisation_s=time.perf_counter() - a)
        card.mark("after initialisation")
        rec["evictions_start"] = evictions()
        a = time.perf_counter()
        s.render(0.0)
        rec["warm_up_frame_s"] = time.perf_counter() - a
        card.mark("after the warm-up frame")
        for R in RADII:
            k = min(max(s.at_radius(R)["frames"][0], 1), s.last_frame - 2)
            rows = []
            for q in range(3):
                spent.update(s=0.0, updates=0)
                a = time.perf_counter()
                _, meta = s.render((k + q) / 60)
                rows.append({"frame": k + q, "frame_s": time.perf_counter() - a, "temporal_samples": meta["temporal_samples"], "second_map": bool(s.r.delay and s.r.delay.later_held is not None), "second_map_s": spent["s"] if profile else None, "second_map_updates": spent["updates"] if profile else None,
                             **{n: x for n, x in meta["timing"].items() if isinstance(x, (int, float))}})
            rec["states"][f"{R:g}"] = {"runs": rows, "warm_mean_s": float(np.mean([r["frame_s"] for r in rows[1:]])), "warm_spread_s": float(abs(rows[1]["frame_s"] - rows[2]["frame_s"])), "peak_so_far_mib": max(card.samples), "evictions": evictions()}
            print(name, mode, R, [round(r["frame_s"], 2) for r in rows], "peak MiB", round(max(card.samples)), rec["states"][f"{R:g}"]["evictions"], flush=True)
            save_json(file, rec)
        card.mark("end")
    card.stop.set()
    thread.join()
    used = np.array(card.samples)
    rec.update(marks=card.marks, samples=len(used), peak_mib=float(used.max()), p99_mib=float(np.percentile(used, 99)), headroom_mib=card.total - float(used.max()), system_commit_peak_gib=max(card.commits), process=E1.own_memory())
    save_json(file, rec)
    print({k: v for k, v in rec.items() if k != "states"})


def compare():
    from journey03_cost import STAGES
    from journey04_clock import timeline
    J = lambda n: json.loads((PATH / f"{n}.json").read_text())
    names = [n for n in MODES if (PATH / f"{n}.json").exists()]
    runs, prof = {n: J(n) for n in names}, {n: J(f"{n}-profile") for n in names if (PATH / f"{n}-profile.json").exists()}
    tl, _, _ = timeline()
    r = np.array([tl.radius_at(k / 60) for k in range(27000)])
    out = {"frame_s": {R: {n: [runs[n]["states"][R]["warm_mean_s"], runs[n]["states"][R]["warm_spread_s"]] for n in names} for R in runs[names[0]]["states"]}, "film_rendering_h": {}, "memory": {}, "stages": {}}
    R = np.array([float(x) for x in runs[names[0]]["states"]])
    for n in names:
        t = np.array([v["warm_mean_s"] for v in runs[n]["states"].values()])
        x = lambda q: np.interp(-np.log(r), -np.log(R[q]), t[q])
        far, near, inner = R > 60, (R > 5.04) & (R < 60), R < 5.04
        low, high = np.where(r > 60, x(far), x(near)), x(inner)
        out["film_rendering_h"][n] = float(np.where(r > 5.095, low, np.where(r > 5.047, low + (high - low) / 3, high)).sum() / 3600)
        out["memory"][n] = {k: runs[n][k] for k in ("peak_mib", "p99_mib", "headroom_mib", "card_total_mib", "marks", "evictions_start", "system_commit_before_gib", "system_commit_peak_gib", "process", "initialisation_s")} | {"evictions_end": list(runs[n]["states"].values())[-1]["evictions"]}
    out["film_total_h"] = {n: v + sum(27000 * s / 3600 for s in STAGES.values()) + 0.2 for n, v in out["film_rendering_h"].items()}
    for n, p in prof.items():
        out["stages"][n] = {Q: {k: float(np.mean([z[k] or 0 for z in v["runs"][1:]])) for k in ("field_s", "scene_s", "refine_field_s", "refine_s", "accumulate_s", "display_s", "readback_s", "second_map_s", "second_map_updates", "frame_s") if v["runs"][1].get(k) is not None} for Q, v in p["states"].items()}
    out["estimates_mib"] = {"later (levels 1 and up, 2048 RGBA16F)": 2048 ** 2 * 8 * 4 / 3 / 2 ** 20, "later-full (4096 RGBA16F)": 4096 ** 2 * 8 * 4 / 3 / 2 ** 20}
    save_json(PATH / "compare.json", out)
    for Q, v in out["frame_s"].items():
        print(Q, {n: (round(a, 3), f"{100 * (a / v['pivot'][0] - 1):+.1f}%", round(b, 2)) for n, (a, b) in v.items()})
    print("film h", out["film_rendering_h"], out["film_total_h"])
    print({n: {k: (round(v, 1) if isinstance(v, float) else v) for k, v in m.items() if k not in ("process",)} for n, m in out["memory"].items()})
    print(json.dumps(out["stages"], indent=0)[:6000])


if __name__ == "__main__":
    {"run": run, "compare": compare}[sys.argv[1]](*sys.argv[2:])
