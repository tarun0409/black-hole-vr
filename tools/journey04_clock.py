"""JOURNEY-01/04 section 3: which clock did each JOURNEY-01/03 result use, and is the film's clock right?

audit      (CPU) the material state stored with every JOURNEY-01/03 study at its radius against schedule B's, as disk time and as the angle by
           which the pattern differs, modulo a turn, at fixed radii
schedule   (CPU) all 27,000 frames: the renderer's proper time against sqrt(2)/3 (300^1.5 - r^1.5), computed here from the radius alone; the
           bracketing frames of every study radius; the first and last exposures and their clamping at the shot's boundaries
rotation   (RTX 3050) the rotation actually present in the generated textures between two real shutter times, per ring, by cross-correlation,
           against r^-1.5 times the proper time between them
exposure   (RTX 3050) the authored exposure is applied once: the same frame without the curve and with the equivalent constant
Output: renders/refinements/JOURNEY-01/04/clock/. Run: python tools/journey04_clock.py audit|schedule|rotation|exposure"""
import json
import math
import sys

import numpy as np

from journey04_state import OUT, ROOT, Study, expected_proper_time, kepler_phase, save_json

R3 = ROOT / "renders/refinements/JOURNEY-01/03"
TARGETS = (300.0, 150.0, 60.0, 14.0, 3.0, 2.0, 1.0, 0.75)
PATH = OUT / "clock"
STUDIES = {                                    # read from the tools: how each one sets the state
    "present/, join/, outer/, start/ (layers of journey03_layers.py)": "isolated control: 5-minute film from 60 r_g (from r itself beyond 60 r_g), material clock x 1 (5.14 x Keplerian)",
    "film/grid, previews, storyboards, endings/": "schedule B path and Keplerian clock, point samples in time",
    "film/clip-*, sampling-*, boundary, native/, perf-*, beads/": "schedule B",
    "rerender/": "schedule B through RenderConfig", "pacing/, cost/": "schedules A to D (no material)",
    "survey/, thermal/": "geometry and ring-mean temperatures: no clock"}


def timeline():
    from cosmic_engine.infall import RadialInfall
    from cosmic_engine.journey import SCHEDULES, PacedTimeline
    from journey04_state import config
    c = config()
    return PacedTimeline(*SCHEDULES[c.journey]), RadialInfall(c.fall_start), c


def time_at(tl, radius):
    lo, hi = 0.0, tl.duration
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if tl.radius_at(mid) > radius else (lo, mid)
    return hi


def audit():
    tl, fall, c = timeline()
    layers = json.loads((R3 / "layers/C200.json").read_text())
    names = {300.0: "300rg", 150.0: "150rg", 60.0: "60rg", 14.0: "14rg", 3.0: "photon-sphere", 2.0: "horizon", 1.0: "interior-1rg", 0.75: "end-0.75rg"}
    omega = 1.4 * 6 ** 1.5                     # the generator's angular speed per unit of disk time, times r^1.5
    rows = {}
    for R, n in names.items():
        old = layers["states"][n]
        tau = expected_proper_time(R)
        new = tau / 4 * c.material_clock_scale
        rings = [q for q in (10.0, 30.0, 100.0, 190.0)]
        rows[f"{R:g}"] = {"layer_film_time": old["film_time"], "layer_disk_time": old["material_time"], "schedule_time": time_at(tl, R) if R < 300 else 0.0, "schedule_disk_time": new,
                          "pattern_angle_difference_rad": {f"{q:g}": float((omega * q ** -1.5 * (new - old["material_time"]) + math.pi) % (2 * math.pi) - math.pi) for q in rings},
                          "turns_difference": {f"{q:g}": float(omega * q ** -1.5 * (new - old["material_time"]) / (2 * math.pi)) for q in rings}}
        print(R, {k: (round(v, 3) if isinstance(v, float) else {a: round(b, 2) for a, b in v.items()}) for k, v in rows[f"{R:g}"].items()}, flush=True)
    save_json(PATH / "audit.json", {"studies": STUDIES, "layer_digest": layers["digest"], "working_digest": c.digest(), "states": rows})


