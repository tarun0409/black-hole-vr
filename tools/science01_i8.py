"""SCIENCE-01/01 section 1: the repaired JOURNEY-01/04 study against the evidence as delivered. Reads only; refreshes nothing.

Compared: the 12 layer states (time, radius, clocks, exposure, gain, digest, source), the recorded shutter samples and mappings, the array hashes
(old arrays hashed here from layers/, since /04 stored none), the 20 presentation rows, joins, parity measures, the warm-cache rerun.
Output: renders/refinements/SCIENCE-01/01/i8/compare.json. Run: python tools/science01_i8.py"""
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from journey04_state import LAYERS, OUT, expected_proper_time, sha  # noqa: E402

PATH = ROOT / "renders/refinements/SCIENCE-01/02/i8"


def walk(a, b, at=""):
    """(path, old, new) of every leaf that differs; a key missing on one side counts."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            yield from walk(a.get(k, "<absent>"), b.get(k, "<absent>"), f"{at}/{k}")
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            yield from walk(x, y, f"{at}[{i}]")
    elif a != b and not (isinstance(a, float) and isinstance(b, float) and math.isnan(a) and math.isnan(b)):
        yield at, a, b


def main():
    J = lambda d, f: json.loads((OUT / d / f).read_text())
    out = {}
    old, new = J("present", "states.json"), J("present-v2", "states.json")
    added = {"key_version", "key", "name", "sha256"}
    diff = [d for d in walk(old, new) if d[0].split("/")[2] not in added]
    samples = [(k, i, s) for k, r in new.items() if "mapping" in r for i, s in enumerate(r["mapping"]["samples"])]
    worst = max(abs(s["proper_time"] - expected_proper_time(s["observer_radius"])) for _, _, s in samples)
    clock = max(abs(s["disk_time"] - 0.19440394783993475 * s["proper_time"] / 4) for _, _, s in samples)
    out["states"] = {"old": len(old), "new": len(new), "same_names": list(old) == list(new), "differences_beyond_added_fields": diff, "added_fields": sorted(added),
                     "mapped_shutter_samples": len(samples), "shutter_samples_rendered": sum(len(r["sample_disk_times"]) for r in new.values()),
                     "max_proper_time_error_M": worst, "max_generator_time_error": clock,
                     "last_frame": {k: new["crop last-frame"][k] for k in ("t", "frame", "radius", "proper_time", "exposure_ev")}}
    hashes = {}
    for name, rec in new.items():
        v, n = name.split()
        with np.load(OUT / f"layers/{v}-4096-{n}.npz") as d:
            arrays = {k: d[k] for k in ("disk", "sky", "final")}
        arrays["linear_from_layers"] = arrays["disk"] + arrays["sky"]
        with np.load(LAYERS / f"{v}-4096-{n}.npz") as d:
            again = sha(d["disk"] + d["sky"])
        hashes[name] = {**{k: {"old": sha(arrays[k]), "new": rec["sha256"][k], "equal": sha(arrays[k]) == rec["sha256"][k]} for k in ("disk", "sky", "final")},
                        "disk+sky": {"old": sha(arrays["linear_from_layers"]), "new": again, "equal": sha(arrays["linear_from_layers"]) == again}, "linear_as_rendered": rec["sha256"]["linear"]}
    out["hashes"] = hashes
    a, b = J("present", "grade.json"), J("present-v2", "grade.json")
    rows = [(s, c) for s in b for c in b[s]]
    out["presentation"] = {"rows_old": sum(len(v) for v in a.values()), "rows_new": len(rows), "differences": list(walk(a, b)),
                           "star_orders_A_over_B_over_C": {s: [b[s][c]["rear"]["stars_10"] for c in "ABC"] for s in b if "A" in b[s]}}
    out["join"] = {"differences_in_common_states": list(walk(J("present", "join.json"), {k: v for k, v in J("present-v2", "join.json").items() if k in J("present", "join.json")}))}
    rings = lambda s: {round(r["r"]): r["contrast"] for r in J("present-v2", "join.json")[s]["rings"]}
    out["join"]["contrast"] = {s: {str(k): v for k, v in rings(s).items() if k in (47, 52, 57, 127, 141, 156, 172, 190)} for s in ("crop 150rg", "control 150rg", "crop 60rg", "control 60rg")}
    p, q = J("present", "parity.json"), J("present-v2", "parity.json")
    out["parity"] = {"old_measures_equal": all(p[s][m][x] == q[s][m][y] for s in p for m in p[s] for x, y in (("identical", "identical_16bit"), ("max_16bit_steps", "max_16bit_steps"), ("rms_16bit_steps", "rms_16bit_steps"))),
                     "by_path": {m: {"identical_16bit_min_max": [f(q[s][m]["identical_16bit"] for s in q) for f in (min, max)], "identical_upper_10_bits_min_max": [f(q[s][m]["identical_upper_10_bits"] for s in q) for f in (min, max)],
                                     "different_16bit_values": {s: q[s][m]["different_16bit_values"] for s in q}, "max_16bit_steps": max(q[s][m]["max_16bit_steps"] for s in q), "max_units_of_64": max(q[s][m]["max_units_of_64"] for s in q)} for m in next(iter(q.values()))}}
    lines = lambda f: [l for l in (PATH / f).read_text(errors="replace").splitlines() if l.startswith(("crop ", "control "))]
    out["warm_cache"] = {"states": len(lines("layers-warm.log")), "identical_lines": lines("layers.log") == lines("layers-warm.log")}
    (PATH / "compare.json").write_bytes(json.dumps(out, indent=1).encode())
    print("states", {k: v for k, v in out["states"].items() if k != "added_fields"})
    print("hashes equal", {n: [h[k]["equal"] for k in ("disk", "sky", "final", "disk+sky")] for n, h in hashes.items()})
    print("presentation", out["presentation"])
    print("join", out["join"])
    print("parity", json.dumps(out["parity"], indent=0))
    print("warm", out["warm_cache"])


if __name__ == "__main__":
    main()
