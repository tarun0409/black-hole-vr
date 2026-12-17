"""JOURNEY-01/04 section 3: one way to state "the film at radius r", shared by every study of this iteration.

A Study is the production renderer on the JOURNEY-01/03 WORKING configuration plus explicit overrides. Radii are mapped to time by the
renderer's own timeline, so layers, stills, clips and production frames at a radius are the same physical state:
  at_radius(r)      the exact schedule time, the bracketing stored frames and their radii, and the shutter samples' states
  record(t, meta)   resolved configuration, digest, source hash, clock scale, observer proper time, the disk time of every base sample,
                    the field times left in the inner and outer domains, exposure and sample counts: stored with every study
  layers(name)      linear disk and sky layers of a named film state (TARGETS). Collection and every reader share one key (layer_key:
                    version, full resolved configuration with gain and exposure, exact film time, source hash of cosmic_engine/) and one
                    check (checked_layers); a file that differs is refused, not reused. SCIENCE-01/01: until then the key left out the sky
                    gain and the exposure curve, and grade/parity/join read the files without any key
The independent check of the clock (no project code) is expected_proper_time and kepler_phase."""
from __future__ import annotations

import hashlib
import json
import math
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/JOURNEY-01/04"
L = np.array([0.2126, 0.7152, 0.0722], np.float32)
CONTROL = {}                                                                           # the JOURNEY-01/03 working textures
FINE = dict(disk_domain_sizes="4096,2048,4096")                                        # D3 at 4096 cells: the quality reference
CROP = dict(FINE, disk_domain_crop="0,0,2048")                                         # its central 2048 cells only
VARIANTS = {"control": CONTROL, "fine": FINE, "crop": CROP, "fine23": dict(disk_domain_sizes="4096,4096,4096"),
            "ultra": dict(disk_domain_sizes="4096,2048,8192", disk_domain_crop="0,0,4096")}             # D3 at half the fine texel: diagnostic only
KEY_VERSION = 2
LAYERS = OUT / "layers-v2"                                                             # layers/ is the evidence of JOURNEY-01/04 as delivered
TARGETS = {"300rg": 300.0, "150rg": 150.0, "60rg": 60.0, "14rg": 14.0, "3rg": 3.0, "2rg": 2.0, "1rg": 1.0, "0.75rg": 0.75}
M_SECONDS = 4925.5                                                                     # G M / c^3 for 10^9 solar masses


def source_hash():
    h = hashlib.sha256()
    for p in sorted([*ROOT.glob("cosmic_engine/**/*.py"), *ROOT.glob("cosmic_engine/shaders/*")]):
        h.update(p.relative_to(ROOT).as_posix().encode() + p.read_bytes())
    return h.hexdigest()[:16]


def expected_proper_time(r, start=300.0):
    return math.sqrt(2.0) / 3.0 * (start ** 1.5 - r ** 1.5)


def kepler_phase(rho, tau):
    return (tau * rho ** -1.5) % (2 * math.pi)


def config(**changes):
    from cosmic_engine import offline as O
    from journey03_layers import WORKING
    return replace(O.PRESETS["I7-DEV"], **{**WORKING, **changes})


