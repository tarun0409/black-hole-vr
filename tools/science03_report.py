"""SCIENCE-01/03: tables and pictures for the report.

cost      (CPU) from perf/*.json: frame times per place pooled over runs (median, range), run against run, equality of the timed frames, the film
          projection with its frame counts and low/high ends, memory and driver figures, stages. -> perf/compare.json
images    (RTX 3050) the horizon frame at 7680 x 3840 through the separate and the combined path in two sequential renderers: a lossless crop across
          the mask's edge from each, their difference amplified, and the mask. -> images/
events    (CPU) display-driver resets and memory errors that Windows logged since the study began -> perf/windows-events.txt"""
import json
import subprocess
import sys

import numpy as np

from journey04_state import save_json
from science03_perf import PATH, PLACES
from science03_state import OUT, brackets, config, observe, renderer

NAMES = {"pivot": ("pivot-a", "pivot-b"), "separate": ("separate-a", "separate-b"), "combined": ("combined-a", "combined-b"), "schedule": ("schedule-short",), "buffer": ("buffer-short",)}
STAGES = ("field_s", "refine_field_s", "scene_s", "refine_s", "accumulate_s", "refine_flag_s", "refine_composite_s", "display_s", "readback_s", "frame_s")


def film(seconds):
    """Rendering hours from seconds per place: the same interpolation in ln r as /02, by sample count and on each side of 60 r_g."""
    from science03_state import clocks
    c, fall, tl = clocks()
    names, _ = brackets()
    k = np.arange(27000)
    r = np.array([fall.radius_at_time(tl.proper_time_at(q / c.fps, fall)) for q in k])
    eight, sixteen = names["first-eight"], names["first-sixteen"]
    groups = {"4 samples, outside 60 r_g": (k < eight) & (r > 60), "4 samples, inside 60 r_g": (k < eight) & (r <= 60), "8 samples": (k >= eight) & (k < sixteen), "16 samples": k >= sixteen}
    used = {"4 samples, outside 60 r_g": ("299", "60.5"), "4 samples, inside 60 r_g": ("45", "14", "5.2"), "8 samples": ("5.07 (8 samples)",), "16 samples": ("5.03", "4.97", "2", "0.76")}
    out = {}
    for g, m in groups.items():
        x = np.array([-np.log(PLACES[p]) for p in used[g]])
        out[g] = {"frames": int(m.sum()), "hours": float(np.interp(-np.log(r[m]), x, [seconds[p] for p in used[g]]).sum() / 3600)}
    return out


