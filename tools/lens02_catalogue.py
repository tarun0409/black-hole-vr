"""CPU replica of the procedural star catalogue (universe.glsl hash, cell_id, random), for references.

Each lattice cell of a layer holds one star at p = cell + 0.5 + jitter (cell units; direction p/|p|),
with brightness b = random^6, width w = mix(0.018, 0.065, b), peak mix(0.035, 1.7, b) and colour.
A star is visible to the degree support(||p| - scale|) = 1 - smoothstep(0.20, 0.34, .), its offset
along the line of sight. Its source-plane flux (radiance x steradian) is
    F = colour * peak * support * 2 pi w^2 / scale^2   (x (0.16 + 0.24 band) for the second layer).
Point-star references treat that flux as concentrated at p/|p|.
"""
import numpy as np

M32 = np.uint64(0xFFFFFFFF)


def _u32(x):
    return np.asarray(x, np.uint64) & M32


def hash32(v):
    v = _u32(v)
    v ^= v >> np.uint64(16)
    v = (v * np.uint64(0x7FEB352D)) & M32
    v ^= v >> np.uint64(15)
    v = (v * np.uint64(0x846CA68B)) & M32
    return v ^ (v >> np.uint64(16))


def random(v):
    return (hash32(v) >> np.uint64(8)).astype(np.float64) / 16777216.0


def cell_id(cells, seed):
    c = np.asarray(cells, np.int64)
    as_u32 = lambda x: _u32(x.astype(np.int64) & 0xFFFFFFFF)
    return hash32(as_u32(c[..., 0]) ^ _u32(seed)) ^ hash32((as_u32(c[..., 1]) + np.uint64(0x9E3779B9)) & M32) \
        ^ hash32((as_u32(c[..., 2]) + np.uint64(0x85EBCA6B)) & M32)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def band(direction):
    n = np.array([0.28, 0.92, 0.18])
    n = n / np.linalg.norm(n)
    lat = np.abs(direction @ n)
    return np.exp(-lat * lat * 42.0)


LAYERS = ((74.0, 0, False), (145.0, 0x51ED270B, True))


def stars(cells, scale, seed):
    """Star records for integer cells (n, 3) of one layer."""
    ids = cell_id(cells, seed)
    jitter = (np.stack([random(ids), random(ids + np.uint64(1)), random(ids + np.uint64(2))], -1) - 0.5) * 0.30
    p = cells + 0.5 + jitter
    norm = np.linalg.norm(p, axis=-1)
    direction = p / norm[:, None]
    b = random(ids + np.uint64(3)) ** 6
    w = 0.018 + (0.065 - 0.018) * b
    peak = 0.035 + (1.7 - 0.035) * b
    t = random(ids + np.uint64(4))
    c1, c2 = np.array([1.0, 0.67, 0.43]), np.array([0.57, 0.75, 1.0])
    colour = c1 + (c2 - c1) * t[:, None]
    colour = colour + (np.array([1.0, 0.95, 0.89]) - colour) * 0.45
    support = 1 - smoothstep(0.20, 0.34, np.abs(norm - scale))
    flux = colour * (peak * support * 2 * np.pi * w * w / scale ** 2)[:, None]
    return dict(direction=direction, width=w / scale, flux=flux, peak=peak, support=support)


def catalogue(region_directions, seed=42, pad=1):
    """All stars of both layers in cells within `pad` cells of the given sample directions (n, 3)."""
    out = []
    for scale, offset, banded in LAYERS:
        base = np.floor(region_directions * scale).astype(np.int64)
        cells = set()
        for dx in range(-pad, pad + 1):
            for dy in range(-pad, pad + 1):
                for dz in range(-pad, pad + 1):
                    cells.update(map(tuple, base + np.array([dx, dy, dz])))
        cells = np.array(sorted(cells), np.int64)
        record = stars(cells, scale, seed ^ offset)
        keep = record["support"] > 0
        record = {k: v[keep] for k, v in record.items()}
        if banded:
            record["flux"] = record["flux"] * (0.16 + 0.24 * band(record["direction"]))[:, None]
        record["layer"] = np.full(keep.sum(), 2 if banded else 1)
        out.append(record)
    return {k: np.concatenate([o[k] for o in out]) for k in out[0]}