def study_config(variant, width=4096, **changes):
    return config(width=width, height=width // 2, **{**VARIANTS[variant], **changes})


def film_time(cfg, name):
    """Film time of a named state, from the production inversion and schedule built here from the configuration alone (no renderer)."""
    from cosmic_engine.infall import RadialInfall
    from cosmic_engine.journey import SCHEDULES, PacedTimeline
    from cosmic_engine.offline import film_time_at_radius
    tl, fall = PacedTimeline(*SCHEDULES[cfg.journey]), RadialInfall(cfg.fall_start)
    if name == "last-frame":                       # the last stored frame; the schedule's end (the state "0.75rg") is not a stored frame
        return (round(tl.duration * cfg.fps) - 1) / cfg.fps
    return film_time_at_radius(TARGETS[name], fall, tl) if TARGETS[name] < cfg.fall_start else 0.0


def layer_key(cfg, t, source):
    """The one cache identity: version, every resolved setting, the exact film time and the engine source."""
    return hashlib.sha256(json.dumps([KEY_VERSION, asdict(cfg), float(t).hex(), source], sort_keys=True).encode()).hexdigest()


def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()


def checked_layers(path, cfg, variant, name, t, source):
    """(disk, sky, record, final) of a stored file, after its identity, its record and its arrays have been checked; RuntimeError otherwise."""
    with np.load(path) as d:
        if "key" not in d or "record" not in d:
            raise RuntimeError(f"{path.name} has no key or record")
        key, rec = str(d["key"]), json.loads(str(d["record"]))
        want = {"key_version": KEY_VERSION, "key": layer_key(cfg, t, source), "variant": variant, "name": name, "t": float(t), "digest": cfg.digest(),
                "source_sha256_16": source, "config": json.loads(json.dumps(asdict(cfg)))}
        bad = [k for k, v in want.items() if rec.get(k) != v] + (["stored key"] if key != want["key"] else [])
        if bad:
            raise RuntimeError(f"{path.name} belongs to another state, configuration or source ({', '.join(bad)}): move it away to recompute")
        disk, sky, final = d["disk"], d["sky"], d["final"]
    for k, a in (("disk", disk), ("sky", sky), ("final", final)):
        if sha(a) != rec["sha256"][k]:
            raise RuntimeError(f"{path.name}: {k} differs from its recorded hash")
    return disk, sky, rec, final


def read_layers(variant, name, width=4096, folder=None, **changes):
    """The reader of grade, parity and join: same key and check as collection, with the film time recovered independently."""
    cfg = study_config(variant, width, **changes)
    return checked_layers((folder or LAYERS) / f"{variant}-{width}-{name}.npz", cfg, variant, name, film_time(cfg, name), source_hash())


def unit_sky(sky, rec):
    """The stored sky layer at sky gain 1, from the scale recorded with it."""
    scale = rec["config"]["sky_gain_scale"]
    if not scale > 0:
        raise ValueError(f"the stored sky has scale {scale}: the unit sky cannot be recovered")
    return sky / np.float32(scale)


class Study:
    def __init__(self, variant="control", width=4096, profile=False, **changes):
        from cosmic_engine import offline as O
        self.O, self.variant = O, variant
        self.cfg = study_config(variant, width, **changes)
        self.r = O.OfflineRenderer(self.cfg, require_renderer="RTX 3050", profile=profile)
        self.shot = O.Shot("journey", 0.0, self.cfg.video_minutes * 60)
        self.source = source_hash()
        self.last_frame = round(self.shot.end * self.cfg.fps) - 1

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.r.close()

    def at_radius(self, radius):
        t = self.O.film_time_at_radius(radius, self.r.fall, self.r.timeline) if radius < self.cfg.fall_start else 0.0
        k = min(int(math.floor(t * self.cfg.fps + 1e-9)), self.last_frame)
        pair = [k, min(k + 1, self.last_frame)]
        times, shift = self.r.exposure_times(t, self.shot)
        return {"target_radius": radius, "t": t, "frames": pair, "frame_radii": [self.r.state(q / self.cfg.fps)["observer_radius"] for q in pair],
                "exposure_shift_s": shift, "beyond_last_stored_frame": t > self.last_frame / self.cfg.fps,
                "samples": [{"t": x, **{q: self.r.state(x)[q] for q in ("observer_radius", "proper_time", "disk_time")}} for x in times]}

    def render(self, t):
        rgb, meta = self.r.render(t, self.shot)
        return rgb, meta

    def eight(self, t):
        rgb, meta = self.render(t)
        return (rgb >> 8).astype(np.uint8) if rgb.dtype == np.uint16 else rgb, meta

    def linear(self):
        return self.r.scene_linear(0, None)

    def key(self, t):
        return layer_key(self.cfg, t, self.source)

    def time(self, name):
        """The renderer's own film time of a named state."""
        return self.last_frame / self.cfg.fps if name == "last-frame" else self.at_radius(TARGETS[name])["t"]

    def record(self, t, meta):
        st, ex = self.r.state(t), self.r.flow.extra
        tau = st["proper_time"]
        return {"variant": self.variant, "digest": self.cfg.digest(), "config": asdict(self.cfg), "source_sha256_16": self.source, "gl_renderer": self.r.renderer,
                "t": t, "frame": t * self.cfg.fps, "radius": st["observer_radius"], "proper_time": tau, "proper_time_expected": expected_proper_time(st["observer_radius"]),
                "days": tau * M_SECONDS / 86400, "clock_scale": self.cfg.material_clock_scale, "temporal_samples": meta["temporal_samples"], "exposure_shift_s": meta["exposure_shift_s"],
                "sample_disk_times": [s["disk_time"] for s in meta["sample_states"]], "field_time_after_frame": self.r.flow.time,
                "domain_times_after_frame": [f.time for f in ex.fields], "material_times_after_frame": [m.time for m in ex.materials],
                "exposure_ev": self.r.view.display.look.exposure_ev, "sky_gain": self.r.view.sky.gain}

    def layers(self, name, folder=None):
        """(disk, sky at the working gain, record, the production frame), layers linear; computed once per state, configuration and source."""
        folder, t = folder or LAYERS, self.time(name)
        if t != film_time(self.cfg, name):
            raise RuntimeError(f"{name}: the renderer's film time {t!r} differs from the independent one {film_time(self.cfg, name)!r}")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / f"{self.variant}-{self.cfg.width}-{name}.npz"
        if path.exists():
            return checked_layers(path, self.cfg, self.variant, name, t, self.source)
        gain = self.r.view.sky.gain
        final, meta = self.render(t)
        full, rec = self.linear(), self.record(t, meta)
        try:
            self.r.view.sky.gain = 0.0
            self.render(t)
            disk = self.linear()
        finally:
            self.r.view.sky.gain = gain
        sky, key = full - disk, self.key(t)
        rec.update({"key_version": KEY_VERSION, "key": key, "name": name, "sha256": {"linear": sha(full), "disk": sha(disk), "sky": sha(sky), "final": sha(final)}})
        rec = json.loads(json.dumps(rec))
        tmp = path.with_name(path.stem + ".partial.npz")
        np.savez(tmp, disk=disk, sky=sky, final=final, key=key, record=json.dumps(rec))
        tmp.replace(path)
        return disk, sky, rec, final


def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(json.dumps(data, indent=1).encode())


def directions(x, y, width, height):
    """Unit view directions of equirectangular pixel positions in the tracer's frame (+z outward; the film looks along -z)."""
    la, lo = (0.5 - y / height) * np.pi, (x / width - 0.5) * 2 * np.pi
    return np.stack([np.cos(la) * np.sin(lo), np.sin(la), -np.cos(la) * np.cos(lo)], -1)


def disk_points(radius, x, y, width, height, step=0.02, order=0):
    """(rho, disk x, disk y) of the first (order 0) disk crossing seen at pixel positions: float64, independent of the shader. The disk
    axes are the shader's, so x and y are texture axes of every material domain."""
    from journey02_retarded import trace
    rho, _, psi, _ = trace(radius, directions(x, y, width, height), r_out=600.0, kmax=order + 1, step=step)
    rho, psi = rho[:, order], psi[:, order]
    return rho, rho * np.cos(psi), rho * np.sin(psi)