def schedule():
    tl, fall, c = timeline()
    t = np.arange(round(tl.duration * c.fps)) / c.fps
    r = np.array([tl.radius_at(x) for x in t])
    tau = np.array([tl.proper_time_at(x, fall) for x in t])
    err = tau - np.array([expected_proper_time(x) for x in r])
    half = 0.25 / c.fps
    out = {"frames": len(t), "max_abs_proper_time_error_M": float(np.abs(err).max()), "total_proper_time_M": expected_proper_time(0.75), "monotonic": bool((np.diff(r) < 0).all()),
           "mathematical_endpoint": {"t": tl.duration, "radius": tl.radius_at(tl.duration)}, "last_stored_frame": {"frame": len(t) - 1, "t": float(t[-1]), "radius": float(r[-1])},
           "first_exposure": {"nominal": [-half, half], "used": [0.0, 2 * half], "shift_s": half}, "last_exposure": {"nominal": [float(t[-1]) - half, float(t[-1]) + half], "shift_s": 0.0},
           "endpoint_still": {"nominal": [tl.duration - half, tl.duration + half], "used": [tl.duration - 2 * half, tl.duration], "shift_s": -half, "stored": False}, "targets": {}}
    for R in TARGETS:
        x = time_at(tl, R) if R < 300 else 0.0
        k = min(int(x * c.fps + 1e-9), len(t) - 1)
        out["targets"][f"{R:g}"] = {"t": x, "frames": [k, min(k + 1, len(t) - 1)], "frame_radii": [float(r[k]), float(r[min(k + 1, len(t) - 1)])], "proper_time_M": expected_proper_time(R),
                                    "days": expected_proper_time(R) * 4925.5 / 86400, "kepler_phase_rad": {f"{q:g}": kepler_phase(q, expected_proper_time(R)) for q in (6.0, 18.0, 60.0, 190.0)}}
        print(R, out["targets"][f"{R:g}"], flush=True)
    print({k: v for k, v in out.items() if k != "targets"})
    save_json(PATH / "schedule.json", out)


def ring(tex, field, radius, n=8192):
    """The field's broad channel along a ring, bilinear."""
    side = tex.shape[0]
    a = np.arange(n) / n * 2 * math.pi
    x, y = [radius * f(a) / field["extent"] * side + side / 2 - 0.5 for f in (np.cos, np.sin)]
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    return (tex[j, i] * (1 - u) + tex[j, i + 1] * u) * (1 - v) + (tex[j + 1, i] * (1 - u) + tex[j + 1, i + 1] * u) * v


def rotation():
    res = []
    with Study("control", width=512) as s:
        flow = s.r.flow
        for R, gap in ((150.0, 6.0), (14.0, 6.0), (2.0, 4.0)):
            base = s.at_radius(R)["samples"][0]["disk_time"]
            for label, domain, rho in (("inner", None, 10.0), ("D1", 0, 30.0), ("D2", 1, 100.0), ("D3", 2, 180.0)):
                scale = s.cfg.material_clock_scale / 4
                dtau = 0.12 * rho ** 1.5                      # about 0.12 rad: shorter than the features' lives
                got = []
                for x in (base, base + dtau * scale):
                    if domain is None:
                        flow.update(x, force=True)
                        f = flow
                    else:
                        flow.extra.update(x)
                        f = flow.extra.fields[domain]
                    tex = f.read_split(0)[..., 0]
                    got.append(np.stack([ring(tex, {"extent": f.extent}, rho * q) for q in (0.995, 1.0, 1.005)]).mean(0))
                a, b = [np.fft.rfft(g - g.mean()) for g in got]
                corr = np.fft.irfft(np.conj(a) * b, 8 * len(got[0]))
                k = int(corr.argmax())
                p, q, w = corr[k - 1], corr[k], corr[(k + 1) % len(corr)]
                turn = (k + 0.5 * (p - w) / (p - 2 * q + w)) / len(corr) * 2 * math.pi
                turn = (turn + math.pi) % (2 * math.pi) - math.pi
                want = dtau * rho ** -1.5
                row = {"observer": R, "where": label, "rho": rho, "proper_time_between_M": dtau, "measured_rad": turn, "kepler_rad": want, "ratio": turn / want, "correlation": float(q / np.sqrt((np.abs(a) ** 2).sum() * (np.abs(b) ** 2).sum()) * 4 * len(got[0]))}
                res.append(row)
                print({k: round(v, 5) if isinstance(v, float) else v for k, v in row.items()}, flush=True)
    save_json(PATH / "rotation.json", res)


def exposure():
    from cosmic_engine.cinema import LOOKS
    from cosmic_engine.journey import exposure_path
    out = {}
    for R in (300.0, 14.0, 1.4):
        with Study("control", width=1024) as s:
            t = s.at_radius(R)["t"]
            a, _ = s.render(t)
            ev = s.r.view.display.look.exposure_ev
            want = exposure_path(s.r.state(t)["observer_radius"])
        with Study("control", width=1024, exposure_curve="", cinema_exposure=want - LOOKS["I6"].exposure_ev) as s:
            b, _ = s.render(t)
            other = s.r.view.display.look.exposure_ev
        out[f"{R:g}"] = {"curve_ev": want, "look_ev_used": ev, "constant_look_ev_used": other, "scene_exposure_ev": s.cfg.exposure, "identical_frames": bool((a == b).all()),
                         "max_difference_16bit": int(np.abs(a.astype(int) - b.astype(int)).max())}
        print(R, out[f"{R:g}"], flush=True)
    save_json(PATH / "exposure.json", out)


if __name__ == "__main__":
    for what in sys.argv[1:]:
        globals()[what]()