def cost():
    from journey03_cost import STAGES as OTHER
    runs = {n: [json.loads((PATH / f"{t}.json").read_text()) for t in tags if (PATH / f"{t}.json").exists()] for n, tags in NAMES.items()}
    out = {"places": {}, "film": {}, "memory": {}, "stages": {}, "timed_frames_identical_to_separate": {}}
    stat = {}
    for p in PLACES:
        row = {}
        for n, rs in runs.items():
            t = [[x["frame_s"] for x in r["places"][p]["runs"][1:]] for r in rs if p in r["places"]]
            if t:
                flat = [v for q in t for v in q]
                row[n] = {"median_s": float(np.median(flat)), "range_s": [min(flat), max(flat)], "run_medians_s": [float(np.median(q)) for q in t], "frames": len(flat)}
                stat.setdefault(n, {})[p] = row[n]
        out["places"][p] = row
        same = [r["places"][p]["hashes"] for n in runs if n != "pivot" for r in runs[n] if p in r["places"]]
        out["timed_frames_identical_to_separate"][p] = all(h == same[0] for h in same)
        print(p, {n: (round(v["median_s"], 2), [round(q, 2) for q in v["range_s"]], [round(q, 2) for q in v["run_medians_s"]]) for n, v in row.items()}, out["timed_frames_identical_to_separate"][p])
    other = sum(27000 * s / 3600 for s in OTHER.values()) + 0.2
    for n in ("pivot", "separate", "combined"):
        rows = {k: film({p: f(v) for p, v in stat[n].items()}) for k, f in (("median", lambda v: v["median_s"]), ("low", lambda v: v["range_s"][0]), ("high", lambda v: v["range_s"][1]))}
        out["film"][n] = {"groups": rows["median"], "rendering_h": {k: sum(g["hours"] for g in v.values()) for k, v in rows.items()}, "other_stages_h": other}
        out["film"][n]["all_stages_h"] = {k: v + other for k, v in out["film"][n]["rendering_h"].items()}
        per_run = [sum(g["hours"] for g in film({p: stat[n][p]["run_medians_s"][i] for p in PLACES}).values()) for i in range(len(runs[n]))]
        out["film"][n]["rendering_h_run_by_run"] = per_run
        print(n, json.dumps(out["film"][n]))
    med = {n: out["film"][n]["rendering_h"]["median"] for n in out["film"]}
    out["film"]["premium_of_separate_h"], out["film"]["premium_of_combined_h"] = med["separate"] - med["pivot"], med["combined"] - med["pivot"]
    for n, rs in runs.items():
        for r in rs:
            last = list(r["places"].values())[-1]["driver"]
            out["memory"][f"{n}-{r['tag']}"] = {k: r.get(k) for k in ("started", "logical_textures_mib", "logical_peak_mib", "logical_boundary_targets_mib", "peak_mib", "p50_mib", "p99_mib", "headroom_mib", "system_commit_before_gib", "system_commit_peak_gib", "system_commit_limit_gib", "system_commit_limit_end_gib", "free_physical_before_gib", "free_physical_lowest_gib", "process", "initialisation_s", "warm_up_frame_s", "marks")} | {
                "driver_available_start_mib": r["driver_start"]["available_kib"] / 1024, "driver_available_around_boundary_targets_mib": [r[f"driver_{q}_boundary_targets"]["available_kib"] / 1024 for q in ("before", "after")], "driver_available_end_mib": last["available_kib"] / 1024,
                "evictions": last["eviction_count"] - r["driver_start"]["eviction_count"], "evicted_mib": (last["evicted_kib"] - r["driver_start"]["evicted_kib"]) / 1024,
                "slowest_over_median_warm_frame": max(max(x["frame_s"] for x in v["runs"][1:]) / v["warm_median_s"] for v in r["places"].values())}
            m = out["memory"][f"{n}-{r['tag']}"]
            print(n, r["tag"], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in m.items() if k not in ("process", "marks")})
    for n in ("separate", "combined"):
        f = PATH / f"{n}-profile.json"
        if f.exists():
            out["stages"][n] = {p: {s: float(np.median([x.get(s, 0.0) for x in v["runs"][1:]])) for s in STAGES} for p, v in json.loads(f.read_text())["places"].items()}
            for p, v in out["stages"][n].items():
                print(n, "profile", p, {k: round(x, 2) for k, x in v.items()})
    print({k: v for k, v in out["film"].items() if k.startswith("premium")})
    save_json(PATH / "compare.json", out)


def images():
    from PIL import Image
    folder = OUT / "images"
    folder.mkdir(parents=True, exist_ok=True)
    x, y, w, h = 4040, 2380, 640, 480
    got, rec = {}, {"crop_xywh_top_down": [x, y, w, h], "frame": 24975}
    for m in ("separate", "combined"):
        r = renderer(config(m, 7680))
        try:
            d, raw, flag, final = observe(r, 24975, keep=True)
        finally:
            r.close()
        linear = np.frombuffer(raw, np.uint32).reshape(3840, 7680, 4)[::-1][y:y + h, x:x + w].copy()
        got[m] = (final[y:y + h, x:x + w].copy(), linear, np.frombuffer(flag, np.uint8).reshape(3840, 7680)[::-1][y:y + h, x:x + w].copy())
        rec[m] = {k: d[k] for k in ("linear_rgba32f", "flag", "final")}
        Image.fromarray((got[m][0] >> 8).astype(np.uint8)).save(folder / f"horizon-{m}.png")
        del raw, flag, final
    a, b = got["separate"], got["combined"]
    rec.update(largest_final_code_difference_of_65535=int(np.abs(a[0].astype(int) - b[0]).max()), differing_linear_channels=int((a[1] != b[1]).sum()), flagged_pixels_in_crop=int((a[2] > 127).sum()), whole_frames_identical=rec["separate"] == rec["combined"])
    Image.fromarray(np.clip(np.abs(a[0].astype(int) - b[0]) * 65535, 0, 255).astype(np.uint8)).save(folder / "horizon-difference-x65535.png")
    Image.fromarray(a[2]).save(folder / "horizon-mask.png")
    save_json(folder / "images.json", rec)
    print(rec)


def events():
    began = (OUT / "study-run.log").read_text().splitlines()[0].split(" ", 1)[1]
    q = f"Get-WinEvent -FilterHashtable @{{LogName='System'; StartTime=[datetime]'{began}'}} -ErrorAction SilentlyContinue | Where-Object {{ $_.ProviderName -match 'nvlddmkm|Display|Resource-Exhaustion' }} | Select-Object TimeCreated, Id, ProviderName | Format-Table -AutoSize | Out-String"
    text = subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True).stdout.strip()
    (PATH / "windows-events.txt").write_text(f"since {began}\n{text or 'none'}\n", encoding="utf-8")
    print(text or "none")


if __name__ == "__main__":
    {"cost": cost, "images": images, "events": events}[sys.argv[1]]()
