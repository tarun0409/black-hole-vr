"""SCIENCE-01/02 section 1: stored study images that know exactly what they are.

A stored image carries a manifest: engine and study source hashes, the resolved configuration and its digest, the observer event (film time, radius,
PG time), camera, size, sample pattern, clock scale, seed, the lookback constants, the method and all its parameters (lookbacks, ladder rungs with
tent sides, image and domain selection), and the SHA-256 of every array. identity() builds all but the last on the CPU from the state's name and the
method, without a renderer; the renderer refuses to store when its own state differs, and read() refuses any file whose manifest is not the one
expected now. Nothing is ever appended to a stored file. SCIENCE-01/01 kept one NPZ per state, keyed by name, to which a method was added after the
shader had changed."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from journey04_state import film_time, sha, source_hash, study_config
from science01_delay import OUT

VERSION = 1
TOOLS = Path(__file__).resolve().parent
PIXELS = ("journey04_state.py", "science01_delay.py", "science01_methods.py", "science02_store.py")      # the study code that decides pixel values
EXTRA = {"40rg": 40.0, "20rg": 20.0, "8rg": 8.0, "4rg": 4.0, "1.6rg": 1.6}                                # off the survey's states
SAMPLING = {"point": dict(shutter_degrees=0.0, spatial_samples=2, boundary_total=0), "production": {}}


def study_hash():
    h = hashlib.sha256()
    for n in PIXELS:
        h.update(n.encode() + (TOOLS / n).read_bytes())
    return h.hexdigest()[:16]


def state_time(name, cfg):
    """Film time of a named state, a radius name, or 'frame-K' (a stored frame)."""
    if name.startswith("frame-"):
        return int(name[6:]) / cfg.fps
    if name in ("last-frame", "300rg", "60rg", "14rg", "3rg", "2rg", "0.75rg"):
        return film_time(cfg, name)
    from cosmic_engine.infall import RadialInfall
    from cosmic_engine.journey import SCHEDULES, PacedTimeline
    from cosmic_engine.offline import film_time_at_radius
    return film_time_at_radius(float(name[:-2]), RadialInfall(cfg.fall_start), PacedTimeline(*SCHEDULES[cfg.journey]))


def event(t, cfg):
    from cosmic_engine.infall import RadialInfall
    from cosmic_engine.journey import SCHEDULES, PacedTimeline
    fall = RadialInfall(cfg.fall_start)
    tau = PacedTimeline(*SCHEDULES[cfg.journey]).proper_time_at(t, fall)
    return {"film_seconds": t, "proper_time_M": tau, "radius": fall.radius_at_time(tau)}


def config_for(mode, width=2048, sampling="point"):
    return study_config("crop", width, disk_delay=mode, **SAMPLING[sampling])


def identity(state, method, parameters, mode, width=2048, sampling="point", patch=None):
    from cosmic_engine import disk_delay as DD
    cfg = config_for(mode, width, sampling)
    d = {"version": VERSION, "engine_source_16": source_hash(), "study_source_16": study_hash(), "digest": cfg.digest(), "config": asdict(cfg), "state": state, "observer": event(state_time(state, cfg), cfg),
         "camera": "forward: yaw 0, pitch 0, equirectangular sphere", "size": [cfg.width, cfg.height], "patch": patch, "sampling": sampling, "clock_scale": cfg.material_clock_scale, "seed": cfg.flow_seed,
         "fits": {"pivot": DD.PIVOT, "hold": DD.HOLD, "later": DD.LATER, "later_ramp": [DD.LATER_FROM, DD.LATER_FULL]}, "method": method, "parameters": parameters}
    return json.loads(json.dumps(d))


def path_of(root, ident):
    size = f"{ident['size'][0]}" + (f"-{'x'.join(map(str, ident['patch']))}" if ident["patch"] else "") + ("" if ident["sampling"] == "point" else f"-{ident['sampling']}")
    return Path(root) / size / ident["state"] / f"{ident['method']}.npz"


def write(root, ident, observed, **arrays):
    """observed: the renderer's own event and digest; it must be the one the identity was built from."""
    want = {**ident["observer"], "digest": ident["digest"]}
    if {k: observed.get(k) for k in want} != want:
        raise RuntimeError(f"the renderer's state {observed} is not {want}")
    path = path_of(root, ident)
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {**ident, "arrays_sha256": {k: sha(a) for k, a in arrays.items()}}
    tmp = path.with_name(path.stem + ".partial.npz")
    np.savez(tmp, **arrays, manifest=json.dumps(manifest))
    tmp.replace(path)
    return manifest


def read(root, ident):
    """The arrays of exactly this identity; RuntimeError when the file describes anything else or its arrays changed."""
    path = path_of(root, ident)
    with np.load(path) as d:
        if "manifest" not in d.files:
            raise RuntimeError(f"{path.name} has no manifest")
        m = json.loads(str(d["manifest"]))
        hashes = m.pop("arrays_sha256", {})
        bad = [k for k in sorted(set(m) | set(ident)) if m.get(k) != ident.get(k)]
        if bad:
            raise RuntimeError(f"{path.parent.name}/{path.name} was made for another {', '.join(bad)}")
        arrays = {k: d[k] for k in d.files if k != "manifest"}
    if set(arrays) != set(hashes) or any(sha(a) != hashes[k] for k, a in arrays.items()):
        raise RuntimeError(f"{path.name}: an array differs from its manifest")
    return arrays


def has(root, ident):
    try:
        read(root, ident)
        return True
    except FileNotFoundError:
        return False
