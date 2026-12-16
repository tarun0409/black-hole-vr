"""JOURNEY-01/04 section 6: native 8K wall times, memory and the 27,000-frame cost (RTX 3050).

run VARIANT [profile]   warm-up frame, then every state cold and twice warm (the two following stored frames: the same work, programs and
          allocations warm, new field times as in production). Without `profile` nothing is synchronised except the renderer's own bands:
          the stage times are CPU submission buckets and only frame_s is a measurement of the whole. With `profile` every stage ends in
          glFinish: GPU work is attributed to its stage, at the price of a slightly longer frame.
          Peak VRAM of the device and system commit are sampled during the run; FFV1 sizes of the 10-bit masters are measured at each state.
cost      (CPU) the frames of schedule B from the measured states, other stages at TEMPORAL-01/03's measured rates
Output: renders/refinements/JOURNEY-01/04/perf/. Run: python tools/journey04_perf.py run crop [profile] | cost"""
import ctypes
import json
import math
import subprocess
import sys
import threading
import time

import numpy as np

from journey04_state import OUT, Study, save_json

PATH = OUT / "perf"
SHORT = (190.0, 60.0, 5.2, 4.5, 2.0, 0.76)
FULL = (300.0, 190.0, 120.0, 60.0, 30.0, 14.0, 8.0, 5.2, 4.5, 3.0, 2.0, 1.0, 0.76)


class Performance(ctypes.Structure):
    _fields_ = [("cb", ctypes.c_uint32)] + [(n, ctypes.c_size_t) for n in ("CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal", "PhysicalAvailable", "SystemCache", "KernelTotal", "KernelPaged", "KernelNonpaged", "PageSize")] \
        + [(n, ctypes.c_uint32) for n in ("HandleCount", "ProcessCount", "ThreadCount")]


def commit_gib():
    p = Performance()
    p.cb = ctypes.sizeof(p)
    ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p), p.cb)
    return p.CommitTotal * p.PageSize / 2 ** 30, p.CommitLimit * p.PageSize / 2 ** 30


def ffv1_mb(rgb):
    from cosmic_engine.production import planes
    p = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-s", "7680x3840", "-i", "-", "-c:v", "ffv1", "-level", "3", "-slices", "24", "-slicecrc", "1", "-g", "1", "-f", "matroska", "-"],
                       input=planes(rgb).tobytes(), capture_output=True, check=True)
    return len(p.stdout) / 1e6


def run(variant, mode=""):
    import temporal01_encode as E1
    profile, commits, vram, stop = mode == "profile", [], [], threading.Event()

    def watch():
        while not stop.wait(1.0):
            commits.append(commit_gib()[0])
    idle = commit_gib()
    threads = [threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True), threading.Thread(target=watch, daemon=True)]
    for t in threads:
        t.start()
    rec = {"variant": variant, "synchronised": profile, "system_commit_before_gib": idle[0], "system_commit_limit_gib": idle[1], "states": {}, "failures": []}
    with Study(variant, width=7680, profile=profile) as s:
        rec.update(digest=s.cfg.digest(), gl_renderer=s.r.renderer, gl_version=s.r.ctx.info["GL_VERSION"])
        a = time.perf_counter()
        s.render(0.0)
        rec["warm_up_frame_s"] = time.perf_counter() - a
        for R in FULL if variant == "crop" and not profile else SHORT:
            k = s.at_radius(R)["frames"][0]
            k = min(max(k, 1), s.last_frame - 2)
            rows = []
            for q in range(3):
                a = time.perf_counter()
                try:
                    rgb, meta = s.render((k + q) / 60)
                except Exception as e:                    # reported, never hidden
                    rec["failures"].append([R, repr(e)])
                    raise
                rows.append({"frame": k + q, "frame_s": time.perf_counter() - a, "temporal_samples": meta["temporal_samples"], **{n: x for n, x in meta["timing"].items() if isinstance(x, (int, float))}})
            rec["states"][f"{R:g}"] = {"runs": rows, "median_s": float(np.median([r["frame_s"] for r in rows])), "spread_s": float(np.ptp([r["frame_s"] for r in rows])), "vram_mib_so_far": max(vram), **({} if profile else {"master_mb": ffv1_mb(rgb)})}
            print(variant, "profile" if profile else "", R, [round(r["frame_s"], 2) for r in rows], "VRAM", max(vram), rec["states"][f"{R:g}"].get("master_mb"), flush=True)
            save_json(PATH / f"{variant}{'-profile' if profile else ''}.json", rec)
    stop.set()
    rec.update(vram_mib_peak=max(vram), system_commit_peak_gib=max(commits), process=E1.own_memory())
    save_json(PATH / f"{variant}{'-profile' if profile else ''}.json", rec)


def cost():
    from journey03_cost import STAGES
    from journey04_clock import timeline
    tl, _, c = timeline()
    n = 27000
    t = np.arange(n) / 60
    r = np.array([tl.radius_at(x) for x in t])
    changes = json.loads((OUT / "temporal/log.json").read_text())["changes"]
    k8, k16 = changes[0]["first_frame_after"], changes[1]["first_frame_after"]
    p = json.loads((PATH / "crop.json").read_text())["states"]
    R = np.array([float(x) for x in p])
    med = np.array([v["median_s"] for v in p.values()])
    count = np.array([v["runs"][0]["temporal_samples"] for v in p.values()])
    at = lambda q, v: np.interp(-np.log(r), -np.log(R[q]), v[q])
    k = np.arange(n)
    low, high = at(count == 4, med), at(count == 16, med)
    frame = np.where(k < k8, low, np.where(k < k16, low + (high - low) / 3, high))        # 8 samples: linear in the sample count between 4 and 16
    size = np.interp(-np.log(r), -np.log(R), [v["master_mb"] for v in p.values()])
    hours = {"rendering": float(frame.sum() / 3600), **{a: n * b / 3600 for a, b in STAGES.items()}, "final assembly": 0.2}
    out = {"frames": n, "frames_by_samples": {"4": int(k8), "8": int(k16 - k8), "16": int(n - k16)}, "hours": hours, "total_h": sum(hours.values()), "mean_frame_s": float(frame.mean()), "masters_gb": float(size.sum() / 1000),
           "largest_180_frame_batch_gb": float(np.convolve(size, np.ones(180), "valid").max() / 1000), "assumptions": "8-sample frames interpolated between the 4- and 16-sample costs; stages after rendering at TEMPORAL-01/03's measured rates; provisional until I9 to I11"}
    for v in ("control", "fine"):
        q = json.loads((PATH / f"{v}.json").read_text())["states"]
        d = np.array([q[x]["median_s"] - p[x]["median_s"] for x in q])
        a = np.interp(-np.log(r), -np.log([float(x) for x in q]), d)
        out[f"rendering_h_{v}"] = float((frame + a).sum() / 3600)
    print(json.dumps(out, indent=1))
    save_json(PATH / "cost.json", out)


if __name__ == "__main__":
    {"run": run, "cost": cost}[sys.argv[1]](*sys.argv[2:])
