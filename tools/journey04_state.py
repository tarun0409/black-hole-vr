"""JOURNEY-01/04 section 3: one way to state "the film at radius r", shared by every study of this iteration.

A Study is the production renderer on the JOURNEY-01/03 WORKING configuration plus explicit overrides. Radii are mapped to time by the
renderer's own timeline, so layers, stills, clips and production frames at a radius are the same physical state:
  at_radius(r)      the exact schedule time, the bracketing stored frames and their radii, and the shutter samples' states
  record(t, meta)   resolved configuration, digest, source hash, clock scale, observer proper time, the disk time of every base sample,
                    the field times left in the inner and outer domains, exposure and sample counts: stored with every study
  layers(t)         linear disk and sky layers of that frame. The cache key is the digest, the time, the size and the hash of
                    cosmic_engine/; a file whose stored key differs is refused, not reused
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


class Study:
    def __init__(self, variant="control", width=4096, profile=False, **changes):
        from cosmic_engine import offline as O
        self.O, self.variant = O, variant
        self.cfg = config(width=width, height=width // 2, **{**VARIANTS[variant], **changes})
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
        data = {k: v for k, v in asdict(self.cfg).items() if k not in ("exposure_curve", "sky_gain_scale")}
        return hashlib.sha256(json.dumps([data, float(t).hex(), self.source], sort_keys=True).encode()).hexdigest()[:20]

    def record(self, t, meta):
        st, ex = self.r.state(t), self.r.flow.extra
        tau = st["proper_time"]
        return {"variant": self.variant, "digest": self.cfg.digest(), "config": asdict(self.cfg), "source_sha256_16": self.source, "gl_renderer": self.r.renderer,
                "t": t, "frame": t * self.cfg.fps, "radius": st["observer_radius"], "proper_time": tau, "proper_time_expected": expected_proper_time(st["observer_radius"]),
                "days": tau * M_SECONDS / 86400, "clock_scale": self.cfg.material_clock_scale, "temporal_samples": meta["temporal_samples"], "exposure_shift_s": meta["exposure_shift_s"],
                "sample_disk_times": [s["disk_time"] for s in meta["sample_states"]], "field_time_after_frame": self.r.flow.time,
                "domain_times_after_frame": [f.time for f in ex.fields], "material_times_after_frame": [m.time for m in ex.materials],
                "exposure_ev": self.r.view.display.look.exposure_ev, "sky_gain": self.r.view.sky.gain}

    def layers(self, t, name):
        """(disk, sky at the working gain, record, the production frame), layers linear; computed once per configuration, time and source."""
        folder = OUT / "layers"
        folder.mkdir(parents=True, exist_ok=True)
        path, key = folder / f"{self.variant}-{self.cfg.width}-{name}.npz", self.key(t)
        if path.exists():
            d = np.load(path)
            if str(d["key"]) != key:
                raise RuntimeError(f"{path.name} belongs to another clock, configuration or source: remove it to recompute")
            return d["disk"], d["sky"], json.loads(str(d["record"])), d["final"]
        gain = self.r.view.sky.gain
        final, meta = self.render(t)
        full, rec = self.linear(), self.record(t, meta)
        try:
            self.r.view.sky.gain = 0.0
            self.render(t)
            disk = self.linear()
        finally:
            self.r.view.sky.gain = gain
        np.savez(path, disk=disk, sky=full - disk, final=final, key=key, record=json.dumps(rec))
        return disk, full - disk, rec, final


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
