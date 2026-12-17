"""SCIENCE-01/03 section 5: time and memory of the compact benchmark and its exact candidates at native 8K (RTX 3050), one configuration per process.

run CONFIG TAG [profile] [short]   CONFIG: pivot, separate (the original later path), schedule, buffer or combined. Initialisation, a warm-up frame,
        then four consecutive stored frames at each place: complete elapsed time with readback; the first (another place's caches) is kept apart.
        After the last frame's clock has stopped its raw accumulation, flag and pixels are hashed: the timed frames themselves are compared.
        Memory: the whole card every ~4 ms (NVML) from before the renderer exists; the driver's own available memory and eviction counters; system
        commit and free physical memory; this process's faults and commit; and a ledger of every texture the code creates. `profile` ends every stage
        in glFinish; `short` visits three places
compare   (CPU) tables, the film projection with its frame counts and range, equality of the timed frames. Output: perf/"""
import ctypes
import json
import sys
import threading
import time
from pathlib import Path

import numpy as np

import science02_perf as P2
from journey04_state import save_json, source_hash
from science03_state import OUT, config, observe, renderer, shot

PATH = OUT / "perf"
PLACES = {"299": 299.0, "60.5": 60.5, "45": 45.0, "14": 14.0, "5.2": 5.2, "5.07 (8 samples)": 5.07, "5.03": 5.03, "4.97": 4.97, "2": 2.0, "0.76": 0.76}      # /02's, and a frame of 8 samples
SHORT = ("45", "5.07 (8 samples)", "2")
BYTES = {"f1": 1, "f2": 2, "f4": 4, "i1": 1, "i2": 2, "i4": 4, "u1": 1, "u2": 2, "u4": 4, "nf2": 2}


class Ledger:
    """Logical size of every texture and render buffer alive, by the code's own requests (mip chains when they are built)."""

    def __init__(self):
        import moderngl
        self.live, self.peak, self.undo = {}, 0, []
        C, led = moderngl.Context, self

        def wrap(cls, name, size):
            real = getattr(cls, name)

            def call(ctx, *a, **k):
                item = real(ctx, *a, **k)
                led.add(item, size(*a, **k), name)
                return item
            setattr(cls, name, call)
            self.undo.append((cls, name, real))
        area = lambda s: int(np.prod(s))
        kind = lambda a, k, i: k.get("dtype", a[i] if len(a) > i and isinstance(a[i], str) else "f1")
        wrap(C, "texture", lambda s, c, *a, **k: area(s) * c * BYTES.get(kind(a, k, 9), 4))
        wrap(C, "texture3d", lambda s, c, *a, **k: area(s) * c * BYTES.get(kind(a, k, 9), 4))
        wrap(C, "texture_cube", lambda s, c, *a, **k: 6 * area(s) * c * BYTES.get(kind(a, k, 9), 4))
        wrap(C, "depth_texture", lambda s, *a, **k: area(s) * 4)
        wrap(C, "simple_framebuffer", lambda s, components=4, **k: area(s) * (components * BYTES[k.get("dtype", "f1")] + 4))       # with its depth buffer
        for cls in (moderngl.Texture, moderngl.TextureCube, moderngl.Texture3D, moderngl.Framebuffer):
            real = cls.release
            cls.release = (lambda real: lambda item: (led.live.pop(id(item), None), real(item))[1])(real)
            self.undo.append((cls, "release", real))
        for cls in (moderngl.Texture, moderngl.TextureCube):
            real = cls.build_mipmaps
            cls.build_mipmaps = (lambda real: lambda item, *a, **k: (led.mips(item), real(item, *a, **k))[1])(real)
            self.undo.append((cls, "build_mipmaps", real))

    def add(self, item, size, name):
        self.live[id(item)] = [size, False, name, getattr(item, "size", None), item]
        self.peak = max(self.peak, self.total())

    def mips(self, item):
        if id(item) in self.live and not self.live[id(item)][1]:
            self.live[id(item)][0] = self.live[id(item)][0] * 4 // 3
            self.live[id(item)][1] = True
            self.peak = max(self.peak, self.total())

    def total(self):
        return sum(v[0] for v in self.live.values())

    def largest(self, n=24):
        return [{"mib": round(v[0] / 2 ** 20, 1), "kind": v[2], "size": str(v[3])} for v in sorted(self.live.values(), key=lambda q: -q[0])[:n]]


class Status(ctypes.Structure):
    _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("total_phys", "avail_phys", "total_page", "avail_page", "total_virtual", "avail_virtual", "ext")]


def free_physical_gib():
    s = Status()
    s.length = ctypes.sizeof(s)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.avail_phys / 2 ** 30


