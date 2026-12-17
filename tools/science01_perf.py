"""SCIENCE-01/01: cost of the pivoted slices against I8 at native 8K, at matched film frames (RTX 3050). One configuration per process.

run i8|pivot [profile]   a warm-up frame, then at each state three consecutive stored frames. Without `profile` nothing is synchronised beyond the
                         renderer's own bands: frame_s is complete elapsed time including the readback that ends the frame, the stage times are CPU
                         submission. With `profile` every stage ends in glFinish. Device memory is sampled from before the renderer exists.
compare                  (CPU) tables, the film's cost on schedule B from the measured states, and the projected cost of a second inner slice
Output: perf/. Run: python tools/science01_perf.py run pivot"""
import json
import sys
import threading
import time

import numpy as np

from journey04_perf import commit_gib
from journey04_state import Study, save_json
from science01_delay import OUT

PATH = OUT / "perf"
RADII = (299.0, 190.0, 60.0, 14.0, 5.2, 4.5, 2.0, 0.76)


def run(name, mode=""):
    import temporal01_encode as E1
    profile, vram, commits, stop = mode == "profile", [], [], threading.Event()

    def watch():
        while not stop.wait(0.5):
            commits.append(commit_gib()[0])
    before = commit_gib()
    threads = [threading.Thread(target=E1.vram_sampler, args=(stop, vram), daemon=True), threading.Thread(target=watch, daemon=True)]
    for t in threads:
        t.start()
    time.sleep(3)
    rec = {"configuration": name, "synchronised": profile, "vram_mib_before": max(vram), "system_commit_before_gib": before[0], "system_commit_limit_gib": before[1], "states": {}}
    a = time.perf_counter()
    with Study("crop", width=7680, profile=profile, **({"disk_delay": "pivot"} if name == "pivot" else {})) as s:
        rec.update(digest=s.cfg.digest(), gl_renderer=s.r.renderer, gl_version=s.r.ctx.info["GL_VERSION"], initialisation_s=time.perf_counter() - a, vram_mib_after_initialisation=max(vram))
        a = time.perf_counter()
        s.render(0.0)
        rec["warm_up_frame_s"] = time.perf_counter() - a
        for R in RADII:
            k = min(max(s.at_radius(R)["frames"][0], 1), s.last_frame - 2)
            rows = []
            for q in range(3):
                a = time.perf_counter()
                _, meta = s.render((k + q) / 60)
                rows.append({"frame": k + q, "frame_s": time.perf_counter() - a, "temporal_samples": meta["temporal_samples"], **{n: x for n, x in meta["timing"].items() if isinstance(x, (int, float))}})
            rec["states"][f"{R:g}"] = {"runs": rows, "warm_mean_s": float(np.mean([r["frame_s"] for r in rows[1:]])), "warm_spread_s": float(abs(rows[1]["frame_s"] - rows[2]["frame_s"]))}
            print(name, mode, R, [round(r["frame_s"], 2) for r in rows], "VRAM", max(vram), flush=True)
            save_json(PATH / f"{name}{'-profile' if profile else ''}.json", rec)
    stop.set()
    rec.update(vram_mib_peak=max(vram), vram_headroom_mib=4096 - max(vram), system_commit_peak_gib=max(commits), process=E1.own_memory())
    save_json(PATH / f"{name}{'-profile' if profile else ''}.json", rec)
    print({k: v for k, v in rec.items() if k not in ("states",)})


def compare():
    from journey03_cost import STAGES
    from journey04_clock import timeline
    J = lambda n: json.loads((PATH / f"{n}.json").read_text())
    a, b, pa, pb = J("i8"), J("pivot"), J("i8-profile"), J("pivot-profile")
    tl, _, _ = timeline()
    r = np.array([tl.radius_at(k / 60) for k in range(27000)])
    out = {"states": {}, "measured": "frame times, memory", "projected": "film hours, a second inner slice"}
    for R in a["states"]:
        x, y = a["states"][R]["warm_mean_s"], b["states"][R]["warm_mean_s"]
        f = lambda q: {n: float(np.mean([z[n] for z in q["states"][R]["runs"][1:]])) for n in ("field_s", "scene_s", "refine_field_s", "refine_s", "accumulate_s") if n in q["states"][R]["runs"][1]}
        out["states"][R] = {"i8_s": x, "pivot_s": y, "ratio": y / x, "spread_s": [a["states"][R]["warm_spread_s"], b["states"][R]["warm_spread_s"]], "synchronised_i8": f(pa), "synchronised_pivot": f(pb)}
        print(R, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in out["states"][R].items() if k in ("i8_s", "pivot_s", "ratio", "spread_s")}, f(pa), f(pb))
    R = np.array([float(x) for x in a["states"]])
    four = R > 5
    film = {}
    for n, q in (("i8", a), ("pivot", b)):
        t = np.array([v["warm_mean_s"] for v in q["states"].values()])
        low, high = np.interp(-np.log(r), -np.log(R[four]), t[four]), np.interp(-np.log(r), -np.log(R[~four]), t[~four])
        film[n] = float(np.where(r > 5.095, low, np.where(r > 5.047, low + (high - low) / 3, high)).sum() / 3600)
    out["film_rendering_h"] = film
    out["film_total_h"] = {n: v + sum(27000 * s / 3600 for s in STAGES.values()) + 0.2 for n, v in film.items()}
    out["memory"] = {n: {k: q[k] for k in ("vram_mib_before", "vram_mib_after_initialisation", "vram_mib_peak", "vram_headroom_mib", "system_commit_before_gib", "system_commit_peak_gib", "system_commit_limit_gib", "process")} for n, q in (("i8", a), ("pivot", b))}
    out["second_inner_slice_projection"] = {"texture_mib": 4096 ** 2 * (2 * 2 + 4 * 2) * 4 / 3 / 2 ** 20, "note": "4,096-cell field (RG16F) and response map (RGBA16F) with mips; the field can be shared scratch, then the map alone: 171 MiB"}
    save_json(PATH / "compare.json", out)
    print({k: v for k, v in out.items() if k != "states"})


if __name__ == "__main__":
    {"run": run, "compare": compare}[sys.argv[1]](*sys.argv[2:])
