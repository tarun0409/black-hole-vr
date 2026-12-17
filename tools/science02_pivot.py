"""SCIENCE-01/02 section 1 (CPU): one pivot definition, and what correcting SCIENCE-01/01's survey changes.

check    the renderer's lookbacks in all four domains at every survey state, beside 5 r_g and at the last frame: against the stored coefficients
         evaluated here, against the unheld fit, and as bound to the shader after a shutter field is reused
compare  the delivered survey (unheld fit) against the corrected one (tools/science01_survey.py survey): which columns moved, which may not
Run: python tools/science02_pivot.py check|compare"""
import json
import math
import sys
from types import SimpleNamespace

import numpy as np

from science01_delay import CLOCK, DELIVERED, OUT
from science01_survey import NAMES, STATES, observer, pivot_fit, pivots, proper_time

PATH = OUT / "pivot"


def independent(k, r):
    """Clenshaw evaluation of the module's coefficients, written out here, with the hold."""
    from cosmic_engine import disk_delay as DD
    a, b = math.log(2.75), math.log(302.0)
    x = (2 * math.log(max(r, 5.0) + 2) - a - b) / (b - a)
    c0 = c1 = 0.0
    for c in reversed(DD.PIVOT[k][1:]):
        c0, c1 = 2 * x * c0 - c1 + c, c0
    return x * c0 - c1 + DD.PIVOT[k][0]


def check():
    from cosmic_engine import disk_delay as DD
    from cosmic_engine.infall import RadialInfall
    table, fall, rows = pivots(), RadialInfall(300.0), {}
    places = {**{n: observer(n) for n in STATES}, "5+": 5 + 1e-9, "5-": 5 - 1e-9, "endpoint": 0.75}
    worst = 0.0
    for n, r in places.items():
        held, fit = [float(v) for v in DD.pivot(r)], [pivot_fit(table, k, r) for k in range(4)]
        worst = max(worst, max(abs(independent(k, r) - held[k]) for k in range(4)))
        rows[n] = {"radius": r, "renderer_M": held, "fit_M": fit, "difference_M": [h - f for h, f in zip(held, fit)]}
        print(f"{n:11} {r:8.4f} renderer {np.round(held, 3)} fit {np.round(fit, 3)}")
    # what is bound for a sub-sample that reuses the field of another shutter time
    delay = DD.DiskDelay("pivot", CLOCK, fall)
    bound = []
    for r in (190.0, 5.0, 2.0):
        tau, dt = proper_time(r), 0.05
        flow = SimpleNamespace(extra=SimpleNamespace(times=None), time=None)
        flow.update = lambda t, tiles: setattr(flow, "time", t)
        delay.update(flow, CLOCK * tau / 4, 4)
        program = {"disk_delay_slice": SimpleNamespace(value=None)}
        delay.bind(program, flow, tau + dt)
        error = np.abs(np.array(program["disk_delay_slice"].value) - (DD.pivot(r) + dt)).max()
        bound.append({"radius": r, "reused_after_M": dt, "bound_M": list(program["disk_delay_slice"].value), "max_error_M": float(error)})
        print("bound after reuse", r, np.round(program["disk_delay_slice"].value, 4), "error", error)
    out = {"states": rows, "max_difference_from_independent_evaluation_M": worst, "bound_after_reuse": bound, "proper_time_from_5_to_0.75_M": proper_time(0.75) - proper_time(5.0)}
    print("independent evaluation", worst, "| 5 to 0.75 r_g lasts", out["proper_time_from_5_to_0.75_M"], "M")
    PATH.mkdir(parents=True, exist_ok=True)
    (PATH / "check.json").write_bytes(json.dumps(out, indent=1).encode())


def compare():
    a, b = (json.loads((d / "delay/survey.json").read_text())["states"] for d in (DELIVERED, OUT))
    gross = ("rays", "share_of_disk_solid_angle", "share_of_disk_light", "T_em_range", "generator_time_range", "D_p5_p50_p95_solid_angle", "D_p5_p50_p95_light", "phase_unwrapped_rad_p5_p50_p95",
             "abs_lookback_in_lifetimes_p50", "footprint_strain_p50_p95", "residual_beyond_own_ring_mean_M_p95")
    moved, out = [], {}
    for s in a:
        for k in a[s]["rows"]:
            x, y = a[s]["rows"][k], b[s]["rows"][k]
            moved += [f"{s}/{k}/{c}" for c in gross if x[c] != y[c]]
            out.setdefault(s, {})[k] = {c: [x[c], y[c]] for c in ("pivot_M", "residual_M_p5_p50_p95", "abs_residual_phase_rad_p50_p95", "abs_residual_phase_rad_p50_p95_light", "abs_residual_phase_wrapped_rad_p50_p95", "abs_residual_in_lifetimes_p50_p95")}
    print("gross columns that moved:", moved or "none")
    for s in ("3rg", "2rg", "1.25rg", "0.75rg"):
        f, g = (out[s][f"{NAMES[0]} order {o}"] for o in (1, 2))
        print(s, "pivot", np.round(f["pivot_M"], 3), "first p95", np.round([q[1] for q in f["abs_residual_phase_rad_p50_p95"]], 3), "second p95", np.round([q[1] for q in g["abs_residual_phase_rad_p50_p95"]], 3))
    outside = [s for s in out if s in ("300rg", "190rg", "60rg", "30rg", "14rg")]
    print("outside 5 r_g, largest change of a p95 phase:", max(abs(v["abs_residual_phase_rad_p50_p95"][0][1] - v["abs_residual_phase_rad_p50_p95"][1][1]) for s in outside for v in out[s].values()))
    (PATH / "compare.json").write_bytes(json.dumps({"gross_columns_moved": moved, "old_new": out}, indent=1).encode())


if __name__ == "__main__":
    {"check": check, "compare": compare}[sys.argv[1]]()