def run(name, tag, *options):
    import temporal01_encode as E1
    profile, places = "profile" in options, {k: v for k, v in PLACES.items() if "short" not in options or k in SHORT}
    card = P2.Card()
    physical = []
    thread = threading.Thread(target=card.run, daemon=True)
    thread.start()
    time.sleep(1)
    card.mark("before")
    ledger = Ledger()
    cfg = config("separate", 7680, "pivot") if name == "pivot" else config(name, 7680)
    before = P2.commit_gib()
    file = PATH / f"{name}-{tag}.json"
    rec = {"configuration": name, "tag": tag, "digest": cfg.digest(), "engine_source_16": source_hash(), "synchronised": profile, "started": time.strftime("%Y-%m-%d %H:%M:%S"), "card_total_mib": card.total, "system_commit_before_gib": before[0], "system_commit_limit_gib": before[1],
           "free_physical_before_gib": free_physical_gib(), "process_before": E1.own_memory(), "places": {}}
    from cosmic_engine import offline as O
    real = O.OfflineRenderer._refine_setup

    def setup(self):
        if getattr(self, "sample_fbo", None) is not None:
            return
        self.ctx.finish()
        card.mark("before the boundary targets")
        rec["driver_before_boundary_targets"], logical = P2.evictions(), ledger.total()
        real(self)
        for fbo in [self.flag_fbo] + ([] if self.shared else [self.refined_fbo, self.composite_fbo]):
            fbo.clear()                                                                     # the driver allocates on first use
        self.ctx.finish()
        card.mark("after the boundary targets")
        rec["driver_after_boundary_targets"], rec["logical_boundary_targets_mib"] = P2.evictions(), (ledger.total() - logical) / 2 ** 20
    O.OfflineRenderer._refine_setup = setup
    a = time.perf_counter()
    r = renderer(cfg, profile=profile)
    try:
        rec.update(gl_renderer=r.renderer, gl_version=r.ctx.info["GL_VERSION"], initialisation_s=time.perf_counter() - a, driver_start=P2.evictions())
        card.mark("after initialisation")
        a = time.perf_counter()
        r.render(0.0, shot())
        rec["warm_up_frame_s"] = time.perf_counter() - a
        rec["logical_textures_mib"], rec["logical_peak_mib"], rec["largest_textures"] = ledger.total() / 2 ** 20, ledger.peak / 2 ** 20, ledger.largest()
        card.mark("after the warm-up frame")
        for place, radius in places.items():
            t = O.film_time_at_radius(radius, r.fall, r.timeline)
            k = min(max(int(t * 60), 1), 26999 - 3)
            rows = []
            for q in range(4):
                a = time.perf_counter()
                _, meta = r.render((k + q) / 60, shot())
                rows.append({"frame": k + q, "frame_s": time.perf_counter() - a, "temporal_samples": meta["temporal_samples"], "second_map": r.delay.later_held is not None, **{n: x for n, x in meta["timing"].items() if isinstance(x, (int, float))}})
                physical.append(free_physical_gib())
            warm = [x["frame_s"] for x in rows[1:]]
            # The frame whose clock has stopped is hashed as it stands: no other frame is rendered for this.
            import hashlib
            h = {"frame": k + 3, "linear_rgba32f": hashlib.sha256(r.accum.read(alignment=1)).hexdigest(), "flag": hashlib.sha256(r.flag_tex.read(alignment=1)).hexdigest(), "final": hashlib.sha256(_.tobytes()).hexdigest()}
            rec["places"][place] = {"runs": rows, "warm_median_s": float(np.median(warm)), "warm_range_s": [min(warm), max(warm)], "hashes": h, "peak_so_far_mib": max(card.samples), "driver": P2.evictions()}
            print(name, tag, place, k, [round(x["frame_s"], 2) for x in rows], "card", round(max(card.samples)), P2.evictions(), h["linear_rgba32f"][:12], flush=True)
            save_json(file, rec)
        card.mark("end")
    finally:
        r.close()
        O.OfflineRenderer._refine_setup = real
    card.stop.set()
    thread.join()
    used = np.array(card.samples)
    rec.update(marks=card.marks, samples=len(used), peak_mib=float(used.max()), p50_mib=float(np.median(used)), p99_mib=float(np.percentile(used, 99)), headroom_mib=card.total - float(used.max()), system_commit_peak_gib=max(card.commits), system_commit_limit_end_gib=P2.commit_gib()[1],
               free_physical_lowest_gib=min(physical), process=E1.own_memory(), finished=time.strftime("%Y-%m-%d %H:%M:%S"))
    save_json(file, rec)
    np.save(PATH / f"{name}-{tag}-card.npy", used.astype(np.float32))
    print({k: v for k, v in rec.items() if k not in ("places", "largest_textures")})


if __name__ == "__main__":
    {"run": run}[sys.argv[1]](*sys.argv[2:])
